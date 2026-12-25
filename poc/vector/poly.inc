; poly.inc - the polygon filler (runs in RAM: it patches itself).  The list at
; PL: pattern, n, n x (x 1/8 pixel, y line), counter-clockwise on the screen.
; Each edge is stepped down into a per-line table (pixels within the byte,
; column), left chain and right chain, written by PUSH from the top line
; down; the fill then runs from the bottom line up, reading them with POP.
; An interrupt only touches the two bytes below SP: an entry not written yet,
; or one already used.
LT      equ 0x8010              ; left chain, line y at LT + 2 (159 - y)
RT      equ 0x8160              ; right chain
EXT     equ 0x84                ; per line the drawn extent, first / last column:
                                ; 0x84-85 the buffer at 0x4000, 0x86-87 at 0xC000
PUSHMIN equ 16

; ---- every polygon of the list
polys:  ld hl,PL
po1:    ld a,(hl)
        inc a
        ret z
        dec a
        add a,a
        ld e,a
        ld d,0
        ld b,(hl)
        inc hl
        ld a,(hl)
        ld (p_n),a
        inc hl
        ld (p_v),hl
        push hl
        ld hl,PATTAB
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (p_pat),de
        pop hl
        add a,a                 ; n x 4 to the next polygon
        add a,a
        ld e,a
        ld d,0
        add hl,de
        push hl
        call poly
        pop hl
        jr po1

; the vertex A -> HL = its y
vy:     ld hl,(p_v)
        add a,a
        add a,a
        inc a
        inc a
        add a,l
        ld l,a
        jr nc,1F
        inc h
1:      ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

poly:   ld a,(p_n)              ; the top vertex and both y limits
        ld b,a
        ld c,0
        xor a
        call vy
        ld (p_min),hl
        ld (p_max),hl
        xor a
        ld (p_top),a
1:      inc c
        dec b
        jr z,3F
        ld a,c
        call vy
        ld de,(p_min)
        call less
        jr nc,2F
        ld (p_min),hl
        ld a,c
        ld (p_top),a
2:      ld de,(p_max)
        call less
        jr c,1B
        ld (p_max),hl
        jr 1B
3:      ld de,(p_max)
        ld hl,(p_min)
        call less
        ret nc                  ; no height
        ld hl,(p_max)
        bit 7,h
        ret nz                  ; above the window
        ld a,h
        or l
        ret z
        ld hl,(p_min)
        bit 7,h
        jr nz,7F
        ld a,h
        or a
        ret nz                  ; below it
        ld a,l
        cp 160
        ret nc
7:
        ld hl,(p_v)             ; every vertex off the same side: nothing to draw
        ld a,(p_n)
        ld b,a
        ld c,3                  ; bit 0: all left of it, bit 1: all right of it
8:      inc hl
        ld a,(hl)
        inc hl
        inc hl
        inc hl
        bit 7,a
        jr z,9F
        res 1,c
        jr 10F
9:      res 0,c
        cp 0x0A
        jr nc,10F
        res 1,c
10:     djnz 8B
        ld a,c
        or a
        ret nz
; the left chain runs forward from the top, the right chain backward
        ld hl,LT+320
        ld (e_tab),hl
        ld a,1
        call chain
        ld hl,RT+320
        ld (e_tab),hl
        ld a,(p_n)
        dec a
        call chain
        ld hl,(p_min)
        bit 7,h
        jr z,4F
        ld hl,0
4:      ld b,l                  ; first line
        ld hl,(p_max)
        ld a,h
        or a
        jr nz,5F
        ld a,l
        cp 160
        jr c,6F
5:      ld a,160
6:      sub b                   ; lines
        ret z
        ld ixl,a
        add a,b
        dec a
        ld ixh,a                ; from the last line up
        ld l,a
        ld a,159
        sub l
        ld l,a
        ld h,0
        add hl,hl
        ld de,LT
        add hl,de
        ld bc,(p_pat)           ; C even lines, B odd lines
        ld a,c
        ld (pl_pa0+1),a
        ld (pl_pb0+1),a
        ld (pl_pc0+1),a
        ld (pl_pd0+1),a
        ld (pl_pe0+1),a
        ld a,b
        ld (pl_pa1+1),a
        ld (pl_pb1+1),a
        ld (pl_pc1+1),a
        ld (pl_pd1+1),a
        ld (pl_pe1+1),a
        ld (pl_ret+1),sp
        ld sp,hl
        ld a,ixh
        rrca
        jp c,pl1

