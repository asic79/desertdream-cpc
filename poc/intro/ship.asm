; The ship of the opening's fly-past, all of it live: the path (a B-spline by forward
; differences), the rotation, the corners, the faces that look at the eye, their light,
; the perspective, the near plane, the fill.  A cart page of its own that runs at 0x0000;
; the interrupt switches to page 0 by itself (the same first bytes in both).
; What makes it quick: products by squares; the ship's own numbers as shifts and adds
; (gen.py writes them); the sines of sums for the rotation; planes shared by the faces; and
; three ways onto the screen, by the stretch of the path (gen.py: regimes): the long one with
; the near plane and the window's edges, a quick one, and far off a linear one.
; RAM, what the letters have done with: 0x8000-0x8BFF line tables, the corners (SC, RAW), 0x8C00
; the corners for the long way (SL), 0x9000 polygons cut, 0x9200 variables, 0x9400 the filler.
; Lengths: 256 << scale = 1 of ship.py.  Built by tools/build_intro.sh
; With FLY: its flight past the Earth (fly.py), in pages of its own.  It does not turn: the
; turned corners are constants and the place comes from a table; which faces are seen, and
; their order, from lists.  What it covered comes back from a picture in the upper ROM.
; With ENDING: the desert's last part (poc/ending): another shape, two stretches of path, mode 1 over
; the colours by lines; every face has one grey, the byte before it; the caller shows the picture.
        define NOSINES
        include "plus.inc"
        include "introsym.inc"          ; what it uses of the opening
        ifdef FLY
        include "flydata.inc"
        define BELOW                    ; polygons may reach below the window
SHIPT0  equ FLYT0
        endif
        include "shipdata.inc"
        ifdef ENDING
        include "endship.inc"
        endif
SC      equ 0x8800                      ; 26 corners, 6 bytes: y, x, z as seen; then on the screen:
                                        ; flag (1 above, 2 left, 8 right, 4 cut its faces, 255 behind), line
                                        ; (+ line0), x (256 = a byte)
RAW     equ 0x8900                      ; y, x, z kept, where they are still wanted
        ifndef ENDING
LTC     equ 0x8D00                      ; the lines' addresses, low, high, as LTLO, of the buffer at 0xC000
        endif
SL      equ 0x8C00                      ; y line, x 1/8 pixel, both whole words
PL      equ 0x9000                      ; a polygon while it is cut, twice 64 bytes: x 1/8 pixel, y
VARS    equ 0x9200
FILL    equ 0x9400
        ifdef FLY
CUTAT   equ 180                         ; on the page SC: a cut polygon's corners
        else
CUTAT   equ 6*NCORN+4
        endif
        org 0x0000
        incbin "page0.bin",0,frame      ; the interrupt's head and tail, as in page 0
        ds 0x100-$
; ================================================================ one picture
ship:
        ifdef ENDING
        ld hl,(f_tick)                  ; the second stretch's keys come after the first's
        ld de,-ENDT1
        add hl,de
        ld de,ENDAT1
        jr c,1F
        ld hl,(f_tick)
        ld de,-ENDT0
1:      add hl,de
        push hl                         ; the horizon's line, the ground's spread
        res 0,l
        ld de,hortab
        add hl,de
        ld a,(hl)
        ld (horizon),a
        inc hl
        ld a,(hl)
        ld (spread),a
        pop hl
        call path
        call matrix
        call eyepos
        call corners
        call bounds
        call faces
        ld hl,nowr12                    ; until the last picture is seen, and this buffer free
        ld a,(newr12)
1:      cp (hl)
        jr nz,1B
        call clear
        call draw
        call keepbox
        ld a,1
        ld (drew),a
        ret
        else
        ld hl,(tick)                    ; it will show about as long from now as the last one took
        ld de,(sh_was)
        ld (sh_was),hl
        push hl
        or a
        sbc hl,de
        ld a,h
        or a
        ld a,l
        pop hl
        jr nz,1F
        cp 12
        jr c,2F
1:      ld a,2
2:      ld e,a
        ld d,0
        add hl,de
        ld de,-SHIPT0
        add hl,de
        call path
        ifndef FLY
        call matrix
        call eyepos
        endif
        call corners
        call bounds
        call clear
        ifndef FLY
        call stars2
        endif
        call faces
        call draw
        ifdef FLY
        ld hl,b_max
        ld a,160
        cp (hl)
        jr nc,1F
        ld (hl),a
1:
        endif
        call keepbox
        ld hl,drawnct
        inc (hl)
; the buffer drawn is shown from the next frame on; the other one is drawn next
show:   ld a,(buf)
        ld c,a
        rrca
        rrca
        and 0x30
        ld hl,newga
        ld (hl),0x88                    ; in mode 0, the upper ROM off
        ld (newr12),a
        ld hl,nowr12
1:      cp (hl)
        jr nz,1B
        ld a,c
        xor 0x80
        ld (buf),a
        ret
        endif

        ifdef FLY
; ---- the box the ship had in this buffer: the Earth again, from the same places in the ROM
clear:  ld a,(buf)
        rlca
        ld hl,box_a
        ld c,0x7F
        jr nc,1F
        ld hl,box_b
        ld c,0xFF
