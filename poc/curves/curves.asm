; Part 2's seventh scene: "12000 dots!", two curves of dots, 25 pictures a second, then the word REVOLUTION (curves.py).
; A dot's column never changes, its line is the table's entry some steps on; a picture later all of them are two entries further.  So:
; - the table holds the lines' addresses, sorted into CVAPART tables so that the dots' entries are neighbours: POP after POP;
; - the Z80 writes the drawing itself, once, at the beginning: a piece of code for each dot and the blue one opposite, with the
;   columns and the bits in it (CVDOT bytes);
; - the blue dot: the lines' bits turned round, a byte to the right.
; While SP is in the table no interrupt may come: it waits for the end of CVRUN dots.
; Two buffers, 0x4000 and 0xC000; wiped by the same way through the table again.  Runs at 0x8000 in the dots' place, both ROMs off.
        module cv
        include "curves.inc"
CVNOROM equ 0x8D                        ; mode 1, both ROMs off
CVMORE  equ 0xB300                      ; the sine, the texts, the beginning: behind the drums' lists
CVRUN   equ 40                          ; pairs of dots without an interrupt
CVDOT   equ 18
CVGLUE  equ 15
CVDRAW  equ 0x0040                      ; the drawing: in the RAM under the lower ROM
CVCOLS  equ (CVDRAW+CVDOTS*CVDOT+CVDOTS/CVRUN*CVGLUE+3+255)&0xFF00
CVFREE  equ CVCOLS+CVDOTS
CVEACH  equ CVLENGTH/CVAPART*2          ; bytes of one of the tables
CVHIGH  equ 0x9100                      ; three of them here
CVWORD  equ CVFREE+(CVAPART-3)*CVEACH   ; the word, unpacked
        assert CVDOTS%CVRUN == 0 && CVLENGTH%CVAPART == 0 && CVHIGH+3*CVEACH <= 0xA400
        assert CVWORD+CVWORDW*CVWORDH <= 0x4000

curvecode: di
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld a,CVSCROLL
        ld (ASIC_SSCR),a
        ld hl,ASIC_SPRRAM
        ld de,ASIC_SPRRAM+1
        ld bc,0xFFF
        ld (hl),0
        ldir
        ld hl,CVTINK                    ; the sprites' pen: the text's
        ld (ASIC_PAL+34),hl
        ld hl,0x4F00                    ; the cursor
        ld b,8
1:      ld c,8
2:      ld (hl),1
        inc l
        dec c
        jr nz,2B
        ld a,l
        add a,8
        ld l,a
        djnz 1B
        ld hl,ASIC_SPR                  ; 6 x 2 for the text
        ld c,DTTEXTY
4:      ld de,DTTEXTX*2
        ld b,6
