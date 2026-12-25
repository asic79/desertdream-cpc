; Part 2's sixth scene: the dot objects (dots.py).  448 dots, 50 pictures a second, nothing stored but the two outlines: the
; angles, the axes, the steps of a ring, the rings' sizes are worked out for each picture from the tick.
; The object looks the same turned half round, and so does each ring: one step of one ring is good for four dots.  A dot
; opposite another has all bits of its address turned round, as the screen is 64 bytes x 256 lines.
; A multiplication is a look into a table: a page for each size from 2 to 124 pixels, in the RAM under the lower ROM, so the ROM is
; off while it draws; the interrupt enters by the RAM's own 0x38.
; Two buffers, 0x4000 and 0xC000; for each a list of the addresses that have dots, to wipe them.  The text is in the sprites.
; Runs at 0x8000 in the cube's place.

DTNOROM equ 0x8D                        ; mode 1, both ROMs off
DT_YLO  equ 0x91                        ; pages: a line's address, low; a page down high for 0xC000, a page up for 0x4000
DT_P1   equ 0x93                        ; a pixel's byte, its bit, the bit of the one opposite: pen 1, then pen 2
DT_P2   equ 0x96
DT_COS  equ 0x99                        ; a * the cosine of step 0 (so: a) to 6
DT_SIN  equ 0xA0                        ; four pages: 126 * the sine, 1024 to the circle
DTTOP0  equ 0xB780                      ; the lists, downwards
DTTOP1  equ 0xBC00

        include "dots.inc"
DTTEXTX equ 0
DTTEXTH equ 48
DTACROSS equ 5
DTMORE  equ 0xB300                      ; the text and, only for the beginning, `dtsetup`: behind the drums' lists

dotcode: di
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld a,14                         ; 7 pixels to the right: the window is a little left of the middle
        ld (ASIC_SSCR),a
        ld hl,ASIC_SPRRAM
        ld de,ASIC_SPRRAM+1
        ld bc,0xFFF
        ld (hl),0
        ldir
        ld hl,DTTINK                    ; the sprites' pens: the text's, the cursor's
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
        ld hl,ASIC_SPR                  ; 5 x 3 for the text
        ld de,DTTEXTY
        ld c,3
