; polyfast.inc - a convex polygon wholly inside the window (runs in RAM: it patches itself).
; Corners on the page SC: line, x (2 bytes, 256 = a byte of the screen).  Both chains of
; edges are stepped by PUSH into a left and a right table, a word a line, the last line
; lowest; the fill reads them with POP from the last line up.  It knows no line number:
; the screen's line addresses are tables at a fixed distance, found from SP.
; An interrupt only touches the two bytes below SP: not written yet, or used already.
FLT     equ 0x8000                      ; left: line y at + 2 x (159 - y)
FRT     equ 0x8200                      ; right
FADR    equ 0x8600                      ; the lines' addresses: FRT with bit 2 of the page set;
FADR2   equ 0x8A00                      ; with bit 3: the buffer at 0xC000

; X (DE) x Y (BC), unsigned -> HL = the product / 65536, by squares: f(x + y) - f(x - y)
; with f(n) = n x n / 4; A, IX are lost, it patches itself
        macro HIGH2 x,y                 ; -> A = x * y / 256
        ld a,x
        sub y
        ld l,a
        ld a,SQHI/256
        sbc a,0
        ld h,a
        ld a,(hl)
        ld ixl,a
        ld a,x
        add a,y
        ld l,a
        ld a,SQHI/256
        adc a,0
        ld h,a
        ld a,(hl)
        sub ixl
        endm
        macro UMULH
        HIGH2 d,c
        ld (.t2+1),a
        HIGH2 e,b
.t2:    add a,0
        ld (.t3+1),a
        ld a,0
        adc a,a
        ld (.t4+1),a
        ld a,d
        sub b
        ld l,a
        ld a,SQLO/256
        sbc a,0
        ld h,a
        ld a,(hl)
        ld ixl,a
        set 2,h
        ld a,(hl)
        ld ixh,a
        ld a,d
        add a,b
        ld l,a
        ld a,SQLO/256
        adc a,0
        ld h,a
        ld a,(hl)
        sub ixl
        ld ixl,a
        set 2,h
        ld a,(hl)
        sbc a,ixh
        ld h,a
        ld a,ixl
.t3:    add a,0
        ld l,a
        ld a,h
.t4:    adc a,0
        ld h,a
        endm

; DE x BC, signed -> HL = the product / 65536
smul:   ld a,d
        xor 0x80
        ld d,a
        ld a,b
        xor 0x80
        ld b,a
        UMULH
        ld a,e                          ; both were 32768 too much
        add a,c
        ld e,a
        ld a,d
        adc a,b
        rra
        ld d,a
        ld a,e
        rra
        ld e,a
        or a
        sbc hl,de
        ld a,h
        add a,0x40
        ld h,a
        ret

; DE = a face: n, the places of its corners' lines, twice over, counter-clockwise on the screen
        macro POLY id,clip
        ld a,(de)
        ld ixh,a
        ld (pf_n_id+1),a
        inc e
        ld h,SC/256
        ld bc,0x00FF                    ; C the top, B the bottom
1:      ld a,(de)
        ld l,a
        ld a,(hl)
        cp c
        jr nc,2F
        ld c,a
        ld ixl,e
2:      cp b
        jr c,3F
        ld b,a
3:      inc e
        dec ixh
        jr nz,1B
        ld a,b
        sub c
        ret z
        ret c
        if clip                         ; above the window: from its first line on
b1_id:  ld a,0                          ; (patched: what is line 0)
        cp b
        ret nc
        cp c
        jr c,4F
        ld c,a
4:
        ifdef BELOW
        ld a,c
b6_id:  cp 160                          ; (patched: the line after the last) all of it below
        ret nc
        endif
        endif
        ld a,ixl
        ld e,a                          ; the first chain forward from the top
        ld (pf_lst_id+1),a
        ld (pf_sp+1),sp
        ld a,b
        dec a
        ld (pf_y_id+1),a