1:      ld ixh,c
        ld a,(hl)
        ld ixl,a
        inc hl
        cp (hl)
        ret nc
        ld a,(hl)
        ld (cl_e),a
        inc hl
        ld a,(hl)
        ld (cl_x),a
        inc hl
        sub (hl)                        ; - the bytes a line
        ret nc
        add a,a
        ld e,a
        ld d,255
        ld iy,clend
        add iy,de
        ld a,0x80+BGPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,0x80                       ; mode 0, the upper ROM on
        call setrom
1:      ld h,LTC/256
        ld a,ixl
        ld l,a
        ld a,(cl_x)
        add a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        jr nc,2F
        inc h
2:      ld e,a
        ld a,h
        and ixh
        ld d,a
        jp (iy)
        dup 80
        ldi
        edup
clend:  inc ixl
        ld a,(cl_e)
        cp ixl
        jp nz,1B
        ld a,0x88
setrom: ld (garom),a
        ld b,0x7F
        out (c),a
        ret
        else
; ---- the box the ship had in this buffer, emptied; the two bytes under the last push may be
; an interrupt's: the last pair is written by hand
clear:  ld a,(buf)
        rlca
        ld ix,box_a
        jr nc,1F
        ld ix,box_b
1:      ld a,(ix+3)                     ; columns: even ones
        sub (ix+2)
        ret z
        ret c
        rrca
        ld e,a
        ld d,0
        ld hl,clpush+41
        or a
        sbc hl,de
        ld (cl_j),hl
        ld a,(ix+1)
        sub (ix+0)
        ret z
        ret c
        ld b,a                          ; lines
        ld c,(ix+0)
        ld a,(ix+3)
        ld iyl,a
        ld ix,(cl_j)
        ld a,(buf)
        rlca
        ld a,LTLO/256
        jr nc,5F
        ld a,LTC/256
5:      ld iyh,a
        ld (cl_sp),sp
        ld de,0
2:      ld a,iyh
        ld h,a
        ld l,c
        ld a,(hl)
        inc h
        ld h,(hl)
        add a,iyl
        ld l,a
        jr nc,3F
        inc h
3:      ld sp,hl
        jp (ix)
clpush: dup 40
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(cl_sp)
        dec hl
        ld (hl),e
        dec hl
        ld (hl),e
        inc c
        djnz 2B
        ret

        endif

; ---- this picture's box, for when its buffer comes round again
keepbox: ld hl,b_min
        ld de,box_a
        ld a,(buf)
        rlca
        jr nc,1F
        ld de,box_b
1:      ldi
        ldi
        ldi
        ldi
        ret

        ifdef FLY
; HL = ticks from the table's first entry -> P_: y, x, z at the scale; which faces, which way
path:   bit 7,h
        jr z,1F
        ld hl,0
1:      srl h
        rr l
        ld de,FLYN-1
        or a
        sbc hl,de
        jr c,1F
        ld hl,0
1:      add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,flypath
        add hl,de
        ld de,P_
        dup 6
        ldi
        edup
        ld a,(hl)
        ld (flyl),a
        inc hl
        ld l,(hl)
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,flyregs
        add hl,de
        ld a,(hl)
        ld (way),a
        inc hl
        ld a,(hl)
        ld (line0),a
        inc hl
        ld a,(hl)                       ; corners
        ld (flyn),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (flyc),de
        ret
        else
        ifndef ENDING
; ---- the stars on the lines the last picture in this buffer had
stars2: ld a,(buf)
        ld c,a
        rlca
        ld hl,box_a
        jr nc,1F
        ld hl,box_b
1:      ld d,STARI/256
        ld e,(hl)                       ; first line
        ld a,(de)
        ld b,a
        inc hl
        ld e,(hl)                       ; past the last
        ld a,(de)
        ld e,a
        ld a,e
        sub b
        ret z
        ret c
        ld l,b                          ; 3 bytes a star
        ld h,0
        ld b,a
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,STARTAB
        add hl,de
1:      ld e,(hl)
        inc hl
        ld a,(hl)
        or c
        ld d,a
        inc hl
        ld a,(de)
        or (hl)
        ld (de),a
        inc hl
        djnz 1B
        ret
        endif

; ================================================================ the path
; HL = ticks from the first key -> P_: pitch, yaw, roll (8192 a turn, even); x, y, z
path:   ld a,l
        and 15
        ld c,a                          ; C = the step in the segment
        dup 4
        srl h
        rr l
        edup
        ld a,(s_seg)                    ; L = the segment
        cp l
        jr nz,1F
        ld a,(s_step)
        ld b,a
        ld a,c
        sub b
        jr nc,2F
1:      ld a,l
        ld (s_seg),a
        push bc
        call regime
        ld a,(s_seg)
        call segment
        pop bc
        ld a,c
2:      ld b,a                          ; B steps to go
        ld a,c
        ld (s_step),a
        inc b
        jr 5F
3:      push bc
        ld ix,state
        ld b,6
