; Vector PoC - the desert fly-by as real vector graphics on the Z80: the camera
; between its key positions, rotation, back faces, depth order, perspective, the
; near plane, then the polygons (world.inc, math.inc, poly.inc), in one 16 KB
; page.  The motion follows the clock, so a slow frame never slows the flight.
; The background is the raster-interrupt one of poc/desert.
; RAM: 0x8000 line tables and extents, 0x8A00 objects, 0x8C00 the polygon
; list, 0x8F00 variables, 0x9000 the filler, stacks below 0xC000; the screens
; are 0x4000 and 0xC000.   Build: tools/build_vector.sh
        include "plus.inc"
PL      equ 0x8C00
VARS    equ 0x8F00
LOOPS   equ 0x9000
SLEDN   equ 24
INKMIN  equ 43
LOGV    equ 0xA000              ; blanks per frame, one byte each, from the start
        ifndef INKUS
        define INKUS 55         ; the ink write, us into the interrupt: no jitter on a
        endif                   ; GX4000 (HW-5)
        define SIDLIST 0xB300   ; behind the sound DMA's lists: subtune 3 has samples on channel C too
        org 0x0000
        di
        ld sp,0xBFFE
        jp start
        ds 0x38-$
        jp isr
frame:  push de
        ld hl,(vtime)
        inc hl
        ld (vtime),hl
        ld hl,since
        inc (hl)
        ld a,(pending)
        or a
        jr z,nof
        ld a,(hl)
        ld (hl),0
        ld (lastvb),a
        xor a
        ld (pending),a
        ld hl,flips
        inc (hl)
        ld bc,0xBC0C
        out (c),c
        ld a,(newr12)
        inc b
        out (c),a
        ld hl,(newband)
        ld (band),hl
nof:    ld hl,(band)            ; the top colour, then as any other line
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (ASIC_PAL),de
        ld a,(hl)
        ld (ASIC_PRI),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (rnext),de
        ld (rptr),hl
        call music
        ld a,(vtime)            ; (every other frame is enough for the pad)
        rrca
        call c,pad
        pop de
        jp iret

start:  ld bc,0x7FC0
        out (c),c
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        call asic_unlock
        ld hl,crtc
        ld e,0
cr1:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,cr1
        ld a,RMR2_P0
        call rm_set
        ld hl,0x4000            ; all the RAM to 0, both screens: they may hold a picture
        ld de,0x4001
        ld bc,0xBFFF
        ld (hl),0
        ldir
        ld hl,loopsrc
        ld de,LOOPS
        ld bc,loopend-LOOPS
        ldir
        ld hl,EXT*256           ; nothing drawn yet
        call ext0
        ld hl,(EXT+2)*256
        call ext0
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,inks
        ld de,ASIC_PAL
        ld bc,34
        ldir
        ld hl,ASIC_SPR
        ld bc,0x8000
sp1:    ld (hl),c
        inc l
        djnz sp1
        ld a,200
        ld (ASIC_PRI),a
        xor a
        ld (ASIC_DCSR),a
        ld a,RMR2_P0
        call rm_set
        ld hl,(BANDTAB)
        ld (band),hl
        ld hl,marker
        ld (rptr),hl
        ld hl,LOGV
        ld (logp),hl
        ld a,2
        ld (dirty),a
        ld a,1                  ; this tune: the AY alone (HW-6)
        ld (musmode),a
        ld a,INKUS
        ld (inkus),a
        call music_init
        im 1
        ei

; ---- one frame
main:   call controls
        ld a,(bufhi)
        xor 0x80
        ld (bufhi),a
        rlca
        rlca
        ld c,a
        add a,LTLO/256
        ld (pl_lt0+1),a
        ld (pl_lt1+1),a
        ld (er_lt+1),a
        ld a,c
        add a,EXT
        ld (pl_ext0+1),a
        ld (pl_ext1+1),a
        ld (er_ext+1),a
        ld hl,(vtime)           ; the moment this frame shows
        ld de,(tstart)
        or a
        sbc hl,de
        ld a,(frozen)
        or a
        jr z,m0
        ex de,hl                ; held: the start moves along
        ld hl,(vtime)
        ld bc,(ftime)
        or a
        sbc hl,bc
        ld (tstart),hl
        ld h,b
        ld l,c
