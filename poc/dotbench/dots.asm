; How many dots?  A benchmark (dots.py): objects of dots turn while part 2's tune plays; the pad chooses how many, at most how
; many pictures a second, and the way they are made:
;   1 live, an object that looks the same turned half round (a ball): one calculation is good for four dots
;   2 live, any points on a grid of 32 x 32 x 32: x and y are three table entries each
;   3 stored: the addresses come from the ROM, sorted by the byte that goes there
; Two buffers, 64 bytes x 256 lines, at 0x4000 and 0xC000.  It runs at 0x8000 in the cube's place.
        include "plus.inc"
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7
        include "syms.inc"

T_YLO   equ 0x91                        ; pages: a line's address, low; a page down high, for 0xC000, a page up for 0x4000
T_XB    equ 0x93                        ; a pixel's byte, its bit, the bit of the one opposite
T_RING  equ 0x96                        ; a * the ring's radius
T_PX    equ 0x96                        ; (mode 2: three coordinates on x, on y; then the points)
T_PTS   equ 0x98
POSE    equ 0xA000
VARS_   equ 0xA080
domode  equ VARS_                       ; 0 to 2
docap   equ VARS_+1                     ; frames a picture: 1, 2
don     equ VARS_+2                     ; so much: x 64, mode 2 x 16, mode 3 x 256
dok     equ VARS_+3                     ; the buffer to draw
doready equ VARS_+4
dosince equ VARS_+5
doidle  equ VARS_+6                     ; loops of 10 us without work, since the start
dopics  equ VARS_+8                     ; pictures
docnt   equ VARS_+10                    ; by buffer: what is in its list, x 16; mode 3: layers
dopict  equ VARS_+12                    ; mode 3: by buffer, the picture's number
donext  equ VARS_+14
dosec   equ VARS_+15
dopicb  equ VARS_+16
dorate  equ VARS_+18
doshow  equ VARS_+20                    ; 9 digits wanted,
doseen  equ VARS_+30                    ; those that are there
dosp    equ VARS_+40
doframe equ VARS_+42
donew   equ VARS_+44
TOP0    equ 0xB780                      ; the lists, downwards
TOP1    equ 0xBC00

        org 0x8000
start:  di
        ld b,UROM_PORT/256              ; all of it, and the tables
        ld a,CUCPG
        out (c),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ld hl,CUCAT
        ld de,0x8000
        ld bc,codeend-0x8000
        ldir
        jp 1F
1:      ld de,(T_YLO-1)*256
        ld bc,0x600
        ldir
        ld hl,VARS_
        ld de,VARS_+1
        ld bc,127
        ld (hl),0
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ld a,GA_MODE1_LO
        ld (garom),a
        ld a,P_RAM
        ld (rompage),a
        ld a,1
        ld (docap),a
        ld (donew),a
        ld a,4
        ld (don),a
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld hl,ASIC_SPRRAM
        ld de,ASIC_SPRRAM+1
        ld bc,0xFFF
        ld (hl),a
        ldir
        ld hl,0x0FFF
        ld (ASIC_PAL+34),hl
        ld hl,0x0CF6
        ld (ASIC_PAL+2),hl
        ld hl,ASIC_SPR                  ; the digits
        ld de,doxs
        ld b,9
2:      ld a,(de)
        inc de
        ld (hl),a
        inc hl
        ld a,(de)
        inc de
        ld (hl),a
        inc hl
        ld (hl),8
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0x0E                    ; X4 Y2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz 2B
        ld a,250
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        ld hl,doseen
        ld b,9
3:      ld (hl),0xFF
        inc l
        djnz 3B
        ld hl,crtc
4:      ld a,(hl)
        inc hl
        cp 0xFF
        jr z,5F
        ld bc,0xBC00
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        jr 4B
5:      ld hl,doirq
        ld (irqv),hl
        ei

; ---- a picture
doloop: ld hl,(doidle)                  ; wait until the other buffer is seen: how long?
        ld de,doready
1:      ld a,(de)                       ; 10 us
        or a
        jr z,2F
        inc hl
        jr 1B
2:      ld (doidle),hl
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        or a
        call nz,dopad
        ld a,(donew)
        or a
        call nz,dofresh
        ld a,(domode)
        cp 2
        jr z,dostored
        call dopose
        call doerase
        ld a,(domode)
        or a
        jr nz,3F
        call dorings
        jr dodone
3:      call dopoints
dodone: ld hl,(dopics)
        inc hl
        ld (dopics),hl
        ld a,1
        ld (doready),a
        jr doloop

