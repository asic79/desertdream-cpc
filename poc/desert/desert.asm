; Desert PoC - the pyramid fly-by in mode 1 with a raster background.
; pen 0 = the background (its colour changes by raster interrupt), pens 1-2 the
; sand faces (dithered for the third tone), pen 3 shadows.  On the caption's rows
; pen 2 turns white and sprites patch the dark face back.  Frames come from poc/desert/gen.py; only
; the strips where edges moved are drawn.  25 fps is the cap (2 vertical blanks).
; Two buffers: 0x4000 and 0xC000.  The frame data is read through the upper ROM
; at 0xC000 while the writes land in the RAM under it; nothing reads the screen.
; RAM: 0x8000-0x8FFF the old columns (8 slots x 2 buffers), 0x9000 loops,
; 0xA000 variables, 0xA080 the sprite table, 0xA100 log of vertical blanks per frame, stack below 0xC000.
; Build: tools/build_desert.sh
        include "plus.inc"
SLOTCOL equ 0x80
        ifndef RDELAY
        define RDELAY 7
        endif
;RDELAY                 ; puts the ink write in the horizontal blank
LOOPS   equ 0x9000
VARS    equ 0xA000
LOGV    equ 0xA100
SHADOW  equ 0xA080             ; 16 x 8 bytes: the sprite registers to come
        org 0x0000
        di
        ld sp,0xBFFE
        jp start
        ds 0x38-$
; ---- the raster interrupt
        push af
        push bc
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,(rptr)
        ld c,(hl)               ; the ink's low address byte
        inc hl
        bit 7,c
        jr nz,frame
        ld a,(hl)
        inc hl
        ld b,ASIC_PAL/256
        dup RDELAY              ; into the horizontal blank
        nop
        edup
        ld (bc),a
        inc c
        ld a,(hl)
        inc hl
        ld (bc),a
        ld a,(hl)
        inc hl
        ld (ASIC_PRI),a
        ld (rptr),hl
iret:   ld a,(rmr2)
        ld b,0x7F
        ld c,a
        out (c),c
        pop hl
        pop bc
        pop af
        ei
        ret
; ---- after the display: flip, restart the band list
frame:  push de
        ld hl,vcount
        inc (hl)
        ld hl,since
        inc (hl)
        ld a,(pending)
        or a
        jr z,nof
        ld a,(hl)
        cp 2
        jr c,nof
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
        ld a,(sprflag)          ; the sprite table and the inks change with the flip
        or a
        jr z,fs1
        xor a
        ld (sprflag),a
        ld hl,SHADOW
        ld de,ASIC_SPR
        ld bc,128
        ldir
fs1:    ld a,(inkflag)
        or a
        jr z,nof
        xor a
        ld (inkflag),a
        ld hl,newinks
        ld de,ASIC_PAL+2
        ld bc,6
        ldir
nof:    ld hl,(band)            ; the first entry is line 0: set it now
        inc hl
        ld a,(hl)
        ld (ASIC_PAL),a
        inc hl
        ld a,(hl)
        ld (ASIC_PAL+1),a
        inc hl
        ld a,(hl)
        ld (ASIC_PRI),a
        inc hl
        ld (rptr),hl
        pop de
        jp iret

start:  ld bc,0x7FC0
        out (c),c
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        call asic_unlock
        ld hl,crtc              ; 320 x 176, standard 50 Hz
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
        ld hl,VARS
        ld de,VARS+1
        ld bc,0x3F0
        ld (hl),0
        ldir
        ld hl,loopsrc
        ld de,LOOPS
        ld bc,loopend-LOOPS
        ldir
        ld hl,RAMTAB            ; the cut-byte tables in RAM
rt1:    ld a,(hl)
        inc hl
        or a
        jr z,rt3
        ld d,a
        ld e,0
rt2:    ld a,(hl)
        inc hl
        ld b,64
rt4:    ld (de),a
        inc e
        djnz rt4
        ld a,e
        or a
        jr nz,rt2
        jr rt1
rt3:
; the ASIC: inks, the title sprites
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,inks
        ld de,ASIC_PAL
        ld bc,34
        ldir
        ld hl,sprinks
        ld de,ASIC_SPRPAL
        ld bc,sprinks_e-sprinks
        ldir
        ld hl,ASIC_SPR          ; every sprite off
        ld bc,0x8000            ; 128 bytes of 0