3:      ld (hl),e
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
        jr nc,$+3
        inc d
        djnz 3B
        ld a,c
        add a,16
        ld c,a
        cp DTTEXTY+32
        jr nz,4B
        ld hl,0
        ld (ASIC_SPR+15*8+2),hl
        ld a,250
        ld (ASIC_PRI),a
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,GA_MODE1_LO
        ld (garom),a
        call rm_set
        ld hl,cvvars
        ld de,cvvars+1
        ld bc,cvvend-cvvars-1
        ld (hl),0
        ldir
        ld hl,cvirq                     ; from now on the tune goes on
        ld (irqv),hl
        ei
        call cvsetup                    ; (the dots' end has emptied the buffers)
        ld a,0xC3                       ; the RAM's own way to the interrupt
        ld (0x38),a
        ld hl,cvirq
        ld (0x39),hl
        ld a,CVNOROM
        ld (garom),a
        ld bc,0x7F00+CVNOROM
        out (c),c

; ---- a picture
cvloop: ld a,(cvready)                  ; wait until the other buffer is seen
        or a
        jr nz,cvloop
        call cvkeys
        ld hl,(tick)                    ; it is for two frames, from an even tick on
        inc hl
        inc hl
        res 0,l
        ld de,CVZERO+1
        or a
        sbc hl,de
        jr c,cvloop
        add hl,de
        ld de,CVFLASH
        or a
        sbc hl,de
        jr nc,cvlast
        add hl,de
        ld (cvt),hl
        call cverase
        call cvplace
        call cvdraw
        ld a,1
        ld (cvready),a
        jr cvloop
; the word, until the end
cvlast: ld hl,CVFLASH
        ld (cvt),hl
        call cverase
        call cvput
        ld a,1
        ld (cvmid),a
        ld (cvready),a
        ld a,GA_MODE1_LO                ; meanwhile something for the next scene
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
2:      ld a,(cvready)
        or a
        jr nz,2B
        ld a,(cvk)
        call tunlines
1:      call cvkeys
        ld hl,(tick)
        ld de,CVEND
        or a
        sbc hl,de
        jr c,1B
        call cvleave
        jp tunnels
cvaway: call cvleave
        jp boleave
cvkeys: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        and 3
        ret z
        pop hl
        rrca
        jr nc,cvaway
        call cvleave
        call boquiet
        ld a,3
        call tosect
        jp zooms
cvleave: ld a,GA_MODE1_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        di
        ld a,P_ASIC
        call rm_set
        xor a
        ld (ASIC_SSCR),a
        ld (cvmid),a
        ld bc,0xBC01
        out (c),c
        ld bc,0xBD00+32
        out (c),c
        call dark
        ld a,P_RAM
        call rm_set
        ei
        ret

; (cvt) -> HL = where the first dot's line is in the tables, also kept for the buffer
cvplace: ld hl,(cvt)
        ld de,-CVZERO
        add hl,de
        ld de,CVAPART*128               ; / CVAPART
        ld bc,0x800
1:      or a
        sbc hl,de
        jr nc,2F
        add hl,de
2:      ccf
        rl c
        srl d
        rr e
        djnz 1B
        ld h,0                          ; L: which table
        add hl,hl
        ld de,cvtabs
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld h,0
        ld l,c
        add hl,hl
        add hl,de
        ex de,hl
        call cvwas
        ld (hl),e
        inc hl
        ld (hl),d
        ex de,hl
        ret
cvwas:  ld hl,cvwas0
        ld a,(cvk)
        or a
        ret z
        ld hl,cvwas1
        ret
cvtabs: defw CVHIGH,CVHIGH+CVEACH,CVHIGH+2*CVEACH
i_=0
        dup CVAPART-3
        defw CVFREE+i_*CVEACH
i_=i_+1
        edup

; ---- the buffer's old dots away
cverase: call cvwas
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,d
        or e
        ret z
        ld (cvsv),de
        ld a,(cvk)                      ; SET 7,H or RES 7,H
        or a
        ld a,0xBC
        jr z,1F
        ld a,0xFC
1:      ld hl,ce_0+6
        ld de,CESTEP
        ld b,8
2:      ld (hl),a
        add hl,de
        djnz 2B
        ld bc,0x3F00
        ld de,CVCOLS
        ld ixh,CVDOTS/CVRUN
        di
        ld (cvst),sp
3:      ld sp,(cvsv)
        ld ixl,CVRUN/8
ce_0:   dup 8
        pop hl
        ld a,(de)
        inc de
        or l
        ld l,a
        set 7,h
        ld (hl),c
        xor 0xC0
        inc a
        ld l,a
        ld a,h
        xor b
        ld h,a
        ld (hl),c
        edup
ce_1:
CESTEP  equ (ce_1-ce_0)/8
        dec ixl
        jp nz,ce_0
        ld (cvsv),sp
        ld sp,(cvst)
        ei
        dec ixh
        di
        jp nz,3B
        ei
        ret

; ---- the new ones: HL = the first one's place in the table
cvdraw: ld bc,0x003F
        ld a,(cvk)
        or a
        jr z,1F
        ld b,0x80
1:      di
        ld (cvst),sp
        ld sp,hl
        jp CVDRAW
cvdrawn: ld sp,(cvst)
        ei
        ret

; the word into the buffer
cvput:  ld hl,CVWORD
        ld de,0x4000+((CVWORDY&7)<<11)+(CVWORDY>>3)*CVWSTRIDE+CVWORDX
        ld a,(cvk)
        or a
        jr z,1F
        set 7,d
1:      ld a,CVWORDH
2:      push de
        ld bc,CVWORDW
        ldir
        pop de
        ex af,af
        ld a,d                          ; a line down
        add a,8
        ld d,a
        and 0x38
        jr nz,3F
        ld a,e
        add a,CVWSTRIDE
        ld e,a
        ld a,d
        jr c,4F
        sub 0x40
        ld d,a
        jr 3F
4:      sub 0x3F
        ld d,a
3:      ex af,af
        dec a
        jr nz,2B
        ret

; ---- the frame's interrupt, below the picture
cvirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(garom)                    ; (the tune puts it back as it thinks it was)
        push af
        ld a,GA_MODE1_LO
        ld (garom),a
        ld a,(cvready)
        or a
        jr z,1F
        ld hl,(tick)                    ; not before its time
        inc hl
        ld de,(cvt)
        or a
        sbc hl,de
        jr c,1F
        xor a
        ld (cvready),a
        ld hl,cvk
        ld a,(hl)
        ld bc,0xBC01                    ; the word's picture has rows of 68 bytes: the window is two characters wider to the right, the word
        out (c),c                       ; at its 6th byte in the middle, as the original's (a narrow window is left of the middle: part 2's
        ld a,(cvmid)                    ; sync is set for the wide ones).  It comes in the flash, all of one colour
        add a,a
        add a,32
        inc b
        out (c),a
        cp 32                           ; and no soft scroll: it would bring a line's last pixels to the left of the next
        jr z,3F
        xor a
        ld (ASIC_SSCR),a