4:      ld l,(ix+0)                     ; v += d
        ld h,(ix+1)
        ld e,(ix+3)
        ld d,(ix+4)
        add hl,de
        ld (ix+0),l
        ld (ix+1),h
        ld a,(ix+2)
        adc a,(ix+5)
        ld (ix+2),a
        ex de,hl                        ; d += dd
        ld e,(ix+6)
        ld d,(ix+7)
        ld a,d
        rlca
        sbc a,a
        add hl,de
        adc a,(ix+5)
        ld (ix+5),a
        ld (ix+3),l
        ld (ix+4),h
        ld de,8
        add ix,de
        djnz 4B
        pop bc
5:      djnz 3B
        ld ix,state
        ld de,P_
        ld b,3
6:      ld l,(ix+1)
        ld h,(ix+2)
        dup 3
        srl h
        rr l
        edup
        res 0,l
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ex de,hl
        call nextval
        djnz 6B
        ld b,3
7:      ld c,(ix+0)                     ; the place, to the scale
        ld l,(ix+1)
        ld h,(ix+2)
        ld a,(scale)
        or a
        jr z,9F
8:      sla c
        adc hl,hl
        dec a
        jr nz,8B
9:      ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ex de,hl
        call nextval
        djnz 7B
        ret
nextval: push de
        ld de,8
        add ix,de
        pop de
        ret
; A = a segment: the way onto the screen, the scale, the planes' distances in it
regime: ld hl,regtab
        add a,l
        ld l,a
        jr nc,1F
        inc h
1:      ld a,(hl)
        ld c,a
        and 3
        ld (scale),a
        ld b,a
        ld a,c
        dup 4
        rrca
        edup
        and 3
        ld e,a
        ld d,0
        ld hl,line0s
        add hl,de
        ld a,(hl)
        ld (line0),a
        ld a,c
        rrca
        rrca
        and 3
        ld (way),a
        ld hl,disttab
        ld de,NDIST*2
        inc b
        jr 3F
2:      add hl,de
3:      djnz 2B
        ld b,d
        ld c,e
        ld de,dist
        ldir
        ret

; A = a segment: its three keys -> the values and differences at its start
segment: ld l,a                         ; 12 bytes a key
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,keys
        add hl,de
        push hl
        pop ix
        ld iy,state
        ld b,6
1:      push bc
        ld e,(ix+0)
        ld d,(ix+1)
        ld l,(ix+12)
        ld h,(ix+13)
        or a
        sbc hl,de                       ; D1 = P1 - P0
        ld (s_d1),hl
        ex de,hl                        ; (HL = P0)
        ld de,(s_d1)                    ; v = P0 x 256 + D1 x 128
        sra d
        rr e
        ld a,0
        rra                             ; DE:A = D1 x 128
        ld (iy+0),a
        add hl,de
        ld (iy+1),l
        ld (iy+2),h
        ld e,(ix+12)                    ; D2 = P2 - P1 - D1
        ld d,(ix+13)
        ld l,(ix+24)
        ld h,(ix+25)
        or a
        sbc hl,de
        ld de,(s_d1)
        or a
        sbc hl,de
        ld (iy+6),l
        ld (iy+7),h
        sra h                           ; d = D1 x 16 + D2 / 2
        rr l
        ld c,h
        ld a,d
        rlca
        sbc a,a
        ex de,hl                        ; A HL = D1, DE = D2 / 2
        dup 4
        add hl,hl
        adc a,a
        edup
        ld b,a
        ld a,c
        rlca
        sbc a,a
        add hl,de
        adc a,b
        ld (iy+3),l
        ld (iy+4),h
        ld (iy+5),a
        inc ix
        inc ix
        ld de,8
        add iy,de
        pop bc
        djnz 1B
        ret

; ================================================================ the rotation
; HL = an angle, 8192 a turn, even (its high bits do not matter) -> DE = sine, BC = cosine, 1.14
sincos: ld b,h
        ld a,h
        and 7
        add a,SINTAB/256
        ld h,a
        ld e,(hl)
        inc l
        ld d,(hl)                       ; DE = the quarter's sine
        dec l
        xor a
        sub l
        ld l,a
        ld a,SINTAB/256*2+8
        sbc a,h
        ld h,a
        ld a,b
        ld c,(hl)
        inc l
        ld b,(hl)                       ; BC = its cosine
        and 0x18
        ret z
        cp 0x10
        jr z,2F
        jr nc,3F
        ld h,b                          ; 2nd quarter: cos, - sin
        ld l,c
        xor a
        sub e
        ld c,a
        sbc a,a
        sub d
        ld b,a
        ex de,hl
        ret
2:      xor a                           ; 3rd: both less than 0
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
        jp negbc
3:      ld h,d                          ; 4th: - cos, sin
        ld l,e
        xor a
        sub c
        ld e,a
        sbc a,a
        sub b
        ld d,a
        ld b,h
        ld c,l
        ret
neghl:  xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ret

; Ry(yaw) Rx(pitch) Rz(roll).  Every element is a sum of sines and cosines of sums of the
; angles; with w = yaw -+ roll: sin p cos w = (sin(p + w) + sin(p - w)) / 2 and so on
        macro SUMHALF                   ; HL = (HL + DE) / 2
        add hl,de
        sra h
        rr l
        endm
        macro DIFHALF
        or a
        sbc hl,de
        sra h
        rr l
        endm
        macro PLUSMINUS a1,a2
        ld hl,(a1)
        ld de,(a2)
        call sumdif
        endm