sp1:    ld (hl),c
        inc l
        djnz sp1
        ld a,RMR2_P0
        ld (rmr2),a
        call rm_set
        ld hl,(BANDS0)
        ld (band),hl
        ld a,0xFF               ; a lone end marker: the first interrupt is "frame"
        ld (VARS+0x70),a
        ld hl,VARS+0x70
        ld (rptr),hl
        ld a,0x40
        ld (bufhi),a            ; toggled before the first frame
restart:
        di
        call clear
        ld hl,FRAMES
        ld (fptr),hl
        ld hl,NFRAMES
        ld (left),hl
        ld hl,LOGV
        ld (logp),hl
        ld a,RMR2_P0_ASIC
        call rm_set
        ld a,200
        ld (ASIC_PRI),a
        xor a
        ld (ASIC_DCSR),a
        ld a,RMR2_P0
        call rm_set
        im 1
        ei

; ---- one frame
main:   ld a,(bufhi)            ; 0x00: the buffer at 0x4000, 0x80: 0xC000
        xor 0x80
        and 0x80
        ld (bufhi),a
        ld (e_bh0+1),a
        ld (e_bh1+1),a
        ld (e_bh2+1),a
        ld (e_bh3+1),a
        ld (e_bh4+1),a
        ld (e_bh5+1),a
        ld (r_bh+1),a
        rrca
        rrca
        rrca
        rrca
        or SLOTCOL              ; 8 pages further for the second buffer
        ld (e_slot+1),a
        ld (r_slot+1),a
        ld hl,(fptr)
        ld a,(hl)
        add a,0x80+FIRSTPAGE-1
        ld (fpage),a
        ld c,a
        ld b,UROM_PORT/256
        out (c),c
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ld h,(hl)
        ld l,a
        ex (sp),hl
        inc hl
        ld (fptr),hl
        pop hl                  ; HL = the frame's data
        ld a,(hl)
        inc hl
        ld (nband),a
        jp nextop
drawn:  ld a,(since)            ; blanks since the last flip: the log
        ld hl,(logp)
        ld (hl),a
        inc hl
        ld (logp),hl
        call status
wpend:  ld a,(pending)
        or a
        jr nz,wpend
        ld a,(nband)
        add a,a
        ld e,a
        ld d,0
        ld hl,BANDS0
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (newband),de
        ld hl,(drawnspr)        ; this frame's sprite / ink changes (two flags)
        ld (sprflag),hl
        ld hl,0
        ld (drawnspr),hl
        ld a,(bufhi)
        or a
        ld a,0x10
        jr z,v1
        ld a,0x30
v1:     ld (newr12),a
        ld a,1
        ld (pending),a
wflip:  ld a,(pending)          ; the other buffer is free after the flip
        or a
        jr nz,wflip
        ld hl,(left)
        dec hl
        ld (left),hl
        ld a,h
        or l
        jp nz,main
        jp restart

; ---- both window buffers to pen 0
clear:  ld hl,0x4000
        call cl1
        ld hl,0xC000
cl1:    ld d,h
        ld e,1
        ld bc,0x3FFF
        ld (hl),0
        ldir                    ; reads see the ROM at 0xC000: fill by value there
        bit 7,h
        ret z
        ld h,0xC0
        ld l,0
cl2:    ld (hl),0
        inc hl
        ld a,h
        or a
        jr nz,cl2
        ret

; ---- the status line: frames a second and the lowest, measured over 50 blanks
status: ld a,(vcount)
        ld c,a
        ld a,(vmark)
        ld b,a
        ld a,c
        sub b
        cp 50
        jr c,st2
        ld a,b
        add a,50
        ld (vmark),a
        ld a,(flips)
        ld (fps),a
        ld b,a
        xor a
        ld (flips),a
        ld a,(nsec)             ; the first second is start-up: not counted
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
st2:    ld hl,0x4000+21*80+4
        ld a,10
        call glyph
        ld a,11
        call glyph
        ld a,12
        call glyph
        inc hl
        ld a,(fps)
        call num
        inc hl
        inc hl
        inc hl
        ld a,13
        call glyph
        ld a,14
        call glyph
        ld a,15
        call glyph
        inc hl
        ld a,(fpsmin)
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
; A = glyph, HL = screen address for the 0x4000 buffer (moved on 2 bytes)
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
        and 0xF0                ; pen 1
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

        include "plus_lib.inc"