3:      xor a
4:      ld (hl),a
        inc l
        ld (hl),0
        inc l
        ld (hl),e
        inc l
        ld (hl),d
        inc l
        ld (hl),SPR_X2Y1
        inc l
        inc l
        inc l
        inc l
        add a,32
        cp 160
        jr nz,4B
        ld a,e
        add a,16
        ld e,a
        dec c
        jr nz,3B
        ld h,0                          ; the cursor's high bytes: never more
        ld l,h
        ld (ASIC_SPR+15*8),hl
        ld (ASIC_SPR+15*8+2),hl
        ld a,250
        ld (ASIC_PRI),a
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,GA_MODE1_LO
        ld (garom),a
        call rm_set
        ld hl,dtvars
        ld de,dtvars+1
        ld bc,dtvend-dtvars-1
        ld (hl),0
        ldir
        ld hl,dtirq                     ; from now on the tune goes on
        ld (irqv),hl
        ei
        call dtsetup                    ; (the buffers are empty: the cube's end sees to that)
        ld hl,dtcrtc
5:      ld a,(hl)
        inc hl
        ld bc,0xBC00
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld a,(hl)
        inc a
        jr nz,5B
        ld a,0xC3                       ; the RAM's own way to the interrupt
        ld (0x38),a
        ld hl,dtirq
        ld (0x39),hl
        ld a,DTNOROM
        ld (garom),a
        ld bc,0x7F00+DTNOROM
        out (c),c

; ---- a picture
dtloop: ld a,(dtready)                  ; wait until the other buffer is seen
        or a
        jr nz,dtloop
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jr c,dtback
        rrca
        jr c,dtaway
        ld hl,(tick)                    ; it will be seen from the next frame on
        inc hl
        ld (dtt),hl
        ld de,DTEND
        or a
        sbc hl,de
        jr nc,dtnext
        call dtpose
        call dterase
        call dtdraw
dtdone: ld a,1
        ld (dtready),a
        jr dtloop
dtnext: call dterase                    ; both buffers empty for the next scene
        ld hl,dtk
        ld a,(hl)
        xor 1
        ld (hl),a
        call dterase
        call dtleave
        jp curves
dtaway: call dtleave
        jp boleave
dtback: call dtleave
        call boquiet
        ld a,3
        call tosect
        jp zooms
dtleave: ld a,GA_MODE1_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        di
        ld a,P_ASIC
        call rm_set
        xor a
        ld (ASIC_SSCR),a
        call dark
        ld a,P_RAM
        call rm_set
        ei
        ret
dtcrtc: defb 1,32, 6,32, 12,0x30, 13,0, 0xFF

; ---- the pose for (dtt)
; B bytes from HL on x A / 127, by the tables: they go in steps of 2, so half of each neighbour
dtscale: cp 127
        ret nc
        cp 2
        jr nc,1F
        ld a,2
1:      ld c,b
        srl a
        ld b,a
        adc a,0
        ld ixl,c
        ld c,a
2:      ld e,(hl)
        ld d,b
        ld a,(de)
        ld d,c
        ex de,hl
        add a,(hl)
        ex de,hl
        jp pe,$+5                       ; 9 bits: the top one is the carry if it overflows, else bit 7 again
        rlca
        rrca
        rra
        ld (hl),a
        inc hl
        dec ixl
        jr nz,2B
        ret
; HL = an angle -> A = 126 x its sine
dtsine: ld a,h
        and 3
        add a,DT_SIN
        ld h,a
        ld a,(hl)
        ret
; A = B x C / 128, all signed; DE, HL go
dtmul:  ld a,b
        xor c
        push af
        ld a,b
        or a
        jp p,1F
        neg
1:      ld e,a
        ld d,0
        ld a,c
        or a
        jp p,2F
        neg
2:      add a,a                         ; its bits from the top
        ld hl,0
        dup 7
        add hl,hl
        add a,a
        jr nc,$+3
        add hl,de
        edup
        ld de,127
        add hl,de
        add hl,hl
        pop af
        ld a,h
        ret p
        neg
        ret

dtpose: ld hl,(dtt)                     ; the angles: 3 and 2 steps a tick
        ld de,-5000
        add hl,de
        push hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,598
        add hl,de
        push hl
        call dtsine
        ld (dtwx),a                     ; the axis: sin A, - sin B cos A
        pop hl
        inc h
        call dtsine
        ld (dtux),a                     ; across: cos A, sin A sin B
        pop hl
        add hl,hl
        ld de,212
        add hl,de
        push hl
        call dtsine
        ld b,a
        push bc
        ld a,(dtwx)
        ld c,a
        call dtmul
        ld (dtuy),a
        pop bc
        ld a,b
        neg
        ld b,a
        ld a,(dtux)
        ld c,a
        call dtmul
        ld (dtwy),a
        pop hl
        inc h
        call dtsine
        ld (dtvy),a                     ; the other way across: 0, cos B
        ld hl,(dtt)                     ; how large, 127 = all
        ld de,-DTSHRINK
        add hl,de
        jr c,1F
        ld hl,(dtt)
        ld de,-DTGROW
        add hl,de
        ld a,0
        jr nc,3F
        ld a,h
        or a
        jp nz,5F
        ld a,l
        cp 136
        jr nc,5F
        ld d,h                          ; x 15 / 16
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        sbc hl,de
        call dtsh4
        jr 3F
1:      push hl                         ; the axis: its size 127 - x 11 / 2, without the sign
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,de
        srl h
        rr l
        ld a,127
        sub l
        jr nc,8F
        neg
8:      ld hl,dtwx
        ld b,2
        call dtscale
        pop hl
        ld d,h                          ; all: 127 - x 26 / 16
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        call dtsh4
        ld e,a
        ld a,127
        sub e
3:      ld hl,dtux
        ld b,5
        call dtscale
5:      ld hl,(dtt)                     ; the fold: the page for all steps but the fins'
        ld de,-DTFOLD
        add hl,de
        ld a,DT_COS                     ; (none)
        jr nc,7F
        srl h
        rr l
        ld a,l
        sub 60
        ld a,3
        jr nc,7F
        ld a,62
        sub l
7:      ld (dtfold_),a

        ld a,(dtux)                     ; ---- the ring's steps, right into the code that draws them
        ld e,a
        ld a,(dtuy)
        ld c,a
        ld a,(dtvy)
        ld b,a
j_=0
        dup DTSTEPS
        if j_ == DTSTEPS/2+1            ; beyond the quarter: the cosine turns round
        xor a
        sub e
        ld e,a
        xor a
        sub c
        ld c,a
        endif
        if j_ < DTSTEPS/2
k_=DT_COS+j_
        else
k_=DT_COS+DTSTEPS-j_
        endif
        if j_ < DTSTEPS/2
q_=DT_COS+DTSTEPS/2-j_
        else
q_=DT_COS+j_-DTSTEPS/2
        endif
        if j_ == DTSTEPS/2
        xor a
        else
        ld h,k_
        ld l,e
        ld a,(hl)
        endif
        if j_ > 3 && j_ < DTSTEPS-3
        ld l,a
        ld a,(dtfold_)
        ld h,a
        ld a,(hl)
        endif
        ld (dr_0+1+j_*DRSTEP),a
        if j_ == DTSTEPS/2
        xor a
        else
        ld h,k_
        ld l,c
        ld a,(hl)
        endif
        if j_ > 0
        ld h,q_
        ld l,b
        add a,(hl)
        endif
        if j_ > 3 && j_ < DTSTEPS-3
        ld l,a
        ld a,(dtfold_)
        ld h,a
        ld a,(hl)
        endif
        ld (dr_0+8+j_*DRSTEP),a
        ld (dr_0+DR2+4+j_*DRSTEP),a
j_=j_+1
        edup

        ld hl,(dtt)                     ; ---- the rings: from the cone's to the ball's size at a constant speed
        ld de,-DTMORPH
        add hl,de
        ld a,0
        jr nc,2F
        ld a,l
        inc h
        dec h
        jr nz,1F
        cp 127
        jr c,2F
1:      ld a,127
2:      ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        srl h
        rr l
        srl l
        ld c,l                          ; C: how far the radius went: x 3 / 4
        ld l,e
        ld h,d
        add hl,hl
        add hl,hl
        add hl,de
        ld a,l
        dup 4
        srl h
        rra
        edup
        ld ixl,a                        ; the height: x 5 / 16
        ld hl,dtcone
        ld de,dtring
        ld b,DTRINGS
3:      call dtmix                      ; its radius: a page
        ld (de),a
        inc de
        ld a,c
        ld c,ixl
        ld ixl,a
        call dtmix                      ; its height: the middle's place
        push hl
        ex af,af
        ld a,c
        ld c,ixl
        ld ixl,a
        ex af,af
        ld h,a
        ld a,(dtwx)
        ld l,a
        ld a,(hl)
        add a,128
        ld (de),a
        inc de
        ld a,(dtwy)
        ld l,a
        ld a,(hl)
        add a,128
        ld (de),a
        inc de
        pop hl
        djnz 3B
        ret
; HL -> the cone's value, DTRINGS * 2 further the ball's: A = C on the way from one to the other, or there
dtmix:  push de
        ld d,(hl)
        push hl
        ld a,l
        add a,DTRINGS*2
        ld l,a
        jr nc,$+3
        inc h
        ld e,(hl)
        pop hl
        inc hl
        ld a,e
        sub d
        jr c,2F
        cp c
        jr c,1F                         ; there
        ld a,d
        add a,c
        pop de
        ret
2:      neg
        cp c
        jr c,1F
        ld a,d
        sub c
        pop de
        ret
1:      ld a,e
        pop de
        ret
; A = HL / 16, at most 127
dtsh4:  add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        cp 128
        ret c
        ld a,127
        ret

; ---- the buffer's old dots away
; HL = the list's begin, DE = its count's place
dtlist: ld a,(dtk)
        or a
        ld hl,DTTOP0
        ld de,dtcnt
        ret z
        ld hl,DTTOP1
        inc de
        ret
dterase: call dtlist
        ld a,(de)
        or a
        ret z
        ld b,a                          ; x 8 pairs
        ld de,-DTRINGS*DTSTEPS*2*2
        add hl,de
        ld (dtsp),sp
        ld sp,hl
        ld de,0x3F00
1:      dup 8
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
        jp nz,1B
        ld sp,(dtsp)
        ret

; ---- the new ones
dtdraw: call dtlist
        ld a,DTRINGS*DTSTEPS*2/8
        ld (de),a
        ld hl,dr_0+19                   ; the buffer's INC H or DEC H
        ld a,(dtk)
        or a
        ld a,0x24
        jr z,1F
        inc a
1:      ld b,DTSTEPS
2:      ld (hl),a
        ld de,DR2+18-19
        add hl,de
        ld (hl),a
        ld de,DRSTEP-DR2-18+19
        add hl,de
        djnz 2B
        call dtlist
        ld (dtsp),sp
        ld sp,hl
        ld hl,dtring
        ld (dr_r+1),hl
        ld a,DTRINGS
dr_1:   ld (dr_n+1),a
dr_r:   ld hl,0                         ; a ring: its radius, its middle
        ld a,(hl)
        ld ixh,a
        inc hl
        ld b,(hl)
        ld a,b
        add a,a
        ld ixl,a
        inc hl
        ld c,(hl)
        inc hl
        ld (dr_r+1),hl
DRSTEP  equ (dr_end-dr_0)/DTSTEPS
DR2     equ (DRSTEP+1)/2                ; (the second dot's code is a byte shorter)
; the two dots of a step: x = the middle + the size's table at the step's x, then twice the middle - that x; y the same, but looked
; up twice
        macro DTFIRST
        ld l,0
        ld a,ixh
        ld h,a
        ld a,b
        add a,(hl)
        ld l,0
        ld e,a
        ld a,c
        add a,(hl)
        endm
        macro DTSECOND
        ld a,ixl
        sub e
        ld l,0
        ld e,a
        ld a,ixh
        ld h,a
        ld a,c
        sub (hl)
        endm
        macro DTDOT
        ld d,DT_P1+3*(j_&1)
        ld l,a
        ld h,DT_YLO
        ld a,(de)
        or (hl)
        inc h                           ; (or DEC H)
        ld h,(hl)
        ld l,a
        push hl
        inc d
        ld a,(de)
        or (hl)
        ld (hl),a
        ld a,l                          ; the one opposite
        cpl
        ld l,a
        ld a,h
        xor 0x3F
        ld h,a
        inc d
        ld a,(de)
        or (hl)
        ld (hl),a
        endm
j_=0
dr_0:   dup DTSTEPS
        DTFIRST
        DTDOT
        DTSECOND
        DTDOT
j_=j_+1
        edup
dr_end:
dr_n:   ld a,0
        dec a
        jp nz,dr_1
        ld sp,(dtsp)
        ret

; ---- the frame's interrupt, below the picture
dtirq:  push af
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
        ld hl,dtready
        ld a,(hl)
        or a
        jr z,1F
        ld (hl),0
        ld hl,dtk
        ld a,(hl)
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD10
        or a
        jr z,2F
        ld c,0x30
2:      out (c),c
        xor 1
        ld (hl),a
1:      call dtinks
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
dtinks: ld hl,(tick)
        inc hl
        ld de,-DTGROW
        add hl,de
        ret nc                          ; black yet
        ld de,DTGROW-DTSHRINK
        add hl,de
        jr c,1F
        ld hl,DTWHITE
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+6),hl
        ld hl,DTCYAN
        ld (ASIC_PAL+4),hl
        ret
1:      ld a,l                          ; the flash
        sub DTFLASH-DTSHRINK
        cp 2
        ld de,0
        jr nc,3F
        ld de,DTGREY
3:      ld (ASIC_PAL),de
        ld (ASIC_PAL+32),de
        ld a,l                          ; 15 - x 3 / 8, all grey
        add a,a
        add a,l
        rrca
        rrca
        rrca
        and 0x1F
        ld e,a
        ld a,15
        sub e
        jr nc,2F
        xor a
2:      ld h,a
        rlca
        rlca
        rlca
        rlca
        or h
        ld l,a
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+4),hl
        ld (ASIC_PAL+6),hl
        ret

