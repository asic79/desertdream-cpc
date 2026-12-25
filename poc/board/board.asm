; Part 2's third scene, the DESERT DREAM board (motion.py, board.py); part of poc/picture's page.  Every line of the
; screen is a line of the picture on the board, as wide as the shape is there: first a sheet that swings like jelly, then
; the sides of a box.  `shape` makes the list of them, `bodraw` copies those that are not yet so in the buffer it is
; about.  A line comes from one of two copies of the picture in the upper ROM, the second half a byte further to the right, so
; its ends are right to a pixel of mode 0; a narrower line leaves bytes out, a wider one has some twice: for
; each width a chain of LDIs, made at the start (5 us a byte).
; Screens: the RAM under this page and the one under the upper ROM, 76 bytes x 208 lines.  The RAM at 0x4000: the
; chains, the tables.  The interrupt, at line 210: the tune, the other buffer, the flash.

NEWH    equ 0x9000                      ; the list: half widths, then the picture's lines
OLDH    equ 0x9200                      ; the same of what is in the buffers, two pages each
LADLO   equ 0x9600                      ; the buffers' lines
T1LO    equ 0x9800                      ; the picture's lines, its first copy, then the second
BULGE   equ 0x9E00
HALVES  equ 0x9F00                      ; (x + 4) / 8 + 44
LOOP_   equ 0xA000                      ; the copying loop: in the RAM, it changes itself
CHAINS  equ 0x4000                      ; by half width, a page each
TABS    equ 0x6000
T_DU    equ TABS                        ; board.py's `tab`
T_R     equ TABS+0x200
T_Y     equ TABS+0x400
T_H     equ TABS+0x500
T_SIN   equ TABS+0x600
HMIN    equ 48
HMAX    equ 76
VISIBLE equ 208
BOTOP   equ 32                          ; the screen's lines above them, so that the box is in the middle: `boirq`
BOPAL   equ LADLO                       ; the scene's colours (the table begins at FIRST)
FIRST   equ 256-VISIBLE               ; a line's place in the lists: the last one's is 255
bolive  equ 0xBC13                      ; the flash may come
bobank  equ 0xBC14                      ; the buffer to draw: 0 or 0xC0
bot     equ 0xBC16                      ; its tick
boshown equ 0xBC18                      ; that of the one on the screen (tests)
boy     equ 0xBC1A
bon     equ 0xBC1C
bodu    equ 0xBC1E
boa     equ 0xBC20                      ; the bulge that is in BULGE
bohb    equ 0xBC21
bocount equ 0xBC22                      ; pictures made (tests)

boards: di                              ; dark, the ASIC at 0x4000
        xor a
        ld (ASIC_SSCR),a
        ld (ASIC_SPLT),a
        ld (bolive),a
        ld (bocount),a
        ld (boa),a
        ld (bohb),a
        dec a
        ld (newr12),a
        ld a,VISIBLE+2
        ld (ASIC_PRI),a
        ld hl,aret                      ; an interrupt that waits from the scene before is not a tick
        ld (irqv),hl
        ei
        nop
        nop
        di
        ld hl,boirq
        ld (irqv),hl
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ei
        ld hl,0                         ; both buffers empty: the whole first and last 16 K
        call wipe
        ld hl,0xC000
        call wipe
        ld hl,NEWH                      ; (and OLDH)
1:      ld (hl),0
        inc hl
        ld a,h
        cp LADLO/256
        jr nz,1B
        ld a,BOTABPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_M0
        ld (garom),a
        call rm_set
        ld hl,BOTABAT
        ld de,TABS
        ld bc,BOTABLEN
        ldir
; where the lines are
        ld hl,LADLO+FIRST
        call mklad
        ld hl,T1LO
        ld de,0xC000
        ld c,70
        ld b,BOLINES
        call bolads
        ld hl,T1LO+0x200
        ld de,BOAT2
        ld c,71
        ld b,BOCUT
        call bolads
        ld de,BOAT3
        ld b,BOLINES-BOCUT
        call bolads
        call mkchain
        ld hl,HALVES