; ---- mode 3: this buffer's old picture away, the next one there, both from the ROM
dostored: ld a,(dok)
        ld e,a
        ld d,0
        ld hl,docnt
        add hl,de
        ld a,(hl)                       ; layers
        push hl
        ld hl,dopict
        add hl,de
        push hl
        ld e,(hl)
        ld c,0x00                       ; all bytes 0
        or a
        call nz,stplay
        pop hl
        ld a,(donext)                   ; (even pictures are for the first buffer)
        ld (hl),a
        ld e,a
        inc a
        cp STORED
        jr c,1F
        xor a
1:      ld (donext),a
        pop hl
        ld a,(don)
        ld (hl),a
        ld c,0xFF
        call stplay
        jr dodone
; A = layers, picture E, C = 0xFF: its bytes, 0: zeros
stplay: ld ixl,a
        ld a,c
        ld (st_c+1),a
        ld a,e
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,dostat
        add hl,de
        di
        ld a,(hl)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld (dosp),sp
st_1:   ld sp,hl                        ; a group; the interrupt only between them
st_2:   pop bc                          ; B = eights, C = the byte
        ld a,b
        or a
        jr z,st_lay
        ld a,c
st_c:   and 0
        ld c,a
st_3:   dup 8
        pop hl
        ld (hl),c
        edup
        djnz st_3
st_4:   ld hl,0
        add hl,sp
        ld sp,(dosp)
        ei
        nop
        di
        jr st_1
st_lay: dec ixl
        jr nz,st_4
        ld sp,(dosp)
        ld a,GA_MODE1_LO
        ld (garom),a
        ld b,0x7F
        out (c),a
        ei
        ret

; ---- live: the pose for the frame
dopose: ld hl,(doframe)
        add hl,hl                       ; x 96
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,0xC000
        add hl,de
        di
        ld b,UROM_PORT/256
        ld a,0x84
        out (c),a
        ld (uppage),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ld de,POSE
        ld bc,REC-4
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ei
        ret

; the buffer's list: HL = where it begins, B = how much is in it
dolist: ld a,(dok)
        or a
        ld hl,TOP0
        ld de,docnt
        ret z
        ld hl,TOP1
        inc de
        ret
doerase: call dolist
        ld a,(de)
        or a
        ret z
        ld b,a
        ld l,a                          ; from its end on: 32 bytes each
        push hl
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
        pop hl
        ld l,0x80                       ; (its low byte again)
        ld a,(dok)
        or a
        jr z,1F
        ld l,0
1:      or a
        sbc hl,de
        ld (dosp),sp
        ld sp,hl
        ld de,0x3F00                    ; D: turned half round, E = 0
        ld a,(domode)
        or a
        jr nz,er_2
        sla b
er_1:   dup 8
        pop hl
        ld (hl),e
        ld a,l
        cpl
        ld l,a
        ld a,h
        xor d
        ld h,a
        ld (hl),e
        edup
        dec b
        jp nz,er_1
        ld sp,(dosp)
        ret
er_2:   dup 16
        pop hl
        ld (hl),e
        edup
        djnz er_2
        ld sp,(dosp)
        ret

; ---- mode 1.  (don) rings of 32 dots and the same opposite; from 8 on with the dots between
dorings: call dolist
        ld a,(don)
        add a,a                         ; 32 addresses each
        ld (de),a
        ld hl,rg_0+RGBUF
        ld de,RGHALF
        ld b,32
        call dobuf
        call dolist
        ld (dosp),sp
        ld sp,hl
        ld hl,POSE
        call dopatch_
        ld a,(don)
        ld iyl,a
        cp 9
        jr c,1F
        ld a,8
1:      call doring_
        ld a,(don)
        sub 9
        jr c,2F
        inc a
        ld hl,POSE+32
        ld iyl,a
        call dopatch_
        ld a,iyl
        call doring_
2:      ld sp,(dosp)
        ret

dopatch_:
        pop de                          ; (the stack is the list: the way back goes into the JP)
        ld a,e
        ld (dp_ret+1),a
        ld a,d
        ld (dp_ret+2),a
        ex de,hl
n_=0
        dup 16                          ; the steps' places in the rings' tables
        ld a,(de)
        ld (rg_0+1+n_*RGLEN),a
        ld (rg_0+1+n_*RGLEN+RGHALF),a
        inc e
n_=n_+1
        edup
n_=0
        dup 16
        ld a,(de)
        ld (rg_0+RGY+n_*RGLEN),a
        ld (rg_0+RGY+n_*RGLEN+RGHALF),a
        inc e
n_=n_+1
        edup
dp_ret: jp 0

