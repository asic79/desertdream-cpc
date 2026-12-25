; Part 2's eleventh scene, the white cog (cog.py has the list of what to draw, and when to show it).  Mode 0, the medal's window.
; Four pictures are in a screen at a time, a bit plane each: they are drawn one after another, only their edges, exclusive-or, and then filled
; all at once, from the left.  Showing one of them is a matter of inks and R12 only: the interrupt does it in its time, whatever is being drawn.
; The corners: 24 on each of two circles, seen in space; from the first two of a circle the others follow with shifts and additions.
; The ROMs are off while it draws: the interrupt enters by the RAM's own 0x38, in the gap of the first screen.
        include "plus.inc"
        include "tunsym.inc"
        include "medsym.inc"
        include "cog.inc"
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7
CGNONE  equ 0x8C                        ; mode 0: no ROM,
CGUP    equ 0x84                        ; the upper one,
CGLO    equ 0x88                        ; the lower one
CGBOTH  equ 0x80
CGROW   equ 0x8800                      ; the 28 rows' addresses
CGREC   equ 0x8900                      ; a record
CGV     equ 0x9B00                      ; corners: x (8 bits behind the point), line, -
CGC     equ 0x9C00                      ; what a byte leaves to the next one
CGM     equ 0x9D00                      ; by the x: the bits to change; a page for each of 7 sets of pens
        org 0x9000
cgrun:  ld hl,CGC                       ; tables
1:      ld a,l
        and 0x55
        ld c,a
        add a,a
        or c
        ld (hl),a
        inc l
        jr nz,1B
        ld de,cgsets
        ld h,CGM/256
2:      ld a,(de)
        inc de
        ld b,a
        and 0x55
        ld c,a
3:      ld a,l
        cp 144
        ld a,0
        jr nc,4F
        bit 0,l
        ld a,b
        jr z,4F
        ld a,c
4:      ld (hl),a
        inc l
        jr nz,3B
        inc h
        ld a,h
        cp CGM/256+7
        jr nz,2B
        ld hl,0xC000
        ld (cgjob),hl
        ld hl,CGSCHED
        ld (cgev),hl
        ld hl,0x1234
        ld (cgseed),hl
        di
        ld a,0xC3
        ld (0x38),a                     ; (the RAM under the ROM)
        ld hl,cgirq
        ld (0x39),hl
        ld (irqv),hl
        ei
; ---- one screen
cgnext: ld a,CGUP
        call cgrom
        ld hl,(cgjob)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (cgfree),de
        ld a,d
        inc a
        jr nz,1F
        ld de,CGEND                     ; that was the last one
        ld (cgfree),de
        call cgwait
        jp cgaway
1:      ld a,(hl)
        inc hl
        ld (cgscr),a
        ld a,(hl)
        inc hl
        ld (cgnoise),a
        push hl
        call cgwait                     ; until it is not seen any more
        ld a,(cgscr)                    ; its rows
        ld h,a
        ld l,0
        or a
        jr nz,2F
        ld l,CGSHIFT
2:      ex de,hl
        ld hl,CGROW
        ld b,28
3:      ld (hl),e
        inc l
        ld (hl),d
        inc l
        ld a,e
        add a,72
        ld e,a
        jr nc,4F
        inc d
4:      djnz 3B
        ld a,(cgscr)                    ; the first one's last row is the next line's beginning, but for 16 bytes
        or a
        jr nz,5F
        dec l
        ld a,(hl)
        sub 8
        ld (hl),a
5:      pop hl
6:      ld a,(hl)                       ; empty what was there
        inc hl
        inc a
        jr z,7F
        call cgbox
        push hl
        call cgclear
        pop hl
        jr 6B
7:      ld a,(hl)                       ; the pictures' edges
        inc hl
        cp 0xFF
        jr z,9F
        add a,CGM/256
        ld (cgpen+1),a
        ld a,(hl)
        inc hl
        or a
        jr nz,8F
        ld de,CGREC
        ld bc,16
        ldir
        push hl
        ld a,CGNONE
        call cgrom
        call cgflat
        ld a,48
        jr 10F
8:      ld b,a                          ; a list
        push af
        ld de,CGV
