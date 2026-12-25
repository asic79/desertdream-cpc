; The opening: the eyes, the KEFRENS letters, the credits, over the tune of the
; first part.  The tune's frame is the clock: a script says what happens at which.
; Letters: outlines filled live (trapezoids, XOR); eyes: hardware sprites; credits
; and stars: the original's pixels; fades: the palette.
; RAM: 0x8F00 variables, 0x9000 scale tables, 0x9800 line addresses, 0xA400 the
; sound DMA's lists, stacks below 0xC000; the screens are 0x4000 and 0xC000.
; Build: tools/build_intro.sh
        define SIDV                     ; (music.inc: the melody as pulses by the sound DMA)
        include "plus.inc"
VARS    equ 0x8F00
SCALES  equ 0x9000              ; 8 x 256: k x scale, low bytes, then at + 128 high
LINES_  equ 0x9800              ; a line's address in the buffer at 0, low; + 256 high
LEAD    equ 4                   ; a letters' picture takes about this many frames to draw
NOPS    equ 20                  ; the ink write 60 us after the interrupt: in the middle of the border (HW-35)
        org 0x0000
        di
        ld sp,0xBFFE
        jp start
        ds 0x38-$
        macro FRAMEMID
        call seteyes
        ld a,(e_on)
        or a
        jr z,.no
        ld hl,(inks+2)          ; the Earth's captions: sprites that fade as the text
        ld (ASIC_SPRPAL),hl
.no:
        endm
        macro BANDHL
        ld hl,band
        endm
        include "kernel.inc"

; the text's brightness goes to its goal, a step every (fadeby) frames; its colour
fades:  ld a,(fadeby)
        ld b,a
        ld hl,fadecnt
        inc (hl)
        ld a,(hl)
        cp b
        jr c,2F
        ld (hl),0
        ld hl,level
        ld a,(goal)
        cp (hl)
        jr z,2F
        jr c,1F
        inc (hl)
        jr 2F
1:      dec (hl)
2:      ld a,(flash)
        or a
        ld hl,0x0FFF
        jr nz,white
        ld hl,0                 ; the lines below the window black, but in a flash
        ld (band+4),hl
        ld a,(o_on)             ; a scene's own: black, and the sky for all the rest
        or a
        jr z,8F
        ld hl,(o_sky)
        call allof
        ld hl,(o_blk)
        ld (border),hl
        ld (inks),hl
        ret
8:
        ld hl,(bgcol)           ; on black, or no darker than what is behind
        ld (band+1),hl
        ld hl,0
        ld (border),hl
        ld (inks),hl
        ld a,(level)
        ld hl,(bgcol)
        ld b,a                  ; B = the level; blue, green at least the background's
        ld a,l
        and 15
        cp b
        jr nc,3F
        ld a,b
3:      ld c,a
        ld a,h
        cp b
        jr nc,4F
        ld a,b
4:      ld h,a
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,a
        or c
        ld l,a
        ld a,(flying)
        or a
        jr z,5F
        push hl                 ; the letters: cyan 4 frames, white 2; from the 36th on
        ld hl,(tick)            ; cyan, then the word white
        ld de,-START
        add hl,de
        ld a,h
        or a
        ld a,l
        pop hl
        jr nz,5F
        cp SHRINK-START
        jr nc,5F
        cp 36
        jr nc,7F
6:      sub 6
        jr nc,6B
        cp -2
        jr nc,5F
7:      ld hl,0x0C0D
5:      ld (inks+2),hl
        ld hl,(star1)
        ld (inks+4),hl
        ld hl,(star2)
        ld (inks+6),hl
        ret
white:  ld (band+4),hl          ; the flash
allof:  ld (border),hl
        ld (band+1),hl
        ld (inks),hl
        ld (inks+2),hl
        ld (inks+4),hl
        ld (inks+6),hl
        ret

start:  ld bc,0x7FC0
        out (c),c
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        call asic_unlock
        ld hl,crtc
        ld e,0
1:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,1B
        ld a,RMR2_P0
        call rm_set
        ld hl,0x4000
        ld de,0x4001
        ld bc,0xBF00
        ld (hl),0
        ldir
        ld hl,VARS              ; (the stack is above)
        call tables
        ld hl,bandrom
        ld de,band
        ld bc,10
        ldir
        ld hl,farrom0
        ld de,far
        ld bc,farend-farrom+3
        ldir
        ld a,RMR2_P0
        ld (rompage),a
        ld a,GA_MODE1_LO
        ld (garom),a
        ld a,1
        ld (musmode),a
        ld (fadeby),a
        ld a,NOSET
        ld (eyeset),a
        ld (eyeson),a
        ld a,0x30
        ld (newr12),a
        ld a,0x40               ; the buffer to draw in: 0x4000, 0xC000 shows
        ld (buf),a
        ld hl,script
        ld (evp),hl
        ld hl,band+10-1
        ld (rptr),hl            ; (first interrupt: a frame)
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,black
        ld de,ASIC_PAL
        ld bc,34
        ldir
        ld hl,ASIC_SPR
        ld bc,0x8000