RGHALF  equ (rg_end-rg_0)/32            ; a dot and the one opposite
RGLEN   equ RGHALF*2
RGY     equ 8
RGBUF   equ 17                          ; the INC H
; E = x, A = y, D = T_XB: that dot, its address into the list, and the one opposite, all the bits of the address turned
        macro PLOT2
        ld l,a
        ld h,T_YLO
        ld a,(de)
        or (hl)
        inc h                           ; (or DEC H: `dobuf`)
        ld h,(hl)
        ld l,a
        push hl
        inc d
        ld a,(de)
        or (hl)
        ld (hl),a
        ld a,l
        cpl
        ld l,a
        ld a,h
        xor 0x3F
        ld h,a
        inc d
        ld a,(de)
        or (hl)
        ld (hl),a
        dec d
        dec d
        endm
; A = rings
doring_: pop hl
        ld (dr_ret+1),hl
        ld (rg_n+1),a
        ld hl,POSE+64
        ld (rg_c+1),hl
        ld a,T_RING
        ld ixh,a
rg_c:   ld hl,0                         ; the ring's middle
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld (rg_c+1),hl
        ld d,T_XB
rg_0:   dup 16
        ld l,0                          ; x: the middle + the step's
        ld a,ixh
        ld h,a
        ld a,b
        add a,(hl)
        ld l,0
        ld e,a
        ld a,c
        add a,(hl)
        PLOT2
        ld l,0                          ; and the one across the ring
        ld a,ixh
        ld h,a
        ld a,b
        sub (hl)
        ld l,0
        ld e,a
        ld a,c
        sub (hl)
        PLOT2
        edup
rg_end:
        inc ixh
rg_n:   ld a,0
        dec a
        ld (rg_n+1),a
        jp nz,rg_c
dr_ret: jp 0

; the buffer's INC H or DEC H into B places, DE apart
dobuf:  ld a,(dok)
        or a
        ld a,0x24
        jr z,1F
        inc a
1:      ld (hl),a
        add hl,de
        djnz 1B
        ret
PTBUF   equ 33

; ---- mode 2.  (don) x 16 points
dopoints: ld hl,POSE+80                 ; the tables: x of 32 steps along each axis, then y
        ld de,T_PX*256
        ld a,3
1:      push af
        call doramp
        push de
        inc d
        ld a,e
        sub 32
        ld e,a
        call doramp
        pop de
        pop af
        dec a
        jr nz,1B
        call dolist
        ld a,(don)
        ld (de),a
        add a,a
        ld iyl,a
        ld hl,pt_1+PTBUF
        ld de,(pt_end-pt_1)/8
        ld b,8
        call dobuf
        call dolist
        ld (dosp),sp
        ld sp,hl
        ld hl,T_PTS*256
        ld b,T_PX
pt_1:   dup 8
        ld c,(hl)
        inc hl
        ld a,(bc)
        ld e,a
        inc b
        ld a,(bc)
        ld d,a
        ld c,(hl)
        inc hl
        ld a,(bc)
        add a,d
        ld d,a
        dec b
        ld a,(bc)
        add a,e
        ld e,a
        ld c,(hl)
        inc hl
        ld a,(bc)
        add a,e
        ld e,a
        inc b
        ld a,(bc)
        add a,d
        ld b,h                          ; BC = the next point
        ld c,l
        ld d,T_XB
        ld l,a
        ld h,T_YLO
        ld a,(de)
        or (hl)
        inc h                           ; (or DEC H: `dobuf`)
        ld h,(hl)
        ld l,a
        push hl
        inc d
        ld a,(de)
        or (hl)
        ld (hl),a
        ld h,b
        ld l,c
        ld b,T_PX
        edup
pt_end: dec iyl
        jp nz,pt_1
        ld sp,(dosp)
        ret
; HL -> a step, 8.8: 32 of them from -15.5 to 15.5 at DE; the first axis has the middle in it
doramp: ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld h,b                          ; 15.5 x
        ld l,c
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push hl
        ld h,b
        ld l,c
        sra h
        rr l
        ex (sp),hl
        ex de,hl
        ex (sp),hl                      ; HL = half, (SP) = DE's place, DE = 16 x
        or a
        sbc hl,de
        pop de
        ld a,e
        cp 32
        jr nc,1F
        ld a,h
        add a,128
        ld h,a
1:      dup 32
        ld a,h
        ld (de),a
        inc e
        add hl,bc
        edup
        pop hl
        ret

; ---- the pad: left and right how many, up and down the way, a button how fast
dopad:  ld c,a
        ld hl,donew
        ld (hl),1
        bit 2,c
        ld hl,don
        jr z,1F
        ld a,(hl)
        dec a
        ret z
        ld (hl),a
        ret
1:      bit 3,c
        jr z,2F
        ld a,(domode)
        ld e,a
        ld d,0
        ld hl,domax
        add hl,de
        ld a,(don)
        cp (hl)
        ret z
        inc a
        ld (don),a
        ret