; a line of this parity: D = first column, E = its pixels; B, C the last's
pl0:    pop de
        ld hl,RT-LT-2
        add hl,sp
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld a,b
        sub d
        jp c,plx0
        ex af,af'               ; the width in columns, and its zero flag
        ld a,ixh
        ld l,a
pl_ext0: ld h,EXT              ; (patched: the buffer)
        ld a,d
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      inc h
        ld a,b
        cp (hl)
        jr c,2F
        ld (hl),a
2:
pl_lt0: ld h,LTLO/256          ; (patched: the buffer)
        ld a,(hl)
        inc h
        ld h,(hl)
        add a,d
        ld l,a
        jr nc,3F
        inc h
3:      ld d,MSKTAB/256
        ld a,(de)
        ld e,a                  ; the pixels from x on
        ex af,af'
        jr z,pls0
        ld b,a
        ld a,(hl)               ; the left byte
pl_pa0: xor 0
        and e
        xor (hl)
        ld (hl),a
        ld a,l
        add a,b
        ld l,a
        jr nc,4F
        inc h
4:      ld e,c
        ld a,(de)
        ld e,a
        ld a,(hl)               ; the right byte: kept from x on
pl_pb0: xor 0
        and e
pl_pc0: xor 0
        ld (hl),a
        dec b
        jr z,plx0
pl_pd0: ld c,0
        ld a,b
        cp PUSHMIN
        jr nc,plw0
        add a,a
        neg
        ld (plj0+1),a
plj0:   jp plslide0-256
; a wide run by PUSH.  The last pair is written by hand once SP is back, as an
; interrupt may have used it.
plw0:   ld (pl_s0+1),sp
        srl a
        jr nc,5F
        dec hl
        ld (hl),c
5:      neg
        inc a
        ld (plk0+1),a
        ld d,c
        ld e,c
        ld sp,hl
plk0:   jp pwslide0-256
pls0:   ld b,e                  ; both edges in one byte
        ld e,c
        ld a,(de)
        cpl
        and b
        ld e,a
        ld a,(hl)
pl_pe0: xor 0
        and e
        xor (hl)
        ld (hl),a
        jr plx0
plr0:   ld hl,0
        add hl,sp
pl_s0:  ld sp,0
        dec hl
        ld (hl),c
        dec hl
        ld (hl),c
plx0:   dec ixh
        dec ixl
        jp nz,pl1
        jp pl_ret

; a line of this parity: D = first column, E = its pixels; B, C the last's
pl1:    pop de
        ld hl,RT-LT-2
        add hl,sp
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld a,b
        sub d
        jp c,plx1
        ex af,af'               ; the width in columns, and its zero flag
        ld a,ixh
        ld l,a
pl_ext1: ld h,EXT              ; (patched: the buffer)
        ld a,d
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      inc h
        ld a,b
        cp (hl)
        jr c,2F
        ld (hl),a
2:
pl_lt1: ld h,LTLO/256          ; (patched: the buffer)
        ld a,(hl)
        inc h
        ld h,(hl)
        add a,d
        ld l,a
        jr nc,3F
        inc h
3:      ld d,MSKTAB/256
        ld a,(de)
        ld e,a                  ; the pixels from x on
        ex af,af'
        jr z,pls1
        ld b,a
        ld a,(hl)               ; the left byte
pl_pa1: xor 0
        and e
        xor (hl)
        ld (hl),a
        ld a,l
        add a,b
        ld l,a
        jr nc,4F
        inc h
4:      ld e,c
        ld a,(de)
        ld e,a
        ld a,(hl)               ; the right byte: kept from x on
pl_pb1: xor 0
        and e
pl_pc1: xor 0
        ld (hl),a
        dec b
        jr z,plx1
pl_pd1: ld c,0
        ld a,b
        cp PUSHMIN
        jr nc,plw1
        add a,a
        neg
        ld (plj1+1),a