1:      ld (hl),c
        inc l
        djnz 1B
        call eyesprs            ; (behind that: their places are there)
        ld a,200
        ld (ASIC_PRI),a
        xor a
        ld (ASIC_DCSR),a
        ld a,RMR2_P0
        call rm_set
        ifdef NEXTAT                    ; (come back from the next block: at its section)
        ld a,i
        and 0x7F
        ld (sect),a
        call sectick
        endif
        ld a,(sect)             ; at power-on (section 0): 2.5 s of black in the picture's shape first,
        or a                    ; so that a scaler (OSSC) has locked on before the eyes open
        jr nz,3F
        call dramfill           ; (128 KB: the samples of the ship's landing into the extra RAM, in the black, ~1.7 s; not
                                ; in an ifdef: DRAMN comes later, in dramz.inc, and an ifdef before it was always false)
        ld d,125-DRAMWAIT
        ld b,0xF5
2:      in a,(c)                ; (the VSYNC: out of it, then into it)
        rra
        jr c,2B
4:      in a,(c)
        rra
        jr nc,4B
        dec d
        jr nz,2B
3:      call music_init
        ifdef NEXTAT                    ; (a later block's section, as from part 2: on to it at once, no frame of its tune here, its
        ld hl,(tick)                    ; page need not be in this block)
        ld de,NEXTAT
        or a
        sbc hl,de
        jp nc,gojump
        endif
        im 1
        ei

; ---- what the script says, then the letters if they fly
main:   call controls
        ld hl,(tick)
        ld de,(last)
        ld (last),hl
        or a
        sbc hl,de
        jr nc,ev
        ld hl,script            ; back at the start
        ld (evp),hl
ev:     ld hl,(evp)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(last)
        or a
        sbc hl,de
        pop hl
        jr c,nomore
        ld c,(hl)               ; what, with what
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (evp),hl
        ld b,0
        ld hl,acts
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld bc,ev
        push bc
        jp (hl)
nomore: ld a,(shipon)
        or a
        jr z,1F
        ld hl,SHIPCODE
        add a,0xA0
        call far
        jp main
1:      ld a,(e_on)
        or a
        jr z,1F
        ld a,255
        call scene
        jp main
1:      ld a,(flying)
        or a
        jr z,1F
        call letters
        jr main
1:      ld a,(vtime)
2:      ld hl,vtime
        cp (hl)
        jr z,2B
        jr main

A_EYES  equ 0
A_INK   equ 2
A_GOAL  equ 4
A_PIC   equ 6
A_FLY   equ 8
A_FLASH equ 10
A_SKY   equ 12
A_SHIP  equ 14                  ; its page: the next one fills the RAM, then it flies; 0 = away with it
A_EARTH equ 16                  ; earth.asm's: what it can do
A_NEXT  equ 18
acts:   defw eyes,ink,fade,pic,fly,flashes,sky,ship,earth
        ifdef NEXTAT
        defw goon
        endif
        macro EV when,what,arg
        defw when
        defb what
        defw arg
        endm