sumdif: push hl                         ; the sine, cosine of HL + DE and of HL - DE
        push de
        add hl,de
        call sincos
        ld (t_sa),de
        ld (t_ca),bc
        pop de
        pop hl
        or a
        sbc hl,de
        call sincos
        ld (t_sb),de
        ld (t_cb),bc
        ret
matrix: ld hl,(P_+2)
        ld de,(P_+4)
        push hl
        or a
        sbc hl,de
        ld (w_m),hl
        pop hl
        add hl,de
        ld (w_p),hl
        PLUSMINUS P_,w_m
        ld hl,(w_m)
        call sincos
        ld hl,(t_sa)                    ; cos (1 + sin p) / 2
        push de
        ld de,(t_sb)
        SUMHALF
        add hl,bc
        sra h
        rr l
        ld (t_a),hl
        pop de
        ld hl,(t_cb)                    ; sin (1 + sin p) / 2
        ld bc,(t_ca)
        or a
        sbc hl,bc
        sra h
        rr l
        SUMHALF
        ld (t_c),hl
        PLUSMINUS P_,w_p
        ld hl,(w_p)
        call sincos
        push de
        ld hl,(t_sa)                    ; cos (1 - sin p) / 2
        ld de,(t_sb)
        SUMHALF
        ld d,b
        ld e,c
        ex de,hl
        DIFHALF
        ld de,(t_a)
        ex de,hl                        ; HL = A, DE = B
        push hl
        add hl,de
        ld (M_),hl
        pop hl
        or a
        sbc hl,de
        ld (M_+14),hl
        pop bc                          ; sin (1 - sin p) / 2
        ld hl,(t_cb)
        ld de,(t_ca)
        DIFHALF
        ex de,hl
        ld h,b
        ld l,c
        DIFHALF
        ex de,hl                        ; DE = D
        ld hl,(t_c)
        push hl
        or a
        sbc hl,de
        ld (M_+2),hl
        pop hl
        add hl,de
        call neghl
        ld (M_+12),hl
        PLUSMINUS P_+2,P_
        ld hl,(t_sa)
        ld de,(t_sb)
        SUMHALF
        ld (M_+4),hl
        ld hl,(t_ca)
        ld de,(t_cb)
        SUMHALF
        ld (M_+16),hl
        PLUSMINUS P_+4,P_
        ld hl,(t_sa)
        ld de,(t_sb)
        SUMHALF
        ld (M_+6),hl
        ld hl,(t_ca)
        ld de,(t_cb)
        SUMHALF
        ld (M_+8),hl
        ld hl,(P_)
        call sincos
        call negde
        ld (M_+10),de
        ret

; ---- the eye in the ship's own space (64 << scale = 1), and the light there (8.8)
        macro EYE1 j
        ld de,(M_+2*j)
        ld bc,(P_+6)
        call smul
        push hl
        ld de,(M_+6+2*j)
        ld bc,(P_+8)
        call smul
        push hl
        ld de,(M_+12+2*j)
        ld bc,(P_+10)
        call smul
        pop de
        add hl,de
        pop de
        add hl,de
        call neghl
        ld (eye+2*j),hl
        endm
eyepos: EYE1 0
        EYE1 1
        EYE1 2
        ifndef ENDING
        LIGHT0
        ld (light),hl
        LIGHT1
        ld (light+2),hl
        LIGHT2
        ld (light+4),hl
        endif
        ret

        endif

; ================================================================ the corners
        ifndef FLY
rowx:   ROWX                            ; r_x, r_y, r_z, r_p -> the distances' and the places' parts
        ROWYZ
        ret
to_0:   ROWOUT 0
        ret
to_2:   ROWOUT 2
        ret
to_4:   ROWOUT 4
        ret
        macro MROW nr,at                 ; a row of the matrix at the scale: 8 units = 2048 << scale
        ld hl,(M_+6*nr)
        call toscale
        ld (r_x),hl
        ld hl,(M_+6*nr+2)
        call toscale
        ld (r_y),hl
        ld hl,(M_+6*nr+4)
        call toscale
        ld (r_z),hl
        ld hl,(P_+6+2*nr)
        ld (r_p),hl
        call rowx
        call to_at
        endm
toscale: ld a,(scale)                   ; HL >> (3 - scale)
1:      cp 3
        ret z
        sra h
        rr l
        inc a
        jr 1B

        endif

corners: xor a
        ld (anyout),a
        ifdef FLY
        macro ADDROW at                 ; the place added to all the ys, the xs, the zs
        ld bc,(P_+at)
        ld de,SC+at
        dup NCORN
        ld a,(hl)
        add a,c
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        adc a,b
        ld (de),a
        inc hl
        ld a,e
        add a,5
        ld e,a
        edup
        endm
        ld hl,(flyc)
        ADDROW 0
        ADDROW 2
        ADDROW 4
        else
        ld a,(way)
        cp 2
        jp z,faroff
        MROW 1,0
        MROW 0,2
        MROW 2,4
        endif
        ld a,(way)
        or a
        jp z,longway

