; Part 2's fourth scene, the text that grows past (zoom.py); part of poc/picture's page.  A letter has eight rows of
; pixels, so a picture has no more than eight different lines however high it is.  Every second frame:
; `zobuild` makes the eight from the text's columns, `zocode` turns each into code that pushes it (a word that repeats costs 4
; us), and that code runs once for each line it is to be in.
; All of it is in the RAM at 0x4000, the one place where the stack can be in the screen with the interrupts on (below
; and above, reads come from the ROMs): two buffers of 8 character rows, and nine empty rows for the rest of the screen.
; Up to 55 lines high: all its lines, in the window of lines 72 to 135.  Higher: only the eight, each in the eight lines
; of a character row; on the screen the ASIC's split shows a row as often as it takes: it is set again at every
; character row and at every row of the letters, by raster interrupts (a list for each picture).
; The eight colours come with three pens: by the same interrupts.

ROWS_   equ 0x9800                      ; the eight lines, a page each
ZLIST   equ 0x9000                      ; the interrupts' lists, 2 x 0x200
ZCOLS   equ 0xA000                      ; the columns on the screen
ZCODE   equ 0xA100
ISTACK  equ 0x8E00                      ; the interrupts' (the main program's is in the screen now and then)
znew    equ 0xBC30                      ; 1: a picture is ready.  It is:
znlist  equ 0xBC33                      ; its list
zninks  equ 0xBC35                      ; its first three colours
zlist   equ 0xBC37                      ; the list that is on
evptr   equ 0xBC39
evsp    equ 0xBC3B
zk      equ 0xBC3D                      ; the buffer to draw: 0 or 1
zot     equ 0xBC3E                      ; its tick
zonext  equ 0xBC5E                      ; the next one's tick
zoshown equ 0xBC40                      ; (tests)
zoq     equ 0xBC42                      ; its sizes: zoom.py
zoh     equ 0xBC44
zon     equ 0xBC45
zoy     equ 0xBC46                      ; the rows' first lines, and the end
zoold   equ 0xBC50                      ; by buffer: the lines that have something: first, end
zop     equ 0xBC54
zosp    equ 0xBC56
zophase equ 0xBC5A                      ; where the first pixel looks: zoom.py
        ifndef ZDELAY
ZDELAY  equ 8                       ; us.  Early: the split must be written before its line's display ends (AceDL: 30 is right, 36 not; konCePCja, 6 to 52)
        endif

zooms:  di                              ; dark; the ASIC at 0x4000, 38 x 26 characters
        ld hl,boirq                     ; the tune meanwhile
        ld (irqv),hl
        ld a,VISIBLE+2
        ld (ASIC_PRI),a
        xor a
        ld (bolive),a
        ld (znew),a
        ld (zk),a
        ld (zoh),a
        ld l,a
        ld h,a
        ld (zoold),hl
        ld (zoold+2),hl
        dec a
        ld (newr12),a
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ei
        ld hl,0x4000
        call wipe
        ld hl,ZCOLS
1:      ld (hl),0
        inc l
        jr nz,1B
        ld (ZLIST),hl                   ; (L = 0: an empty list)
        ld hl,ZLIST
        ld (hl),0
        ld (zlist),hl
        ld hl,LADLO                     ; (the board's, but for its first line)
        call mklad
        di
        ld hl,(ZEMPTY&255)*256+ZEMPTY/256       ; the screen begins with the empty rows, always
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),l
        ld bc,0xBC0D
        out (c),c
        inc b
        out (c),h
        ld a,GA_M1
        ld (garom),a
        call rm_set
        ld bc,0xBC01
        out (c),c
        ld bc,0xBD00+38
        out (c),c
        ld bc,0xBC06
        out (c),c
        ld bc,0xBD00+VISIBLE/8
        out (c),c
        ld hl,zfirq
        ld (irqv),hl
        ld hl,ZOBEGIN                   ; (if that is past: zoloop sees to it)
        ld (zonext),hl
        ei