NOEYES  equ 255
NOSET   equ 255
script: EV 0,A_FLASH,0
        EV 0,A_SHIP,0
        EV 0,A_FLY,0
        EV 0,A_EYES,NOEYES
        EV 0,A_INK,0
        EV 0,A_SKY,nosky
        EV 0,A_EARTH,0
        EV 0,A_PIC,255          ; both buffers
        EV 0,A_PIC,255
        EV 35,A_EYES,0
        EV 37,A_EYES,1
        EV 39,A_EYES,2
        EV 41,A_EYES,3
        EV 43,A_EYES,4
        EV 45,A_EYES,5
        EV 47,A_EYES,6
        EV 49,A_EYES,7
        EV 51,A_EYES,8
        EV 117,A_EYES,7
        EV 119,A_EYES,6
        EV 121,A_EYES,4
        EV 123,A_EYES,2
        EV 125,A_EYES,0
        EV 127,A_EYES,NOEYES
        EV 129,A_EYES,0
        EV 131,A_EYES,2
        EV 133,A_EYES,3
        EV 135,A_EYES,5
        EV 137,A_EYES,6
        EV 139,A_EYES,7
        EV 141,A_EYES,8
        EV 175,A_EYES,6
        EV 177,A_EYES,5
        EV 179,A_EYES,4
        EV 181,A_EYES,3
        EV 183,A_EYES,2
        EV 185,A_EYES,1
        EV 187,A_EYES,0
        EV 191,A_EYES,NOEYES
        EV 193,A_EYES,0
        EV 197,A_EYES,1
        EV 199,A_EYES,2
        EV 201,A_EYES,3
        EV 203,A_EYES,4
        EV 205,A_EYES,5
        EV 207,A_EYES,6
        EV 209,A_EYES,7
        EV 211,A_EYES,8
        EV 277,A_EYES,7
        EV 279,A_EYES,6
        EV 281,A_EYES,4
        EV 283,A_EYES,2
        EV 285,A_EYES,1
        EV 289,A_EYES,3
        EV 291,A_EYES,5
        EV 295,A_EYES,3
        EV 297,A_EYES,1
        EV 299,A_EYES,0
        EV 301,A_EYES,NOEYES
        EV 321,A_FLASH,1
        EV 323,A_FLASH,0
        EV 323,A_INK,15
        EV 323,A_FLY,1
        EV 541,A_GOAL,0x200     ; darker, a step in 2 frames
        EV 580,A_FLY,0
        EV 580,A_PIC,0
        EV 595,A_GOAL,0x20F
        EV 743,A_GOAL,0x200
        EV 774,A_PIC,1
        EV 779,A_GOAL,0x20F
        EV 927,A_GOAL,0x200
        EV 958,A_PIC,2
        EV 961,A_GOAL,0x20F
        EV 1111,A_GOAL,0x200
        EV 1137,A_PIC,0x103     ; with the stars, still black
        EV 1142,A_GOAL,0x10F
        EV 1195,A_SKY,sky1
        EV 1222,A_SKY,sky2
        EV 1250,A_SKY,sky3
        EV 1301,A_GOAL,0x100
        EV 1306,A_SKY,sky4
        EV 1317,A_PIC,0x1FF     ; the stars alone, in both buffers
        EV 1317,A_PIC,0x1FF
        EV 1318,A_SHIP,SHIPPAGE
        EV 1994,A_SHIP,0
        EV 1994,A_PIC,0x1FF
        EV 1994,A_SKY,sky4
        EV 1996,A_EARTH,1       ; a credit, as dark as the sky
        EV 2013,A_GOAL,0x20F
        EV 2100,A_EARTH,3       ; (the sprites of the next)
        EV 2163,A_GOAL,0x200
        EV 2195,A_EARTH,2       ; the Earth rises
        EV 2790,A_INK,9
        EV 2790,A_EARTH,4
        EV 2793,A_GOAL,0x20F
        EV 2945,A_GOAL,0x209
        EV 2951,A_EARTH,5
        EV 3030,A_SHIP,FLYPAGE  ; the ship once more, past it
        EV 3664,A_SHIP,0
        EV 3680,A_EARTH,6
        EV 3736,A_INK,9
        EV 3736,A_EARTH,7
        EV 3739,A_GOAL,0x20F
        EV 3890,A_GOAL,0x209
        EV 3895,A_EARTH,5
        EV 3990,A_SKY,sky6      ; the stars go out
        EV 3995,A_SKY,sky7
        EV 4000,A_SKY,sky8
        EV 4005,A_SKY,sky9
        EV 4009,A_EARTH,8       ; the Earth comes near
        EV 4139,A_EARTH,9       ; white, then black
        ifdef NEXTAT
        EV NEXTAT,A_NEXT,0      ; all is white: the desert is in the next block
        endif
        EV 0xFFFF,0,0
nosky:  defw 0x0000,0x0000,0x0000       ; the background, the bright stars, the others
sky1:   defw 0x0001,0x0334,0x0112
sky2:   defw 0x0001,0x0778,0x0334
sky3:   defw 0x0002,0x0AAB,0x0556
sky4:   defw 0x0103,0x0BBC,0x0667
sky6:   defw 0x0103,0x088A,0x0546
sky7:   defw 0x0103,0x0657,0x0335
sky8:   defw 0x0103,0x0335,0x0214
sky9:   defw 0x0103,0x0103,0x0103

SHIPCODE equ 0x0100                     ; ship.asm: in its page a picture, in the one after it: make ready
ship:   ld a,e
        ld (shipon),a
        ld hl,shipin
        or a
        jr nz,1F
        cp (hl)                         ; off: the letters' scales were there
        ret z
        ld (hl),a
        jp tables
1:      ld (hl),a
        ifndef SHIPSET
SHIPSET equ SHIPPAGE+1
FLYSET  equ FLYPAGE+1
        endif
        if SHIPSET != SHIPPAGE+1 || FLYSET != FLYPAGE+1   ; (its setup page, from the upper ROM: the single cart's, the build's SHIPSET, FLYSET)
        cp SHIPPAGE
        ld a,0x80+SHIPSET
        jr z,2F
        ld a,0x80+FLYSET
2:
        else
        add a,0x80+1                    ; (its setup page: from the upper ROM, the next)
        endif
        ld de,0xC100
        jp farup
; E = what the Earth's page is to do
earth:  ld a,e
        or a
        jr nz,scene
        ld hl,e_on                      ; away with it: the eyes' sprites are the eyes' again
        or (hl)
        ret z
        xor a
        call scene
        ld a,RMR2_P0_ASIC
        ld (rompage),a
        call rm_set
        call eyesprs
        ld a,RMR2_P0
        ld (rompage),a
        jp rm_set
scene:  ld (e_arg),a
        ld hl,SHIPCODE
        ld a,0xA0+EARTHPAGE
        jp far
eyesprs: ld hl,a_eyepal
        ld de,ASIC_SPRPAL
        ld bc,30
        ldir
        ld de,ASIC_SPR          ; four sprites, two an eye; twice
        ld a,2
2:      ld hl,eyeat
        ld bc,32
        ldir
        dec a
        jr nz,2B
        ret
; from RAM: HL = a routine in a scene's page, A = 0xA0 + the page
farrom0: ld (farcode+8),hl
farrom:
        ld (rompage),a
        ld b,0x7F
        out (c),a
        call 0                          ; (patched)
        ld a,RMR2_P0
        ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
