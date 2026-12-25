; What `curves.asm` needs only at its beginning, behind the drums' lists: the tables, the drawing's code, the word.
        module cv
        assert ($&255) == 0
cvsin:
        include "curvesin.inc"
; a wave: its place's top byte on, + its step; A = the sine there (DE, HL go)
        macro CVWAVE start,low,high
.h:  ld hl,start
        ld b,h
.l:  ld a,0
        add a,low
        ld (.l+1),a
        ld de,high
        adc hl,de
        ld (.h+1),hl
        ld h,cvsin/256
        ld l,b
        ld a,(hl)
        endm
        macro CVADD                     ; HL', the sum, + A
        exx
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        endm
cvsetup: ld hl,cvword
        ld de,0xC000                    ; (it reads its own output, so not under the ROM)
        call unzxp
        ld hl,0xC000
        ld de,CVWORD
        ld bc,CVWORDW*CVWORDH
        push bc
        ldir
        pop bc
        ld hl,0xC000                    ; the buffer empty again
        ld de,0xC001
        dec bc
        ld (hl),l
        ldir
        ld hl,cvtabs                    ; where the next line of each table goes
        ld de,cvto
        ld bc,CVAPART*2
        ldir
        ld hl,CVLENGTH/CVAPART
1:      push hl
        ld hl,cvto
        ld (cvto_),hl
        ld a,CVAPART
2:      push af
        ld hl,0
        exx
        CVWAVE CVS0,CVL0,CVI0           ; 4 x the first + 2 x the second + the others
        CVADD
        add hl,hl
        exx
        CVWAVE CVS1,CVL1,CVI1
        CVADD
        add hl,hl
        exx
        CVWAVE CVS2,CVL2,CVI2
        CVADD
        exx
        CVWAVE CVS3,CVL3,CVI3
        CVADD
        ld (cvsum),hl
        pop af
        push af
        cp CVAPART
        call z,cvpair                   ; a dot begins here
        ld hl,(cvsum)                   ; the line: 128 - (it + 4) / 8
        ld de,4
        add hl,de
        dup 5
        add hl,hl
        edup
        ld a,128
        sub h
        ld l,a                          ; its address
        rlca
        rlca
        rlca
        ld c,a
        and 7
        ld h,a
        ld a,l
        and 7
        rlca
        rlca
        rlca
        or h
        or 0x40
        ld d,a
        ld a,c
        and 0xC0
        ld e,a
        ld hl,(cvto_)                   ; into this table
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld a,e
        ld (bc),a
        inc bc
        ld a,d
        ld (bc),a
        inc bc
        ld (hl),b
        dec hl
        ld (hl),c
        inc hl
        inc hl
        ld (cvto_),hl
        pop af
        dec a
        jp nz,2B
        pop hl
        dec hl
        ld a,h
        or l
        jp nz,1B
        ret

; the drawing's next piece: HL = the sum
cvpair: ld bc,(cvleft)
        ld a,b
        or c
        ret z
        dec bc
        ld (cvleft),bc
        ld hl,(cvsum)                   ; x = CVXMID + it x 35 / 256
        ld d,h
        ld e,l
        add hl,hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,bc
        add hl,de
        ld de,CVXMID*256+128
        add hl,de
        ld a,h
        and 3
        rlca
        rlca
        rlca
        ld b,a
        ld a,0xFE                       ; SET 7 - the pixel,(HL)
        sub b
        ld (pr_3),a
        sub 0x20                        ; the blue one's: four bits on
        ld (pr_5),a
        ld a,h
        rrca
        rrca
        and 0x3F
        ld (pr_2),a
        ld hl,(cvcol)
        ld (hl),a
        inc hl
        ld (cvcol),hl
        ld b,a
        inc a
        xor b
        or 0xC0
        ld (pr_4),a
        ld hl,pr_0
        ld de,(cvgo)
        ld bc,CVDOT
        ldir
        ld hl,cvrun_
        dec (hl)
        jr nz,1F
        ld (hl),CVRUN
        ld hl,pr_g                      ; time for an interrupt
        ld bc,CVGLUE
        ldir
1:      ld (cvgo),de
        ld a,0xC3                       ; (if it was the last)
        ld (de),a
        inc de
        ld hl,cvdrawn
        ld a,l
        ld (de),a
        inc de
        ld a,h
        ld (de),a
        ret
pr_0:   pop hl
        ld a,h
        or b
        ld h,a
        ld a,l
pr_2    equ $+1
        or 0
        ld l,a
pr_3    equ $+1
        set 7,(hl)
pr_4    equ $+1
        xor 0
        ld l,a
        ld a,h
        xor c
        ld h,a
pr_5    equ $+1
        set 3,(hl)
        assert $-pr_0 == CVDOT
pr_g:   ld (cvsv),sp
        ld sp,(cvst)
        ei
        nop
        di
        ld sp,(cvsv)
        assert $-pr_g == CVGLUE
cvgo    defw CVDRAW
cvcol   defw CVCOLS
cvleft  defw CVDOTS
cvrun_  defb CVRUN
cvsum   defw 0
cvto_   defw 0
cvto    ds CVAPART*2
cvword:
        include "curveword.inc"
        endmodule
