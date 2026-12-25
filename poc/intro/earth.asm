; The Earth: a credit, then the disc rises past the stars, a credit over it.  A cart page of
; its own that runs at 0x0000 (as ship.asm: the interrupt's first bytes are page 0's).
; Mode 0: pen 0 the sky (raster), 1 the text (it fades with the opening's ink), 2 and 3 the
; stars, 4 to 12 the Earth, 13 a shadow.  The disc is four pictures in the upper ROM, half a
; pixel apart (earth.py): a step in 4 ticks, as the original; each is drawn out of sight
; ahead of its time.  Small captions: hardware sprites, 320 pixels fine; names: the picture.
; Built by tools/build_intro.sh
        include "plus.inc"
        include "introsym.inc"          ; what it uses of the opening
        include "earthdata.inc"
EVARS   equ 0x8000
LINES_  equ 0x9800                      ; the opening's line addresses
ROM_OFF equ 0x88                        ; mode 0, the upper ROM off; on
ROM_ON  equ 0x80
        org 0x0000
        incbin "page0.bin",0,frame
        ds 0x100-$
; what to do, (e_arg): 0 away with it; 1 the credit into both pictures; 2 the Earth begins;
; 3, 6 a caption's sprites made ready; 4, 7 it is shown; 5 hidden; 8 the zoom begins, 9 all goes
; white, then black; 255 a step of what is on
earth:  ld a,(e_arg)
        inc a
        jp z,step
        dec a
        jp z,leave
        dec a
        jp z,credit
        dec a
        jp z,enter
        cp 6
        jp nc,zoomin
        ld hl,cap0
        ld de,names0
        sub 2                           ; (2 are off already)
        jr c,1F                         ; 3
        jr z,2F                         ; 4
        dec a
        jp z,hide
        ld hl,cap1
        ld de,names1
        dec a
        jr nz,2F
1:      jp ready
2:      jp caption

; ---- mode 1, pen 1 = the sky's colour for now: 8 pixels a byte over what is there
credit: ld a,0x40
        call 1F
        ld a,0xC0
1:      ld ixh,a
        ld hl,pic0
        ld a,(hl)
        inc hl
        ld iyl,a                        ; line
        ld a,(hl)
        inc hl
        ld iyh,a                        ; column
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
2:      push bc
        call where
        ld b,c
3:      ld a,(hl)
        call 4F
        ld a,(hl)
        inc hl
        dup 4
        rlca
        edup
        call 4F
        djnz 3B
        inc iyl
        pop bc
        djnz 2B
        ret
4:      and 0xF0                        ; 4 pixels, no star in them
        ld c,a
        dup 4
        rrca
        edup
        cpl
        ex de,hl
        and (hl)
        or c
        ld (hl),a
        ex de,hl
        inc de
        ret
; IYL = a line, IYH a column, IXH the buffer -> DE (A is lost)
where:  push hl
        ld h,LINES_/256
        ld a,iyl
        ld l,a
        ld a,(hl)
        inc h
        ld h,(hl)
        add a,iyh
        ld e,a
        ld a,h
        adc a,0
        or ixh
        ld d,a
        pop hl
        ret

; ---- from mode 1 to mode 0: the stars again in the hidden picture, over with the frame's end
enter:  ld a,(buf)
        call sky
        ld a,1                          ; from now on the interrupt keeps this mode, and gives
        ld (e_on),a                     ; the sprites' pen 1 the text's colour
        ld hl,vtime
        ld a,(hl)
1:      cp (hl)
        jr z,1B
        ld a,ROM_OFF                    ; (below the window, all is black)
        call rom
        ld a,0xA0+0x18+EARTHPAGE        ; the ASIC's page, this one still at 0
        call rmr
        ld hl,pens
        ld de,ASIC_PAL+8
        ld bc,24
        ldir
        ld hl,shadow
        ld de,ASIC_SPRPAL+2
        ldi
        ldi
        ld a,0xA0+EARTHPAGE
        call rmr
        call flipnow
        ld a,(buf)
        call sky
        ld a,255
        ld (e_step),a
        ld (e_both),a
        ld a,22                         ; rows 22 to 24, under the window: not shown (ship.asm writes there)
rows:   ld bc,0xBC06
        out (c),c
        inc b
        out (c),a
        ret
leave:  xor a
        ld (e_on),a
        ld (o_on),a
        ld a,25
        call rows
        call spritesoff
        ld a,GA_MODE1_LO
; A = the mode and the ROMs: kept for the interrupt first
rom:    ld (garom),a
        ld (newga),a
        ld b,0x7F
        out (c),a
        ret
rmr:    ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
; A = a buffer: emptied, the stars
sky:    ld ixh,a
        add a,0x40
        ld h,a                          ; (an interrupt may leave 2 bytes below the last push:
        ld l,0                          ; under the buffer, where nothing is)
        ld (e_sp),sp
        ld sp,hl
        ld de,0
        ld b,0                          ; 256 x 32 x 2 bytes
1:      dup 32
        push de
        edup
        djnz 1B
        ld sp,(e_sp)
; the stars where the sky is: pen 0 is nowhere else
stars:  ld hl,estars
        ld b,(hl)
        inc hl
1:      ld e,(hl)
        inc hl
        ld a,(hl)
        or ixh
        ld d,a
        inc hl
        ld a,(de)
        ld c,a
        and (hl)
        inc hl
        jr nz,2F
        ld a,c
        or (hl)
        ld (de),a
2:      inc hl
        djnz 1B
        ret

; the buffer drawn is shown: at once (after a frame's interrupt only), or from the next one on
flipnow: ld a,(buf)
        ld c,a
        rrca
        rrca
        and 0x30
        ld (newr12),a
        ld (nowr12),a
        ld b,0xBC
        ld e,12
        out (c),e
        inc b
        out (c),a
        jr other
flip:   ld a,(buf)
        ld c,a
        rrca
        rrca
        and 0x30
        ld (newr12),a
        ld hl,nowr12
1:      cp (hl)
        jr nz,1B
other:  ld a,c
        xor 0x80
        ld (buf),a
        ret

; ---- the next step, for its moment; once at rest, in both buffers
step:   ld a,(e_on)
        cp 2
        jp z,zoom
        jp nc,white
        ld a,(e_both)
        or a
        ret z
        ld a,(e_step)
        inc a
        ld b,a                          ; the one after the last (the first, after none)
        call target
        cp 255
        jr z,1F
        cp b
        jr nc,2F                        ; its moment is gone by: the one for now
1:      ld a,b
2:      cp ESTEPS
        jr c,3F
        ld a,ESTEPS-1                   ; at rest: the other buffer too, then nothing
        call disc
        xor a
        ld (e_both),a
        ret
3:      ld (e_step),a
        call disc
        ld a,(e_step)                   ; its moment, a frame less
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,ET0-1
        add hl,de
        ex de,hl
4:      ld hl,(tick)
        or a
        sbc hl,de
        jr nc,5F
        ld a,h
        inc a
        ret nz                          ; (the pad: long until then)
        ld a,l
        cp -12
        ret c
        jr 4B
5:      jp flip
; -> A = the step that (tick) should show (255 = none yet)
target: ld hl,(tick)
        ld de,-ET0
        add hl,de
        ld a,255
        ret nc
        srl h
        rr l
        srl h
        rr l
        ld a,h
        or a
        ld a,ESTEPS-1
        ret nz
        cp l
        ret c
        ld a,l
        ret

; A = a step: the disc into the hidden buffer, its trail wiped, the stars
disc:   ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,epath
        add hl,de
        ld a,(buf)
        ld ixh,a
        ld a,160
        sub (hl)                        ; lines seen
        ld ixl,a
        ld a,(hl)
        add a,16
        ld iyl,a
        inc hl
        ld a,(hl)
        ld iyh,a
        inc hl
        ld a,(hl)                       ; which of the four
        ld c,a
        rra
        add a,EPAGE
        res 7,a
        or 0x80
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,c
        and 1
        rrca
        rrca
        rrca
        or 0xC0
        ld h,a
        ld l,0
        ld a,ROM_ON
        call rom
row:    ld c,(hl)                       ; bytes to skip
        inc hl
        ld b,(hl)                       ; where in the LDIs
        inc hl
        push hl
        ld h,LINES_/256
        ld a,iyl
        ld l,a
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld a,c
        add a,iyh
        add a,l
        ld e,a
        ld a,h
        adc a,0
        or ixh
        ld d,a
        ld l,b
        ld h,ldis/256
        ex (sp),hl
        ret
        align 256
ldis:   dup LDIS
        ldi
        edup
        inc iyl
        dec ixl
        jp nz,row
        ld a,ROM_OFF
        call rom
        jp stars

; ---- HL = a caption: its sprites' pixels, none of them on
ready:  push hl
        call spritesoff
        ld a,0xA0+0x18+EARTHPAGE
        call rmr
        ld hl,shadow                    ; (the flight had a grey of the ship's there)
        ld de,ASIC_PAL+26
        ldi
        ldi
        pop hl
        ld c,(hl)                       ; sprites
        inc hl
        inc hl
        inc hl
        inc hl
        ld de,ASIC_SPRRAM
1:      ld b,64
2:      push bc
        ld c,(hl)
        inc hl
        dup 4
        rlc c
        rlc c
        ld a,c
        and 3
        ld (de),a
        inc de
        edup
        pop bc
        djnz 2B
        dec c
        jr nz,1B
        jr page
; HL = the caption, DE the names: into the hidden picture, then all at once
caption: push hl
        push de
        ld a,ESTEPS-1                   ; (after a jump the Earth may not be there yet)
        ld (e_step),a
        call disc
        xor a
        ld (e_both),a
        pop hl
1:      ld a,(hl)
        inc hl
        or a
        jr z,4F
        ld iyl,a
        ld a,(hl)
        inc hl
        ld iyh,a
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
2:      push bc
        call where
        ld b,c
3:      ld a,(de)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (de),a
        inc de
        djnz 3B
        inc iyl
        pop bc
        djnz 2B
        jr 1B
4:      call flip
        pop hl
        ld a,0xA0+0x18+EARTHPAGE
        call rmr
        ld b,(hl)                       ; their places
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,ASIC_SPR
5:      ld (hl),e
        inc l
        ld (hl),d
        inc l
        ld (hl),c
        inc l
        ld (hl),0
        inc l
        ld (hl),SPR_X2Y1
        ld a,l
        add a,4
        ld l,a
        ld a,e
        add a,32
        ld e,a
        jr nc,6F
        inc d
6:      djnz 5B
page:   ld a,0xA0+EARTHPAGE
        jp rmr
; the Earth alone again: this picture, then the other
hide:   call target
        inc a
        ret z
        ld a,ESTEPS-1
        ld (e_step),a
        call disc
        call flip
        call spritesoff
        ld a,ESTEPS-1
        jp disc
spritesoff: ld a,0xA0+0x18+EARTHPAGE
        call rmr
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,16
1:      ld (hl),0
        add hl,de
        djnz 1B
        jr page

; ---- the zoom, live: nearest pixels as the original's.  A row is a page of the ROM with both
; bytes a pixel can begin, so a byte of the screen is LD L,n: LDI.  That code is made for each
; picture, then run for every line with H = the row.  (No stack in a picture: an interrupt would
; return through the ROM above the one at 0xC000.)
        macro ZAT                       ; DE = the line's first byte
        ld d,LINES_/256
        ld a,iyl
        ld e,a
        ld a,(de)
        inc d
        add a,iyh
        ld c,a
        ld a,(de)
        adc a,0
        or ixh
        ld d,a
        ld e,c
        ld (z_to),de
        endm
zoomin: sub 4                           ; 6, 7 -> 2, 3
        ld (e_on),a
        ld a,255
        ld (z_was),a
        ld hl,whites
        ld (w_at),hl
        ld hl,ZCODE                     ; LD L,0: LDI, 80 times, JP
        ld b,80
1:      ld (hl),0x2E
        inc hl
        inc hl
        ld (hl),0xED
        inc hl
        ld (hl),0xA0
        inc hl
        djnz 1B
        ld (hl),0xC3
        inc hl
        ld (hl),zrow&255
        inc hl
        ld (hl),zrow/256
        ret
zoom:   ld hl,(tick)                    ; the step for when it will show
        ld de,5-ZT0
        add hl,de
        ret nc
        srl h
        rr l
        ld a,h
        or a
        jr nz,1F
        ld a,l
        cp ZN
        jr c,2F
1:      ld a,ZN-1
2:      ld hl,z_was
        cp (hl)
        ret z
        ld (hl),a
        ld l,a                          ; 10 bytes a step
        ld h,0
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,zooms
        add hl,de
        ld c,(hl)                       ; BC = source pixels a pixel, 8.8
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)                       ; DE = the first one's
        inc hl
        ld d,(hl)
        inc hl
        push de
        ld e,(hl)                       ; where in the code
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        ld iyh,a                        ; the first column
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                          ; the first line's row
        ld (z_row),hl
        exx
        pop hl
        exx
        push bc
        ld hl,ZCODE
        add hl,de
        ld (z_j),hl
        srl d
        rr e
        ld hl,zcopy
        add hl,de
        ld (z_c),hl
        ld hl,(z_j)
        inc hl
        ex de,hl
        exx
        pop bc
        exx
z_pix:  exx
        ld a,h
        add hl,bc
        cp h
        jr z,2F
        or 0x80                         ; this pixel and the next
2:      add hl,bc
        exx
        ld (de),a
        ld a,e
        add a,4
        ld e,a
        jr nc,z_pix
        inc d
        bit 0,d                         ; (from page 0x81 or 0x82 to the start of 0x83)
        jr z,z_pix
        exx                             ; the other registers: HL the row, BC the same step
        ld hl,(z_row)
        ld a,(buf)
        ld ixh,a
        ld iyl,16
        ld a,h
        call zpage
        push bc
        ld a,ROM_ON
        call rom
        pop bc
        ld a,h
        exx
        or 0xC0
        ld h,a
        jr zline
; IYL = the line; the other registers: HL the row, BC the step
zrow:   exx
        ld d,h
        add hl,bc
        inc iyl
        ld a,iyl
        cp 176
        jp z,zend
        ld a,h
        cp d
        jr z,zsame
        ld e,a
        and 0x3F
        ld a,e
        call z,zpage                    ; the row: its page
        ld a,e
        exx
        or 0xC0
        ld h,a
        ld a,(garom)
        cp ROM_ON
        jr z,zline
        ld a,ROM_ON
        ld (garom),a
        ld b,0x7F
        out (c),a
zline:  ZAT
        ld bc,(z_j)                     ; (LDI counts BC down: no matter)
        push bc
        ret
; the same row again: the line above copied, from the RAM
zsame:  exx
        ld a,(garom)
        cp ROM_OFF
        jr z,1F
        ld a,ROM_OFF
        ld (garom),a
        ld b,0x7F
        out (c),a
1:      ld hl,(z_to)
        ZAT
        ld bc,(z_c)
        push bc
        ret
zcopy:  dup 80
        ldi
        edup
        jp zrow
zend:   ld a,ROM_OFF
        call rom
        ld hl,drawnct
        inc (hl)
        jp flip
zpage:  rlca                            ; A = a row
        rlca
        and 3
        add a,ZPAGE
        ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ret

; ---- all colours brighter by so much, to white; then one grey for all, down to black
white:  ld hl,(w_at)                    ; the last step whose moment has come
        ld c,0
w_next: ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(tick)
        or a
        sbc hl,de
        pop hl
        jr c,w_go
        ld c,(hl)
        inc hl
        ld (w_at),hl
        jr w_next
w_go:   ld a,c
        or a
        ret z
        ld de,w_pens
        ld hl,w_base
        ld b,14                         ; black, the sky, pens 4 to 15
        bit 7,a
        jr z,1F
        and 15
        ld c,a
        rlca
        rlca
        rlca
        rlca
        or c
2:      ld (de),a
        inc de
        push af
        ld a,c
        ld (de),a
        inc de
        pop af
        djnz 2B
        jr 4F
1:      ld c,a
3:      ld a,(hl)                       ; red, blue
        rrca
        rrca
        rrca
        rrca
        call more
        rlca
        rlca
        rlca
        rlca
        ld ixl,a
        ld a,(hl)
        call more
        or ixl
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        call more
        ld (de),a
        inc hl
        inc de
        djnz 3B
4:      ld hl,(w_pens)                  ; the interrupt's: black and the sky
        ld (o_blk),hl
        ld hl,(w_pens+2)
        ld (o_sky),hl
        ld a,1
        ld (o_on),a
        ld hl,vtime                     ; ours right after it, under the window
        ld a,(hl)
5:      cp (hl)
        jr z,5B
        ld a,0xA0+0x18+EARTHPAGE
        call rmr
        ld hl,w_pens+4
        ld de,ASIC_PAL+8
        ld bc,24
        ldir
        jp page
more:   and 15
        add a,c
        cp 16
        ret c
        ld a,15
        ret
w_base: defw 0x000,0x103
        EARTHPENS
whites: WHITES
zooms:  ZOOMS

pic0:   CREDIT
cap0:   CAPTION0
names0: NAMES0
cap1:   CAPTION1
names1: NAMES1
estars: EARTHSTARS
epath:  EARTHPATH
pens:   EARTHPENS
shadow: SHADOWPEN
        assert $ <= 0x4000
        ds 0x4000-$
        org EVARS
e_sp:   defw 0
e_step: defb 0                          ; the last one drawn, 255 = none
e_both: defb 0                          ; 0 = at rest, and in both buffers
z_j:    defw 0
z_row:  defw 0
z_c:    defw 0
z_to:   defw 0
z_was:  defb 0                          ; the zoom's step drawn last
w_at:   defw 0
w_pens: ds 28
ZCODE   equ 0x8300-321
