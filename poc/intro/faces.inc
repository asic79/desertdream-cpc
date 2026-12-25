; faces.inc - the list VIS (a face's low byte, its grey; 0 ends) onto the screen: what lies in the
; window straight to polyfast.inc, what goes out of it through its clipping, what comes behind
; the eye or is far outside cut here first, at the near plane and at the window's edges.
; The part brings: SC, RAW, SL, PL, CUTAT, NEARHI; PATTAB; the faces in one page (f_hull0);
; toscr, recip, smq15; its variables.
; ================================================================ every one onto the screen
draw:   ld a,(buf)                      ; 0x40 or 0xC0: the fillers' line addresses
        rlca
        ld a,0xD4
        jr nc,1F
        ld a,0xDC
1:      call setbuf
        ld a,(line0)
        call setline
        ld hl,vis
1:      ld a,(hl)
        or a
        ret z
        ld e,a
        inc l
        ld a,(hl)
        inc l
        push hl
        ld hl,p_grey
        cp (hl)
        jr z,2F
        ld (hl),a
        add a,a
        add a,PATTAB&255
        ifdef UNI                       ; (f_pat, after p_grey: the ending's patterns after the melon's)
        inc hl
        add a,(hl)
        endif
        ld l,a
        ld h,PATTAB/256
        ld c,e
        ld e,(hl)
        inc l
        ld d,(hl)
        call setpat
        ld e,c
2:      ld d,f_hull0/256
        ld a,(anyout)
        or a
        jr z,4F
        ld a,(de)                       ; one of its corners outside, or behind?
        ld b,a
        ld c,e
        ld h,SC/256
        xor a
3:      inc e
        ex af,af'
        ld a,(de)
        dec a
        ld l,a
        ex af,af'
        or (hl)
        djnz 3B
        ld e,c
        jr z,4F
        push af                         ; all of them past the same edge: nothing to see
        ld a,(de)
        ld b,a
        ld c,1+2+8+16
3:      inc e
        ld a,(de)
        dec a
        ld l,a
        ld a,(hl)
        cp 255
        jr z,3F                         ; (behind: who knows)
        and c
        ld c,a
        djnz 3B
        or a
        jr z,3F
        pop af
        jr 5F
3:      pop af
        ld b,a
        pop hl                          ; DE = the face again
        push hl
        dec l
        dec l
        ld e,(hl)
        ld a,(way)
        or a
        ifdef FLY
        jr nz,dr_w
        else
        jr nz,3F
        endif
        bit 2,b
        jr nz,6F
dr_w:   call widen
3:      call polyfc
        jr 5F
6:      call cutface
        jr 5F
4:
        ifdef FLY
        call widen
        else
        ld a,(way)
        or a
        call z,widen
        endif
        call polyf
5:      pop hl
        jp 1B

; ---- DE = a face: cut at the near plane, then at the window's edges, then filled as the others
cutface: ld hl,PL
        ld (f_out),hl
        ld a,(de)
        ld b,a
        xor a
        ld (f_cnt),a
1:      inc e
        push bc
        push de
        ld a,(de)
        dec a
        ld iyl,a                        ; from
        ld iyh,SC/256
        inc e
        ld a,(de)
        dec a
        ld ixl,a                        ; to
        ld ixh,SC/256
        ld a,(iy+0)
        inc a
        ld c,a                          ; 0 = behind
        push bc
        call nz,cornerout
        pop bc
        ld a,(ix+0)
        inc a
        jr z,2F
        ld a,c                          ; that one ahead
        or a
        jr nz,4F
        jr 3F
2:      ld a,c
        or a
        jr z,4F
        ld a,ixl                        ; IY the one behind
        ld b,iyl
        ld iyl,a
        ld a,b
        ld ixl,a
3:      ld ixh,RAW/256
        ld iyh,RAW/256
        call cut
4:      pop de
        pop bc
        djnz 1B
        ld hl,PL
        ld (c_in),hl
        ld a,(f_cnt)
        cp 3
        ret c
        ld b,a
        ld c,0                          ; C: which edges it crosses
1:      inc hl
        ld a,(hl)
        rlca
        jr nc,2F
        set 2,c                         ; left
        jr 3F
2:      cp 0x14
        jr c,3F
        set 3,c                         ; right
3:      inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        rlca
        jr nc,4F
        set 0,c                         ; top
        jr 5F
4:      or a
        jr nz,6F
        ld a,e
        cp 161
        jr c,5F
6:      set 1,c                         ; bottom
5:      djnz 1B
        ld hl,PL+64
        ld (c_to),hl
        ld hl,edges
        ld b,4
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        rrc c
        jr nc,2F
        push hl
        push bc
        push de
        pop iy
        ld de,4
        add iy,de
        ld e,(iy-4)                     ; the edge's place, and which coordinate it is of
        ld d,(iy-3)
        ld (c_edge),de
        ld a,(iy-2)
        ld (c_axis),a
        call clip1
        pop bc
        pop hl
        ld a,(f_cnt)
        cp 3
        ret c
2:      djnz 1B
        ld b,a                          ; into the corners' page, after the ship's
        ld a,(f_cnt)
        ld b,a
        ld hl,(c_in)
        ld de,SC+CUTAT
1:      push bc
        ld c,(hl)                       ; x
        inc hl
        ld b,(hl)
        inc hl
        ld a,b                          ; on the left edge: just outside, as 80 is on the right, so
        or c                            ; that the steps' rounding is held within the window
        jr nz,2F
        dec bc
2:      ld a,(line0)
        add a,(hl)
        ld (de),a
        inc e
        inc hl
        inc hl
        ld a,c
        add a,a
        rl b
        add a,a
        rl b
        add a,a
        rl b
        ld (de),a
        inc e
        ld a,b
        ld (de),a
        inc e
        pop bc
        djnz 1B
        ld de,cutlist
        ld a,(f_cnt)
        ld (de),a
        ld c,a
        ld b,2
1:      push bc
        ld b,c
        ld a,SC+CUTAT&255
2:      inc e
        ld (de),a
        add a,3
        djnz 2B
        pop bc
        djnz 1B
        ld de,cutlist
        call widen
        jp polyfc
; DE = a face: the box in this picture around what is in the window of it too (kept: DE)
widen:  push de
        ld a,(de)
        ld b,a
        ld h,SC/256
1:      inc e
        ld a,(de)
        ld l,a
        ld a,(line0)
        ld c,a
        ld a,(hl)                       ; its line
        inc l
        inc l
        sub c
        jr nc,2F
        xor a
2:      ld c,(hl)                       ; its column
        bit 7,c
        jr z,2F
        ld c,0
2:
        ld hl,b_min
        cp (hl)
        jr nc,2F
        ld (hl),a
2:      ld hl,b_max
        cp (hl)
        jr c,3F
        ld (hl),a
3:      ld a,c
        ld hl,b_left
        cp (hl)
        jr nc,4F
        and 0xFE
        ld (hl),a
        ld a,c
4:      ld hl,b_right
        cp (hl)
        jr c,5F
        add a,2
        and 0xFE
        cp 80
        jr c,6F
        ld a,80
6:      ld (hl),a
5:      ld h,SC/256
        djnz 1B
        pop de
        ret
; a window's edge: its place, the coordinate (0 = x, 2 = y), then: DE = a corner -> HL = how far inside
edges:  defw e_top,e_bot,e_left,e_right
e_top:  defw 0,2
        ld h,d
        ld l,e
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
e_bot:  defw 160,2
        inc de
        inc de
        ld a,(de)
        ld l,a
        inc de
        ld a,(de)
        ld h,a
        dec de
        dec de
        dec de
        push de
        ex de,hl
        ld hl,160
        or a
        sbc hl,de
        pop de
        ret
e_left: defw 0,0
        ld h,d
        ld l,e
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
e_right: defw 320*8,0
        ld a,(de)
        ld l,a
        inc de
        ld a,(de)
        ld h,a
        dec de
        push de
        ex de,hl
        ld hl,320*8
        or a
        sbc hl,de
        pop de
        ret
jpiy:   jp (iy)
; the polygon at (c_in) with what is outside one edge cut off, to (c_to); they change places
clip1:  ld hl,(c_to)
        ld (f_out),hl
        ld a,(f_cnt)
        ld b,a
        xor a
        ld (f_cnt),a
        ld a,b
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,(c_in)
        add hl,de
        ex de,hl                        ; from the last one
        call jpiy
        ld (c_d0),hl
        ld (c_v0),de
        ld de,(c_in)
1:      push bc
        call jpiy
        ld (c_d1),hl
        push de
        ld a,(c_d0+1)
        xor h
        jp p,2F
        call cross
        pop de
        push de
        ld hl,(c_d1)
2:      bit 7,h
        jr nz,3F
        ex de,hl
        ld de,(f_out)
        dup 4
        ldi
        edup
        ld (f_out),de
        ld hl,f_cnt
        inc (hl)
3:      pop de
        ld (c_v0),de
        ld hl,(c_d1)
        ld (c_d0),hl
        inc de
        inc de
        inc de
        inc de
        pop bc
        djnz 1B
        ld hl,(c_in)
        ld de,(c_to)
        ld (c_in),de
        ld (c_to),hl
        ret
; DE = the corner after (c_v0), on the other side: where the edge is crossed, from the inner one
cross:  ld bc,(c_d1)
        ld a,b
        rlca
        ld hl,(c_v0)
        ld ix,(c_d0)
        jr c,1F
        ex de,hl                        ; HL = the inner one, IX how far in; DE the outer, BC
        push ix
        push bc
        pop ix
        pop bc
1:      push de
        push hl
        push ix
        pop hl
        push hl
        or a
        sbc hl,bc
        ld b,h
        ld c,l
        pop hl
        call share
        pop hl
        call other
        ex (sp),hl
        call other
        pop de                          ; DE inner's, HL outer's
        call between
        ld hl,(f_out)                   ; DE = the other coordinate there
        ld bc,(c_edge)
        ld a,(c_axis)
        or a
        jr z,1F
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),c
        inc hl
        ld (hl),b
        jr 2F