2:      bit 1,c
        jr z,3F
        ld a,(domode)
        inc a
        cp 3
        jr c,4F
        xor a
4:      ld (domode),a
        ld e,a
        ld d,0
        ld hl,dofirst
        add hl,de
        ld a,(hl)
        ld (don),a
        ret
3:      bit 0,c
        jr z,5F
        ld a,(domode)
        dec a
        jp p,4B
        ld a,2
        jr 4B
5:      ld a,(docap)
        xor 3
        ld (docap),a
        ret
domax:  defb 16,32,LAYERS
dofirst: defb 4,8,2

; another setting: both buffers empty, the mode's tables
dofresh: xor a
        ld (donew),a
        ld (docnt),a
        ld (docnt+1),a
        ld (donext),a
        ld hl,0x4000
        call dowipe
        ld hl,0xC000
        call dowipe
        ld a,(domode)                   ; its tables
        cp 2
        jr nc,1F
        ld hl,CUCAT+codeend-0x8000+0x600
        ld de,T_RING*256
        ld bc,0x800
        or a
        jr z,2F
        ld hl,CUCAT+codeend-0x8000+0xE00
        ld de,T_PTS*256
        ld bc,0x600
2:      di
        push bc
        ld b,UROM_PORT/256
        ld a,CUCPG
        ld (uppage),a
        out (c),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        pop bc
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ei
1:      ld a,(dok)                      ; mode 3: even pictures to the first buffer
        ld (donext),a
; the numbers: the way, at most so many a second, dots
        ld a,(domode)
        inc a
        ld hl,doshow
        ld (hl),a
        inc l
        ld (hl),5
        inc l
        ld (hl),0
        ld a,(docap)
        dec a
        jr z,3F
        ld (hl),5
        dec l
        ld (hl),2
        inc l
3:      inc l
        ex de,hl
        ld a,(don)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(domode)
        dec a
        jr z,4F
        add hl,hl
        add hl,hl
        dec a
        jr nz,4F
        add hl,hl
        add hl,hl
4:      ld bc,1000
        call dodig
        ld bc,100
        call dodig
        ld bc,10
        call dodig
        ld a,l
        ld (de),a
        ret
dodig:  ld a,255
1:      inc a
        or a
        sbc hl,bc
        jr nc,1B
        add hl,bc
        ld (de),a
        inc e
        ret
dowipe: ld d,h
        ld e,l
        inc e
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ret

; ---- the frame's interrupt, below the picture
doirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,(doframe)
        inc hl
        ld a,l
        cp POSES
        jr nz,9F
        ld l,h
9:      ld (doframe),hl
        ld hl,dosince
        inc (hl)
        ld a,(docap)
        dec a
        cp (hl)
        jr nc,1F                        ; not yet
        ld a,(doready)
        or a
        jr z,1F
        ld (hl),0
        xor a
        ld (doready),a
        ld hl,dok
        ld a,(hl)
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD10                    ; the buffer that is ready
        or a
        jr z,2F
        ld c,0x30
2:      out (c),c
        xor 1
        ld (hl),a
1:      ld hl,dosec                     ; pictures in the last second
        inc (hl)
        ld a,(hl)
        cp 50
        jr c,3F
        ld (hl),0
        ld hl,(dopics)
        ld de,(dopicb)
        ld (dopicb),hl
        or a
        sbc hl,de
        ld a,l
        ld c,255
4:      inc c
        sub 10
        jr nc,4B
        add a,10
        ld hl,doshow+7
        ld (hl),c
        inc l
        ld (hl),a
3:      ld hl,doshow                    ; one digit that is not up to date
        ld de,doseen
        ld b,0
5:      ld a,(de)
        cp (hl)
        jr nz,6F
        inc e
        inc l
        inc b
        ld a,b
        cp 9
        jr c,5B
        jr 7F
6:      ld a,(hl)
        ld (de),a
        ld c,a                          ; 15 bytes a digit
        add a,a
        add a,a
        add a,a
        add a,a
        sub c
        ld e,a
        ld d,0
        ld hl,dofont
        add hl,de
        ld a,b
        add a,0x40
        ld d,a
        ld e,0
        ld c,5
8:      ldi
        ldi
        ldi
        inc bc
        inc bc
        inc bc
        ld a,e
        add a,13
        ld e,a
        dec c
        jr nz,8B
7:      call tune
        ld a,(tick)
        rrca
        call c,pad
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

crtc:   defb 1,32, 6,32, 12,0x30, 13,0, 0xFF
doxs:   defw 0, 40,56, 96,112,128,144, 184,200
        include "dots.inc"
codeend:
        assert $ <= VARS
        incbin "dottab.bin"
        incbin "dotpts.bin"
