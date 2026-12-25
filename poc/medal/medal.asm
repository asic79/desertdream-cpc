; Part 2's tenth scene (medal.py): all white out of the discs, then the unicorn medal in 16 inks, at last all white again.  Mode 0, 72 bytes x 224 lines,
; 24 lines down: not by a split, the frame itself begins three rows later while all is of one colour; its syncs stay 312 lines apart.
; Nothing moves but the inks: 32 bytes from the ROM for each two ticks, set under the picture.
        include "plus.inc"
        include "tunsym.inc"
        include "medal.inc"
        include "medhead.inc"
        include "cog.inc"
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7
MDGA    equ 0x80                        ; mode 0, both ROMs on
MDLINE  equ 226                         ; the interrupt, under the window
        org 0x8000
mdrun:  di
        ld a,P_ASIC
        call rm_set
        ld hl,mdirq
        ld (irqv),hl
        ld hl,MDINKS
        call mdput
        ld a,MDGA
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,P_RAM
        ld (rompage),a
        xor a
        ld (mdshow),a
        ld a,5
        ld (mdshape),a                  ; three rows further down, from the next frame but one on
        ld a,250                        ; (this frame is still the old one: its window ends at 216 or more)
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        ei
        ld hl,MDBLANK                   ; the screen nobody sees: the medal and the black around it, line by line
        ld de,0xC000
        ld a,224
1:      push de
        ld bc,MDLEFT                    ; (the ROM's end is empty)
        push hl
        ld hl,MDNIL
        ldir
        pop hl
        ld bc,MDBYTES
        ldir
        push hl
        ld hl,MDNIL
        ld bc,72-MDLEFT-MDBYTES
        ldir
        pop hl
        pop de
        ex af,af'
        ld a,d
        add a,8
        ld d,a
        jr nc,2F
        ex de,hl
        ld bc,0xC000+72
        add hl,bc
        ex de,hl
2:      ex af,af'
        dec a
        jr nz,1B
        ld a,1
        ld (mdshow),a
        ld a,CGPG                       ; the next scene's code; it goes on from here, the first of its pictures are made while the medal is seen
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld hl,CGAT
        ld de,0x9000
        ld bc,CGLEN
        ldir
        jp 0x9000
mdback: call mdleave                    ; (as the discs do)
        call boquiet
        ld a,3
        call tosect
        jp zooms
mdleave: di
        ld a,P_ASIC
        call rm_set
        call dark
        ld a,3
        ld (mdshape),a
        ld a,P_RAM
        call rm_set
        ei
1:      ld a,(mdshape)
        or a
        jr nz,1B
        ret

mdirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(mdshape)                  ; 1, 2: three rows more in this frame, then the syncs three rows sooner; 3, 4: back
        or a
        jr z,5F
        ld hl,mdforms-4
        ld c,a
        add a,a
        add a,a
        add a,l
        ld l,a
        ld a,0
        adc a,h
        ld h,a
        ld de,0x0704
        call mdcrtc                     ; R4, R7
        ld a,(hl)
        ld (ASIC_PRI),a
        inc hl
        ld a,(hl)
        ld (mdshape),a
        ld a,c
        cp 2
        jr nz,5F
        ld hl,mdshown                   ; and the window: this screen's rows; what is seen is still one colour
        ld de,0x060C
        call mdcrtc
        ld de,0x0D0D
        call mdcrtc
        xor a
        ld (ASIC_SPLT),a
5:      ld a,(mdshape)
        cp 3
        jr nc,6F                        ; (going: black)
        call mdink
6:      call tune
        ld a,(tick)
        rrca
        call c,pad
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; registers E, then D, from (HL)
mdcrtc: ld b,0xBC
        out (c),e
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        dec b
        out (c),d
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ret
;            R4, R7, the next interrupt's line, the next step
mdforms: defb 41,35,MDLINE,2
        defb 38,32,MDLINE,0
        defb 35,32,MDLINE,4             ; (a frame three rows shorter)
        defb 38,35,250,0
        defb 38,35,250,1                ; the first interrupt may be the discs', late, at any line: both steps in one frame, and a sync was too early (HW-120)
mdshown: defb 0x30,28,0,0               ; R12, R6, R13
; the inks of the frame that comes
mdink:  ld a,(mdshow)
        ld hl,(tick)
        inc hl
        ld de,MDBEGIN
        or a
        sbc hl,de
        ret c
        srl h
        rr l
        ld a,l                          ; (less than 256 of them)
        cp MDFIRST
        jr c,1F
        ld a,(MDOUT-MDBEGIN)/2-1
        sub l
        ld a,MDFIRST-1
        jr nc,1F
        ld a,l
        sub (MDOUT-MDBEGIN)/2-MDFIRST
        cp MDROWS
        jr c,1F
        ld a,MDROWS-1
1:      ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,MDINKS
        add hl,de
; the 16 inks at HL in the ROM; as long as there is no medal all of the first one
mdput:  ld a,(uppage)
        push af
        ld bc,UROM_PORT+MDPG
        out (c),c
        ld bc,0x7F00+MDGA
        out (c),c
        ld de,ASIC_PAL
        ld bc,32
        ld a,(mdshow)
        or a
        jr nz,1F
        push hl
        ldi
        ldi
        ld hl,ASIC_PAL
        ld c,30
        ldir
        pop hl
        jr 2F
1:      push hl
        ldir
        pop hl
2:      ld de,ASIC_BORDER
        ldi
        ldi
        pop af
        ld b,UROM_PORT/256
        out (c),a
        ret
mdshow: defb 0
mdshape: defb 0
        assert $ <= 0x8000+MDLEN
        ds 0x8000+MDLEN-$