farend:
        include "farup.inc"

ink:    di                      ; at once
        ld a,e
        ld (level),a
        ld (goal),a
        ei
        ret
fade:   di
        ld a,e
        ld (goal),a
        ld a,d
        ld (fadeby),a
        ei
        ret
flashes: ld a,e
        ld (flash),a
        ret
fly:    ld hl,0xFFFF            ; nothing in the buffers
        ld (was1),hl
        ld a,e
        ld (flying),a
        ret
sky:    ex de,hl
        ld de,bgcol
        ld bc,6
        di
        ldir
        ei
        ret

; E = the eyes' picture, or none
eyes:   ld hl,(evp)             ; after a jump: not those already gone by
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,e
        inc a
        jr z,1F
        push de
        ex de,hl
        ld hl,(last)
        or a
        sbc hl,de
        pop de
        ret nc
1:      ld a,e
        inc a
        jr nz,2F
        ld a,NOSET              ; closed: neither set
        ld (eyeset),a
        ret
2:      ld hl,eyeson            ; the last change is through
        ld a,(eyeset)
        cp (hl)
        jr nz,2B
        ld a,(eyenext)          ; into the set that is not on, 0 or 4 sprites on
        xor 4
        ld (eyenext),a
        ld c,a
        ld d,e                  ; 512 bytes a picture
        ld e,0
        sla d
        ld hl,a_eyes
        add hl,de
        ld a,ASIC_SPRRAM/256
        add a,c
        ld d,a
        ld e,0
        ld b,64                 ; 8 bytes = 16 pixels at a time: an interrupt waits 0.4 ms at most
2:      push bc
        di
        ld a,RMR2_P0_ASIC
        call rm_set
        ld b,8
3:      ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc e
        ld a,(hl)
        inc hl
        ld (de),a
        inc de
        djnz 3B
        ld a,RMR2_P0
        call rm_set
        ei
        pop bc
        djnz 2B
        ld a,(eyenext)          ; the interrupt changes over, below the eyes
        ld (eyeset),a
        ret
; from the interrupt: the sprites of (eyeset) on, the others off
seteyes: ld a,(eyeset)
        ld hl,eyeson
        cp (hl)
        ret z
        ld (hl),a
        ld c,a
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,e
1:      ld a,b                  ; 8 to 5: the first set, 4 to 1: the second
        dec a
        xor 4
        and 4
        cp c
        ld a,0
        jr nz,2F
        ld a,SPR_X2Y1
2:      ld (hl),a
        add hl,de
        djnz 1B
        ret

; E = the text (255 none), D = with the stars: drawn out of sight, then shown
pic:    push de
        xor a
        ld (c_c0),a
        ld hl,200*256           ; everything
        ld (c_y0),hl
        ld a,80
        ld (c_c1),a
        call clear
        pop de
        push de
        ld a,d
        or a
        call nz,stars
        pop de
        ld a,e
        inc a
        call nz,words
        call show
        ld hl,200*256           ; (the other buffer is to be cleared whole, too)
        ld (box1),hl
        ld (box2),hl
        ld hl,80*256
        ld (box1+2),hl
        ld (box2+2),hl
        ret

words:  ld l,e
        ld h,0
        add hl,hl
        ld de,a_text
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(hl)               ; line
        ld (w_y),a
        inc hl
        ld a,(hl)
        ld (w_x),a
        inc hl
        ld c,(hl)               ; bytes
        inc hl
        ld b,(hl)               ; lines
        inc hl
1:      push bc
        ex de,hl
        ld a,(w_y)
        call line
        ld a,(w_x)
        add a,l
        ld l,a
        jr nc,2F
        inc h
2:      ex de,hl                ; DE the screen, HL the picture
        ld b,c
3:      ld a,(hl)               ; 8 pixels of pen 1, no star in them
        call 4F
        ld a,(hl)
        inc hl
        rlca
        rlca
        rlca
        rlca
        call 4F
        djnz 3B
        ld a,(w_y)
        inc a
        ld (w_y),a
        pop bc
        djnz 1B
        ret
4:      and 0xF0
        ld c,a
        rrca
        rrca
        rrca
        rrca
        cpl
        ex de,hl
        and (hl)
        or c
        ld (hl),a
        ex de,hl
        inc de
        ret

; two pixels wide, as in the scenes in mode 0: their change is not to be seen
stars:  ld hl,a_stars
        ld b,(hl)
        inc hl
1:      push bc
        ld e,(hl)               ; x
        inc hl
        ld c,(hl)               ; line
        inc hl
        ld b,(hl)               ; x high, bit 7 the bright ones
        inc hl
        push hl
        ld a,c
        call line
        ld a,b
        and 1
        ld d,a
        ld a,e
        and 2
        push af
        srl d
        rr e
        srl e
        add hl,de
        pop af
        ld c,0x0C               ; pen 2, or 3 = both bits, for the faint
        bit 7,b
        jr nz,2F
        ld c,0xCC
2:      or a
        jr z,4F
3:      srl c
        dec a
        jr nz,3B
4:      ld a,(hl)
        or c
        ld (hl),a
        pop hl
        pop bc
        djnz 1B
        ret