; ---- all of them ahead, and not far outside: z to 0x2200..0x43FF, its reciprocal in 8 bits
        macro PMUL r,rh,rl              ; A, IYH = the reciprocal -> HL = r (signed) x it / 256
        add a,a                         ; (its top bit is always 1)
        ld h,rh
        ld l,rl
        dup 7
        add hl,hl
        adc a,a
        jr nc,1F
        add hl,r
        adc a,0
1:
        edup
        bit 7,rh
        jr z,1F
        sub iyh
1:      ld l,h
        ld h,a
        endm
        ld (pm_sp),sp
        ld sp,SC
        ld ix,SC
        ld a,(flyn)
        ld iyl,a
pm_1:   pop de                          ; y, x, z
        pop bc
        pop hl
        jr 2F
1:      add hl,hl
        sla e
        rl d
        sla c
        rl b
2:      ld a,h
        cp 0x22
        jr c,1B
        add hl,hl
        add hl,hl
        add hl,hl
        ld l,h
        ld a,RECTAB8/256
        adc a,0
        ld h,a
        ld a,(hl)
        ld iyh,a
        PMUL de,d,e                     ; 1/32 line
        ld de,80*32+16
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(line0)
        ld d,a
        add a,h
        ld (ix+1),a
        cp d
        sbc a,a
        and 1
        ifdef FLY
        ld a,160                        ; (below it, here: none is above)
        cp h
        sbc a,a
        and 1
        endif
        ld (pm_f),a                     ; above the window?
        ld a,iyh
        PMUL bc,b,c
        add hl,hl                       ; 1/256 byte
        ld de,40*256
        add hl,de
        ld (ix+2),l
        ld (ix+3),h
        ld a,h
        cp 80
        ld a,(pm_f)
        jr c,3F
        or 2
        bit 7,h
        jr nz,3F
        xor 2+8
3:      ld (ix+0),a
        ld hl,anyout
        or (hl)
        ld (hl),a
        ld de,6
        add ix,de
        dec iyl
        jp nz,pm_1
        ld sp,(pm_sp)
        ret

; ---- the long way: some may be behind, or anywhere
longway: ld hl,SC
        ld de,RAW
        ld bc,NCORN*6
        ldir
        ld iy,RAW
        ld a,(flyn)
        ld b,a
lw_1:   push bc
        ld e,(iy+4)
        ld d,(iy+5)
        ld a,iyl
        ld ixl,a
        ld ixh,SC/256
        ld a,d
        add a,0x80
        cp 0x80+NEARHI
        jr nc,2F
        ld a,255                        ; behind
        ld (ix+0),a
        ld (anyout),a
        jp 9F
2:      call recip
        ld e,(iy+2)
        ld d,(iy+3)
        ld c,(iy+0)
        ld b,(iy+1)
        call toscr
        ld ixh,SL/256
        ld (ix+0),l
        ld (ix+1),h
        ld (ix+2),e
        ld (ix+3),d
        ld ixh,SC/256
        ld a,(line0)
        ld c,a
        ld b,0                          ; B = the flag
        ld a,h
        add hl,bc
        rlca
        jr nc,1F
        inc b                           ; above
1:      ld (ix+1),l
        ld a,h                          ; can the filler take it?  Its line in a byte?
        or a
        jr nz,1F
        ld a,c                          ; (line 0 = 0: none below the window)
        or a
        jr nz,2F
        ld a,l
        cp 161
        jr c,2F
1:      set 2,b
2:      ld a,d
        rlca
        jr nc,1F
        set 1,b                         ; left
        jr 2F
1:      ld a,d
        cp 0x0A
        jr c,2F
        set 3,b                         ; right
2:      ld a,d                          ; its x in 127 bytes?
        add a,0x10
        cp 0x20
        jr c,1F
        set 2,b
1:      ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (ix+2),l
        ld (ix+3),h
5:      ld (ix+0),b
        ld a,(anyout)
        or b
        ld (anyout),a
9:      ld de,6
        add iy,de
        pop bc
        dec b
        jp nz,lw_1
        ret

        ifndef FLY
; ---- far off: the screen's x and y are linear in the ship's own.  About its middle (C):
; x = F (Cx + dx - tx dz) / Cz with tx = Cx / Cz; the rows of that instead of the matrix's
        macro FARC r                    ; HL = the middle's, at the scale
        ld hl,(M_+6*r+4)
        call toscale
        TIMESZJ
        ld de,(P_+6+2*r)
        add hl,de
        endm
        macro FAR1 r,j,kt               ; HL = M x K - M's third row x K tx
        ld de,(M_+12+2*j)
        ld bc,(kt)
        call smul
        push hl
        ld de,(M_+6*r+2*j)
        ld bc,(f_k)
        call smul
        pop de
        or a
        sbc hl,de
        endm
        macro FARK kt                   ; DE = the middle on the screen, 1/8 pixel -> kt = K tx
        ld h,d
        ld l,e
        dup 4
        add hl,hl
        edup
        TIMESK15
        ex de,hl
        ld bc,(f_k)
        call smul
        add hl,hl
        ld (kt),hl
        endm