plj1:   jp plslide1-256
; a wide run by PUSH.  The last pair is written by hand once SP is back, as an
; interrupt may have used it.
plw1:   ld (pl_s1+1),sp
        srl a
        jr nc,5F
        dec hl
        ld (hl),c
5:      neg
        inc a
        ld (plk1+1),a
        ld d,c
        ld e,c
        ld sp,hl
plk1:   jp pwslide1-256
pls1:   ld b,e                  ; both edges in one byte
        ld e,c
        ld a,(de)
        cpl
        and b
        ld e,a
        ld a,(hl)
pl_pe1: xor 0
        and e
        xor (hl)
        ld (hl),a
        jr plx1
plr1:   ld hl,0
        add hl,sp
pl_s1:  ld sp,0
        dec hl
        ld (hl),c
        dec hl
        ld (hl),c
plx1:   dec ixh
        dec ixl
        jp nz,pl0
        jp pl_ret
pl_ret: ld sp,0
        ret

less:   push hl                 ; HL < DE signed -> carry
        ld a,h
        xor 0x80
        ld h,a
        ld a,d
        xor 0x80
        push de
        ld d,a
        or a
        sbc hl,de
        pop de
        pop hl
        ret

; the edges going down from the top vertex, A = the step (1, or n - 1 for back)
chain:  ld (p_step),a
        ld a,(p_top)
        ld (p_i),a
        ld a,(p_n)
        ld b,a
1:      push bc
        ld a,(p_i)
        ld c,a
        ld hl,p_step
        add a,(hl)
        ld hl,p_n
        cp (hl)
        jr c,2F
        sub (hl)
2:      ld (p_j),a
        ld a,c
        ld de,ex0
        call getv
        ld a,(p_j)
        ld (p_i),a
        ld de,ex1
        call getv
        ld hl,(ey1)
        ld de,(ey0)
        or a
        sbc hl,de
        jr z,3F                 ; level: on to the next
        bit 7,h
        jr nz,4F                ; upwards: the chain is done
        ld (e_dy),hl
        call edge
3:      pop bc
        djnz 1B
        ret
4:      pop bc
        ret
getv:   add a,a
        add a,a
        ld hl,(p_v)
        add a,l
        ld l,a
        jr nc,1F
        inc h
1:      ldi
        ldi
        ldi
        ldi
        ret

; one edge: ex0, ey0 down to ex1, ey1, e_dy lines, into the tables at e_page
edge:   ld hl,(ey1)             ; wholly above, or starting below?
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z
        ld hl,(ey0)
        bit 7,h
        jr nz,1F
        ld a,h
        or a
        ret nz
        ld a,l
        cp 160
        ret nc
1:
        ld hl,(ex1)
        ld de,(ex0)
        or a
        sbc hl,de
        ex de,hl                ; DE = dx
        ld hl,(e_dy)
        ld a,d
        ld (e_sign),a
        bit 7,d
        call nz,negde
1:      ld a,h                  ; long edges: halve both until dy fits a byte
        or a
        jr z,2F
        srl h
        rr l
        srl d
        rr e
        jr 1B
2:      ld h,0
        add hl,hl
        ld bc,DIVTAB
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)               ; 65536 / dy
        call umul
        ld a,3
9:      add hl,hl
        rl e
        rl d
        jp m,9F                 ; over 512 pixels a line: held there
        dec a
        jr nz,9B
        jr 3F
9:      ld de,0x7FFF
3:      ld a,(e_sign)
        rlca
        call c,negde
        ld (e_k),de
; x at the first line's middle, 24 bits of 1/64 pixel in A HL
        ld hl,(ex0)
        ld a,h
        rlca
        sbc a,a
        dup 3
        add hl,hl
        rla
        edup
        sra d
        rr e
        ld c,a
        ld a,d
        rlca
        sbc a,a
        ld b,a
        add hl,de
        ld a,c
        adc a,b
        ld (e_x),hl
        ld (e_x+2),a
        ld hl,(ey0)
        bit 7,h
        jr z,6F
        ex de,hl                ; lines above the window: x += k * lines
        call negde
        ld b,d
        ld c,e
        ld de,(e_k)
        ld a,d
        push af
        bit 7,d
        call nz,negde
        call umul
        pop af
        or a
        jp p,4F
        xor a                   ; negate E HL (24 bits)
        sub l
        ld l,a
        ld a,0
        sbc a,h
        ld h,a
        ld a,0
        sbc a,e
        ld e,a