1:      ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
2:      inc hl
        ld (f_out),hl
        ld hl,f_cnt
        inc (hl)
        ret
other:  ld a,(c_axis)                   ; HL = a corner -> its coordinate along the edge
        xor 2
        add a,l
        ld l,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
cornerout: dec a                        ; IY = a corner on the screen: into the polygon
        jr z,1F
        ld iyh,SL/256
        ld l,(iy+0)
        ld h,(iy+1)
        ld e,(iy+2)
        ld d,(iy+3)
        ld iyh,SC/256
        jr point
1:      ld e,(iy+2)
        ld d,(iy+3)
        dup 3
        srl d
        rr e
        edup
        ld a,(line0)
        ld l,a
        ld a,(iy+1)
        sub l
        ld l,a
        ld h,0
point:  push hl                         ; DE = x, HL = y
        ld hl,(f_out)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (f_out),hl
        ld hl,f_cnt
        inc (hl)
        ret
; from IY (behind the near plane) to IX: where it goes through
cut:    ld e,(iy+4)
        ld d,(iy+5)
        ld l,(ix+4)
        ld h,(ix+5)
        or a
        sbc hl,de
        ld b,h
        ld c,l                          ; BC = the whole way
        ld hl,NEARHI*256
        or a
        sbc hl,de                       ; HL = the way to the plane, less
        call share
        ld e,(iy+0)
        ld d,(iy+1)
        ld l,(ix+0)
        ld h,(ix+1)
        call between
        push de
        ld e,(iy+2)
        ld d,(iy+3)
        ld l,(ix+2)
        ld h,(ix+3)
        call between
        push de
        ld de,NEARHI*256
        call recip
        pop de
        pop bc
        call toscr
        jp point
share:  ld de,0                         ; HL / BC (more than it), 1.15 -> c_f
        ld a,15
1:      add hl,hl
        or a
        sbc hl,bc
        jr nc,2F
        add hl,bc
2:      ccf
        rl e
        rl d
        dec a
        jr nz,1B
        ld (c_f),de
        ret
between: push de                        ; DE + (HL - DE) x the share
        or a
        sbc hl,de
        ex de,hl
        ld bc,(c_f)
        call smq15
        pop hl
        add hl,de
        ex de,hl
        ret