; ---- a picture
zoloop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,zoback
        rrca
        jp c,zoleave
        ld hl,(zonext)                  ; when it is to be seen: ZOEVERY ticks after the one before, always
        ld de,(tick)
        or a
        sbc hl,de
        jr z,1F
        jr nc,2F
1:      ld hl,ZOEVERY                   ; far too late: from now on
2:      add hl,de
        ld (zot),hl
        ld de,ZOEVERY
        ld a,(zoh)                      ; (the last one's)
        cp ZOSMALL
        jr nc,3F
        ld e,ZOFAST
3:      add hl,de
        ld (zonext),hl
        ld hl,(zot)
        ld de,ZOEND
        or a
        sbc hl,de
        jr nc,zocube
        ld de,ZOEND-ZOBEGIN
        add hl,de
        ld a,ZOPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        push hl
        ld a,l
        res 0,l
        add hl,hl                       ; 4 bytes for 2 ticks
        ld de,ZOSIZE
        add hl,de
        ld de,zoq
        ld bc,4
        ldir
        rrca
        call c,zohalf
        pop hl
        push hl
        ld de,ZOPHASE
        add hl,de
        ld a,(hl)
        ld (zophase),a
        pop hl
        ld de,ZOTEXT
        add hl,de
        ld de,ZCOLS
        ld bc,ZOSEEN
        ldir
        call zorows
        call zobuild
1:      ld a,(znew)                     ; the last one is on the screen: the other buffer is free
        or a
        jr nz,1B
        ld a,(zoh)
        cp ZOGREAT
        jr nc,2F
        call zosmall
        jr 3F
2:      call zogreat
3:      ld hl,(zot)
        ld (zoshown),hl
        ld a,(zk)
        xor 1
        ld (zk),a
        ld a,1
        ld (znew),a
        jp zoloop

zocube: call bostill                    ; black first: the cube's code goes where the interrupts' lists are (HW-99)
        jp cubes
zoback: call boquiet
        ld a,2
        call tosect
        jp boards
zoleave equ boleave

; an odd tick: half way to the next size, that HL points at
zohalf: ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(zoq)
        add hl,de
        srl h
        rr l
        ld (zoq),hl
        pop hl
        ld a,(zoh)
        add a,(hl)
        rra
        ld (zoh),a
        inc hl
        ld a,(zon)                      ; (the longer line of the two)
        cp (hl)
        ret nc
        ld a,(hl)
        ld (zon),a
        ret

; (zoh) -> (zoy): nine lines
zorows: ld a,(zoh)
        ld c,a
        srl a
        ld b,a
        ld a,ZOMID
        sub b
        ld e,a                          ; E = the first
        ld hl,4
        ld b,h                          ; BC = the height
        ld ix,zoy
        ld a,9
1:      ex af,af'
        push hl
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        add a,e
        ld (ix+0),a
        inc ix
        pop hl
        add hl,bc
        ex af,af'
        dec a
        jr nz,1B
        ret

; a row of four columns' bits, B C D E, to (HL), in the pen
        macro ZOBITS pen
        xor a
        rl b
        rla
        rl c
        rla
        rl d
        rla
        rl e
        rla
        if pen != 2
        if pen == 3
        ld iyl,a
        endif
        add a,a
        add a,a
        add a,a
        add a,a
        if pen == 3
        or iyl
        endif
        endif
        ld (hl),a
        inc h
        endm

; ZCOLS, (zoq), (zon) -> ROWS_
zobuild: ld a,(zon)
        ld ixl,a
        ld ixh,0                        ; the last byte's column if it was one all over, and
        ld iyh,0                        ; 1: it was
        ld de,(zoq)
        ld a,(zophase)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld b,ZCOLS/256
        exx
        ld hl,ROWS_
        exx
zobyte: dup 4,n
        ld c,h
        add hl,de
        ld a,(bc)
        exx
        if n == 0
        ld b,a
        endif
        if n == 1
        ld c,a
        endif
        if n == 2
        ld d,a
        endif
        if n == 3
        ld e,a
        endif
        if n != 3
        exx
        endif
        edup
        cp b                            ; (A = E)
        jr nz,.mixed
        cp c
        jr nz,.mixed
        cp d
        jr nz,.mixed
        cp ixh
        ld ixh,a
        jr nz,.one
        ld a,iyh
        or a
        jr z,.one
        dup 8                           ; the same as the byte before
        dec l
        ld a,(hl)
        inc l
        ld (hl),a
        inc h
        edup
        jp .next
.mixed: ld iyh,0
        jr .make
.one:   ld iyh,1
.make:  ld a,(zoh)
        cp 16
        jp c,.few
        ZOBITS 1
        ZOBITS 2
        ZOBITS 3
        ZOBITS 1
        ZOBITS 2
        ZOBITS 3
        ZOBITS 1
        ZOBITS 2
        jp .next
.few:   ZOBITS 1
        ZOBITS 1
        ZOBITS 1
        ZOBITS 2
        ZOBITS 2
        ZOBITS 3
        ZOBITS 3
        ZOBITS 3
.next:  ld h,ROWS_/256
        inc l
        ld a,l
        exx
        cp ixl
        jp nz,zobyte
        cp 76                           ; the rest is empty
        ret z
        ld b,a
        ld a,76
        sub b
        ld c,a
        ld l,b
        ld h,ROWS_/256
        ld e,8
        xor a
1:      ld b,c
        push hl
2:      ld (hl),a
        inc l
        djnz 2B
        pop hl
        inc h
        dec e
        jr nz,1B
        ret

; row A -> ZCODE: pushes its 76 bytes from the right end on, then JP (IX)
zocode: add a,ROWS_/256
        ld h,a
        ld l,75
        ld de,ZCODE
        ld a,38
        ex af,af'
        ld b,(hl)
        dec l
        ld c,(hl)
        dec l
        jr 2F
1:      ld b,(hl)
        dec l
        ld c,(hl)
        dec l
        ld a,c
        cp iyl
        jr nz,2F
        ld a,b
        cp iyh
        jr z,3F
2:      push bc
        pop iy
        ld a,0x21                       ; LD HL,nn
        ld (de),a
        inc e
        ld a,c
        ld (de),a
        inc e
        ld a,b
        ld (de),a
        inc e
3:      ld a,0xE5                       ; PUSH HL
        ld (de),a
        inc e
        ex af,af'
        dec a
        jr z,4F
        ex af,af'
        jp 1B
4:      ld a,0xDD
        ld (de),a
        inc e
        ld a,0xE9
        ld (de),a
        ret

; HL = the end of a line: the code puts it there
zoput:  ld (zosp),sp
        ld sp,hl
        ld ix,.back
        jp ZCODE
.back:  ld sp,(zosp)
        ret

; A = a line -> HL = its end in the buffer (zk)
zoline: sub 72
        ld l,a
        ld h,LADLO/256
        ld c,(hl)
        inc h
        ld b,(hl)
        ld a,(zk)
        or a
        ld hl,0x4000+8+76
        jr z,1F
        ld hl,0x4000+688+76
1:      add hl,bc
        ret

; ---- up to 55 lines: all of them.  From the bottom up: an interrupt may leave four bytes to the left of a line's
; beginning, that is at the right end of the one eight above it
zosmall: ld a,(zk)
        add a,a
        add a,zoold&255
        ld l,a
        ld h,zoold/256
        ld e,(hl)                       ; what the buffer had: E to D, what it gets: C to B
        inc l
        ld d,(hl)
        ld a,(zoy+8)
        ld (hl),a
        ld b,a
        dec l
        ld a,(zoy)
        ld (hl),a
        ld c,a
        ld a,e
        cp d
        jr z,3F                         ; it had nothing
        push de
1:      dec d                           ; the lines that stay empty now
        ld a,d
        cp c
        jr c,2F
        cp b
        jr nc,2F
        ld d,c                          ; (on above the new ones)
        ld a,e
        cp d
        jr c,1B
        jr 4F
2:      push bc
        push de
        call zoline
        call zoblank
        pop de
        pop bc
        ld a,e
        cp d
        jr c,1B
4:      pop de
        call zoleft
3:      ld c,7                          ; the rows
4:      ld b,0
        ld hl,zoy
        add hl,bc
        ld e,(hl)                       ; from E to D - 1
        inc hl
        ld d,(hl)
        ld a,d
        cp e
        jr z,6F
        push bc
        push de
        ld a,c
        call zocode
        pop de
5:      dec d
        ld a,d
        call zoline
        call zoput
        ld a,d
        cp e
        jr nz,5B
        pop bc
6:      dec c
        jp p,4B
        ld a,(zoy)
        ld e,a
        call zoleft
; its list: the window, the colours
        call zolist
        ld a,(zk)
        or a
        ld de,0x1000+8/2
        jr z,1F
        ld de,0x1000+688/2
1:      ld a,72
        call zosp1
        call zonoink
        ld de,(zoh-1)
        ld a,d
        cp 16
        ld de,zofew
        jr c,9F
        ld c,2                          ; at row R, 2 to 6: the pen of row R + 1
8:      push hl
        ld b,0
        ld hl,zoy
        add hl,bc
        ld a,(hl)
        pop hl
        ld (hl),a
        inc l
        ld (hl),b                       ; no split
        inc l
        inc l
        inc l
        call zoink
        inc c
        ld a,c
        cp 7
        jr nz,8B
        ld de,zoinks
9:      ld (zninks),de
        ld a,136
        call zovoid
        ld (hl),0
        ret

; what interrupts left to the left of the eight lines from E on
zoleft: ld b,8
1:      push bc
        ld a,e
        call zoline
        ld bc,-77
        add hl,bc
        xor a
        dup 4
        ld (hl),a
        dec hl
        edup
        inc e
        pop bc
        djnz 1B
        ret

; HL = the buffer's list, and in (znlist)
zolist: ld a,(zk)
        add a,a
        add a,ZLIST/256
        ld h,a
        ld l,0
        ld (znlist),hl
        ret

; HL = an entry's last four bytes: the pen of row C + 1, its colour
zoink:  ld a,c
        inc a
        push af
1:      sub 3
        jr nc,1B
        add a,4                         ; pen 1 to 3
        add a,a
        ld (hl),a
        inc l
        pop af
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,zoinks
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ld (hl),e
        inc l
        ld (hl),d
        inc l
        inc hl
        ret

; an empty line, HL its end
zoblank: ld (zosp),sp
        ld sp,hl
        ld hl,0
        dup 38
        push hl
        edup
        ld sp,(zosp)
zero:   ret

; ---- 56 lines and more.  The RAM at 0x4000: two sets of eight rows, 84 bytes apart, from 8 and 688 on; from 1364 on
; nine empty ones
ZEMPTY  equ 0x1000+1364/2
zogreat: ld a,(zk)
        add a,a
        add a,zoold&255
        ld l,a
        ld h,zoold/256
        ld (hl),72                      ; for the next small one all of it is to go
        inc l
        ld (hl),136
        ld a,(zk)
        or a
        ld hl,0x4000+8+76
        jr z,1F
        ld hl,0x4000+688+76
1:      ld c,0
2:      push bc
        push hl
        ld a,c
        call zocode
        pop hl
        ld b,8
3:      push hl
        call zoput                      ; (it keeps BC and DE)
        pop hl
        ld a,h
        add a,8
        ld h,a
        djnz 3B
        ld bc,84-0x4000
        add hl,bc
        pop bc
        inc c
        ld a,c
        cp 8
        jr nz,2B
; its list
        call zolist
        ld a,(zoy)
        cp 73
        jr c,1F
        ld a,64                         ; the empty rows again
        call zovoid
1:      ld a,(zk)
        or a
        ld de,0x1000+8/2
        jr z,2F
        ld de,0x1000+688/2
2:      ld (zop),de
        ld c,0
3:      push hl
        ld b,0
        ld hl,zoy
        add hl,bc
        ld a,(hl)
        inc hl
        ld b,(hl)                       ; B = the next row's line
        pop hl
        push af
        call zosplit
        ld a,c
        sub 2
        cp 5
        jr c,4F
        call zonoink
        jr 5F
4:      call zoink
5:      pop af
6:      and 0xF8                        ; the character rows that begin in it
        add a,8
        cp b
        jr nc,7F
        push af
        call zosplit
        call zonoink
        pop af
        jr 6B
7:      ld de,(zop)
        ld a,e
        add a,84/2
        ld e,a
        jr nc,8F
        inc d
8:      ld (zop),de
        inc c
        ld a,c
        cp 8
        jr nz,3B
        ld a,(zoy+8)
        push af
        call zovoid
        pop af
        cp 142
        ld a,176
        call c,zovoid
        ld (hl),0
        ld hl,zoinks
        ld (zninks),hl
        ret

; an entry: line A, the split to (zop)
zosplit: ld de,(zop)
zosp1:  ld (hl),a
        inc l
        dec a
        ld (hl),a
        inc l
        ld (hl),d
        inc l
        ld (hl),e
        inc l
        ret
zovoid: ld de,ZEMPTY
        call zosp1
zonoink: ld (hl),30                     ; (a pen nobody sees)
        inc l
        ld (hl),0
        inc l
        ld (hl),0
        inc l
        inc hl
        ret

; ---- the interrupts.  Line 210: the picture is over: the new one, its first colours, the tune
zfirq:  ld (evsp),sp
        ld sp,ISTACK
        push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        xor a
        ld (ASIC_SPLT),a
        ld a,(znew)
        or a
        jr z,1F
        ld hl,(tick)                    ; not before its time
        inc hl
        ld de,(zot)
        sbc hl,de
        jr c,1F
        xor a
        ld (znew),a
        ld hl,(znlist)
        ld (zlist),hl
        ld hl,(zninks)
        ld (zop2),hl
1:      ld hl,(zlist)
        ld a,(hl)
        or a
        jr z,2F
        ld (evptr),hl
        sub 3
        ld (ASIC_PRI),a
        ld hl,evirq
        ld (irqv),hl
2:      ld hl,(zop2)
        ld de,ASIC_PAL+2
        ld bc,6
        ldir
        call tune
        ld a,(tick)
        rrca
        call c,pad
evout:  ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ld sp,(evsp)
        ei
        ret
zop2    equ 0xBC58

; three lines before the one the list says
evirq:  ld (evsp),sp
        ld sp,ISTACK
        push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,(evptr)
        dup ZDELAY
        nop
        edup
evnext: ld c,(hl)                       ; 64 us from here to here for lines that follow each other
        inc l
        ld a,(hl)
        inc l
        ld d,(hl)
        inc l
        ld e,(hl)
        inc l
        ld b,e
        ld e,d
        ld d,b
        ld (ASIC_SSA),de                ; (high byte first)
        ld (ASIC_SPLT),a
        ld e,(hl)
        inc l
        ld d,ASIC_PAL/256
        ld a,(hl)
        inc l
        ld (de),a
        inc e
        ld a,(hl)
        ld (de),a
        inc l
        inc hl
        ld a,(hl)
        or a
        jr z,evend
        sub c
        cp 4
        jr nc,evfar
        dup 4
        nop
        edup
        dec a
        jr z,2F
1:      ld b,14                         ; 64 us
        djnz $
        nop
        nop
        nop
        dec a
        jr nz,1B
        nop
        nop
2:      jp evnext
evfar:  ld (evptr),hl
        ld a,(hl)
        sub 3
        ld (ASIC_PRI),a
        jp evout
evend:  ld a,VISIBLE+2
        ld (ASIC_PRI),a
        ld hl,zfirq
        ld (irqv),hl
        jp evout