faroff: FARC 2
        ex de,hl
        call recip
        ld a,(scale)                    ; K
        ld b,a
        ld a,(prK)
        add a,b
        ld hl,(prR)
        jr 2F
1:      srl h
        rr l
        inc a
2:      cp 2
        jr c,1B
        ld (f_k),hl
        FARC 0
        ex de,hl
        call persp
        push de
        FARK f_kx
        FAR1 0,0,f_kx
        ld (r_x),hl
        FAR1 0,1,f_kx
        ld (r_y),hl
        FAR1 0,2,f_kx
        ld (r_z),hl
        TIMESZJ
        ex de,hl
        pop hl                          ; 1/64 pixel
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de
        ld de,160*64
        add hl,de
        ld (r_p),hl
        call rowx
        call to_2
        FARC 1
        ex de,hl
        call persp
        push de
        FARK f_kx
        FAR1 1,0,f_kx
        add hl,hl
        add hl,hl
        ld (r_x),hl
        FAR1 1,1,f_kx
        add hl,hl
        add hl,hl
        ld (r_y),hl
        FAR1 1,2,f_kx
        add hl,hl
        add hl,hl
        ld (r_z),hl
        TIMESZJ
        ex de,hl
        pop hl                          ; 1/256 line
        dup 5
        add hl,hl
        edup
        or a
        sbc hl,de
        ld de,80*256+128
        add hl,de
        ld (r_p),hl
        call rowx
        jp to_0

        endif

; ---- the box around them: the outermost corners come first
bounds:
        ifndef FLY
        ld a,(way)
        or a
        jr nz,1F
        endif
        ld hl,160                       ; the long way: none, the faces widen it as they come
        ld (b_min),hl
        ld hl,80
        ld (b_left),hl
        ret
        ifndef FLY
1:      ld hl,SC+1
        ld de,0xFF00                    ; D, E = the lines; B, C = the columns, + 128
        ld b,d
        ld c,e
        ld ixl,NBOX
2:      ld a,(hl)
        cp d
        jr nc,3F
        ld d,a
3:      cp e
        jr c,4F
        ld e,a
4:      inc l
        inc l
        ld a,(hl)
        add a,0x80
        cp b
        jr nc,5F
        ld b,a
5:      cp c
        jr c,6F
        ld c,a
6:      ld a,l
        add a,4
        ld l,a
        dec ixl
        jr nz,2B
        ld a,(line0)
        ld h,a
        ld a,d
        sub h
        jr nc,1F
        xor a
1:      ld (b_min),a
        ld a,e
        sub h
        jr nc,1F
        xor a
1:      inc a
        ld (b_max),a
        ld a,b
        call column
        and 0xFE
        ld (b_left),a
        ld a,c
        call column
        add a,2
        and 0xFE
        ld (b_right),a
        ret
column: sub 0x80                        ; held in the window
        jr nc,1F
        xor a
1:      cp 79
        ret c
        ld a,79
        ret

        endif

; DE = x, BC = y, by the reciprocal -> DE = screen x, 1/8 pixel, HL = line
toscr:  push bc
        call persp
        ld hl,160*8
        add hl,de
        ex (sp),hl
        ex de,hl
        call persp
        ld hl,80*8+4
        add hl,de
        sra h
        rr l
        sra h
        rr l
        sra h
        rr l
        pop de
        ret

; ================================================================ the faces
        ifdef FLY
faces:  ld a,(flyl)                     ; -> VIS: the face, its grey; 0 ends
        add a,a
        ld l,a
        ld h,0
        ld de,flylists
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld de,vis
        ld a,(hl)
        or a
        jr nz,1F
        ld (de),a                       ; nothing
        ret
1:      ldi
        ldi
        ld a,(hl)
        or a
        jr nz,1B
        ld (de),a
        ret
        else
; which of them look at the eye -> VIS: the face, its grey; 0 ends
        macro SIDEOF p                  ; minus: the eye is behind the plane
        EYE_p
        ld de,(D_p)
        or a
        sbc hl,de
        endm
        macro FACE p,fac,base
        LIT_p
        ld a,base
        ld c,fac&255
        call face1
        endm
face1:
        ifdef ENDING                    ; its grey
        ld h,f_hull0/256
        ld l,c
        dec l
        ld b,(hl)
        else
        add a,h                         ; its light to one of the 7 greys
        ld b,0
        cp STEP0
        jr c,9F
        inc b
        cp STEP1
        jr c,9F
        inc b
        cp STEP2
        jr c,9F
        inc b
        cp STEP3
        jr c,9F
        inc b
        cp STEP4
        jr c,9F
        inc b
        cp STEP5
        jr c,9F
        inc b
        endif
9:      ld hl,(visp)
        ld (hl),c
        inc l
        ld (hl),b
        inc l
        ld (visp),hl
        ret