1:      ld a,l
        add a,4
        rrca
        rrca
        rrca
        and 31
        add a,44
        ld (hl),a
        inc l
        jr nz,1B
        ld hl,loopsrc
        ld de,LOOP_
        ld bc,loopend-loopsrc
        ldir
        ld hl,tick                      ; the interrupt moves from line 210 to 242: not between the two, it would come twice in a frame
        ld a,(hl)
1:      cp (hl)
        jr z,1B
        ld bc,0x0003                    ; 3 ms, 48 lines
1:      djnz 1B
        dec c
        jr nz,1B
        di
        ld bc,0xBC01
        out (c),c
        ld bc,0xBD00+38
        out (c),c
        ld bc,0xBC06
        out (c),c
        ld bc,0xBD00+(VISIBLE+BOTOP)/8
        out (c),c
        ld hl,boinks
        ld de,BOPAL
        ld bc,32
        ldir
        ld a,P_ASIC
        call rm_set
        ld a,0x30                       ; (the first one drawn is the RAM at 0)
        call boshow
        ld a,BOTOP-1
        ld (ASIC_SPLT),a
        ld a,VISIBLE+BOTOP+2
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        ei
        xor a
        ld (bobank),a
        inc a
        ld (bolive),a

; ---- a picture of the board
boloop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,bobacks
        rrca
        jr nc,1F
        call boquiet
        ld a,3
        call tosect
        jp zooms
1:
        ld hl,(tick)
        ld de,BOEND+17
        or a
        sbc hl,de
        jr c,1F
        call boquiet
        jp zooms
1:      ld hl,(tick)                    ; it will be seen some four frames from now
        ld de,4
        add hl,de
        ld de,BOEND-2
        or a
        sbc hl,de
        jr c,1F
        ld hl,0
1:      add hl,de
        res 0,l
        ld (bot),hl
        ld de,BOBEGIN
        or a
        sbc hl,de
        jr c,boloop
        call shape
1:      ld a,(newr12)                   ; until the last one is on the screen: then the other buffer is free
        inc a
        jr nz,1B
        call bodraw
        ld hl,bocount
        inc (hl)
        ld hl,(bot)
        ld (boshown),hl
        ld a,(bobank)
        ld c,a
        xor 0xC0
        ld (bobank),a
        ld a,c
        rrca
        rrca
        ld (newr12),a                   ; (0 or 0x30)
        jr boloop

; up: the scene before, from its start
bobacks: call boquiet
        ld a,1
        call tosect
        jp scrolls
; from the last scene to the tune's screen
boleave: call bostill
        ld a,SKULLPG3                   ; the tune's screen, while the tune plays on
        ld hl,SKULL3
        ld de,0x4000
        call unpack
        ld hl,0x4000
        ld de,0xC000
        ld b,h
        ld c,l
        ldir
        call boquiet
        jp choice
; black, while the tune plays on; the upper ROM may be read
bostill: di
        call boupper
        ld hl,boirq
        ld (irqv),hl
        xor a
        ld (bolive),a
        dec a
        ld (newr12),a
        ld a,P_ASIC
        call rm_set
        xor a
        ld (ASIC_SPLT),a
        ld a,VISIBLE+2
        ld (ASIC_PRI),a
        call dark
        ld a,P_RAM
        ld (rompage),a                  ; (the interrupt puts that back)
        call rm_set
        ei
        ret
; no interrupts, no colours; the ASIC at 0x4000
boupper: ld a,GA_MODE1_LOUP             ; the cube and the dots run without the upper ROM; what comes next unpacks from it
        ld (garom),a
        jp rm_set
boquiet: di
        call boupper
        ld a,P_ASIC
        ld (rompage),a
        call rm_set
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_PRI),a
        ld hl,aret
        ld (irqv),hl
        jp dark