m0:     ld (ftime),hl
        ld de,TEND
        push hl
        or a
        sbc hl,de
        pop hl
        jr c,m1
        ld hl,(vtime)           ; from the start again
        ld (tstart),hl
        ld a,2
        ld (dirty),a
        xor a
        ld (nsec),a
        ld (fpsmin),a
        ld hl,0
m1:     call world
        call erase
        call polys
        call status
        ld hl,(logp)            ; blanks between the last two flips
        ld a,(lastvb)
        ld (hl),a
        ld a,h
        cp 0xA3
        jr nc,m4
        inc hl
        ld (logp),hl
m4:     ld a,(hor)
        sub HORMIN
        add a,a
        ld e,a
        ld d,0
        ld hl,BANDTAB
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (newband),de
        ld a,(bufhi)
        or a
        ld a,0x10
        jr z,m5
        ld a,0x30
m5:     ld (newr12),a
        ld a,1
        ld (pending),a
m6:     ld a,(pending)
        or a
        jr nz,m6
        jp main

ext0:   ld (hl),0xFF
        inc l
        jr nz,ext0
        ret

status: ld hl,(vtime)
        ld a,(vmark)
        ld b,a
        ld a,l
        sub b
        cp 50
        jr c,st2
        ld a,l
        ld (vmark),a
        ld a,(flips)
        ld (fps),a
        ld b,a
        ld a,2
        ld (dirty),a
        xor a
        ld (flips),a
        ld a,(nsec)
        inc a
        jr z,st1
        ld (nsec),a
st1:    cp 2
        jr c,st2
        ld a,(fpsmin)
        or a
        jr z,st3
        cp b
        jr c,st2
st3:    ld a,b
        ld (fpsmin),a
st2:    ld hl,dirty             ; only when it changed, once in each buffer
        ld a,(hl)
        or a
        ret z
        dec (hl)
        ld hl,0x4000+21*80
        ld de,t_fps
        call text
        ld a,(fps)
        call num
        ld de,t_min
        call text
        ld a,(fpsmin)
        call num
        ld a,(musmode)
        rrca                    ; x 16
        rrca
        rrca
        rrca
        ld c,a
        ld b,0
        push hl
        ld hl,t_mode
        add hl,bc
        ex de,hl
        pop hl
        call text
        ld de,t_sec
        call text
        ld a,(sect)
        inc a
        call glyph
        ld de,t_ink
        call text
        ld a,(inkus)
        jr num
text:   ld a,(de)
        inc de
        cp 0xFF
        ret z
        push de
        call glyph
        pop de
        jr text
num:    ld b,0
n1:     cp 10
        jr c,n2
        sub 10
        inc b
        jr n1
n2:     push af
        ld a,b
        call glyph
        pop af
glyph:  push hl
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,font
        add hl,de
        ex de,hl
        pop hl
        push hl
        ld a,(bufhi)
        add a,h
        ld h,a
        ld b,8
g1:     ld a,(de)
        inc de
        ld c,a
        and 0xF0
        ld (hl),a
        inc hl
        ld a,c
        rlca
        rlca
        rlca
        rlca
        and 0xF0
        ld (hl),a
        dec hl
        ld a,h
        add a,8
        ld h,a
        djnz g1
        pop hl
        inc hl
        inc hl
        ret
SP_     equ 10
t_fps:  defb 11,12,13,0xFF
t_min:  defb SP_,14,15,16,0xFF
t_sec:  defb SP_,13,0xFF
t_ink:  defb SP_,15,16,27,0xFF

; ---- the pad: fire 1 music, fire 2 hold the flight, up / down section,
; left / right the ink write's moment
controls: ld hl,pad_new
        di
        ld c,(hl)
        ld (hl),0
        ei
        ld a,c
        or a
        ret z
        ld a,2
        ld (dirty),a
        bit 5,c
        jr z,1F
        ld a,(musmode)
        inc a
        cp NMODES
        jr c,8F
        xor a
8:      ld (musmode),a
        di
        call seek
        ei
        xor a                   ; (and the slowest second starts again)
        ld (fpsmin),a
        ld (nsec),a
1:      bit 4,c
        jr z,2F
        ld a,(frozen)
        xor 1
        ld (frozen),a
2:      bit 0,c                 ; up: the section before
        jr z,4F
        ld a,(sect)
        or a
        jr nz,3F
        ld a,NSECT