b2_id:  ld a,160                        ; (patched: the line after the last)
        sub c
        add a,a
        ld l,a
        ld a,FLT/256
        adc a,0
        ld h,a
        inc l                           ; above the top: no line
        ld (hl),0xFF
        dec l
        ld sp,hl
        ld a,h
        add a,2
        ld h,a
        ld (pf_rsp_id+1),hl
        ld h,SC/256
        ld a,0x1C                       ; inc e
        ld (pc_dir_id),a
        ld bc,pf_right_id
        ld (pc_end_id+1),bc
        ld iy,pc_exx_id
; ---- a chain: DE the list at its top corner, SP the table; down until it turns
pc_go_id: ld a,(de)
        ld l,a
        ld a,(hl)
        ld ixh,a                        ; IXH = the line here, BC = x
pc_flat_id: inc l
        ld c,(hl)
        inc l
        ld b,(hl)
pc_next_id: 
pc_dir_id: inc e                           ; (patched: the way round)
        ld a,(de)
        ld l,a
        ld a,(hl)
        ld ixl,a
        sub ixh
pc_end_id: jp c,0                          ; (patched)
        jr z,pc_flat_id
        if clip
        ld a,ixl
b3_id:  cp 1                            ; (patched: line 1) all of it above?
        jr nc,1F
        ld ixh,a
        jr pc_flat_id
1:      sub ixh
        endif
        ld (pc_x0_id+1),bc
        inc l
        ld c,(hl)
        inc l
        ld b,(hl)
        ld (pc_x1_id+1),bc
        ld ixh,ixl
        exx
pc_x0_id: ld de,0
pc_x1_id: ld hl,0
        if clip                         ; an end left or right of the window?
        ld b,a
        ld a,d
        cp 80
        jr nc,1F
        ld a,h
        cp 80
        jr c,3F
        jr 2F
1:      ld a,h
        cp 80
        jr c,2F
        xor d
        jp m,2F
        bit 7,h                         ; both, on the same side: its edge all the way
        ld hl,80*256
        jr z,1F
        ld h,l
1:      ld a,ixh
b5_id:  sub 0                           ; (patched: line 0)
        cp b
        jr nc,1F
        ld b,a
1:      push hl
        djnz 1B
        exx
        jp pc_next_id
2:      ld iy,pc_lim
3:      ld a,b
        or a
        endif
        sbc hl,de                       ; HL = the way across, A = the lines
        dec a
        jr nz,pc_many_id
        sra h                           ; one line: its middle
        rr l
        add hl,de
        push hl
        if clip
        ld a,1
        ld (pc_cnt+1),a
        jp (iy)
        endif
pc_exx_id: exx
        jp pc_next_id
        if clip
pc_lim: ld iy,pc_exx_id                 ; one end outside: the columns held within 0..80
        ld hl,1
        add hl,sp
pc_cnt: ld b,0
1:      ld a,(hl)
        cp 80
        jr nc,3F
2:      inc hl
        inc hl
        djnz 1B
        exx
        jp pc_next_id
3:      rlca
        ld a,80
        jr nc,4F
        xor a
4:      ld (hl),a
        dec hl
        ld (hl),0
        inc hl
        jr 2B
        endif
pc_many_id: inc a
        ld b,a
        ld c,h                          ; the sign
        bit 7,h
        jr z,1F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
1:      ld a,h
        or a
        jp nz,pc_long_id
        ld a,b
        cp 17
        jp nc,pc_long_id
        add a,DIV8T&255                 ; under 4 pixels across, up to 16 lines: one product
        ld e,a
        ld d,DIV8T/256
        ld a,(de)
        ld e,a
        ld d,l
        ld a,d
        sub e
        ld l,a
        ld a,SQHI/256
        sbc a,0
        ld h,a
        ld a,(hl)
        ld (pc_m_id+1),a
        ld a,d
        add a,e
        ld l,a
        ld a,SQHI/256
        adc a,0
        ld h,a
        ld a,(hl)