faces:  ld hl,vis
        ld (visp),hl
        SIDEOF PODBOT                   ; what both pods share
        add hl,hl
        ld a,0
        rla
        ld (podf),a
        SIDEOF PODTOP
        add hl,hl
        ld a,(podf)
        rla
        ld (podf),a
        SIDEOF PODFRONT
        add hl,hl
        ld a,(podf)
        rla
        ld (podf),a
        ld hl,(eye)                     ; the parts, the farthest first: by which side of
        ld de,(D_1)                     ; the planes x = 1 and x = 2.12 the eye is
        or a
        sbc hl,de
        jp p,1F
        ld hl,(eye)
        add hl,de
        jp m,2F
        call lefts
        call rights
        call hull
        jr 9F
1:      call lefts                      ; far on the right
        call hull
        call rights
        jr 9F
2:      call rights
        call hull
        call lefts
9:      ld hl,(visp)
        ld (hl),0
        ret

        ifdef ENDING
        macro HULL plane,fac
        SIDEOF plane
        ld c,fac&255
        call p,face1
        endm
hull:   HULL FRONT,f_hull0
        HULL BELLY,f_hull1
        HULL DECK,f_hull2
        HULL REAR,f_hull3
        HULL SIDER,f_hull4
        HULL BACKR,f_hull5
        HULL SIDEL,f_hull6
        HULL BACKL,f_hull7
        ret
        else
hull:   ld a,(eye+5)
        rlca
        jr nc,1F
        ld hl,(light+4)
        call neghl
        ld a,GREY
        ld c,f_hull0&255
        call face1
1:      SIDEOF HULLBOT
        jp m,1F
        FACE HULLBOT,f_hull1,GREY
1:      SIDEOF HULLTOP
        jp m,1F
        FACE HULLTOP,f_hull2,GREY
1:      SIDEOF SIDER
        jp m,1F
        FACE SIDER,f_hull3,GREY
1:      SIDEOF BACKR
        jp m,1F
        FACE BACKR,f_hull4,GREY
1:      SIDEOF SIDEL
        jp m,1F
        FACE SIDEL,f_hull5,GREY
1:      SIDEOF BACKL
        ret m
        FACE BACKL,f_hull6,GREY
        ret
        endif

rights: ld hl,(eye)
        ld de,(D_IN)
        or a
        sbc hl,de
        jp p,1F
        call podr                       ; the pod is the farther one
        jp wingr
1:      call wingr
podr:   xor a
        call podboth
        ld hl,(eye)
        ld de,(D_IN)
        or a
        sbc hl,de
        jp p,1F
        ld hl,(light)
        call neghl
        ld a,GREY
        ld c,f_podr4&255
        jp face1
1:      ld hl,(eye)
        ld de,(D_OUT)
        or a
        sbc hl,de
        ret m
        ld hl,(light)
        ld a,GREY
        ld c,f_podr5&255
        jp face1
lefts:  ld hl,(eye)
        ld de,(D_IN)
        add hl,de
        jp m,1F
        call podl
        jp wingl
1:      call wingl
podl:   ld a,f_podl0-f_podr0
        call podboth
        ld hl,(eye)
        ld de,(D_IN)
        add hl,de
        add hl,hl
        jr c,1F
        ld hl,(light)
        ld a,GREY
        ld c,f_podl4&255
        jp face1
1:      ld hl,(eye)
        ld de,(D_OUT)
        add hl,de
        add hl,hl
        ret nc
        ld hl,(light)
        call neghl
        ld a,GREY
        ld c,f_podl5&255
        jp face1
wingr:  SIDEOF WINGR                    ; its upper or its lower side
        jp m,1F
        FACE WINGR,f_wingr0,WINGREY
        ret
1:      LIT_WINGR
        call neghl
        ld a,WINGREY
        ld c,f_wingr1&255
        jp face1
wingl:  SIDEOF WINGL
        jp m,1F
        FACE WINGL,f_wingl0,WINGREY
        ret
1:      LIT_WINGL
        call neghl
        ld a,WINGREY
        ld c,f_wingl1&255
        jp face1
        macro PFACE p,fac
        LIT_p
        ld a,(podo)
        add a,fac&255
        ld c,a
        ld a,GREY
        call face1
        endm
podboth: ld (podo),a                    ; the four faces both pods have alike; A to the left one's
        ld a,(eye+5)
        rlca
        jr nc,1F
        ld hl,(light+4)
        call neghl
        ld a,(podo)
        add a,f_podr0&255
        ld c,a
        ld a,GREY
        call face1
1:      ld a,(podf)
        and 4
        jr nz,1F
        PFACE PODBOT,f_podr1
1:      ld a,(podf)
        and 2
        jr nz,1F
        PFACE PODTOP,f_podr2
1:      ld a,(podf)
        rrca
        ret c
        PFACE PODFRONT,f_podr3
        ret

        endif

        include "faces.inc"

; ================================================================ tables
        include "math.inc"
        ifdef FLY
PATTAB: PATTERNS
        assert PATTAB/256 == (PATTAB+5)/256
        FLYLISTS
        FLYREGS
        FLYPATH
        else
        SHIPTABLES
line0s: LINE0S
        assert PATTAB/256 == (PATTAB+13)/256
keys:   KEYDATA
        ifdef ENDING
hortab: HORIZONS
        endif
        align 256
LTLO:   LINETABS
        ifdef ENDING