crtc:   defb 63,40,46,0x8E,38,0,22,29,0,7,0,0,0x10,0x00
inks:   defw 0x0000,0x0000+(0xF9)+(0xD<<8),0xE8+(0xC<<8),0x22+(0x2<<8)
        ds 24
        defw 0x0000             ; border
sprinks: defw 0x0FFF,0x0111                     ; white, black (free)
        defw 0x04B2,0x0B42,0x0A65              ; the melon: red, green, shaded rind
        defw 0x0CE8                            ; the dark sand patches under the caption
sprinks_e:
; GA colour order in the ASIC: low = red << 4 | blue, high = green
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
        defb 0x7E,0x60,0x60,0x7C,0x60,0x60,0x60,0     ; F
        defb 0x7C,0x66,0x66,0x7C,0x60,0x60,0x60,0     ; P
        defb 0x3C,0x66,0x60,0x3C,0x06,0x66,0x3C,0     ; S
        defb 0xC6,0xEE,0xFE,0xD6,0xC6,0xC6,0xC6,0     ; M
        defb 0x7E,0x18,0x18,0x18,0x18,0x18,0x7E,0     ; I
        defb 0xC6,0xE6,0xF6,0xDE,0xCE,0xC6,0xC6,0     ; N

; ---- the drawing loops: copied to RAM, their constants patched per op
loopsrc:
        phase LOOPS