pc_m_id: sub 0
        ld e,a
        ld d,0
pc_sign_id: bit 7,c
        jr z,1F
        xor a
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
1:      ld h,d                          ; DE = the step a line; from the first line's middle
        ld l,e
        sra h
        rr l
        ld a,b
        ld bc,(pc_x0_id+1)
        add hl,bc
        ld b,a
        if clip
        ld a,ixh
b4_id:  sub 0                           ; (patched: line 0)
        cp b
        jr nc,4F
        ld c,a                          ; so many lines are in the window: on by the others
        ld a,b
        sub c
        ld b,c
        ld (pc_s_id+1),hl
        ld hl,0
        dup 8
        add hl,hl
        rla
        jr nc,1F
        add hl,de
1:
        edup
        ld a,b
pc_s_id: ld bc,0
        add hl,bc
        ld b,a
4:      ld a,b
        ld (pc_cnt+1),a
        endif
        cp 7
        jr nc,2F
1:      push hl
        add hl,de
        djnz 1B
        jp (iy)
2:      xor a                           ; into the steps, so many from their end
        sub b
        ld c,a
        sbc a,a
        ld b,a
        sla c
        rl b
        ld a,b
        add a,edendf/256
        ld b,a
        ld (pc_j_id+1),bc
pc_j_id: jp 0
pc_long_id: ld (pc_k_id+1),bc
        ld a,ixh
        ld (pc_y_id+2),a
        ex de,hl                        ; DE = the way; BC = 65536 / lines
        ld l,b
        ld h,0
        add hl,hl
        ld bc,DIVTAB
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        UMULH
        ex de,hl
pc_k_id: ld bc,0
pc_y_id: ld ixh,0
        jp pc_sign_id