; A = a line -> HL its address in the buffer being drawn (DE, BC kept)
line:   ld h,LINES_/256
        ld l,a
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld a,(buf)
        or h
        ld h,a
        ret

; the buffer drawn is shown from the next frame on; the other one is drawn next
show:   ld a,(buf)
        ld c,a
        rrca
        rrca
        and 0x30
        ld hl,newga
        ld (hl),GA_MODE1_LO
        ld (newr12),a
        ld hl,nowr12
1:      cp (hl)                 ; (it may take until line 200)
        jr nz,1B
        ld a,c
        xor 0x80
        ld (buf),a
        ret

; lines (c_y0) to (c_y0+1), bytes (c_c0) to (c_c1) of the buffer, emptied with pushes.
; Two bytes below the last push may be an interrupt's return address: none in here
clear:  ld a,(c_c0)
        and 0xFE
        ld c,a
        ld a,(c_c1)
        inc a
        and 0xFE
        ld (c_c1),a
        sub c
        ret z
        ret c
        rrca                    ; pushes
        ld e,a
        ld d,0
        ld hl,pushes+41
        or a
        sbc hl,de
        push hl
        pop ix
        ld de,0
        ld hl,(c_y0)            ; L the first, H past the last
        ld a,h
        sub l
        ret z
        ret c
        ld b,a
1:      ld a,l
        push hl
        call line
        ld a,(c_c1)
        add a,l
        ld l,a
        jr nc,2F
        inc h
2:      ld (c_sp),sp
        ld sp,hl
        jp (ix)