; The window is BOTOP lines down: the CRTC begins four character rows earlier, with the buffer's last three, unseen as all is
; black, and the 72 bytes behind them, that are always empty; then the ASIC's split goes to the buffer's first line.  The syncs
; stay where they are.  A = the buffer, 0 or 0x30
boshow: ld (ASIC_SSA),a
        ld bc,0xBC0C
        out (c),c
        inc b
        or BOFROM/256
        out (c),a
        ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00+BOFROM%256
        out (c),c
        xor a
        ld (ASIC_SSA+1),a
        ret
BOFROM  equ VISIBLE/8*38-3*36           ; (words; up there a line is 36, the 72 bytes)

; in those empty lines: the colours
bopal:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,VISIBLE+BOTOP+2
        ld (ASIC_PRI),a
        ld hl,boirq
        ld (irqv),hl
        ld hl,BOPAL+2
        ld de,ASIC_PAL+2
        ld bc,30
        ldir
        ld a,5                          ; as the last empty line's display is over: the lines as wide as the board's
1:      dec a
        jr nz,1B
        ld bc,0xBC01
        out (c),c
        ld bc,0xBD00+38
        out (c),c
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

; HL = the table of the lines' places, low bytes; the high ones a page on
mklad:  ld de,0
        ld bc,VISIBLE*256+8
1:      ld (hl),e
        inc h
        ld (hl),d
        dec h
        inc l
        ld a,d                          ; a line down
        add a,8
        ld d,a
        dec c
        jr nz,2F
        ld c,8
        ld a,e
        add a,76
        ld e,a
        ld a,d
        adc a,-0x40
        ld d,a
2:      djnz 1B
        ret

wipe:   xor a
        ld bc,0x0008                    ; 256 x 8 x 8
1:      dup 8
        ld (hl),a
        inc hl
        edup
        djnz 1B
        dec c
        jr nz,1B
        ret

; B addresses from DE on, C apart, to HL and the page after
bolads: ld (hl),e
        inc h
        ld (hl),d
        dec h
        inc l
        ld a,e
        add a,c
        ld e,a
        jr nc,1F
        inc d
1:      djnz bolads
        ret

; the chains: for a half width H of 48 to 76, H + (H & 1) bytes out of 70 + (H & 1) (board.py: columns)
mkchain: ld c,HMIN
1:      ld a,c
        add a,CHAINS/256-HMIN
        ld d,a
        ld e,0
        ld a,c
        and 1
        ld l,a
        add a,69
        ld h,a                          ; H = the last of the source
        ld a,c
        add a,l
        dec a
        ld l,a                          ; L = the last of the line
        ld b,a
        srl a
        push bc
        ld c,a                          ; C = the rest
2:      ld a,0xED                       ; LDI
        ld (de),a
        inc de
        ld a,0xA0
        ld (de),a
        inc de
        push bc
        ld a,c                          ; on by 0, 1 or 2
        ld b,-1
        add a,h                         ; (69 + 71 at most)
3:      inc b
        sub l
        jr nc,3B
        add a,l
        ld c,a
        ld a,b
        dec a
        jr z,5F
        ld a,0x23                       ; INC HL
        jp p,4F
        ld a,0x2B                       ; DEC HL
4:      ld (de),a
        inc de
5:      ld a,c
        pop bc
        ld c,a
        djnz 2B
        ld a,0xED                       ; (the last one)
        ld (de),a
        inc de
        ld a,0xA0
        ld (de),a
        inc de
        ld a,0xC3                       ; JP LOOP_
        ld (de),a
        inc de
        ld a,LOOP_&255
        ld (de),a
        inc de
        ld a,LOOP_/256
        ld (de),a
        pop bc
        inc c
        ld a,c
        cp HMAX+1
        jr nz,1B
        ret

; ---- (bot) -> NEWH, and the page after it
shape:  ld hl,NEWH
        xor a
