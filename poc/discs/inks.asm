; ---- the 16 inks of the picture at (dct), and the list of the next frames' interrupts
dcinks: ld ix,dccol                     ; each disc's own: its ink and its shade, 0 to 15
        ld hl,dcbase
        ld de,dcshade
        ld b,5
dcipk:  push bc
        ld a,(de)
        inc de
        push de
        ld e,a
        push hl
        ld hl,(dct)
        ld bc,-DCRING
        add hl,bc
        pop hl
        jr c,2F
        ld e,0
2:      ld a,(dct+1)                    ; as it was the last time?
        cp DCGREY/256
        ld a,e
        jr nc,3F
        cp (ix+dcshwas-dccol)
        jr nz,3F
        ld bc,3
        add ix,bc
        add hl,bc
        jp dcipn
3:      ld (ix+dcshwas-dccol),a
        ld b,3
1:      ld a,(hl)
        inc hl
        add a,e
        jp p,4F
        xor a
4:      cp 16
        jr c,5F
        ld a,15
5:      ld (ix+0),a
        inc ix
        djnz 1B
        ld a,e                          ; then all go to a grey
        sra a
        add a,12
        ld c,a
        push hl
        ld hl,(dct)
        ld de,-DCGREY
        add hl,de
        jr nc,9F
        srl l
        ld a,l
        cp 8
        jr c,6F
        ld a,8
6:      or a
        jr z,9F
        ld d,a                          ; n: + (grey - it) * n / 8
        ld b,3
7:      ld a,c
        sub (ix-3)
        ld e,a
        xor a
        push bc
        ld b,d
8:      add a,e
        djnz 8B
        pop bc
        sra a
        sra a
        sra a
        add a,(ix-3)
        ld (ix-3),a
        inc ix
        djnz 7B
        dec ix
        dec ix
        dec ix
9:      pop hl
dcipn:  pop de
        pop bc
        dec b
        jp nz,dcipk
        ld de,dcpens                    ; pen 0 is black
        xor a
        ld (de),a
        inc e
        ld (de),a
        ld hl,dccol
        ld de,dcpens+2*1
        call dcink
        ld de,dcpens+2*2
        call dcink
        ld de,dcpens+2*4
        call dcink
        ld de,dcpens+2*8
        call dcink
        ld de,dcpens+2*15
        call dcink
; which two touch: (dx)^2 + (dy / 2)^2 < ((r + r) / 2)^2
        ld ix,dcnew
        ld hl,dctwo+0x80                ; radius, x + 64, y / 2 + 80 of each: bytes
        ld bc,8
        ld d,5
0:      ld a,(ix+3)
        ld (hl),a
        inc l
        ld a,(ix+2)
        add a,64
        ld (hl),a
        inc l
        ld a,(ix+5)
        rra
        ld a,(ix+4)
        rra
        add a,80
        ld (hl),a
        add ix,bc
        ld a,l
        add a,6
        ld l,a
        dec d
        jr nz,0B
        ld hl,dcpairs
        ld de,dctwo
        ld b,10
1:      push bc
        push de
        ld e,(hl)                       ; their places in dcnew
        inc hl
        ld d,(hl)
        ld bc,11
        add hl,bc
        push hl
        call dctouch
        pop hl
        pop de
        ld (de),a
        inc de
        pop bc
        djnz 1B
        xor a
        ld (dcsplits),a
        ld hl,dcpairs
        ld b,10
1:      push bc
        push hl
        call dcpen
        pop hl
        ld de,12
        add hl,de
        pop bc
        djnz 1B
; the interrupts: one each 32 lines, the changes of an ink between them, never two within 3 lines
        ld a,(dcsplits)                 ; (two at most: the upper one first)
        cp 2
        jr c,3F
        ld hl,dcsplit
        ld de,dcsplit+4
        ld a,(de)
        cp (hl)
        jr nc,3F
        ld b,4
2:      ld a,(de)
        ld c,(hl)
        ld (hl),a
        ld a,c
        ld (de),a
        inc hl
        inc de
        djnz 2B
3:      ld a,(dcq)
        xor 1
        ld (dcq),a
        ld de,dclists
        jr z,4F
        ld de,dclists+48
4:      push de
        ld a,(dcsplits)                 ; above the window the inks that change are set back
        or a
        jr z,10F
        ld b,a
        ld c,DCTOP1+8
        ld hl,dcsplit+9
11:     ld a,c
        ld (de),a
        add a,8
        ld c,a
        inc de
        dup 3
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        edup
        inc hl
        djnz 11B