pushes: dup 40
        push de
        edup
        ld hl,0                 ; an interrupt may have left its two bytes under the last push:
        add hl,sp               ; that pair by hand, so none has to wait (the sky's edge)
        ld sp,(c_sp)
        dec hl
        ld (hl),e
        dec hl
        ld (hl),e
        pop hl
        inc l
        djnz 1B
        ret

; ---- the letters at this moment.  While they fly, a buffer remembers the moment it
; shows: a letter that moved since is drawn again there, which inverts it away, then
; at its new place.  The shrinking word is drawn whole on an emptied box.
letters: ld hl,(tick)
        ld de,LEAD
        add hl,de
        ld de,SHRINK
        or a
        sbc hl,de
        jp nc,word
        add hl,de
        ld de,-START
        add hl,de
        ld a,l                  ; frames since the first
        cp 100
        ret nc                  ; (not yet)
        ld (l_new),a
        ld a,(buf)
        rlca
        ld hl,was1
        jr nc,1F
        inc hl
1:      ld a,(hl)
        ld (l_old),a
        ld a,(l_new)
        ld (hl),a
        ld b,7
        ld hl,l_word
        ld de,l_path
2:      push bc
        ld a,(l_new)
        call step
        ld b,a
        ld a,(l_old)
        call step
        cp b
        jr z,3F
        push bc
        inc a
        call nz,flown
        pop bc
        ld a,b
        inc a
        call nz,flown
3:      push hl                 ; the next letter: 6 frames later
        ld hl,l_new
        call less6
        call less6
        ld hl,14
        add hl,de
        ex de,hl
        pop hl
        inc hl
        inc hl
        pop bc
        djnz 2B
        ld hl,drawnct
        inc (hl)
        jp show
less6:  ld a,(hl)
        cp 0xFF
        jr z,1F
        sub 6
        jr nc,1F
        ld a,0xFF
1:      ld (hl),a
        inc hl
        ret
; A = a letter's age -> its step, 0xFF = not there yet
step:   cp 0xFF
        ret z
        srl a
        cp 6
        ret c
        ld a,6
        ret
; a letter (HL: where its address is, DE: its path) at step A - 1
flown:  push hl
        push de
        dec a
        ld c,a
        add a,SCALES/256
        ld (l_tab),a
        ld a,c
        add a,a
        add a,e
        ld e,a
        jr nc,1F
        inc d
1:      ex de,hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (l_left),hl
        ex de,hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call letter
        pop de
        pop hl
        ret

word:   push hl
        ld a,(buf)              ; what this buffer had
        rlca
        ld hl,box1
        jr nc,1F
        ld hl,box2
1:      ld (l_box),hl
        ld de,c_y0
        ld bc,4
        ldir
        call clear
        ld hl,0x00FF            ; the new box: empty
        ld (c_y0),hl
        ld (c_c0),hl
        pop hl
        ex de,hl                ; all of it, smaller and smaller about its middle
        ld b,d
        ld c,e                  ; x L_STEP
        ld hl,0
        ld a,L_STEP
1:      srl a
        jr nc,2F
        add hl,bc
2:      sla c
        rl b
        or a
        jr nz,1B
        ex de,hl
        ld hl,(l_high+12)
        sbc hl,de
        ld d,SCALES/256+7
        call mkscale
        ld a,SCALES/256+7
        ld (l_tab),a
        ld b,7
        ld de,l_off
        ld hl,l_word
3:      push bc
        push hl
        push de
        ld a,(de)               ; its left edge: the middle + 4 x the place
        ld c,a
        or a
        jp p,4F
        neg
4:      ld e,a
        ld d,SCALES/256+7
        ld a,(de)
        set 7,e
        ld h,0
        ex de,hl
        ld l,(hl)
        ld h,0
        ex de,hl                ; DE = the high byte, A the low
        add a,a
        rl e
        rl d
        add a,a
        rl e
        rl d
        add a,a                 ; (rounded)
        jr nc,5F
        inc de
5:      ld hl,L_MID
        bit 7,c
        jr nz,6F
        add hl,de
        jr 7F
6:      or a
        sbc hl,de
7:      ld (l_left),hl
        pop de
        pop hl
        push hl
        push de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call letter
        pop de
        inc de
        pop hl
        inc hl
        inc hl
        pop bc
        djnz 3B
        ld de,(l_box)           ; remember the box, show the picture
        ld hl,c_y0
        ld bc,4
        ldir
        ld hl,drawnct
        inc (hl)
        jp show

; D = a page, HL = a scale, 1/65536: k x it for k = 0 to 127, 8.8
mkscale: ld b,h
        ld c,l
        ld hl,0
        ld e,l
        ld ixl,e
1:      ld a,h
        ld (de),a
        set 7,e
        ld a,ixl
        ld (de),a
        res 7,e
        add hl,bc
        jr nc,2F
        inc ixl
2:      inc e
        jp p,1B
        ret

tables: ld hl,l_high
        ld d,SCALES/256
        ld b,7
1:      push bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld h,b
        ld l,c
        call mkscale
        pop hl
        pop bc
        inc d
        djnz 1B
        ld hl,0                 ; lines: 8 a character row of 80 bytes
        ld de,LINES_
        ld b,200
2:      ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        dec d
        inc e
        ld a,h
        add a,8
        ld h,a
        bit 6,a
        jr z,3F
        push bc
        ld bc,0xC050
        add hl,bc
        pop bc
3:      djnz 2B
        ret

; HL = a letter, (l_left), (l_tab): its parts
letter: ld b,(hl)
        inc hl
        push hl
        pop iy
        push bc
        ld hl,(l_left)
        ld a,l
        and 3
        ld (l_phase),a
        sra h
        rr l
        sra h
        rr l
        ld a,l
        ld (l_col),a            ; bytes, -20 to 80
        ld b,a
        ld hl,c_c0              ; the box: from here ...
        or a
        jp p,1F
        xor a
1:      cp (hl)
        jr nc,2F
        ld (hl),a
2:      ld a,(l_tab)            ; ... this wide
        ld h,a
        ld l,0x80+124
        ld a,(hl)
        rrca
        rrca
        and 0x3F
        add a,b
        add a,2
        ld c,a
        jp m,5F                 ; (all of it left of the screen)
        cp 81
        ld a,0
        jr c,3F
        ld c,80
        inc a
3:      bit 7,b
        jr z,4F
        ld a,1
4:      ld (l_clip),a
        ld a,c
        ld hl,c_c1
        cp (hl)
        jr c,6F
        ld (hl),a
6:      pop bc
part:   push bc
        ld a,(iy+0)
        call ycoord
        ld (l_y0),a
        ld hl,c_y0
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      ld a,(iy+1)
        call ycoord
        inc hl
        cp (hl)
        jr c,2F
        ld (hl),a
2:      ld hl,l_y0
        sub (hl)
        jr z,next
        jr c,next
        ld b,a                  ; lines
        ld a,(l_tab)
        ld h,a
        ld a,(l_phase)
        ld c,a
        ld a,(iy+4)
        or (iy+5)
        or (iy+6)
        or (iy+7)
        jp z,upright
        ld l,(iy+3)             ; right: IX; its step BC'
        call xcoord
        push de
        pop ix
        ld l,(iy+2)             ; left: HL', its step DE'
        call xcoord
        push de
        ld e,(iy+4)
        ld d,(iy+5)
        push de
        ld e,(iy+6)
        ld d,(iy+7)
        push de
        exx
        pop bc
        pop de
        pop hl
        exx
        ld a,(l_y0)
        call line
        ld a,(l_clip)
        or a
        jr nz,clipped
        call spans
        jr next
clipped: call spansc
next:   ld de,8
        add iy,de
        pop bc
        djnz part
        ret
5:      pop bc
        ret

; B lines with upright sides: the same bytes every line
upright: ld l,(iy+3)
        call xcoord
        push de
        ld l,(iy+2)
        call xcoord
        ld e,d
        pop hl
        ld d,h                  ; from E to D
        ld a,e
        cp d
        jp nc,next
        ld h,t_left/256
        ld l,e
        ld c,(hl)               ; the left mask
        rrca
        rrca
        and 0x3F
        ld e,a
        ld a,(l_col)
        add a,e
        jp p,1F
        xor a                   ; from the screen's edge
        ld c,0xF0
1:      cp 80
        jp nc,next
        ld e,a
        ld a,d
        and 3
        or 0x80
        ld l,a
        ld a,d
        ld d,(hl)               ; the right mask
        rrca
        rrca
        and 0x3F
        ld l,a
        ld a,(l_col)
        add a,l
        jp m,next
        cp 80
        jr c,2F
        ld d,0                  ; to the screen's edge
        ld a,80
2:      sub e
        jp c,next
        push af                 ; bytes from the first to the last
        ld a,(l_y0)
        call line
        ld a,l
        add a,e
        ld l,a
        jr nc,3F
        inc h
3:      pop af
        jr nz,5F
        ld a,c                  ; all in one byte
        and d
        ld c,a
        ld de,0x800
4:      ld a,(hl)
        xor c
        ld (hl),a
        add hl,de
        ld a,h
        and 0x38
        call z,wrap
        djnz 4B
        jp next
5:      ld e,a                  ; IX: into the bytes between, (A - 1) of them
        dec a
        push de
        add a,a                 ; 4 bytes of code each
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,upend
        or a
        sbc hl,de
        push hl
        pop ix
        pop hl
        pop de
        ld a,d
        exx
        ld b,a                  ; B' the right mask
        exx
        xor a                   ; DE: from the last byte to the first of the next line
        sub e
        ld e,a
        ld d,7
        push bc
        ld a,b
        ld b,0xF0
        exx
        ld c,a                  ; C' lines
        exx
upline: ld a,(hl)
        xor c
        ld (hl),a
        jp (ix)
        dup 30
        inc hl
        ld a,(hl)
        xor b
        ld (hl),a
        edup
upend:  inc hl
        exx
        ld a,b
        exx
        xor (hl)
        ld (hl),a
        add hl,de
        ld a,h
        and 0x38
        call z,wrap
        exx
        dec c
        exx
        jp nz,upline
        pop bc
        jp next
wrap:   push de
        ld de,0xC050
        add hl,de
        pop de
        ret

; A = a height from the middle, signed -> A = the line
ycoord: ld d,a
        or a
        jp p,1F
        neg
1:      ld e,a
        ld a,(l_tab)
        push hl
        ld h,a
        ld l,e
        ld a,(hl)
        set 7,l
        add a,a                 ; rounded
        ld a,(hl)
        adc a,0
        pop hl
        bit 7,d
        jr z,2F
        neg
2:      add a,100
        ret
; HL = the table at the place, C = the phase -> DE = the place, 8.8, + 1/2
xcoord: ld a,(hl)
        set 7,l
        ld d,(hl)
        add a,0x80
        ld e,a
        ld a,d
        adc a,c
        ld d,a
        ret

; B lines from HL on: from x HL' to IX (not included), inverted in pen 1.
; CLIP: the letter reaches over the screen's edge
        macro SPANS CLIP
.line:  exx
        ld a,h
        add hl,de
        exx
        ld e,a
        exx
        ld a,ixh
        add ix,bc
        exx
        cp e
        jp z,.none
        jp c,.none
        push hl
        push bc
        ld b,a                  ; E from, B to
        ld d,t_left/256
        ld a,(de)
        ld c,a                  ; C the left byte's mask
        ld a,e
        rrca
        rrca
        and 0x3F
        ld e,a
        if CLIP
        ld a,(l_col)
        add a,e
        ld e,a
        jp p,.l1
        ld e,0                  ; from the screen's edge
        ld c,0xF0
.l1:    ld a,e
        cp 80
        jr nc,.out
        ld a,b
        and 3
        or 0x80
        ld d,a                  ; (where the right byte's mask is)
        ld a,b
        rrca
        rrca
        and 0x3F
        ld b,a
        ld a,(l_col)
        add a,b
        jp m,.out
        cp 80
        jr c,.r1
        ld d,0x80               ; to the screen's edge
        ld a,80
.r1:    ld b,d
        ld d,0
        add hl,de
        sub e
        jr c,.out
        else
        ld d,0
        add hl,de
        ld a,(l_col)
        add a,l
        ld l,a
        jr nc,.n1
        inc h
.n1:    ld a,b
        rrca
        rrca
        and 0x3F
        sub e                   ; bytes between
        endif
        jr z,.one
        ld e,a
        ld a,c
        xor (hl)
        ld (hl),a
        inc hl
        ld c,0xF0
        dec e
        jr z,.last
.mid:   ld a,c
        xor (hl)
        ld (hl),a
        inc hl
        dec e
        jp nz,.mid
.last:  ld a,b
        and 3
        or 0x80
        ld e,a
        ld d,t_left/256
        ld a,(de)
        xor (hl)
        ld (hl),a
        jp .out
.one:   ld a,b
        and 3
        or 0x80
        ld e,a
        ld d,t_left/256
        ld a,(de)
        and c
        xor (hl)
        ld (hl),a
.out:   pop bc
        pop hl
.none:  ld a,h                  ; the next line
        add a,8
        ld h,a
        and 0x38
        jp nz,.ok
        ld de,0xC050
        add hl,de
.ok:    dec b
        jp nz,.line
        ret
        endm
spans:  SPANS 0
spansc: SPANS 1

; ---- the pad: fire 1 the tune's version, up / down its section
controls: ld hl,pad_new
        di
        ld c,(hl)
        ld (hl),0
        ei
        bit 5,c
        jr z,1F
        ld a,(musmode)
        inc a
        cp NMODES
        jr c,2F
        ld a,1
2:      ld (musmode),a
        jr again
1:      ld a,(sect)
        bit 0,c
        jr z,3F
        dec a
        jp p,5F
        ld a,NSECT-1
        jr 5F
3:      bit 1,c
        ret z
        inc a
        cp NSECT
        jr c,5F
        xor a
5:      ld (sect),a
again:  di
        call sectick
        call seek
        ifdef NEXTAT
        ld hl,(tick)
        ld de,NEXTAT
        or a
        sbc hl,de
        jr nc,gojump
        endif
        ld hl,0xFFFF            ; the script from its start, up to there
        ld (last),hl
        ei
        ret
sectick: ld a,(sect)
        ld l,a
        ld h,0
        add hl,hl
        ld de,sectat
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (tick),de
        ret
        ifdef NEXTAT
goon:   ei                              ; right after the tune's turn: none is lost
        ld hl,vtime
        ld a,(hl)
1:      cp (hl)
        jr z,1B
gojump1: ld hl,0x3FFE
        jp goblock
        include "blocks.inc"
gojump: ld a,(vtime)                    ; a later block's section: no wait for the tune's turn, its next frame is the section's,
        jr gojump1                      ; maybe in a page this block has not (the single cart: another disk's there): that block plays it
        endif

        include "plus_lib.inc"
        include "music.inc"
        include "mtables.inc"
        include "dramz.inc"
        if DRAMN
DRAMWAIT equ 100                ; (the frames the fill takes, about: 86 without wait states; the black stays ~2.5 s)
; the extra RAM's banks (pack.py's ram): each packed stream from its page (the upper ROM) into its bank at 0x4000
dramfill:                       ; (the interrupts off: power-on, before the music)
        ld ix,dramz
        ld c,0xC4
1:      push bc                 ; (each 4 bytes: page, address, configuration)
        ld a,(ix+0)
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LO&0xF7   ; the upper ROM in too
        ld b,0x7F
        out (c),a
        pop bc
        push bc
        ld b,0x7F
        out (c),c
        ld l,(ix+1)
        ld h,(ix+2)
        ld de,0x4000
        call unzxp
        ld bc,0x7FC0
        out (c),c
        pop bc
        ld de,4
        add ix,de
        inc c
        ld a,c
        cp 0xC4+DRAMN
        jr nz,1B
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ret
        include "unzxp.inc"
        else
DRAMWAIT equ 0
dramfill: ret
        endif
        include "itables.inc"
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
bandrom: defb 14                ; line, colour: the sky's window, 160 lines as the original's
        defw 0
        defb 174                ; (two lines before the colour's first: HW-23)
        defw 0
        defb 200
        defw 0
        defb 0
black:  ds 34
eyeat:  defw EYELX*2,EYELY,0,0, EYELX*2+32,EYELY,0,0, EYERX*2,EYELY,0,0, EYERX*2+32,EYELY,0,0
art:    incbin "art.bin"
        assert $ <= 0x3FFC
        ds 0x4000-$
ISTACK  equ 0xBF00
        org VARS
isp:    defw 0
rptr:   defw 0
rnext:  defw 0
band:   ds 10
inks:   ds 8
border: defw 0
bgcol:  defw 0
star1:  defw 0
star2:  defw 0
tick:   defw 0                  ; the tune's frame
last:   defw 0
evp:    defw 0
vtime:  defb 0
newr12: defb 0
nowr12: defb 0
buf:    defb 0
level:  defb 0
goal:   defb 0
fadeby: defb 0
fadecnt: defb 0
flash:  defb 0
eyeset: defb 0                  ; the sprites to show: from 0 or from 4 on, or NOSET
eyeson: defb 0                  ; those that show
eyenext: defb 0
flying: defb 0
shipon: defb 0
shipin: defb 0
rompage: defb 0                 ; what is at 0 (RMR2)
newga:  defb 0                  ; the next picture's, and
garom:  defb 0                  ; the mode and the ROMs after the tune's turn,
uppage: defb 0                  ; the upper one's page
e_on:   defb 0                  ; the Earth's scene
e_arg:  defb 0
o_on:   defb 0                  ; black and the sky as a scene wants them
o_blk:  defw 0
o_sky:  defw 0
far:    ds 3
farcode: ds farend-farrom
c_sp:   defw 0
c_y0:   defw 0                  ; first line, past the last,
c_c0:   defb 0                  ; first byte,
c_c1:   defb 0                  ; past the last
box1:   ds 4
box2:   ds 4
w_y:    defb 0
w_x:    defb 0
l_new:  defb 0
l_old:  defb 0                  ; (behind l_new)
was1:   defb 0
was2:   defb 0
l_box:  defw 0
l_left: defw 0
l_tab:  defb 0
l_phase: defb 0
l_col:  defb 0
l_clip: defb 0
l_y0:   defb 0
drawnct: defb 0
musmode: defb 0
m_ptr:  defw 0
m_page: defb 0
m_loop: defw 0
sect:   defb 0
m_buf:  defb 0
sh7:    ds 4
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
        assert $ <= 0x8FC0              ; (0x8FC0 to 0x8FDA: flight.asm's UNIRAM; 0x8FDB to 0x8FDD: farup.inc's)
        assert $ <= SCALES