4:      ld bc,(e_x)
        add hl,bc
        ld (e_x),hl
        ld a,(e_x+2)
        adc a,e
        ld (e_x+2),a
        ld hl,0
6:      ld c,l                  ; the first line
        ld hl,(ey1)
        ld a,h
        or a
        jr nz,7F
        ld a,l
        cp 160
        jr c,8F
7:      ld a,160
8:      sub c
        ret z
        ld ixl,a
        ld l,c
        ld h,0
        add hl,hl
        ex de,hl
        ld hl,(e_tab)
        or a
        sbc hl,de
        ld (es_sp+1),hl         ; the first line's entry, pushed down from here
        ld (ed_ret+1),sp
        ld hl,(ex0)             ; both ends inside the window: no checks needed
        call inside
        jr nc,slow
        ld hl,(ex1)
        call inside
        jr nc,slow
        ld a,ixl                ; into the unrolled steps, n from their end
        add a,a
        ld e,a
        ld a,0
        adc a,a
        ld d,a
        ld hl,edend
        or a
        sbc hl,de
        ld (ed_j+1),hl
        ld hl,(e_x)
        ld de,(e_k)
        ld sp,(es_sp+1)
ed_j:   jp 0
inside: ld a,h                  ; 0 <= x < 2560 -> carry
        cp 0x0A
        ret
slow:   exx
        ld bc,0                 ; left of the window: column 0
        ld de,0x5000            ; right of it: column 80, no pixels
        exx
        ld de,(e_k)
        ld a,d
        rlca
        sbc a,a
        ld c,a                  ; the slope's third byte
        ld b,ixl
        ld hl,(e_x)
        ld a,(e_x+2)
es_sp:  ld sp,0
es1:    or a
        jr nz,es3
        ld a,h
        cp 80
        ld a,0
        jr nc,es4
        push hl
        add hl,de
        adc a,c
        djnz es1
        jr ed_ret
es3:    jp p,es4
        exx
        push bc
        exx
        add hl,de
        adc a,c
        djnz es1
        jr ed_ret
es4:    exx
        push de
        exx
        add hl,de
        adc a,c
        djnz es1
ed_ret: ld sp,0
        ret

; ---- background over everything this buffer showed, and the extents reset
erase:  ld (er_sp+1),sp
        ld l,0
er1:
er_ext: ld h,EXT                ; (patched)
        ld b,(hl)
        ld (hl),0xFF
        inc h
        ld a,(hl)
        ld (hl),0
        cp 80
        jr nz,1F
        dec a
1:      sub b
        jr c,er9                ; nothing here
        inc a
        ld c,a                  ; bytes
        add a,b
        ld b,a                  ; the end column
er_lt:  ld h,LTLO/256           ; (patched)
        ld a,(hl)
        inc h
        ld d,(hl)
        add a,b
        ld e,a
        ld a,d
        adc a,0
        ld d,a
        ex de,hl                ; HL = the end, E = the line
        ld d,0
        srl c
        jr nc,2F
        dec hl
        ld (hl),d
2:      jr z,er8
        ld a,40
        sub c
        inc a
        ld (er_j+1),a
        ld a,e
        ld de,0
        ld sp,hl
er_j:   jp erslide
er7:    ld hl,0
        add hl,sp
er_sp:  ld sp,0
        dec hl
        ld (hl),e
        dec hl
        ld (hl),e
        ld e,a
er8:    ex de,hl
er9:    inc l
        ld a,l
        cp 160
        jp nz,er1
        ret
; (the slides end at a page's end: n steps from there)
        ds (256-2*PUSHMIN-$)&255
        dup PUSHMIN
        dec hl
        ld (hl),c
        edup
plslide0: jp plx0
        ds (256-2*PUSHMIN-$)&255
        dup PUSHMIN
        dec hl
        ld (hl),c
        edup
plslide1: jp plx1
        ds (256-40-$)&255
        dup 40
        push de
        edup
pwslide0: jp plr0
        ds (256-40-$)&255
        dup 40
        push de
        edup
pwslide1: jp plr1
        align 256
erslide: dup 40
        push de
        edup
        jp er7