10:     ld ix,dcsplit
        ld a,(dcsplits)
        ld b,a
        ld hl,dcbeams
5:      ld a,(hl)                       ; DE: where to, HL: the next of the 32s, IX, B: the changes left
        ld c,a
        ld a,b
        or a
        jr z,7F
        ld a,(ix+0)
        sub 3
        cp c
        jr nc,7F                        ; that one is far enough below
        add a,6
        cp c
        jr z,6F
        jr c,6F
        inc hl                          ; this one is too near: without it
6:      push hl
        push ix
        pop hl
        push bc
        ld bc,4
        ldir
        pop bc
        push hl
        pop ix
        pop hl
        dec b
        jr 5B
7:      ld a,(hl)
        inc hl
        ld (de),a
        inc de
        cp DCFRAME
        jr z,8F
        xor a                           ; only where the beam is: black is black
        ld (de),a
        inc de
        ld (de),a
        inc de
        ld (de),a
        inc de
        jr 5B
8:      pop hl
        ld (dcevnew),hl
        ret
dcbeams: defb 58,90,122,154,186,218,DCFRAME
dcev0:  defb DCFRAME

; red, green, blue at HL -> the ink at DE
dcink:  ld a,(hl)
        inc hl
        rlca
        rlca
        rlca
        rlca
        ld c,a
        ld a,(hl)
        inc hl
        ld b,a
        ld a,(hl)
        inc hl
        or c
        ld (de),a
        inc de
        ld a,b
        ld (de),a
        ret

; E, D = two discs (0, 8, 16 ...) -> A = 1: they touch
dctouch: ld l,d
        set 7,l
        set 7,e
        ld d,dctwo/256
        ld h,d
        ld a,(de)                       ; the radii's sum / 2
        or a
        ret z
        ld c,a
        ld a,(hl)
        or a
        ret z
        add a,c                         ; (no more than 230)
        srl a
        ld c,a
        inc l
        inc e
        ld a,(de)
        sub (hl)
        jr nc,1F
        neg
1:      cp c
        jr nc,9F
        ld b,a
        inc l
        inc e
        ld a,(de)
        sub (hl)
        jr nc,2F
        neg
2:      cp c
        jr nc,9F
        ld h,DCSQL/256
        ld l,a
        ld e,(hl)
        inc h
        ld d,(hl)
        ld l,b
        ld b,(hl)
        dec h
        ld a,(hl)
        add a,e
        ld e,a
        ld a,b
        adc a,d
        ld d,a
        ld l,c
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ex de,hl
        or a
        sbc hl,de
        jr nc,9F
        ld a,1
        ret
9:      xor a
        ret

; the pen of two discs.  HL = the two (0, 8 ... each), which of dctwo is theirs, which are the others' (3), the two, the other three, the pen x 2
dcpen:  inc hl
        inc hl
        ld d,dctwo/256
        ld e,(hl)
        inc hl
        ld a,(de)
        ld b,a                          ; B: they touch; C: the others all do
        ld e,(hl)
        inc hl
        ld a,(de)
        ld c,a
        ld e,(hl)
        inc hl
        ld a,(de)
        and c
        ld c,a
        ld e,(hl)
        inc hl
        ld a,(de)
        and c
        ld c,a
        or b
        push bc
        ld de,dcmake
        ld bc,6
        ldir
        pop bc
        dec c
        jp nz,dcp2
        dec b
        jp nz,dcp3
        call dcof2                      ; both: one above the other
        push bc
        call dcof3
        push bc
        ld a,(dcmake+2)                 ; the sum of the three y / 3, about
        call dcyof
        push hl
        ld a,(dcmake+3)
        call dcyof
        pop de
        add hl,de
        push hl
        ld a,(dcmake+4)
        call dcyof
        pop de
        add hl,de
        sra h
        rr l
        sra h
        rr l
        ld d,h
        ld e,l
        sra h
        rr l
        sra h
        rr l
        push hl
        add hl,de
        ex de,hl
        pop hl
        sra h
        rr l
        sra h
        rr l
        add hl,de
        push hl                         ; the two's y, the middle one
        ld a,(dcmake)
        call dcyof
        push hl
        ld a,(dcmake+1)
        call dcyof
        pop de
        add hl,de
        sra h
        rr l
        pop de
        push hl
        or a
        sbc hl,de
        bit 7,h
        pop hl
        push af                         ; not 0: the two are the upper ones
        add hl,de
        sra h
        rr l
        pop af
        pop de                          ; the three's ink
        pop bc                          ; the two's
        jr nz,2F
        push bc                         ; BC: the upper, DE: the lower ink
        ld b,d
        ld c,e
        pop de
