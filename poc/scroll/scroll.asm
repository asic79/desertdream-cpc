; Part 2's second scene, the poem that scrolls up (scroll.py); part of poc/picture's page.  A line every second
; frame, by the ASIC's vertical soft scroll and, each 8 lines, the start address.  The picture is 272 lines high, 21 K, and an
; address runs round in 16 K: so two rings, the RAM at 0 for the upper 17 rows and the one at 0x4000 for the lower
; 17 (the ASIC's screen split), and every row of letters is drawn twice, each time below what is seen of its ring.

scrolls: call dark
        ld a,P_RAM
        call rm_set
        call clear32
        ld bc,0xBC01                    ; as wide as the text; the syncs stay where they are
        out (c),c
        ld bc,0xBD00+40
        out (c),c
        ld a,GA_M1
        ld (garom),a
        call rm_set
        ld a,P_ASIC
        call rm_set
        ld a,17*8-1                     ; (it comes a line later)
        ld (ASIC_SPLT),a
scrframe: call vsync
        call tune
        ld hl,(tick)                    ; DE = the paper's line at the top
        ld de,SCREND
        or a
        sbc hl,de
        jr nc,1F
        add hl,de
        ex de,hl
1:      ex de,hl
        ld de,SCRBEGIN
        or a
        sbc hl,de
        jr nc,2F
        ld hl,0
2:      srl h
        rr l
        ld a,l
        and 7
        add a,a
        add a,a
        add a,a
        add a,a
        ld (ASIC_SSCR),a
        srl h                           ; (380 at most)
        rr l
        srl l
        srl l
        ld a,l
        ld (scrtop),a
        call rowat                      ; the first ring's start
        srl h
        rr l
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        ld bc,0xBC0D
        out (c),c
        inc b
        out (c),l
        ld a,(scrtop)                   ; the second's
        add a,17
        call rowat
        srl h
        rr l
        ld a,h
        or 0x10
        ld h,l
        ld l,a
        ld (ASIC_SSA),hl                ; (high byte first)
        ld hl,(tick)                    ; white, then down to black
        ld de,SCRFADE
        or a
        sbc hl,de
        ld a,15
        jr c,3F
        srl l
        sub l
        jr nc,3F
        xor a
3:      ld l,a
        add a,a
        add a,a
        add a,a
        add a,a
        or l
        ld h,l
        ld l,a
        ld (ASIC_PAL+2),hl
        ld a,l                          ; a corner: half of it
        rrca
        and 0x77
        ld l,a
        ld h,a
        ld (ASIC_PAL+4),hl
; the two rows that come into sight next: in the first two of their 16 frames
        ld a,P_RAM
        call rm_set
        ld hl,(tick)
        ld de,SCRBEGIN-4                ; (the first: before it all begins)
        or a
        sbc hl,de
        ld bc,0x4000+34
        jr z,5F
        ld de,4
        sbc hl,de
        jr c,6F
        ld a,l
        and 15
        ld bc,0x4000+35
        jr z,4F
        dec a
        jr nz,6F
        ld bc,18
4:      ld a,(scrtop)
        add a,c
        ld c,a
5:      call drawrow
6:      ld a,P_ASIC
        call rm_set
        call pad
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,topicture
        rrca
        jr nc,7F
        call dark
        ld a,2
        call tosect
        jp boards
7:
        ld hl,(tick)
        ld de,SCRNEXT
        or a
        sbc hl,de
        jp c,scrframe
        call dark
        jp boards

; A = a row of the paper -> HL = its place in a ring, bytes
rowat:  ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        and 7
        ld h,a
        ret

; C = a row of the paper, 34 or more or (the first ring) any, B = its ring (0 or 0x40): 40 letters, eight lines
drawrow: ld a,c
        push bc
        call rowat
        pop bc
        ld a,h
        or b
        ld d,a
        ld e,l
        push de
        ld a,c
        sub 34
        ld bc,0                         ; empty
        jr c,1F
        cp SCRROWS
        jr nc,1F
        ld l,a
        ld h,0
        add hl,hl
        ld de,scrrows
        add hl,de
        ld b,(hl)
        inc hl
        ld c,(hl)
1:      ld l,b                          ; 40 a text
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,scrtext
        add hl,de
        ex de,hl
        ld hl,scrfont
        ld b,0
        add hl,bc
        add hl,bc
        ld (scrline),hl
        pop hl
        ex de,hl                        ; HL the text, DE the screen
        ld b,40
2:      push bc
        push hl
        ld l,(hl)                       ; 52 a letter
        ld h,0
        ld b,h
        ld c,l
        add hl,hl
        add hl,bc
        add hl,hl
        add hl,hl
        add hl,bc
        add hl,hl
        add hl,hl
        ld bc,(scrline)
        add hl,bc
        push de
        ld b,8
3:      ld a,(hl)
        inc hl
        ld (de),a
        inc e
        ld a,(hl)
        inc hl
        ld (de),a
        dec e
        ld a,d
        add a,8
        ld d,a
        djnz 3B
        pop de
        inc de                          ; round in the ring's 2 K
        inc de
        bit 3,d
        jr z,4F
        ld a,d
        and 0x40
        ld d,a
4:      pop hl
        inc hl
        pop bc
        djnz 2B
        ret

; the tick and the tune
tune:   ld hl,(tick)
        inc hl
        ld (tick),hl
        jp music

vsync:  ld b,0xF5
1:      in a,(c)
        rra
        jr c,1B
2:      in a,(c)
        rra
        jr nc,2B
        ret

; the RAM from 0 to 0x7FFF: empty, 4 K a frame, with the tune (the RAM is at 0x4000)
clear32: ld ix,0x1000
1:      call vsync
        ld a,P_ASIC
        call rm_set
        call tune
        ld a,P_RAM
        call rm_set
        ld (spsave),sp
        ld sp,ix
        ld hl,0
        ld b,l                          ; 256 x 16
2:      dup 8
        push hl
        edup
        djnz 2B
        ld sp,(spsave)
        ld de,0x1000
        add ix,de
        ld a,ixh
        cp 0x90
        jr nz,1B
        ret