3:      dec a
        ld (sect),a
        di
        call seek
        ei
4:      bit 1,c
        jr z,5F
        ld a,(sect)
        inc a
        cp NSECT
        jr c,9F
        xor a
9:      ld (sect),a
        di
        call seek
        ei
5:
        ifdef OTHER             ; left / right: the cartridge's other 512 KB, from its start
        ld a,c
        and 12
        ret z
        di
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ld a,RMR2_P0_ASIC
        call rm_set
        xor a
        ld (ASIC_DCSR),a
        ld a,RMR2_P0
        call rm_set
        ld hl,swap
        ld de,LOGV
        ld bc,swape-swap
        ldir
        jp LOGV
swap:   ld a,(OTHER)
        jp 0
swape:
        else
        ld a,(inkus)
        bit 2,c
        jr z,6F
        cp INKMIN
        jr z,6F
        dec a
6:      bit 3,c
        jr z,7F
        cp INKMIN+SLEDN
        jr z,7F
        inc a
7:      ld (inkus),a
        ld b,a
        ld a,INKMIN+SLEDN
        sub b
        ld (isled+1),a
        ret
        endif

        include "plus_lib.inc"
        include "math.inc"
        include "world.inc"
        include "music.inc"
        include "mtables.inc"
crtc:   defb 63,40,46,0x8E,38,0,22,29,0,7,0,0,0x10,0x00
inks:   defw 0x0000,0x0DF9,0x0CE8,0x0111
        ds 24
        defw 0x0000
marker: defb 0
font:   defb 0x3C,0x66,0x6E,0x76,0x66,0x66,0x3C,0
        defb 0x18,0x38,0x18,0x18,0x18,0x18,0x7E,0
        defb 0x3C,0x66,0x06,0x1C,0x30,0x66,0x7E,0
        defb 0x3C,0x66,0x06,0x1C,0x06,0x66,0x3C,0
        defb 0x1C,0x3C,0x6C,0xCC,0xFE,0x0C,0x0C,0
        defb 0x7E,0x60,0x7C,0x06,0x06,0x66,0x3C,0
        defb 0x3C,0x66,0x60,0x7C,0x66,0x66,0x3C,0
        defb 0x7E,0x66,0x06,0x0C,0x18,0x18,0x18,0
        defb 0x3C,0x66,0x66,0x3C,0x66,0x66,0x3C,0
        defb 0x3C,0x66,0x66,0x3E,0x06,0x66,0x3C,0
        ds 8                                          ; 10 space
        defb 0x7E,0x60,0x60,0x7C,0x60,0x60,0x60,0     ; 11 F
        defb 0x7C,0x66,0x66,0x7C,0x60,0x60,0x60,0     ; P
        defb 0x3C,0x66,0x60,0x3C,0x06,0x66,0x3C,0     ; S
        defb 0xC6,0xEE,0xFE,0xD6,0xC6,0xC6,0xC6,0     ; M
        defb 0x7E,0x18,0x18,0x18,0x18,0x18,0x7E,0     ; 15 I
        defb 0xC6,0xE6,0xF6,0xDE,0xCE,0xC6,0xC6,0     ; N
        defb 0x7C,0x66,0x66,0x66,0x66,0x66,0x7C,0     ; D
        defb 0x60,0x60,0x60,0x60,0x60,0x60,0x7E,0     ; L
        defb 0x66,0x66,0x66,0x66,0x66,0x3C,0x18,0     ; V
        defb 0x7E,0x60,0x60,0x7C,0x60,0x60,0x7E,0     ; 20 E
        defb 0x7E,0x18,0x18,0x18,0x18,0x18,0x18,0     ; T
        defb 0x3C,0x66,0x66,0x7E,0x66,0x66,0x66,0     ; 22 A
        defb 0x66,0x66,0x66,0x3C,0x18,0x18,0x18,0     ; Y
        defb 0x7C,0x66,0x66,0x7C,0x6C,0x66,0x66,0     ; R
        defb 0x66,0x66,0x66,0x66,0x66,0x66,0x3C,0     ; 25 U
        defb 0x7C,0x66,0x66,0x7C,0x66,0x66,0x7C,0     ; B
        defb 0x66,0x6C,0x78,0x70,0x78,0x6C,0x66,0     ; K
        defb 0x3C,0x66,0x66,0x66,0x66,0x66,0x3C,0     ; O
        defb 0x00,0x18,0x18,0x7E,0x18,0x18,0x00,0     ; 29 +
        defb 0x7E,0x06,0x0C,0x18,0x30,0x60,0x7E,0     ; 30 Z
        include "vtables.inc"
        dup 160                 ; an edge inside the window: a line a step
        push hl
        add hl,de
        edup