; the text: a letter each second frame, half of it at a time
dttype: ld hl,(tick)
        ld de,-DTOFF
        add hl,de
        jr c,dtgone
        ld de,DTOFF-DTTYPE
        add hl,de
        ret nc
        ld a,h
        or a
        ret nz
        srl l
        push af                         ; carry: the second half
        ld a,l
        cp DTLEN
        jr nc,4F
        ld e,l                          ; its entry: x, y, which
        ld d,0
        add hl,de
        add hl,de
        ld de,dttext
        add hl,de
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        cp 254
        jr nc,3F
        push hl
        ld l,a                          ; 10 rows
        ld h,0
        add hl,hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,hl
        add hl,bc
        ld bc,dtfont
        add hl,bc
        pop bc
        pop af
        push af
        push bc
        jr nc,1F
        ld bc,5
        add hl,bc
        ld a,e
        add a,5
        ld e,a
1:      ld b,5
2:      ld a,e
        cp 48
        jr nc,5F
        ld a,(hl)
        or a
        jr z,6F
        push bc
        push de
        push hl
        ld c,a
        call dtrow
        pop hl
        pop de
        pop bc
6:      inc hl
        inc e
        djnz 2B
5:      pop hl
3:      inc hl                          ; the cursor: where the next one goes
        pop af
        ret nc
        ld a,(hl)
        add a,a
        ld (ASIC_SPR+15*8),a
        inc hl
        ld a,(hl)
        add a,DTTEXTY
        ld (ASIC_SPR+15*8+2),a
        ld a,SPR_X2Y1
        ld (ASIC_SPR+15*8+4),a
        ret