1:      dup 8                           ; (to the end of both pages)
        ld (hl),a
        inc hl
        edup
        bit 1,h
        jr z,1B
        ld hl,(bot)
        ld de,BOTURN
        or a
        sbc hl,de
        jp nc,box
        ld de,BOTURN-BOBEGIN            ; the jelly: 4 bytes for 2 ticks
        add hl,de
        add hl,hl
        ld de,TABS+BOJELLY
        add hl,de
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (bon),a
        ld c,a
        ld a,e                          ; its first line: from -194 on
        sub c
        ld e,a
        sbc a,a
        ld d,a
        ld (boy),de
        ld b,(hl)
        inc hl
        ld c,(hl)
        ld hl,(boa)
        ld a,l
        cp b
        jr nz,1F
        ld a,h
        cp c
        jr z,2F
1:      ld l,b
        ld h,c
        ld (boa),hl
        call mkbulge
2:      call slope                      ; DE = du, HL = u, B lines, C the first
        ret z
        exx
        ld h,BULGE/256
        ld d,NEWH/256
        exx
        ld a,c
        add a,FIRST
        exx
        ld e,a
        exx
3:      ld a,h
        rrca
        rrca
        and 0x3F
        exx
        ld l,a
        ld a,(hl)
        ld (de),a
        inc d
        exx
        ld a,h
        exx
        ld (de),a
        dec d
        inc e
        exx
        add hl,de
        djnz 3B
        ret

; (boy), (bon) -> the picture's line HL (8.8) at the first line that is on the screen, DE more a line, B lines from C on
; (Z: none), A' = how many are above the screen
slope:  ld a,(bon)
        ld l,a
        ld h,T_DU/256
        ld e,(hl)
        inc h
        ld d,(hl)
        ld h,d
        ld l,e
        srl h
        rr l
        ld b,a
        ld c,0
        push hl
        ld hl,(boy)
        bit 7,h
        jr z,2F
        ld a,l                          ; above: so many lines less
        neg
        pop hl
        cp b
        jr nc,4F
        ex af,af'
        ld a,b
        ex af,af'
        ld b,a
        push af
1:      add hl,de
        djnz 1B
        pop af
        ld b,a
        ex af,af'
        sub b
        ld b,a
        ld a,c                          ; A' = those above
        ex af,af'
        ld a,0
        jr 3F
2:      ld c,l
        pop hl
        xor a
3:      ld a,c                          ; below
        add a,b
        jr c,5F
        cp VISIBLE+1
        jr nc,5F
        ld a,b
        or a
        ret
5:      ld a,VISIBLE
        sub c
        ld b,a
        ret
4:      xor a
        ret

; B = the bulge, signed, C = the width at the ends (8 h - 352) -> BULGE
mkbulge: ld a,b
        or a
        push af
        jp p,1F
        neg
1:      ld e,a                          ; E = its size
        ld l,c
        ld h,0
        ld bc,352+4
        add hl,bc
        push hl
        pop ix                          ; IX = 8 h + 4
        ld hl,T_SIN
        ld d,(BOLINES/4+2)/2
        pop af
        ld a,0x19                       ; (ADD HL,DE or SBC: by a flag in C)
        ld c,0
        jp p,2F
        inc c
2:      push de
        push hl
        ld a,(hl)                       ; E x (HL) / 256
        ld h,a
        ld l,0
        ld d,l
        ld b,8
3:      add hl,hl
        jr nc,4F
        add hl,de
4:      djnz 3B
        ld e,h                          ; D is 0
        push ix
        pop hl
        ld a,c
        or a
        jr nz,5F
        add hl,de
        jr 6F
5:      or a
        sbc hl,de
6:      srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        pop hl
        ld d,BULGE/256
        ld e,l                          ; (T_SIN is at the start of a page)
        ld (de),a
        ld b,a                          ; the same from the other end
        ld a,BOLINES/4
        sub e
        ld e,a
        ld a,b
        ld (de),a
        inc hl
        pop de
        dec d
        jr nz,2B
        ret

; the box: angle and sides for 2 ticks a byte
box:    srl h
        rr l
        ld de,TABS+BOPHASE
        add hl,de
        ld a,(hl)
        ld b,a
        and 63
        ld c,a
        bit 6,b
        push bc
        jr nz,1F
        cp 96-BOA0                      ; the upper side: its first corner is at angle - 96
        jr c,1F
        sub 96-BOA0
        call side