LTC:    LINETABC
        endif
        ifndef ENDING
STARI:  STARINDEX
        endif
        endif
        ds (0x800-$)&0x7FF
SQPAGE: SQUARES_LO
SQLO    equ SQPAGE+256                  ; n x n / 4 for n = - 256 to 511
MSKTAB: MASKS
        SQUARES_HI
SQHI    equ SQLO+0x400
        ifndef FLY
SINTAB: SINES
        else
        defb 0
        endif
        assert ($&255) != 0             ; (a face's low byte is never 0)
        SHIPFACES
        assert f_hull0/256 == ($-1)/256
        ds (0x800-$)&0x7FF
RECTAB8: RECIP8
        SHIPREC
        SHIPDIV
        assert $ <= 0x4000
        ds 0x4000-$

; ================================================================ the page after it: what goes to RAM
        org 0xC000                      ; (run from the upper ROM: farup; page 0 stays the lower ROM)
        ds 0x100
; ---- make ready: the filler and the lines' addresses into RAM, nothing drawn yet
        ld hl,s_b
        ld de,FILL
        ld bc,e_b-FILL
        ldir
        ld hl,VARS
        ld de,VARS+1
        ld bc,VAREND-VARS-1
        ld (hl),0
        ldir
        ld a,0xFF
        ld (s_seg),a
        ld (p_grey),a
        ld a,NCORN
        ld (flyn),a
        ifndef ENDING
        ld hl,LTLO2                     ; the other buffer's
        ld de,LTC
        ld bc,512
        ldir
        ld hl,LTC+256
        ld b,c
1:      set 7,(hl)
        inc l
        djnz 1B
        endif
        ld hl,FADR+318                  ; line 0's
        ld de,LTLO2
        ld b,160
1:      ld a,(de)
        ld (hl),a
        set 3,h                         ; FADR2: 0x8A00 for 0x8600
        res 2,h
        ld (hl),a
        inc l
        inc d
        ld a,(de)
        dec d
        or 0x80
        ld (hl),a
        res 3,h
        set 2,h
        and 0x7F
        ld (hl),a
        dec hl
        dec hl
        dec hl
        inc e
        djnz 1B
        ld hl,whole                     ; both pictures are mode 1's yet: drawn anew, all of them
        ld de,box_a
        ld bc,8
        ldir
        ifdef ENDING
        ret
        else
        ld a,(rompage)                  ; its greys
        push af
        or 0x18
        call 2F
        ld hl,greys
        ifdef FLY
        ld de,ASIC_PAL+26
        ld bc,6
        else
        ld de,ASIC_PAL+8
        ld bc,14
        endif
        ldir
        pop af
2:      ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
greys:  SHIPPENS
        endif
whole:  defb 0,160,0,80, 0,160,0,80

        align 256
LTLO2:  ds 0
        LINETABS
s_b:    phase FILL
        include "polyfast.inc"
        ds (256-64-$)&255
        dup 160                         ; an edge, a line a step: SP into the line table
        push hl
        add hl,de
        edup
edendf: jp (iy)
        assert (edendf&255) == 0
        ds -$&255
MSKR:   MASKSR                          ; a right edge reaches a little further: no sky between two faces
e_b:
        assert $ <= 0xA400
        dephase
        ds 0x10000-$                     ; (the page's end: 0xFFFF)

        org VARS
vis:    ds 32
XV:     ds 2*NXS
YV:     ds 2*NYS
PV:     ds 2*NYZ
r_x:    defw 0
r_y:    defw 0
r_z:    defw 0
r_p:    defw 0
M_:     ds 18
P_:     ds 12
eye:    ds 6
light:  ds 6
dist:   ds NDIST*2
w_m:    defw 0
w_p:    defw 0
t_sa:   defw 0
t_ca:   defw 0
t_sb:   defw 0
t_cb:   defw 0
t_a:    defw 0
t_c:    defw 0
f_k:    defw 0
f_kx:   defw 0
pm_sp:  defw 0
pm_f:   defb 0
anyout: defb 0                  ; all the flags together
line0:  defb 0
way:    defb 0
scale:  defb 0
podf:   defb 0
podo:   defb 0
visp:   defw 0
p_grey: defb 0
state:  ds 48
s_seg:  defb 0
s_step: defb 0
s_d1:   defw 0
sh_was: defw 0
c_f:    defw 0
b_min:  defb 0
b_max:  defb 0
b_left: defb 0
b_right: defb 0                 ; (b_min, b_max, b_left, b_right in a row)
box_a:  ds 4                    ; first line, past the last, first column, past the last
box_b:  ds 4
cl_j:   defw 0
flyl:   defb 0
flyn:   defb 0
flyc:   defw 0
cl_e:   defb 0
cl_x:   defb 0
cl_sp:  defw 0
f_cnt:  defb 0
f_out:  defw 0
c_in:   defw 0
c_to:   defw 0
c_edge: defw 0
c_axis: defb 0
c_d0:   defw 0
c_d1:   defw 0
c_v0:   defw 0
cutlist: ds 24
        assert cutlist/256 == ($-1)/256
prR:    defw 0
prK:    defb 0
VAREND:
        assert $ <= FILL