4:      pop af
        ret
dtgone: ld hl,ASIC_SPR+4
        ld de,8
        ld b,16
1:      ld (hl),d
        add hl,de
        djnz 1B
        ret
; a row of a letter, C, to x = D, y = E: the sprite 5 * (E / 16) + D / 16
dtrow:  ld a,e
        and 0xF0
        rrca
        rrca
        ld l,a                          ; x 4 of y / 16
        rrca
        rrca
        add a,l
        ld l,a
        ld a,d
        rrca
        rrca
        rrca
        rrca
        and 15
        add a,l
        add a,0x40
        ld h,a
        ld a,e
        rlca
        rlca
        rlca
        rlca
        and 0xF0
        ld l,a
        ld a,d
        and 15
        or l
        ld l,a
        ld a,d
        and 15
        cp 11
        jr nc,1F
        ld a,1                          ; all of it in this sprite
        dup 6
        sla c
        jr nc,$+4
        ld (hl),a
        ret z
        inc l
        edup
1:      sla c
        jr nc,2F
        ld (hl),1
        ret z                           ; (that was the row's last)
2:      inc l
        ld a,l
        and 15
        jr nz,3F
        inc h                           ; into the next sprite
        ld a,l
        sub 16
        ld l,a
3:      jr 1B

dtvars:
dtt     defw 0                          ; the picture's tick
dtk     defb 0                          ; the buffer to draw
dtready defb 0
dtcnt   defb 0,0                        ; by buffer: the pairs in its list / 8
dtsp    defw 0
dtfold_ defb 0
dtux    defb 0                          ; the axes: across, the other way across (its x is 0), along
dtuy    defb 0
dtvy    defb 0
dtwx    defb 0
dtwy    defb 0
dtring  ds DTRINGS*3                    ; a ring: the page of its radius, its middle
dtvend:
        assert $ <= VARS