11:     ld c,0xFF
        ldi
        ldi
        ldi
        inc e
        djnz 11B
        pop af
        push hl
        push af
        ld a,CGNONE
        call cgrom
        pop af
10:     call cgedges
        ld a,CGUP
        call cgrom
        call cgkeys
        pop hl
        jr 7B
9:      ld a,(hl)                       ; fill
        inc hl
        inc a
        jr z,12F
        call cgbox
        push hl
        ld a,CGNONE
        call cgrom
        call cgfill
        ld a,CGUP
        call cgrom
        pop hl
        jr 9B
12:     ld (cgjob),hl
        jp cgnext

cgrom:  ld (garom),a
        ld b,0x7F
        out (c),a
        ret
; (HL): rows, left, bytes; A = the first row + 1
cgbox:  dec a
        add a,a
        ld (cgbrow),a
        ld a,(hl)
        inc hl
        ld (cgbrows),a
        ld a,(hl)
        inc hl
        ld (cgbleft),a
        ld a,(hl)
        inc hl
        ld (cgbwide),a
        ret
; HL = where the box's next row begins
cgbnext: ld hl,(cgbrow)
        ld h,CGROW/256
        ld e,(hl)
        inc l
        ld d,(hl)
        inc l
        ld a,l
        ld (cgbrow),a
        ld hl,(cgbleft)
        ld h,0
        add hl,de
        ld a,h
        inc a
        ret nz
        ld a,h                          ; (the first screen's last row, before the 16th byte)
        add a,8
        ld h,a
        ret
; empty, or with two pens' worth of anything
cgclear: ld a,(cgbwide)
        srl a
        neg
        ld e,a
        ld d,0xFF
        ld ix,cgpushe
        add ix,de
        ld (cgclsp+1),sp
1:      call cgbnext
        ld a,(cgbwide)
        ld e,a
        ld d,0
        add hl,de
        ld c,8
2:      ld de,0
        ld a,(cgnoise)
        or a
        jr z,3F
        push hl
        ld hl,(cgseed)
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,0x3A35
        add hl,de
        ld (cgseed),hl
        ld a,h
        and 0x03
        ld d,a
        ld a,l
        and 0x03
        ld e,a
        pop hl
3:      di
        ld sp,hl
        jp (ix)
        dup 36
        push de
        edup
cgpushe:
cgclsp: ld sp,0
        ei
        ld a,h
        add a,8
        ld h,a
        dec c
        jr nz,2B
        ld hl,cgbrows
        dec (hl)
        jr nz,1B
        ret
; from the left: each change goes on to the right
cgfill: ld a,(cgbwide)
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ex de,hl
        ld hl,cgfe1
        or a
        sbc hl,de
        push hl
        pop ix
        ld hl,cgfe2
        or a
        sbc hl,de
        push hl
        pop iy
1:      call cgbnext
        ex de,hl
        ld c,e
        ld a,d
        ld (cgfd+1),a
        ld hl,(cgbwide)
        ld a,l
        dec a
        add a,e                         ; a row across a page's end
        sbc a,a
        ld (cgfover+1),a
        ld b,8
2:      ld hl,CGC
        ld a,(cgbleft)
        cp 16
        call z,cgfleft
cgfover: ld a,0
        or a
        jr nz,3F
        jp (ix)
3:      jp (iy)
        dup 72
        ld a,(de)
        xor (hl)
        ld (de),a
        ld l,a
        inc e
        edup
cgfe1:  jp cgfd
        dup 72
        ld a,(de)
        xor (hl)
        ld (de),a
        ld l,a
        inc de
        edup
cgfe2:
cgfd:   ld a,0
        add a,8
        ld (cgfd+1),a
        ld d,a
        ld e,c
        dec b
        jp nz,2B
        ld hl,cgbrows
        dec (hl)
        jp nz,1B
        ret
; the first screen's last row goes on at its 16th byte: what the one before leaves
cgfleft: ld a,(cgscr)
        or a
        ret nz
        ld a,(cgbrow)
        cp 56
        ret nz
        push de
        ld a,d
        add a,7
        ld d,a
        ld a,e
        dec a
        ld e,a                          ; (0 - 1: the line before's end, 0x7FF)
        ld a,(de)
        ld l,a
        pop de
        ret

; the corners of the two circles: CGREC has the first two of each: x, x, y, y, of the outer, of the inner one
cgflat: ld hl,CGREC
        ld a,0
        call cgring
        ld a,4
cgring: push af
        exx
        ld h,CGV/256
        ld l,a
        ld bc,71*256                    ; the middle
        exx
        ld iy,cgstx
        call cgseq
        pop af
        exx
        ld h,CGV/256
        add a,2
        ld l,a
        ld bc,112*256+128
        exx
        ld iy,cgsty
cgseq:  ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push de
        ld d,b
        ld e,c
        call cgst
        pop de
        call cgst
        ld a,10
1:      ex af,af'
        ld h,d                          ; twice this one less the one before, less 1/16, 1/256, 1/512 of it
        ld l,e
        add hl,hl
        or a
        sbc hl,bc
        ld b,d
        ld c,e
        dup 4
        sra d
        rr e
        edup
        or a
        sbc hl,de
        ld e,b
        ld a,b
        add a,a
        sbc a,a
        ld d,a
        scf
        sbc hl,de
        sra d
        rr e
        or a
        sbc hl,de
        ex de,hl
        call cgst
        ex af,af'
        dec a
        jr nz,1B
        pop hl
        ret
cgst:   push de                         ; DE, and half a turn on - DE
        exx
        pop de
        jp (iy)
cgstx:  ld a,c
        add a,e
        ld (hl),a
        inc l
        ld a,b
        adc a,d
        ld (hl),a
        ld a,l
        add a,95
        ld l,a
        ld a,c
        sub e
        ld (hl),a
        inc l
        ld a,b
        sbc a,d
        ld (hl),a
        ld a,l
        sub 89
        ld l,a
        exx
        ret
cgsty:  ld a,c
        add a,e
        ld a,b
        adc a,d
        ld (hl),a
        ld a,l
        add a,96
        ld l,a
        ld a,c
        sub e
        ld a,b
        sbc a,d
        ld (hl),a
        ld a,l
        sub 88
        ld l,a
        exx
        ret

; A corners: the edges between them.  At each line of an edge all from its point on to the right changes
cgedges: ld ixh,a
        add a,a
        add a,a
        ld l,a                          ; the first one again, behind the last
        ld h,CGV/256
        ld d,h
        ld e,l
        ld l,0
        ldi
        ldi
        ldi
        ld l,0
cgedge: ld e,(hl)
        inc l
        ld d,(hl)
        inc l
        ld c,(hl)
        inc l
        inc l
        push hl
        inc l
        inc l
        ld a,(hl)
        sub c
        jp z,cgskip
        jr nc,1F
        neg                             ; upwards: from the other end
        ld b,a
        ld c,(hl)
        dec l
        ld a,(hl)
        dec l
        ld l,(hl)
        ld h,a
        jr 2F
1:      ld b,a
        dec l
        ld a,(hl)
        dec l
        ld l,(hl)
        ld h,a
        ex de,hl
2:      push hl                         ; HL, C = its upper end; DE = the lower one's x; B = lines
        push bc
        ex de,hl
        or a
        sbc hl,de
        sbc a,a
        ld c,a
        jr z,3F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
3:      ld a,h                          ; HL / B
        cp b
        ld h,0
        jr c,4F
        ld h,a
        xor a
        dup 8
        sla h
        rla
        cp b
        jr c,$+4
        sub b
        inc h
        edup
4:
        dup 8
        sla l
        rla
        jr c,$+5
        cp b
        jr c,$+4
        sub b
        inc l
        edup
        bit 0,c
        jr z,5F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
5:      ld b,h
        ld c,l
        pop de                          ; D = lines, E = the first
        ld a,d
        ex af,af'
        ld a,e
        rrca
        rrca
        and 0x3E
        exx
        ld l,a
        ld h,CGROW/256
        ld e,(hl)
        inc l
        ld d,(hl)
        inc l
        ld c,l
        ex af,af'
        ld b,a
        exx
        ld a,e
        and 7
        add a,a
        ld e,a
        ld d,0
        ld hl,cgpieces
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (cgjp+1),hl
        pop hl
        ld de,128
        add hl,de
cgpen:  ld d,0
cgjp:   jp 0
        macro CGLINE k
        ld a,h
        srl a
        ld e,h
        exx
        ld l,a
        ld h,k*8
        add hl,de
        exx
        ld a,(de)
        exx
        xor (hl)
        ld (hl),a
        dec b
        jp z,cgdone
        exx
        add hl,bc
        endm
cgp0:   CGLINE 0
cgp1:   CGLINE 1
cgp2:   CGLINE 2
cgp3:   CGLINE 3
cgp4:   CGLINE 4
cgp5:   CGLINE 5
cgp6:   CGLINE 6
cgp7:   CGLINE 7
        exx
        ld l,c
        ld h,CGROW/256
        ld e,(hl)
        inc l
        ld d,(hl)
        inc l
        ld c,l
        exx
        jp cgp0
cgdone: exx
cgskip: pop hl
        dec ixh
        jp nz,cgedge
        ret
cgpieces: defw cgp0,cgp1,cgp2,cgp3,cgp4,cgp5,cgp6,cgp7
cgsets: defb 0xC0,0x0C,0x30,0x03,0xCC,0xFC,0xFF     ; the pens' bits in both pixels: 1, 2, 4, 8, 3, 7, 15

; until the tick (cgfree)
cgwait: call cgkeys
        ld hl,(tick)
        ld de,(cgfree)
        or a
        sbc hl,de
        jr c,cgwait
        ret
cgkeys: ld hl,pad_new
        ld a,(hl)
        or a
        ret z
        ld (hl),0
        rrca
        jr c,1F
        rrca
        ret nc
cgaway: ld a,(tick)                     ; the ball; just behind an interrupt
        ld l,a
3:      ld a,(tick)
        cp l
        jr z,3B
        di
        ld sp,0xBFFE
        ld a,CGBOTH                     ; (the routines are in the lower ROM)
        call cgrom
        ld a,P_ASIC
        call rm_set
        call dark
        ld a,P_RAM
        call rm_set
        jp balls
1:      call cgstop
        jp mdback
cgstop: pop hl                          ; the medal's interrupt again, both ROMs, the stack from its top
        ld sp,0xBFFE
        push hl
        di
        ld a,CGBOTH
        call cgrom
        ld hl,mdirq
        ld (irqv),hl
        ei
        ret

; ---- line 226: the next frame's picture, the tune
cgirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+CGBOTH
        out (c),c
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(garom)
        push af
        ld a,CGBOTH
        ld (garom),a
        ld hl,(tick)
        inc hl
        push hl
        ld de,CGBEGIN
        or a
        sbc hl,de
        call c,mdink                    ; (still the medal)
        pop bc
        ld hl,CGBURST-1
        or a
        sbc hl,bc
        push bc
        push af
        call nc,cgshow
        call tune
        ld a,(tick)
        rrca
        call c,pad
        pop af
        pop bc
        jr nc,3F
        push bc                         ; the border has a colour: it changes when the beam is below the picture
        ld bc,0xF500+80
1:      in a,(c)
        rra
        jr c,2F
        dec c
        jr nz,1B
2:      pop bc
        call cgshow
3:      ld a,(rompage)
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
; what is due at the tick BC
cgshow: ld hl,(cgev)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ex de,hl
        scf
        sbc hl,bc                       ; its time - 1 - now
        ret nc
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push bc
        ld bc,0xBC0C
        out (c),c
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld bc,0xBC0D
        out (c),c
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld (cgev),hl
        ex de,hl
        ld de,ASIC_PAL
        ld bc,34
        ldir                            ; (the border's ink follows the pens')
        pop bc
        jr cgshow
cgjob:  defw 0
cgev:   defw 0
cgfree: defw 0
cgseed: defw 0
cgscr:  defb 0
cgnoise: defb 0
cgbrow: defb 0
cgbrows: defb 0
cgbleft: defb 0
cgbwide: defb 0
        assert $ <= 0x9000+CGLEN
        ds 0x9000+CGLEN-$