pf_right_id: ld (pf_fsp_id+1),sp              ; the fill's start: the last line's entry
        ifdef BELOW
        if clip                         ; below the window: the window's last line's (up to 94 lines
        ld a,(pf_fsp_id+2)              ; more went under the tables, over rows not shown)
        cp FLT/256
        jr nc,1F
        ld a,FLT/256                    ; (H is the corners' page)
        ld (pf_fsp_id+2),a
        xor a
        ld (pf_fsp_id+1),a
        ld a,159                        ; from that line's pattern on (line 0 has an even number)
        ld (pf_y_id+1),a
        assert (FLT&255) == 0
1:
        endif
        endif
pf_rsp_id: ld sp,0
pf_lst_id: ld a,0                          ; the other chain backward from the top, one round on
pf_n_id: add a,0
        ld e,a
        ld a,0x1D                       ; dec e
        ld (pc_dir_id),a
        ld bc,pf_fsp_id
        ld (pc_end_id+1),bc
        jp pc_go_id
pf_fsp_id: ld sp,0
        ld ix,fs_e                      ; (the high bytes: the steps' pages)
        ld iy,fs_o
        ld b,MSKR/256                   ; (the right edges' masks)
pf_y_id: ld a,0
        rrca
        jp c,fl_o
        jp fl_e
        endm
polyf:  POLY q,0
; the same for one that goes out of the window above (the line numbers say how far), left or right
polyfc: POLY c,1

; ---- the fill.  A line: from the right edge's byte leftward, the bytes between by a jump
; into steps; one copy a line of each parity, as the pattern is in the code
        macro FHEAD id,one,cross,ri,rl
        pop de                          ; D = the left column, E = its pixels; B the right masks' page
        ld hl,FRT-FLT-2
        add hl,sp
        ld c,(hl)                       ; C = the right one's pixels
        inc l
        ld a,d
        sub (hl)
        jp nc,one
        add a,a                         ; - 2 x the columns
        ld rl,a
        ld a,(hl)
ad_id:  set 2,h                         ; (patched: the buffer)
        ld d,(hl)
        dec l
        add a,(hl)
        ld l,a
        ld h,d
        jp c,cross                      ; the line may cross a page
        ld a,(bc)                       ; kept on the right
        ld c,a
        ld d,MSKTAB/256
        ld a,(de)                       ; from x on, on the left
        ld e,a
pt_id:  ld d,0                          ; (patched) the pattern
        ld a,(hl)
        xor d
        and c
        xor d
        ld (hl),a
        jp (ri)
        endm
        macro FCROSS id,rl
        inc h
        ld a,(bc)
        ld c,a
        ld d,MSKTAB/256
        ld a,(de)
        ld e,a
pt_id:  ld d,0
        ld a,rl
        ld (.j+1),a
        ld a,(hl)
        xor d
        and c
        xor d
        ld (hl),a
.j:     jp $&0xFF00
        endm
        macro FONE id,next                 ; HL = the right one's column, A = how much further left it is
        jr z,1F
        inc d
        jp nz,next                      ; nothing on this line
        jp fl_end
1:      ld a,(hl)
ad_id:  set 2,h
        ld d,(hl)
        dec l
        add a,(hl)
        ld l,a
        ld h,d
        jr nc,1F
        inc h
1:      ld a,(bc)
        cpl
        ld c,a
        ld d,MSKTAB/256
        ld a,(de)
        and c
        ld e,a
pt_id:  ld d,0
        ld a,(hl)
        xor d
        and e
        xor (hl)
        ld (hl),a
        jp next
        endm
        macro FTAIL
        ld a,(hl)
        xor d
        and e
        xor (hl)
        ld (hl),a
        endm
fl_end:
pf_sp:  ld sp,0
        ret
        align 256
fl_e:   FHEAD fl_e,fo_e,fx_e,ix,ixl
fs_e:
        assert $ <= (fl_e&0xFF00)+0x60
        ds (fl_e&0xFF00)+0x60-$
        dup 79
        dec l
        ld (hl),d
        edup
        dec l
        FTAIL
fl_o:   FHEAD fl_o,fo_o,fx_o,iy,iyl
fs_o:
        assert $ <= (fl_o&0xFF00)+0x60
        ds (fl_o&0xFF00)+0x60-$
        dup 79
        dec l
        ld (hl),d
        edup
        dec l
        FTAIL
        jp fl_e
fx_e:   FCROSS fx_e,ixl
        assert $ <= (fx_e&0xFF00)+0x60
        ds (fx_e&0xFF00)+0x60-$
        dup 79
        dec hl
        ld (hl),d
        edup
        dec hl
        FTAIL
        jp fl_o
fx_o:   FCROSS fx_o,iyl
        assert $ <= (fx_o&0xFF00)+0x60
        ds (fx_o&0xFF00)+0x60-$
        dup 79
        dec hl
        ld (hl),d
        edup
        dec hl
        FTAIL
        jp fl_e
fo_e:   FONE fo_e,fl_o
fo_o:   FONE fo_o,fl_e
; the buffer (A = 0xD4 for 0x4000, 0xDC for 0xC000), then the pattern (DE: even, odd lines) into it
setbuf: ld (ad_fl_e+1),a
        ld (ad_fl_o+1),a
        ld (ad_fo_e+1),a
        ld (ad_fo_o+1),a
        ret
; A = the number line 0 has on the page SC
setline: ld (b1_c+1),a
        ld (b4_c+1),a
        ld (b5_c+1),a
        inc a
        ld (b3_c+1),a
        add a,159
        ld (b2_c+1),a
        ifdef BELOW
        ld (b6_c+1),a
        endif
        ld (b2_q+1),a
        ret
setpat: ld a,e
        ld (pt_fl_e+1),a
        ld (pt_fx_e+1),a
        ld (pt_fo_e+1),a
        ld a,d
        ld (pt_fl_o+1),a
        ld (pt_fx_o+1),a
        ld (pt_fo_o+1),a
        ret