; one line of an edge.  main: L = line; alternate: HL = x (col.sub), DE = slope,
; BC = the composite table (its page alternates with the line's parity)
        macro EDGEHALF par, bhs, bhr, bhl, slt, lpat, rpat, lle, lri, lne, lr1, ll1
        exx
        ld c,l
        ld a,(bc)               ; the byte the edge cuts
        ex af,af'
        ld a,h                  ; its column
        add hl,de
        if par
        dec b
        else
        inc b
        endif
        exx
slt:    ld h,0
        ld c,(hl)               ; the column two frames ago
        ld (hl),a
        ld h,LTLO/256
        cp c
        jr c,lle
        jr nz,lri
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
bhs:    adc a,0
        ld d,a
        ex af,af'
        ld (de),a
        jr lne
lri: sub c                   ; moved right: fill the old column up to the new
        ld b,a
        ld a,c
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
bhr:    adc a,0
        ld d,a
lpat:   ld a,0
lr1:    ld (de),a
        inc de
        djnz lr1
        ex af,af'
        ld (de),a
        jr lne
lle:  ld b,a                  ; moved left: fill after the new column to the old
        add a,(hl)
        ld e,a
        inc h
        ld a,(hl)
bhl:    adc a,0
        ld d,a
        ld a,c
        sub b
        ld b,a
        ex af,af'
        ld (de),a
rpat:   ld a,0
ll1:    inc de
        ld (de),a
        djnz ll1
lne:  inc l
        dec ixl
        endm
h0:     EDGEHALF 0, e_bh0, e_bh1, e_bh2, h0slot, h0lp, h0rp, h0a, h0b, h0c, h0d, h0e
        jp z,edone
h1:     EDGEHALF 1, e_bh3, e_bh4, e_bh5, h1slot, h1lp, h1rp, h1a, h1b, h1c, h1d, h1e
        jp nz,h0
edone:
opptr equ $+1
        ld hl,0
nextop: ld a,(hl)
        inc hl
        or a
        jp z,drawn
        dec a
        jp nz,notedge
; EDGE: line, height, slot, x, slope, pair
        ld c,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld ixl,a
e_slot: ld a,0                  ; (patched: the buffer's first slot page)
        add a,(hl)
        inc hl
        ld (h0slot+1),a
        ld (h1slot+1),a
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push de
        ld a,(hl)
        inc hl
        ld (opptr),hl
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,PAIRTAB
        add hl,de
        ld b,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (h0lp+1),a
        ld a,(hl)
        inc hl
        ld (h1lp+1),a
        ld a,(hl)
        inc hl
        ld (h0rp+1),a
        ld a,(hl)
        ld (h1rp+1),a
        ld a,c
        and 1
        add a,b
        ld l,c                  ; the line
        exx
        ld b,a
        pop de
        pop hl
        exx
        bit 0,l
        jp z,h0
        jp h1
notedge: dec a
        jp z,raw
        dec a
        jr z,attrs
        dec a
        jr z,image
; INKS: 3 x 2 bytes, shown with the flip
        ld de,newinks
        ld bc,6
        ldir
        ld a,1
        ld (drawnspr+1),a
        jp nextop
; ATTRIBUTES: n, n x (sprite, X, Y, magnification), shown with the flip
attrs:  ld b,(hl)
        inc hl
        ld a,1
        ld (drawnspr),a
at1:    ld a,(hl)
        inc hl
        add a,a
        add a,a
        add a,a
        add a,SHADOW & 255
        ld e,a
        ld d,SHADOW/256
        ld c,255
        dup 4
        ldi
        edup
        ld a,(hl)
        inc hl
        dup 4                   ; the magnification and its mirrors
        ld (de),a
        inc e
        edup
        djnz at1
        jp nextop
; IMAGE: sprite, cart page, address: 256 bytes into the sprite RAM
image:  ld a,(hl)
        inc hl
        add a,ASIC_SPRRAM/256
        ld d,a
        ld e,0
        ld c,(hl)               ; the whole op is read before the page changes
        inc hl
        ld a,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld h,b
        ld l,a
        ld b,UROM_PORT/256
        out (c),c
        ld bc,0x7F00+RMR2_P0_ASIC
        ld a,c
        ld (rmr2),a
        out (c),c
        ld a,16
im1:    dup 16
        ldi
        edup
        dec a
        jp nz,im1
        ld bc,0x7F00+RMR2_P0
        ld a,c
        ld (rmr2),a
        out (c),c
        ld a,(fpage)
        ld b,UROM_PORT/256
        ld c,a
        out (c),c
        pop hl
        jp nextop
; RAW: line, n, n x (slot, column), runs, runs x (column, count, byte | bytes)
raw:    ld e,(hl)
        inc hl
        ld b,(hl)
        inc hl
        inc b
        jr r2
r1:
r_slot: ld a,0
        add a,(hl)
        inc hl
        ld d,a
        ld a,(hl)
        inc hl
        ld (de),a
r2:     djnz r1
        push hl
        ld l,e
        ld h,LTLO/256
        ld e,(hl)
        inc h
        ld a,(hl)
r_bh:   add a,0
        ld d,a
        ld (r_base+1),de
        pop hl
        ld b,(hl)
        inc hl
r_base: ld de,0
        ld a,(hl)
        inc hl
        add a,e
        ld e,a
        jr nc,r3
        inc d
r3:     ld a,(hl)
        inc hl
        bit 7,a
        jr nz,r_lit
        ld c,a
        ld a,(hl)
        inc hl
        srl c                   ; 1, 2, then fours
        jr nc,r5
        ld (de),a
        inc de
r5:     srl c
        jr nc,r6
        ld (de),a
        inc de
        ld (de),a
        inc de
r6:     inc c
        jr r8
r7:     dup 4
        ld (de),a
        inc de
        edup
r8:     dec c
        jr nz,r7
        djnz r_base
        jp nextop
r_lit:  and 0x7F
        ld c,a
        ld a,b
        ld b,0
        ldir
        ld b,a
        djnz r_base
        jp nextop
loopend:
        dephase
        include "tables.inc"
        assert $ <= 0x3FFC
        ds 0x4000-$

; ---- variables (not in the cart: build_desert.sh keeps the first 16 KB)
        org VARS
rptr:   defw 0
band:   defw 0
newband: defw 0
fptr:   defw 0
left:   defw 0
logp:   defw 0
rmr2:   defb 0
pending: defb 0
since:  defb 0
vcount: defb 0
vmark:  defb 0
flips:  defb 0
fps:    defb 0
fpsmin: defb 0
nsec:   defb 0
lastvb: defb 0
newr12: defb 0
sprflag: defb 0                 ; (the pair is written together)
inkflag: defb 0
drawnspr: defw 0
fpage:  defb 0
newinks: ds 6
nband:  defb 0
bufhi:  defb 0