2:      bit 7,h
        jr nz,3F
        ld a,h
        or a
        jp nz,dcput
        ld a,l
        or a
        jr z,3F
        cp DCHIGH
        jp nc,dcput
        ld hl,dcsplits                  ; (two at most: dcsplit's room; the gathered five ask for more, the rest keep the upper ink)
        bit 1,(hl)
        jp nz,dcput
        bit 0,(hl)                      ; (the second within 3 lines of the first: not either, its interrupt would be set after
        jr z,1F                         ; its line had passed, the frame's interrupts broken and the tune's clock a tick short:
        push af                         ; the grey's gather from 8836, two pens a shade apart)
        add a,TOP-1
        ld hl,dcsplit
        sub (hl)
        jr nc,2F
        neg
2:      cp 4
        pop hl
        ld a,h
        jp c,dcput
        ld hl,dcsplits
1:
        push bc
        ld hl,dcsplits
        ld c,(hl)
        inc (hl)
        ld b,0
        ld hl,dcsplit
        add hl,bc
        add hl,bc
        add hl,bc
        add hl,bc
        add a,TOP-1
        ld (hl),a
        inc hl
        ld a,(dcmake+5)
        ld (hl),a
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        ld de,6                         ; and what it is above, for the next frame with this picture
        add hl,de
        pop bc
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),b
        jp dcput
3:      ld b,d
        ld c,e
        jp dcput
dcp3:   call dcof3
        jp dcput
dcp2:   call dcof2
dcput:  ld a,(dcmake+5)
        ld l,a
        ld h,0
        ld de,dcpens
        add hl,de
        ld (hl),c
        inc hl
        ld (hl),b
        ret
; A = a disc x 8 -> HL = its y
dcyof:  ld l,a
        ld h,0
        ld de,dcnew+4
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
; -> BC = the ink of the two, of the three on each other
dcof2:  call dcthru
        jr c,1F
        ld a,(dcmake)
        ld c,a
        ld a,(dcmake+1)
        call dcnear
        jr dcown
1:      call dcmix2
dcm:    ld hl,dcm1
        ld a,(hl)
        inc hl
        rlca
        rlca
        rlca
        rlca
        ld b,(hl)
        inc hl
        or (hl)
        ld c,a
        ret
dcof3:  call dcthru
        jr c,2F
        ld a,(dcmake+2)
        ld c,a
        ld a,(dcmake+3)
        call dcnear
        ld a,(dcmake+4)
        call dcnear
; C = a disc x 8 -> BC = its own ink
dcown:  ld a,c
        rrca
        rrca
        rrca
        ld c,a
        add a,a
        add a,c
        add a,dccol&255
        ld l,a
        ld h,dccol/256
        ld a,(hl)
        inc hl
        rlca
        rlca
        rlca
        rlca
        ld b,(hl)
        inc hl
        or (hl)
        ld c,a
        ret
2:      ld hl,(dcmake+2)
        call dcmixes
        ld a,(dcmake+4)
        call dccolof
        ex de,hl
        ld hl,dcm1
        call dcmix
        jr dcm
dcmix2: ld hl,(dcmake)
; L, H = two discs: half of each in dcm1 to dcm3
dcmixes: ld a,h
        push af
        ld a,l
        call dccolof
        ex de,hl
        pop af
        push de
        call dccolof
        pop de
dcmix:  ld ix,dcm1
        ld b,3
1:      ld a,(de)
        add a,(hl)
        srl a
        ld (ix+0),a
        inc ix
        inc hl
        inc de
        djnz 1B
        ret
dccolof: rrca
        rrca
        rrca
        ld c,a
        add a,a
        add a,c
        add a,dccol&255
        ld l,a
        ld h,dccol/256
        ret
; C: of the discs C and A the one that is nearer (the first, if both are)
dcnear: ld b,a
        ld de,dcnew+6
        ld l,c
        ld h,0
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        push hl
        ld l,b
        ld h,0
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl                          ; HL: C's, DE: A's
        ex de,hl
        or a
        sbc hl,de
        ret nc
        ld c,b
        ret
; carry: they are seen through
dcthru: ld hl,(dct)
        ld de,-DCTHROUGH
        add hl,de
        ret
