; Part 2's eighth scene: the wire tunnel (tunnel.py), all live: the rings' places, the perspective, the lines.
; Nothing turns, so a ring is a size and a middle: one division, two multiplications.  A line begins at its far end, which is on the
; screen, and ends at the near one or at the screen's edge: the number of its pixels is worked out before, nothing is clipped.
; The lines are drawn by code that knows by its own place the pixel's column in the byte and its line in the character
; (tunnel.py's `table`, in the RAM under the lower ROM); it pushes the address of what it sets, and that list wipes the buffer.
; Screens: 0x4000 and 0xC000, 72 bytes x 224 lines, the window TNTOP lines down as the cube's: the CRTC begins with the memory's end,
; three rows that are not to be seen, so the pens are black there and an interrupt colours them before the first line.
        include "plus.inc"
        include "tunsym.inc"
        include "tunnel.inc"
VARS    equ 0x8E00
TNVARS  equ 0x9514                      ; behind the rings
TNLOWE  equ 0x8900                      ; three pieces of code: 0x8000 to here,
TNHIGH  equ 0x9590
TNHIGHE equ 0x9C00
TNUNDER equ 0x2800
TNUNDERE equ 0x3100
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7
TNNOROM equ 0x8D                        ; mode 1, both ROMs off
TNLO    equ 0x9000                      ; the lines' addresses, low, high
TNPLACE equ 0x9200                      ; the rings' middles, x, y: 1024 = half the width
TNRING  equ 0x9500                      ; from near to far, downwards, TNSIZE bytes each: x - h, + h, - s, + s, the same for y, the pen, 1: it has bars
TNSIZE  equ 18
TNLIST0 equ 0xBC00                      ; the lists, downwards
TNLIST1 equ 0xA400
TNFRAME equ 250                         ; the interrupts' lines
        ifndef TNPENS
TNPENS  equ 22
        endif
        org 0x8000
        jp tunnel
tnendf: push hl                         ; a line's end: the flat ones' last byte,
tnends: jp (iy)                         ; the steep ones'
        assert tnendf == TNENDF && tnends == TNENDS

tunnel: di
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld a,TNFRAME
        ld (ASIC_PRI),a
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,GA_MODE1_LO
        ld (garom),a
        call rm_set
        ld hl,tnvars
        ld de,tnvars+1
        ld bc,tnvend-tnvars-1
        ld (hl),0
        ldir
        ld a,0xC3                       ; the RAM's own way to the interrupt
        ld (0x38),a
        ld hl,tnirq
        ld (0x39),hl
        ld (irqv),hl
        ei
        ld hl,0x8000                    ; both buffers empty
        call tnwipe
        ld hl,0
        call tnwipe
        ld hl,0x4000                    ; the lines
        ld de,TNLO
1:      ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        dec d
        add a,8
        ld h,a
        jp p,2F
        ld bc,0xC000+72
        add hl,bc
2:      inc e
        ld a,e
        cp 224
        jr nz,1B
        di                              ; the lower ROM off: the way and the lines' code are under it
        ld a,TNNOROM
        ld (garom),a
        ld bc,0x7F00+TNNOROM
        out (c),c
        ei
        ld hl,TNPLACE                   ; the rings: at 0 up to the first, then a step further each
        ld de,TNPLACE+1
        ld bc,(TNFIRST+1)*4-1
        ld (hl),0
        ldir
        ex de,hl                        ; HL: the next one
        ld de,tnpath
        ld b,TNLAST+8-TNFIRST-1
3:      push bc
        ld a,TNLAST+8-TNFIRST-1-TNSTEPS
        cp b
        call tnnext
        call tnnext
        pop bc
        djnz 3B
        ld hl,-100                      ; the camera, step -1
        ld (tncx),hl
        ld hl,-19460
        ld (tncy),hl
        ld hl,-1
        ld (tnn),hl
        ld a,21
        ld (tnz0),a
        ld hl,TNLIST0
        ld (tnlow),hl
        ld hl,TNLIST1
        ld (tnlow+2),hl
        ld hl,tncrtc
4:      ld a,(hl)
        inc hl
        ld bc,0xBC00
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld a,(hl)
        inc a
        jr nz,4B
        ld a,1
        ld (tnlive),a

; ---- a picture
; A picture a step, a step is two ticks.  What needs no buffer, the rings' places, is worked out before the last picture is seen: so the time left
; over by one picture helps the next one
tnloop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jr c,tnback
        rrca
        jr c,tnaway
        ld hl,(tnn)                     ; the next step's tick
        inc hl
        add hl,hl
        ld de,TNZERO
        add hl,de
        ld de,(tick)                    ; two ticks late or more: one step further
        or a
        sbc hl,de
        add hl,de
        jr nc,1F
        dec de
        sbc hl,de                       ; (carry was set: - 1)
        add hl,de
        jr nc,1F
        call tnstep
        jr tnloop
1:      ld de,TNEND
        or a
        sbc hl,de
        jr nc,tnaway
        add hl,de
        push hl
        call tnstep
        call tnrings
2:      ld a,(tnready)                  ; wait until the last one is seen: then the other buffer is free
        or a
        jr z,3F
        ld hl,(tnidle)                  ; (tests: 22 us each)
        inc hl
        ld (tnidle),hl
        jr 2B
3:      pop hl
        ld (tnt),hl
        call tnerase
        call tndraw
        ld a,1
        ld (tnready),a
        ld hl,tnmade
        inc (hl)
        jr tnloop
tnaway: call tnleave
        jp discs
tnback: call tnleave
        call boquiet
        ld a,3
        call tosect
        jp zooms
tnleave: ld a,GA_MODE1_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        di
        ld a,P_ASIC
        call rm_set
        call dark
        ld a,TNFRAME
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        xor a
        ld (tnlive),a
        ld (tntop),a
        ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00
        out (c),c
        ei
        ret
tncrtc: defb 1,36, 6,28+TNTOP/8, 13,256-TNTOP/8*36, 12,0x33, 0xFF

; the 16 K below HL.  With SP at 0x4000 no interrupt may come, it has the ASIC there: only between two pieces
tnwipe: ld (tnsp),sp
        ld de,0
        ld b,0                          ; 256 x 64 bytes
1:      di
        ld sp,hl
        dup 32
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(tnsp)
        ei
        djnz 1B
        ret
; a ring's place: 4 bytes back + 8 x the step at DE; Z or not yet carry: there are steps
tnnext: push af
        dec hl
        dec hl
        dec hl
        ld b,(hl)
        dec hl
        ld c,(hl)                       ; the last one's
        inc hl
        inc hl
        inc hl
        inc hl
        jr nc,1F                        ; (A >= B: the steps are over)
        ld a,(de)
        inc de
        push hl
        ld l,a
        rla
        sbc a,a
        ld h,a
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,bc
        ld b,h
        ld c,l
        pop hl
1:      ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        pop af
        ret

; ---- a step on
tnstep: ld hl,(tnn)
        inc hl
        ld (tnn),hl
        ld hl,tnz0                      ; the distance of the first ring before the eye, 1 to TNAPART
        ld a,(hl)
        sub TNSPEED
        jr z,1F
        jr nc,2F
1:      add a,TNAPART
        ld (hl),a
        inc hl
        inc (hl)
        dec hl
2:      ld (hl),a
        inc hl
        ld a,(hl)                       ; the camera goes to the next but one
        inc a
        cp TNFIRST
        jr nc,3F
        ld a,TNFIRST
3:      call tnwhere
        ld bc,tncx
        call tneighth
        push hl
        ld hl,(tnn)
        ld de,-TNSINK
        add hl,de
        pop hl
        jr nc,tneighth
        ld hl,(tncy)
        ld de,82
        add hl,de
        ld (tncy),hl
        ret
; the word at BC an eighth of the way to that at HL; both a word on
tneighth: ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld a,(bc)
        ld l,a
        inc bc
        ld a,(bc)
        ld h,a
        ex de,hl
        or a
        sbc hl,de
        dup 3
        sra h
        rr l
        edup
        add hl,de
        ld a,h
        ld (bc),a
        dec bc
        ld a,l
        ld (bc),a
        inc bc
        inc bc
        pop hl
        ret
; A = a ring -> HL = its place
tnwhere: ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,TNPLACE
        add hl,de
        ret

; ---- the rings before the eye
tnrings: ld a,(tnz0)
        ld l,a
        ld h,0
        ld a,(tnfront)
        ld de,TNAPART
        jr 2F
1:      add hl,de
        inc a
2:      cp TNFIRST
        jr c,1B
        ld (tnfst),a                    ; the pens are counted from here,
        ld b,a
        add a,TNRINGS                   ; the last one is so many further
        cp TNLAST+1
        jr c,3F
        ld a,TNLAST
3:      ld (tnlst),a
        ld a,h                          ; too near: the next
        or a
        jr nz,4F
        ld a,l
        cp TNNEAR+1
        jr nc,4F
        add hl,de
        inc b
4:      ld (tnz),hl
        ld a,b
        ld (tni),a
        ld a,1
        ld (tnfrom),a
        ld ix,TNRING
        ld a,b
        cp TNFIRST+1
        jr c,5F
        cp TNLAST+1
        call c,tnclose
5:      ld ix,TNRING-TNSIZE
        xor a
        ld (tnto),a
6:      ld a,(tni)
        ld hl,tnlst
        cp (hl)
        jr z,7F
        ret nc
7:      call tnwhere
        ld de,(tncx)
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld h,b
        ld l,c
        or a
        sbc hl,de
        ld (tndx),hl
        pop hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld de,(tncy)
        or a
        sbc hl,de
        ld (tndy),hl
        ld a,(tni)
        call tnpen
        ld a,(tnlst)                    ; the last one has no bars
        ld hl,tni
        sub (hl)
        jr z,8F
        ld a,1
8:      ld (ix+17),a
        inc (hl)
        ld hl,(tnz)
        call tnproj
        ld hl,(tnz)
        ld de,TNAPART
        add hl,de
        ld (tnz),hl
        ld de,-TNSIZE
        add ix,de
        ld hl,tnto
        inc (hl)
        jr 6B
; A = a ring: its pen
tnpen:  ld hl,tnfst
        sub (hl)
        jr nc,1F
        xor a
1:      ld c,2
        cp 2
        jr c,2F
        dec c
        cp 4
        jr c,2F
        ld c,3
2:      ld (ix+16),c
        ret
; the place where the near plane cuts the lines from ring (tni) to the one before
tnclose: ld a,(tnz)                     ; the part of the way, 256 = all: x 41 / 8
        sub TNNEAR
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        dup 3
        srl h
        rr l
        edup
        ld a,h
        or a
        jr z,1F
        ld l,255
1:      ld a,l
        ld (tnq),a
        ld a,(tni)
        call tnwhere
        ld de,tnpath-2*TNFIRST-2        ; the step to this ring
        push hl
        ld a,(tni)
        ld l,a
        ld h,0
        add hl,hl
        add hl,de
        ex de,hl
        pop hl
        ld bc,(tncx)
        call tnpart
        ld (tndx),bc
        ld bc,(tncy)
        call tnpart
        ld (tndy),bc
        xor a
        ld (tnfrom),a
        ld (ix+17),a
        ld a,(tni)
        dec a
        call tnpen
        ld a,TNSCALE/TNNEAR
        jp tnsized
; BC = the word at HL - BC - (the byte at DE) x (tnq) / 32; both on
tnpart: ld a,(hl)
        sub c
        ld c,a
        inc hl
        ld a,(hl)
        sbc a,b
        ld b,a
        inc hl
        push hl
        ld a,(de)
        inc de
        push de
        ld d,a
        or a
        jp p,1F
        neg
1:      ld e,a
        ld a,d
        ld d,0
        push af
        ld a,(tnq)
        ld hl,0
        dup 8
        add hl,hl
        add a,a
        jr nc,$+3
        add hl,de
        edup
        dup 5
        srl h
        rr l
        edup
        ex de,hl                        ; DE: the part, without the sign
        ld h,b
        ld l,c
        pop af
        or a
        jp m,2F
        sbc hl,de
        jr 3F
2:      add hl,de
3:      ld b,h
        ld c,l
        pop de
        pop hl
        ret

; HL = the distance, (tndx), (tndy) = from the camera -> IX: the eight coordinates
tnproj: ld a,h                          ; the size: TNSCALE / HL
        or a
        ld bc,0x0800
        jr nz,1F
        ld d,l
        ld e,a
        srl d
        rr e
        jr 2F
1:      ld b,5
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
2:      ld hl,TNSCALE
3:      or a
        sbc hl,de
        jr nc,4F
        add hl,de
4:      ccf
        rl c
        srl d
        rr e
        djnz 3B
        ld a,c
; A = the size, at least 2
tnsized: ld (ps_1+1),a
        ld hl,tnmul1-TNMULST            ; the multiplication begins behind the size's first bit
        ld de,TNMULST
1:      add hl,de
        add a,a
        jr nc,1B
        ld (tm_b+1),a
        ld (tm_j+1),hl
        ld hl,(tndy)
        call tnmul
        ld de,112
        add hl,de
        push hl
        ld hl,(tndx)
        call tnmul
        ld de,144
        add hl,de
        ex de,hl                        ; DE = the middle's x
        pop hl                          ; HL = its y
ps_1:   ld bc,0                         ; (the size's byte is here)
        ld b,0
        ld (tnsp),sp
        ld a,ixl                        ; an interrupt writes below: the next ring's place, that is not there yet
        add a,16
        ld (ps_2+1),a
        ld a,ixh
        adc a,0
        ld (ps_2+2),a
ps_2:   ld sp,0
        add hl,bc                       ; y + s, - s, + h, - h
        push hl
        or a
        sbc hl,bc
        or a                            ; (below 0: a borrow)
        sbc hl,bc
        push hl
        add hl,bc
        srl c
        add hl,bc
        push hl
        or a
        sbc hl,bc
        or a                            ; (below 0: a borrow)
        sbc hl,bc
        push hl
        ex de,hl                        ; the same for x: s once more
        ld a,(ps_1+1)
        ld c,a
        add hl,bc
        push hl
        or a
        sbc hl,bc
        or a                            ; (below 0: a borrow)
        sbc hl,bc
        push hl
        add hl,bc
        srl c
        add hl,bc
        push hl
        or a
        sbc hl,bc
        or a                            ; (below 0: a borrow)
        sbc hl,bc
        push hl
        ld sp,(tnsp)
        ret
; HL x the size / 1024
tnmul:  ld a,h
        ld (tm_s+1),a
        or a
        jp p,1F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
1:      ld d,h
        ld e,l
        xor a
tm_b:   ld c,0
tm_j:   jp 0
tnmul1:
i_=0
        dup 7
        if i_ == 1
tnmul2:
        endif
        add hl,hl
        adc a,a
        sla c
        jr nc,$+5
        add hl,de
        adc a,0
i_=i_+1
        edup
TNMULST equ tnmul2-tnmul1
        ld de,512
        add hl,de
        adc a,0
        ld l,h
        ld h,a
        srl h
        rr l
        srl h
        rr l
tm_s:   ld a,0
        or a
        ret p
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ret

; ---- the buffer's old lines away
tnerase: ld de,TNLIST0
        ld hl,tnlow
        ld a,(tnk)
        or a
        jr z,1F
        ld de,TNLIST1
        inc hl
        inc hl
1:      ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex de,hl
        or a
        sbc hl,de
        ret z
        srl h                           ; the entries: singly up to a multiple of 8
        rr l
        ld a,l
        and 7
        ld b,a
        dup 3
        srl h
        rr l
        edup
        ld c,l
        ex de,hl
        ld (tnsp),sp
        ld sp,hl
        ld e,0
        or a
        jr z,3F
2:      pop hl
        ld (hl),e
        djnz 2B
3:      ld b,c
        inc b
        dec b
        jr z,5F
4:      dup 8
        pop hl
        ld (hl),e
        edup
        dec b
        jp nz,4B
5:      ld sp,(tnsp)
        ret

; ---- the new ones.  From here on SP is the list: what a line or a bar pushes stays; calls in between work as ever.  A line or a bar
; goes back by IY
tndraw: ld hl,TNLIST0
        ld a,(tnk)
        or a
        jr z,1F
        ld hl,TNLIST1
        ld a,0x80
1:      ld (ac_b+1),a
        ld (up_b+1),a
        ld (tnyb0+1),a
        ld (tnyb1+1),a
        ld (tnyb2+1),a
        ld (tnyb3+1),a
        ld a,(tnto)
        or a
        jp z,tnlisted
        ld (tnsp),sp
        ld sp,hl
        ld ix,TNRING-TNSIZE             ; the bars
        ld (tnleft),a
2:      ld a,(ix+17)
        or a
        jp nz,tnbars
tnbarred: ld bc,-TNSIZE
        add ix,bc
        ld hl,tnleft
        dec (hl)
        jr nz,2B
        ld a,(tnfrom)                   ; from ring to ring
        ld c,a
        ld a,(tnto)
        sub c
        jr z,4F
        ld (tnleft),a
        ld hl,tnsegs
        ld b,0
        add hl,bc
        add hl,bc
3:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (tnsegp),hl
        ex de,hl
        jp (hl)                         ; what the lines share, then tnlines
tnseged: ld hl,tnleft
        dec (hl)
        ld hl,(tnsegp)
        jr nz,3B
4:      ld hl,0
        add hl,sp
        ld sp,(tnsp)
tnlisted: ld a,(tnk)
        or a
        jr nz,5F
        ld (tnlow),hl
        ret
5:      ld (tnlow+2),hl
        ret

; What is the same for two of the eight lines from ring j_ + 1, the farther, to ring j_, is worked out once: for the four x
; (TNX: how far, how far it may go at most, the byte, the column's part of the entry, 1 = the far end is not on the screen) and the four y
; (TNY: the same with the line's address and the step to the next)
        macro TNSHARE at_,to_
        ld hl,(TNRING-TNSIZE*(j_+1)+at_)
        ld de,(TNRING-TNSIZE*j_+at_)
        call to_
        endm
        macro TNSEG
        ld a,(TNRING-TNSIZE*j_+16)
        add a,TNENTRY-1
        ld (tnpg),a
        add a,2
        ld (tnpg+1),a
        add a,2
        ld (tnpg+2),a
        add a,2
        ld (tnpg+3),a
        TNSHARE 0,tnx0
        TNSHARE 2,tnx1
        TNSHARE 4,tnx2
        TNSHARE 6,tnx3
        TNSHARE 8,tny0
        TNSHARE 10,tny1
        TNSHARE 12,tny2
        TNSHARE 14,tny3
        jp tnlines
        endm
j_=0
tnseg0: TNSEG
j_=1
tnseg1: TNSEG
j_=2
tnseg2: TNSEG
j_=3
tnseg3: TNSEG
j_=4
tnseg4: TNSEG
j_=5
tnseg5: TNSEG
tnsegs: defw tnseg0,tnseg1,tnseg2,tnseg3,tnseg4,tnseg5

; the line's code: D = the steps, L = the larger, E = the smaller distance, C's bit odd_ = it begins at an odd place.  HL -> the rest
        macro TNGO odd_,flat_,k_,row_,byte_,addr_
        ld a,c                          ; the pixels to set: every second one
        rra
        rra
        if !flat_
        rra
        rra
        endif
        ccf
        ld a,d
        adc a,1
        rra
        ld b,a
        inc b
        dec b
        jp z,.next
        ld a,l
        ld ixh,a
        srl a                           ; the error
        bit odd_,c
        jr z,.e1
        sub e
        jr nc,.e1
        xor a
.e1:    ex af,af'
        ld a,e                          ; twice the smaller: less than the larger?
        add a,a
        jr c,.e2
        cp l
        jr nc,.e2
        ld c,a
        ld a,(tnpg+flat_)
        jr .e3
.e2:    sub l
        ld c,a
        ld a,(tnpg+2+flat_)
.e3:    ld h,a
        ld a,(k_)
        ld l,a
        ld a,(row_)
        or l
        ld l,a
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        push hl
        ld hl,(addr_)
        ld a,(byte_)
        add a,l
        ld l,a
        jr nc,.e4
        inc h
.e4:
        endm
        macro TNLINE x_,y_
        ld a,(x_+TX_K)
        ld b,a
        ld a,(y_+TY_R)
        or b
        ld c,a
        rra
        jp c,.next                      ; the far end is not on the screen: nothing
        ld iy,.next
        ld hl,(x_+TX_D)
        ld de,(y_+TY_D)
        ld b,0
        ld a,h
        or d
        call nz,tnhalve
        ld a,l
        cp e
        jp c,.steep
        or b                            ; ---- more across than down: L = the larger, E = the smaller, D = the steps
        ld d,a
        ld a,(x_+TX_L)
        cp d
        jr nc,.l1
        ld d,a
.l1:    ld a,(y_+TY_L)                  ; does it leave the screen up or down?
        ld h,a
        ld a,e
        or b
        cp h
        call nc,tncut
.f:     TNGO 1,1,x_+TX_K2,y_+TY_R,x_+TX_B2,y_+TY_A
        ld de,(y_+TY_S)
        ex af,af'
        ret                             ; there
.steep: ld a,e                          ; ---- more down than across
        ld e,l
        ld l,a
        or b
        ld d,a
        ld a,(y_+TY_L)
        cp d
        jr nc,.l3
        ld d,a
.l3:    ld a,(x_+TX_L)                  ; left or right?
        ld h,a
        ld a,e
        or b
        cp h
        call nc,tncut
.s:     TNGO 3,0,x_+TX_K,y_+TY_R2,x_+TX_B,y_+TY_A2
        ld de,(y_+TY_S)
        sla d
        ex af,af'
        ret
.next:
        endm
tnink:  push bc
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        xor a
        ld (tntop),a
        ld a,TNFRAME
        ld (ASIC_PRI),a
        ld b,TNWAIT                     ; until the line's picture is over
        djnz $
        ld hl,TNINK1
        ld (ASIC_PAL+2),hl
        ld hl,TNINK2
        ld (ASIC_PAL+4),hl
        ld hl,TNINK3
        ld (ASIC_PAL+6),hl
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop bc
        pop af
        ei
        ret

        assert TNPLACE+(TNLAST+8)*4+64 <= TNRING-6*TNSIZE && TNRING+TNSIZE <= TNVARS
        display "TNLOWE: ",/D,TNLOWE-$," left"
        assert $ <= TNLOWE
        ds TNLOWE-$
; ---- the second piece, behind the rings and the variables, below what the second list needs
        org TNHIGH
; HL = the far, DE = the near end's x
        macro TNXREC x_
        ld a,h
        or a
        jr nz,.far
.in:    ex de,hl
        sbc hl,de
        jp m,.left
        ld (x_+TX_D),hl
        ld a,31                         ; 287 - it, 255 at most
        sub e
        jr c,.l1
        inc d
        dec d
        jr nz,.l1
        ld a,255
.l1:     ld (x_+TX_L),a
        ld a,e
        and 3
        add a,a
        ld (x_+TX_K),a
        srl d
        ld a,e
        rra
        srl a
        ld (x_+TX_B),a
        ld c,a
        ld a,e                          ; the next even one to the right
        inc a
        and 2
        add a,a
        ld (x_+TX_K2),a
        ld a,e
        and 3
        cp 3
        ld a,c
        jr nz,.l4
        inc a
.l4:    ld (x_+TX_B2),a
        ret
.left:  xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ld (x_+TX_D),hl
        ld a,d
        or a
        ld a,e
        jr z,.l3
        ld a,255
.l3:     ld (x_+TX_L),a
        ld a,e
        and 3
        add a,a
        or 0x80
        ld (x_+TX_K),a
        and 0x84                        ; the next even one to the left: in the same byte
        ld (x_+TX_K2),a
        srl d
        ld a,e
        rra
        srl a
        ld (x_+TX_B),a
        ld (x_+TX_B2),a
        ret
.far:   dec a
        jr nz,.off
        ld a,l
        cp 32
        jr nc,.off
        or a
        jr .in
.off:   ld a,1
        ld (x_+TX_K),a
        ret
        endm
        macro TNYREC y_,base_
base_:  ld c,0                          ; (the buffer)
        ld a,h
        or a
        jr nz,.off
        ld a,l
        cp 224
        jr nc,.off
        ex de,hl
        or a
        sbc hl,de
        jp m,.up
        ld (y_+TY_D),hl
        ld a,223
        sub e
        ld (y_+TY_L),a
        ld a,0x08
        ld (y_+TY_S+1),a
        ld a,e
        and 7
        rlca
        rlca
        rlca
        ld (y_+TY_R),a
        ld b,e                          ; the next even one down
        inc b
        res 0,b
        ld a,b
        and 7
        rlca
        rlca
        rlca
.l1:    ld (y_+TY_R2),a
        ld h,TNLO/256
        ld l,e
        ld a,(hl)
        ld (y_+TY_A),a
        inc h
        ld a,(hl)
        or c
        ld (y_+TY_A+1),a
        ld l,b
        ld a,(hl)
        or c
        ld (y_+TY_A2+1),a
        dec h
        ld a,(hl)
        ld (y_+TY_A2),a
        ret
.up:    xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ld (y_+TY_D),hl
        ld a,e
        ld (y_+TY_L),a
        ld a,0xF8
        ld (y_+TY_S+1),a
        ld a,e
        and 7
        rlca
        rlca
        rlca
        or 0x40
        ld (y_+TY_R),a
        ld b,e                          ; up
        res 0,b
        and 0x70
        jr .l1
.off:   ld a,1
        ld (y_+TY_R),a
        ret
        endm
TX_D    equ 0
TX_L    equ 2
TX_K    equ 3
TX_B    equ 4
TX_K2   equ 5                           ; the same from the next even column on
TX_B2   equ 6
TY_D    equ 0
TY_L    equ 2
TY_R    equ 3
TY_A    equ 4
TY_S    equ 6
TY_R2   equ 8                           ; from the next even line on
TY_A2   equ 9
tnx0:   TNXREC TNX0
tnx1:   TNXREC TNX1
tnx2:   TNXREC TNX2
tnx3:   TNXREC TNX3
tny0:   TNYREC TNY0,tnyb0
tny1:   TNYREC TNY1,tnyb1
tny2:   TNYREC TNY2,tnyb2
tny3:   TNYREC TNY3,tnyb3

; the four bars of ring IX
tnbars: ld a,(ix+16)                    ; its pen: every second pixel of a byte; a pixel
        ld c,0xA0
        ld b,0x80
        dec a
        jr z,1F
        ld c,0x0A
        ld b,0x08
        dec a
        jr z,1F
        ld c,0xAA
        ld b,0x88
1:      ld a,c
        ld (ac_c+1),a
        ld a,b
        ld (up_c+1),a
        ld l,(ix+0)
        ld h,(ix+1)
        ld e,(ix+2)
        ld d,(ix+3)
        ld c,(ix+12)
        ld b,(ix+13)
        ld iy,$+7
        jp tnacross
        ld l,(ix+0)
        ld h,(ix+1)
        ld e,(ix+2)
        ld d,(ix+3)
        ld c,(ix+14)
        ld b,(ix+15)
        ld iy,$+7
        jp tnacross
        ld l,(ix+8)
        ld h,(ix+9)
        ld e,(ix+10)
        ld d,(ix+11)
        ld c,(ix+4)
        ld b,(ix+5)
        ld iy,$+7
        jp tnup
        ld l,(ix+8)
        ld h,(ix+9)
        ld e,(ix+10)
        ld d,(ix+11)
        ld c,(ix+6)
        ld b,(ix+7)
        ld iy,tnbarred
; from line HL to line DE in column BC
tnup:   ld a,b
        or a
        jr z,1F
        dec a
        jp nz,tnends
        ld a,c
        cp 32
        jp nc,tnends
1:      bit 7,d
        jp nz,tnends
        bit 7,h
        jr z,2F
        ld hl,0
2:      ld a,h
        or a
        jp nz,tnends
        ld a,l
        cp 224
        jp nc,tnends
        ld a,d
        or a
        jr nz,3F
        ld a,e
        cp 224
        jr c,4F
3:      ld e,223
4:      inc l                           ; the even ones
        res 0,l
        ld a,e
        sub l
        jp c,tnends
        srl a
        inc a
        ld d,a                          ; so many
        ld a,c                          ; the pixel
        and 3
        ld e,a
up_c:   ld a,0x80
        inc e
        jr 6F
5:      rrca
6:      dec e
        jr nz,5B
        ld (up_m+1),a
        srl b
        rr c
        srl c                           ; BC = the byte
        ld a,l
        ld h,TNLO/256
        ld e,(hl)
        inc h
        ld h,(hl)
        ld l,e
        add hl,bc
        ld c,a
        ld a,h
up_b:   or 0
        ld h,a
        ld a,c
        and 6
        ld b,d
        ld de,0x1000
up_m:   ld c,0
        jr z,up_q
        cp 4
        jr c,up_2
        jr z,up_4
        jp up_6
        macro TNUP
        ld a,(hl)
        or c
        ld (hl),a
        push hl
        dec b
        jp z,tnends
        add hl,de
        endm
        macro TNUPQ
        ld a,(hl)
        or c
        ld (hl),a
        push hl
        add hl,de
        endm
up_0:   TNUP
up_2:   TNUP
up_4:   TNUP
up_6:   ld a,(hl)
        or c
        ld (hl),a
        push hl
        dec b
        jp z,tnends
        ld de,72-0x3000
        add hl,de
        ld de,0x1000
up_q:   ld a,b                          ; from a character's first line: more than four?
        sub 5
        jr c,up_0
        inc a
        ld b,a
        TNUPQ
        TNUPQ
        TNUPQ
        ld a,(hl)
        or c
        ld (hl),a
        push hl
        ld de,72-0x3000
        add hl,de
        ld de,0x1000
        jp up_q

; from column HL to column DE in line BC
tnacross: ld a,b
        or a
        jp nz,tnends
        ld a,c
        cp 224
        jp nc,tnends
        bit 7,d
        jp nz,tnends
        bit 7,h
        jr z,1F
        ld hl,0
1:      ld a,h                          ; the left end is not behind the right edge
        cp 1
        jr c,2F
        jp nz,tnends
        ld a,l
        cp 32
        jp nc,tnends
2:      ld a,d
        or a
        jr z,4F
        dec a
        jr nz,3F
        ld a,e
        cp 32
        jr c,4F
3:      ld de,287
4:      ld a,l                          ; the ends' masks
        and 3
        ld b,0xFF
        jr z,6F
        ld b,0x77
        dec a
        jr z,6F
        ld b,0x33
        dec a
        jr z,6F
        ld b,0x11
6:      ld a,b
        ld (ac_l+1),a
        ld a,e
        and 3
        ld b,0x88
        jr z,7F
        ld b,0xCC
        dec a
        jr z,7F
        ld b,0xEE
        dec a
        jr z,7F
        ld b,0xFF
7:      ld a,b
        ld (ac_r+1),a
        srl h
        rr l
        srl l
        srl d
        rr e
        srl e
        ld a,e
        sub l
        ld b,a                          ; bytes - 1
        ld e,l
        ld d,0
        ld h,TNLO/256
        ld l,c
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        add hl,de
        ld a,h
ac_b:   or 0
        ld h,a
ac_c:   ld c,0
ac_l:   ld a,0
        and c
        ld d,a
ac_r:   ld a,0
        and c
        ld e,a
        ld a,b
        or a
        ld a,d
        jr z,9F
        or (hl)
        ld (hl),a
        push hl
        inc hl
        dec b
        jr z,10F
8:      ld (hl),c                       ; (bars come first, nothing is there yet)
        push hl
        inc hl
        djnz 8B
10:     ld a,e
        jr 11F
9:      and e                           ; one byte alone
11:     or (hl)
        ld (hl),a
        push hl
        jp tnends

; ---- the interrupts: below the window (the tune, the other buffer); just above it (the pens)
tnirq:  push af
        ld a,(tntop)
        or a
        jp nz,tnink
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
        ld a,(tnlive)
        or a
        jr z,1F
        ld (tntop),a
        ld a,TNPENS
        ld (ASIC_PRI),a
        ld hl,0
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+4),hl
        ld (ASIC_PAL+6),hl
1:      ld a,(tnready)
        or a
        jr z,3F
        ld hl,(tick)                    ; not before its time
        inc hl
        ld de,(tnt)
        or a
        sbc hl,de
        jr c,3F
        xor a
        ld (tnready),a
        ld hl,tnk
        ld a,(hl)
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD13
        or a
        jr z,2F
        ld c,0x33
2:      out (c),c
        xor 1
        ld (hl),a
3:      call tune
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
        display "TNHIGHE: ",/D,TNHIGHE-$," left"
        assert $ <= TNHIGHE
        ds TNHIGHE-$
; ---- the third piece, behind the lines' code in the RAM under the lower ROM
        org TNUNDER
tnlines: TNLINE TNX0,TNY2
        TNLINE TNX1,TNY2
        TNLINE TNX0,TNY3
        TNLINE TNX1,TNY3
        TNLINE TNX2,TNY0
        TNLINE TNX2,TNY1
        TNLINE TNX3,TNY0
        TNLINE TNX3,TNY1
        jp tnseged
tnpath:
        include "tunpath.inc"
; longer than 255: HL and DE halved until they are not; B = 255
tnhalve: srl h
        rr l
        srl d
        rr e
        ld a,h
        or d
        jr nz,tnhalve
        dec b
        ret
; D = at most the steps until it has gone H to the side: (H x L + L / 2) / E
tncut:  inc e
        dec e
        ret z
        push bc
        push de
        push hl
        ld c,e
        ld a,h
        ld e,l
        ld d,0
        ld hl,0
        dup 8
        add hl,hl
        add a,a
        jr nc,$+3
        add hl,de
        edup
        srl e
        add hl,de
        ld a,h
        cp c
        jr nc,1F                        ; 256 or more
        dup 8
        add hl,hl
        ld a,h
        jr c,$+5
        cp c
        jr c,$+5
        sub c
        ld h,a
        inc l
        edup
        ld a,l
        pop hl
        pop de
        pop bc
        cp d
        ret nc
        ld d,a
        ret
1:      pop hl
        pop de
        pop bc
        ret

        display "TNUNDERE: ",/D,TNUNDERE-$," left"
        assert $ <= TNUNDERE
        ds TNUNDERE-$
        org TNVARS
tnvars:
tnlive  ds 1                         ; 1: the window is there
tntop   ds 1                         ; 1: the next interrupt is the one above the window
tnready ds 1                         ; 1: a picture is ready
tnk     ds 1                         ; the buffer to draw
tnt     ds 2                         ; its tick
tnn     ds 2                         ; the step
tnz0    ds 1                         ; the first ring before the eye: its distance,
tnfront ds 1                         ; its number
tncx    ds 2                         ; the camera
tncy  ds 2
tnfst  ds 1
tnlst  ds 1
tni  ds 1
tnfrom  ds 1
tnto  ds 1
tnz  ds 2
tndx  ds 2
tndy  ds 2
tnq  ds 1
tnlow   ds 4                       ; by buffer: how far down its list goes
tnsegp  ds 2
tnleft  ds 1
tnpg    ds 4                         ; the entries' pages for the pen: steep, flat
TNX0    ds 7
TNX1    ds 7
TNX2    ds 7
TNX3    ds 7
TNY0    ds 11
TNY1    ds 11
TNY2    ds 11
TNY3    ds 11
tnsp  ds 2
tnidle  ds 2
tnmade  ds 1
tnvend:
        assert $ <= TNHIGH