edend:  jp ed_ret
loopsrc:
        phase LOOPS
; ---- the raster interrupt, on its own stack: the filler borrows SP.  In RAM:
; the jump into the NOPs sets when the ink is written.
isr:    ld (isp),sp
        ld sp,ISTACK
        push af
        push bc
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,(rnext)           ; fetched by the interrupt before
isled:  jr sled+SLEDN-(INKUS-INKMIN)
sled:   dup SLEDN
        nop
        edup
        ld (ASIC_PAL),hl        ; ends INKMIN + the NOPs run us after the interrupt
        ld hl,(rptr)            ; the next line, then its colour
        ld a,(hl)
        or a
        jp z,frame
        ld (ASIC_PRI),a
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (rptr),hl
        ld (rnext),bc
iret:   ld bc,0x7F00+RMR2_P0
        out (c),c
        pop hl
        pop bc
        pop af
        ld sp,(isp)
        ei
        ret
        include "poly.inc"
loopend:
        dephase
        assert $ <= 0x3FFC
        ds 0x4000-$
ISTACK  equ 0xBF00
        org VARS
isp:    defw 0
rptr:   defw 0
rnext:  defw 0
band:   defw 0
newband: defw 0
vtime:  defw 0
tstart: defw 0
logp:   defw 0
pending: defb 0
since:  defb 0
lastvb: defb 0
vmark:  defb 0
flips:  defb 0
fps:    defb 0
dirty:  defb 0
fpsmin: defb 0
nsec:   defb 0
newr12: defb 0
bufhi:  defb 0
hor:    defw 0
cam_x:  defw 0
cam_z:  defw 0
cam_h:  defw 0
cam_yaw: defw 0
cam_hor: defw 0
cam_u:  defw 0
cam_s:  defw 0
c_sin:  defw 0
c_cos:  defw 0
r_x:    defw 0
r_z:    defw 0
o_t:    defw 0
o_cx:   defw 0
o_cz:   defw 0
o_sc:   defw 0
o_p:    defw 0
o_m:    defw 0
prR:    defw 0
prK:    defb 0
p_x:    defw 0
p_y:    defw 0
v_x:    defw 0
v_y:    defw 0
plp:    defw 0
e_pat:  defb 0
e_idx:  ds 4
e_n:    defb 0
e_i:    defb 0
e_a:    defw 0
e_b:    defw 0
e_fa:   defb 0
e_fb:   defb 0
c_a:    ds 6
c_b:    ds 6
p_n:    defb 0
p_v:    defw 0
p_pat:  defw 0
p_min:  defw 0
p_max:  defw 0
p_top:  defb 0
p_step: defb 0
p_i:    defb 0
p_j:    defb 0
e_tab:  defw 0
ex0:    defw 0
ey0:    defw 0
ex1:    defw 0
ey1:    defw 0
e_dy:   defw 0
e_sign: defb 0
e_k:    defw 0
e_x:    ds 3
inkus:  defb 0
frozen: defb 0
ftime:  defw 0
musmode: defb 0                 ; 0 off, else the versions in mtables.inc
m_ptr:  defw 0
m_page: defb 0
m_loop: defw 0
sect:   defb 0
m_buf:  defb 0
sh7:    ds 4                    ; R7-R10 as the tune has them (within a page)
over:   defb 0
d_go:   defw 0
d_src:  defw 0
d_page: defb 0
d_left: defb 0
d_list: defw 0
d_next: defb 0
d_hold: defb 0
d_pk:   defb 0                          ; the drum's part packed: 0x40 (music.inc's dnib)
m_cnt:  defb 0                          ; a reference's records left (music.inc's muref), where it goes back to
m_ret:  defw 0
m_retp: defb 0
pad_was: defb 0
pad_new: defb 0
        assert sh7/256 == (sh7+3)/256
        assert $ <= 0x9000