1:      pop bc
        bit 7,b
        ret nz
        ld a,c
        cp BOA0+1-32                    ; the lower one: angle - 32, angle + 32
        ret nc
        add a,BOA0-32
; A = the first corner's place in the table, the other's is 64 on
side:   ld l,a
        add a,64
        ld c,a
        ld h,T_Y/256
        ld b,h
        ld e,(hl)                       ; its line, some are above the screen
        ld a,(bc)
        ld d,a
        sub e
        ld (bon),a
        ld a,d                          ; the lower corner is above the upper one: not seen
        add a,16
        ld d,a
        ld a,e
        add a,16
        cp d
        ret nc
        inc a
        cp d
        ret z                           ; (one line: no)
        ld a,e
        ld d,0
        cp 240
        jr c,1F
        dec d
1:      ld (boy),de
        inc h                           ; T_H
        inc b
        ld e,(hl)
        push de
        ld a,(bc)
        sub e
        push af                         ; carry: it gets narrower
        jr nc,2F
        neg
2:      ld c,a
        ld a,(bon)                      ; C x R(lines) / 256
        ld l,a
        ld h,T_R/256
        ld e,(hl)
        inc h
        ld d,(hl)
        ld a,c
        ld hl,0
        ld bc,0x0800
3:      add hl,hl
        rl c
        rla
        jr nc,4F
        add hl,de
        jr nc,4F
        inc c
4:      djnz 3B
        ld l,h
        ld h,c
        pop af
        jr nc,5F
        ex de,hl
        ld hl,0
        or a
        sbc hl,de
5:      pop de                          ; E = the first width
        ex de,hl                        ; DE = more a line
        ld a,l
        ld h,d
        ld l,e
        sra h
        rr l
        ld b,a
        ld c,0
        add hl,bc
        push hl
        push de
        exx
        call slope
        ld a,b
        jr nz,6F
        pop de
        pop hl
        ret
6:      ld b,a
        ld a,c
        add a,FIRST
        ld c,a
        ld a,b
        ld b,NEWH/256                   ; BC' = the list
        exx
        pop de
        pop hl
        ld b,a
        push bc
        ld bc,(boy)
        bit 7,b
        jr z,8F
        ld a,c
        neg
        ld b,a
7:      add hl,de
        djnz 7B
8:      pop bc
        ld ixl,b
        ld b,HALVES/256
9:      ld c,h
        ld a,(bc)
        add hl,de
        exx
        ld (bc),a
        inc b
        ld a,h
        ld (bc),a
        dec b
        inc c
        add hl,de
        exx
        dec ixl
        jp nz,9B
        ret

; ---- the list into the buffer (bobank); lines that it has already stay
bodraw: ld a,(bobank)
        ld ixl,a
        ld (l_bank+1),a
        ld ixh,0
        ld d,OLDH/256
        or a
        jr z,1F
        inc d
        inc d
1:      ld hl,NEWH+FIRST-1
        exx
        jp LOOP_

; The loop, at LOOP_.  The other registers: HL' the new list, D' the page of the buffer's old one
loopsrc:
        disp LOOP_
        exx
l_next: inc l
        ret z
        ld e,l
        ld b,(hl)                       ; B = half the width, C = the picture's line
        inc h
        ld c,(hl)
        dec h
        ld a,(de)
        cp b
        jr nz,l_width
        inc d
        ld a,(de)
        cp c
        jr nz,l_new
        dec d
        jp l_next
l_width: ex af,af'                      ; A' = the width it had
        ld a,b
        ld (de),a
        inc d
        ex af,af'
        or a
        jr z,l_new
        cp b
        jr c,l_new                      ; wider: it covers the old one
        push bc
        ld c,a                          ; narrower: the old one's ends have to go
        ld a,b
        or a
        ld a,HMAX/2
        jr z,1F
        ld a,HMAX
        sub b
        srl a