3:      ld a,(hl)
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD10
        or a
        jr z,2F
        ld c,0x30
2:      out (c),c
        xor 1
        ld (hl),a
1:      call cvinks
        call dttype
        call tune
        ld a,(tick)
        rrca
        call c,pad
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop af
        ld (garom),a
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

; the pens for the next frame
cvinks: ld hl,(tick)
        inc hl
        ld de,-CVSHOW
        add hl,de
        ret nc                          ; black yet
        ld de,CVSHOW-CVFLASH
        add hl,de
        jr c,cvflash
        ld de,CVFLASH-CVSHOW
        add hl,de
        srl h
        rr l
        ld a,h                          ; C: so far each part of a colour
        or a
        ld c,15
        jr nz,1F
        ld a,l
        cp c
        jr nc,1F
        ld c,a
1:
        macro CVPEN r_,g_,b_,at
        ld a,r_
        cp c
        jr c,$+3
        ld a,c
        rlca
        rlca
        rlca
        rlca
        ld l,a
        ld a,b_
        cp c
        jr c,$+3
        ld a,c
        or l
        ld l,a
        ld a,g_
        cp c
        jr c,$+3
        ld a,c
        ld h,a
        ld (ASIC_PAL+at),hl
        endm
        CVPEN CVMR,CVMG,CVMB,2
        CVPEN CVBR,CVBG,CVBB,4
        ld hl,0xFFF
        ld (ASIC_PAL+6),hl
        ret
cvflash: ld b,0                          ; not before the beam is below the last line that is seen (there is time: nothing moves)
1:      djnz 1B
        ld b,180
2:      djnz 2B
        ld a,l                          ; the flash: the paper, and the dots' pens with it, 14 down to 0
        and 0xFE
        ld c,a
        ld a,14
        sub c
        jr nc,2F
        xor a
2:      call cvgrey
        ld (ASIC_PAL),de
        ld (ASIC_PAL+2),de
        ld (ASIC_PAL+4),de
        ld (ASIC_PAL+32),de
        ld a,l                          ; the word: white, at its end down too
        sub CVWORDOFF-CVFLASH
        jr nc,3F
        xor a
3:      ld c,a
        ld a,15
        sub c
        jr nc,4F
        xor a
4:      call cvgrey
        ld (ASIC_PAL+6),de
        ret
cvgrey: ld d,a
        rlca
        rlca
        rlca
        rlca
        or d
        ld e,a
        ret

        include "curvetext.inc"
        include "typing.asm"

cvvars:
cvt     defw 0                          ; the picture's tick
cvk     defb 0                          ; the buffer to draw
cvready defb 0
cvmid  defb 0                          ; 1: the word is shown
cvwas0  defw 0                          ; where in the tables each buffer's dots are from, 0: none
cvwas1  defw 0
cvst    defw 0                          ; the stack
cvsv    defw 0
cvvend:
        assert $ <= VARS
        endmodule