1:      ld b,a
        ld a,HMAX
        sub c
        srl a
        ld c,b
        ld b,a                          ; B = where it began, C = where the new one does
        cp c
        jr z,1F
        push de
        push hl
        ld e,l
        call ends
        pop hl
        pop de
1:      pop bc
l_new:  ld a,c
        ld (de),a
        dec d
        ld a,b
        or a
        jr z,l_next
        cp ixh                          ; as wide as the last one: all but the two addresses is there
        jr nz,l_run
l_same: ld a,l
        exx
        ld e,a
        exx
        ld a,c
        exx
        ld l,a                          ; E = the line's place, L = the picture's line
l_tab:  ld h,T1LO/256
l_par:  jp l_src
l_odd:  cp BOCUT                        ; the second copy is in two pages
        ld a,BOPG2
        jr c,2F
        ld a,BOPG1
2:      ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
l_src:  ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld d,LADLO/256
        ld a,(de)
l_left: add a,0
        ld c,a
        inc d
        ld a,(de)
l_bank: adc a,0
        ld d,a
        ld e,c
l_jump: jp CHAINS
l_run:  ld ixh,a                        ; another width, A: its copy of the picture, its chain, its left end
        exx
        ld c,a
        add a,CHAINS/256-HMIN
        ld (l_jump+2),a
        ld a,HMAX
        sub c
        srl a
        ld (l_left+1),a
        ld a,T1LO/256
        ld hl,l_src
        bit 0,c
        jr z,1F
        ld a,T1LO/256+2
        ld hl,l_odd
1:      ld (l_tab+1),a
        ld (l_par+1),hl
        ld a,BOPG1
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        exx
        jp l_same
        ent
loopend:

; place E's line is cleared from byte B on to C on either side (C = 38: all of it)
ends:   ld d,LADLO/256
        ld a,(de)
        ld l,a
        inc d
        ld a,(de)
        or ixl
        ld h,a
        ld a,c
        cp HMAX/2
        jr nc,2F
        sub b
        ld e,b
        ld d,0
        add hl,de
        ld b,a                          ; B bytes
        ld c,a
        ld a,d
1:      ld (hl),a
        inc hl
        djnz 1B
        ld a,HMAX                       ; on to the right end: from 76 - new on
        sub e
        sub e
        sub c
        sub c
        ld e,a
        add hl,de
        ld a,d
        ld b,c
3:      ld (hl),a
        inc hl
        djnz 3B
        ret
2:      ld a,HMAX/2                     ; a whole line: 2 x (38 - B) bytes
        sub b
        ld e,b
        ld d,0
        add hl,de
        ld b,a
        ld a,d
4:      dup 2
        ld (hl),a
        inc hl
        edup
        djnz 4B
        ret

; ---- line 210: the picture is over
boirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(newr12)
        inc a
        jr z,1F
        dec a
        call boshow
        ld a,0xFF
        ld (newr12),a
1:      ld a,(bolive)                   ; the board: black until the lines over it are past
        or a
        jr z,1F
        ld hl,ASIC_PAL+2
        ld de,ASIC_PAL+3
        ld bc,29
        ld (hl),b
        ldir
        ld bc,0xBC01
        out (c),c
        ld bc,0xBD00+36
        out (c),c
        ld a,BOTOP-5
        ld (ASIC_PRI),a
        ld hl,bopal
        ld (irqv),hl
1:      call tune
        ld a,(tick)
        rrca
        call c,pad
        ld a,(bolive)                   ; the flash: every pen but black the same white, a level less a frame
        or a
        jr z,4F
        ld hl,(tick)
        inc hl                          ; (for the frame that comes)
        ld de,BOEND
        or a
        sbc hl,de
        jr c,4F
        ld a,15
        sub l
        jr nc,2F
        xor a
2:      ld c,a
        rlca
        rlca
        rlca
        rlca
        or c
        ld hl,BOPAL+2
        ld b,15
3:      ld (hl),a
        inc l
        ld (hl),c
        inc l
        djnz 3B
4:      ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
