; Part 2's twelfth scene (ball.py): a teal disc, lines out of it on all sides that turn in space.  Mode 1, the medal's window, two screens in turn.
; Pen 1 a line, 2 the disc, 3 a line before it: a bit plane for the lines.  A picture: the old lines go, each byte that had a point of one is on a
; list; the disc changes only where its edge has moved; the corners, by tables of the turned axes' multiples; the lines, from their outer ends in.
; The stack is the list while the lines are drawn and while they go: an interrupt may come, it only writes under what is valid.
        include "plus.inc"
        include "tunsym.inc"
        include "ball.inc"
        include "ballhead.inc"
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7
BLNONE  equ 0x8D                        ; mode 1: no ROM,
BLUP    equ 0x85                        ; the upper one,
BLBOTH  equ 0x81
BLLINE  equ 226                         ; the interrupt, under the window
BLYL    equ 0x0100                      ; the lines' addresses: low, high bytes
BLYH    equ 0x0200
BLYL64  equ 0x1A00                      ; the same for rows of 64 bytes
BLQ     equ 0x0300                      ; a quarter of the squares, 0 to 511: 2 pages low, 2 high bytes
BLW     equ 0x0700                      ; half the disc's width at each line, as it was and as it will be
BLTX    equ 0x0A00                      ; the multiples, -12 to 12: 3 for x, 2 for y,
BLTY    equ BLTX+150
BLTY2   equ 0x0B00                      ; the third, 3 for z (high bytes only)
BLTZ    equ BLTY2+50
BLV     equ 0x0E00                      ; under it the corners: z, y, x for each line
BLGEN   equ 0x0E00                      ; the code that adds them up, 39 bytes a line
BLLIST0 equ 0x2C00                      ; the lists' ends
BLLIST1 equ 0x4000
BLREC   equ 0x9000                      ; the pictures
BLSIN   equ 0x1400                      ; the sine: 512 words
BLLOG   equ 0x1800                      ; from the difference of two logarithms to the quotient; at + 256 the logarithms
BLSHOW  equ 0xA000
BLDIR   equ 0xA080
BLANG   equ 0xA100                      ; 11 sines, 11 cosines
BLPAR   equ 0xA200                      ; by half the disc's width: the edge's bytes' places, + 256 the bytes; the left ones at + 128
BLM     equ 0xA130                      ; the turned axes: 9 words
BLISTACK equ 0xBF80                     ; the interrupt's own stack

        org 0x8000
blrun:  di
        ld a,0xC3                       ; (the RAM under the ROM)
        ld (0x38),a
        ld hl,blirq
        ld (0x39),hl
        ei
        ld a,BLDPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,BLUP-4                     ; both ROMs: the interrupt is still the one before
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld hl,BLPICS
        ld de,BLREC
        ld bc,BLNPICS
        ldir
        ld hl,BLSEEN
        ld de,BLSHOW
        ld bc,BLNSEEN
        ldir
        ld hl,BLDIRS
        ld de,BLDIR
        ld bc,BLNDIRS
        ldir
        ld hl,BLSINE                    ; the sine: up, down, and both below 0; made where it can be read
        ld de,0x4000
        ld bc,258
        ldir
        ld hl,0x4000+254
        ld b,127
1:      ldi
        inc bc
        ldi
        inc bc
        dec hl
        dec hl
        dec hl
        dec hl
        djnz 1B
        ld hl,0x4000
        ld de,0x4000+512
2:      xor a
        sub (hl)
        ld (de),a
        inc hl
        inc de
        ld a,0
        sbc a,(hl)
        ld (de),a
        inc hl
        inc de
        bit 1,h
        jr z,2B
        ld hl,0x4000
        ld de,BLSIN
        ld bc,1024
        ldir
        ld hl,0x4000                    ; both screens
        call blzero
        ld hl,0xC000
        call blzero
        ld hl,0x0700                    ; no disc yet, no lines
3:      ld (hl),0
        inc hl
        ld a,h
        cp 0x0A
        jr nz,3B
        ld hl,BLLIST0-18
        ld (bllists),hl
        call blend
        ld hl,BLLIST1-18
        ld (bllists+2),hl
        call blend
        ld hl,BLLOGS
        ld de,BLLOG
        ld bc,BLNLOGS
        ldir
        ld hl,BLPAR                     ; by half the width: the byte of the edge right and left of the middle, and what they have
        ld c,0
7:      ld a,c
        rrca
        rrca
        and 0x3F
        ld b,a
        add a,36
        ld (hl),a
        set 7,l
        ld a,35
        sub b
        ld (hl),a
        inc h
        ld a,c
        and 3
        ld b,a
        inc b
        ld de,0x0F0F
        jr 9F
8:      srl d
        sla e
9:      djnz 8B
        ld a,e
        cpl
        and 0x0F
        ld (hl),a
        res 7,l
        ld a,d
        cpl
        and 0x0F
        ld (hl),a
        dec h
        inc l
        inc c
        ld a,c
        cp 72
        jr nz,7B
        ld hl,BLYL
        ld a,72
        call blrowtab
        ld hl,BLYL64
        ld a,64
        call blrowtab
        call bltab
        ld hl,blgen                     ; (in the triangle's page)
        call bltrj
        ld hl,BLREC
        ld (blat),hl
        ld hl,BLBEGIN
        ld (blt),hl
        xor a
        ld (blbuf),a
        ld (blnew),a
        ld (blshape),a
        ld hl,(tick)                    ; just behind an interrupt: from now on the next one is at another line, under this window
4:      ld a,(tick)
        cp l
        jr z,4B
        di
        ld hl,blirq
        ld (irqv),hl
        ld a,P_ASIC
        call rm_set
        ld a,BLLINE
        ld (ASIC_PRI),a
        ld hl,BLMAG
        ld (ASIC_PAL+2),hl
        ld hl,BLTEAL
        ld (ASIC_PAL+4),hl
        ld hl,BLFAINT
        ld (ASIC_PAL+6),hl
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD30
        out (c),c
        ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00
        out (c),c
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,BLNONE
        ld (garom),a
        ld b,0x7F
        out (c),a
        ei

; ---- a picture
blloop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,blback
        rrca
        jp c,blaway
        ld hl,(blat)
        ld a,(hl)
        inc hl
        ld c,a
        ld b,0
        ld a,(hl)
        inc hl
        or a
        jp z,blover
        ld (blr),a
        ld a,(hl)
        inc hl
        ld (blcy),a
        ld a,(hl)
        inc hl
        ld (blat),hl
        ld e,0
        bit 7,a
        jr z,1F
        add a,a
        ld e,a
        xor a
1:      ld d,a
        and 0x3F
        ld (bln),a
        ld a,d
        and 0x40
        ld (bltall),a
        ld a,e
        ld (bltop),a
        ld hl,(blt)
        add hl,bc
        ld (blt),hl
        ld a,(blbuf)                    ; the screen's high byte: 0x40, 0xC0
        or a
        ld a,0x40
        jr z,2F
        ld a,0xC0
2:      ld (blbase2+1),a
        call blerase
        ld a,(bltall)
        or a
        call nz,blrows64
        call bldisc
        ld a,(bln)
        or a
        jr z,3F
        call blmatrix
        call blmult
        call bllines
        jr 4F
3:      ld a,(blbuf)
        call blslot
        push hl
        ld hl,BLLIST0-18
        jr z,5F
        ld hl,BLLIST1-18
5:      ex de,hl
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
4:      ld a,(blbuf)                    ; to be seen from its time on
        xor 1
        ld (blbuf),a
        ld a,0x10
        jr nz,6F
        ld a,0x30
6:      ld c,a
        ld a,(bltall)
        ld (blnewt),a
        ld a,c
        ld (blnew),a
7:      call bltri                      ; (the triangle in or out, at its tick)
        ld a,(pad_new)                  ; (keys)
        and 3
        jr nz,8F
        ld a,(blnew)
        or a
        jr nz,7B
8:      jp blloop

blover: call blblack
        ld bc,0xBC06                    ; its 30 rows; the rest is as it needs it
        out (c),c
        ld bc,0xBD00+30
        out (c),c
        jp theend1
blaway  equ blover
blback: call blblack
        call boquiet
        ld a,3
        call tosect
        jp zooms
; black, the frame as it was before the medal (medal.asm), the ROMs
blblack: di
        ld a,BLBOTH                     ; (the routines are in the lower ROM)
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,P_ASIC
        call rm_set
        call dark
        ld bc,0xBC01                    ; the window as it was
        out (c),c
        ld bc,0xBD00+36
        out (c),c
        ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00
        out (c),c
        ld a,3
        ld (blshape),a
        ld a,P_RAM
        call rm_set
        ei
1:      ld a,(blshape)
        or a
        jr nz,1B
        ret

blzero: ld d,h
        ld e,1
        ld bc,0x3FFF
        ld (hl),0
1:      ld a,h                          ; (written only: under 0xC000 the ROM would be read)
        ld (hl),0
        inc l
        jr nz,1B
        inc h
        ld a,h
        and 0x3F
        jr nz,1B
        ret
; nine words that lead nowhere: the list's end
blend:  ld b,18
1:      ld (hl),0
        inc hl
        djnz 1B
        ret
blslot: or a                            ; A = the screen: HL = where its list's begin is kept
        ld hl,bllists
        ret z
        ld hl,bllists+2
        ret

; the old lines of this screen
blerase: ld a,(blbuf)
        call blslot
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (blsp+1),sp
        ld sp,hl
        ld bc,0x000F
1:
        dup 8
        pop hl
        ld a,(hl)
        and c
        ld (hl),a
        edup
        ld a,h
        or a
        jr nz,1B
blsp:   ld sp,0
        ld a,(blbuf)                    ; (an interrupt may have written over its end)
        or a
        ld hl,BLLIST0-18
        jp z,blend
        ld hl,BLLIST1-18
        jp blend

; ---- the lines
bllines: ld (blsp2+1),sp
        ld a,(bln)                      ; the corners: of the last one first
        ld c,a
        ld a,BLMOST
        sub c
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl                       ; 39
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        sbc hl,de
        ld de,BLGEN
        add hl,de
        ld sp,BLV
        jp (hl)
blgened: ld (blvp+1),sp
        ld a,(blbuf)
        or a
        ld hl,BLLIST0-18
        jr z,1F
        ld hl,BLLIST1-18
1:      ld sp,hl
        ld a,(bln)
        ld (blleft),a
blline:
blvp:   ld hl,0                         ; z, y, x: the first line first
        inc hl
        ld a,(hl)
        inc l
        and 127
        ld e,a
        ld d,BLSHOW/256
        ld a,(de)
        or a
        jr nz,1F
        ld de,5                         ; behind the disc
        add hl,de
        dec hl
        ld (blvp+1),hl
        jp blnext
1:      ld (blseen+1),a
        ld e,(hl)
        inc l
        ld d,(hl)
        inc l
        ld c,(hl)
        inc l
        ld b,(hl)
        inc hl
        ld (blvp+1),hl
        ld hl,64                        ; E = |y|, D = |x|; their signs
        add hl,de
        ld a,h
        ld (blsy),a
        add hl,hl
        ld e,h
        rla
        jr nc,2F
        xor a
        sub e
        ld e,a
2:      ld hl,64
        add hl,bc
        ld a,h
        ld (blsx),a
        add hl,hl
        ld d,h
        rla
        jr nc,3F
        xor a
        sub d
        ld d,a
3:      ld a,e
        cp d
        jp c,blflat
        or a
        jp z,blnext

; more up or down than sideways
        ld (blbig),a
        ld a,d
        ld (blsmall),a
        call blslope                    ; D = points to draw, E = how far sideways in each line, / 256
        ld hl,(blbig)
        ld a,(blsy)
        rla
        ld a,(blcy)
        jr c,4F
        add a,l                         ; under the middle: upwards
        jr c,5F
        cp 224
        jr c,7F
5:      sub 223                         ; (less than 256)
        ld h,223
        jr 6F
4:      sub l
        jr nc,10F
        neg
        ld h,0
6:      ld c,a                          ; so many are outside
        ld a,h
        ld (blline1),a
        ld a,d
        sub c
        jp z,blnext
        jp c,blnext
        ld d,a
        ld a,c
        call blmul
        ld hl,128
        add hl,bc
        ld a,(blsmall)
        sub h
        ld (blsmall),a
        ld a,l
        jr 8F
10:     cp 224                          ; (the middle is under the window, and this too)
        jp nc,blnext
7:      ld (blline1),a
        ld a,128
8:      push af                         ; where it has got to between two points
        ld a,(blsmall)
        call blplace
        ld a,(blline1)
        and 7
        add a,a
        ld c,a
        ld a,(blsx)
        rla
        sbc a,a
        and 16
        or c
        ld c,a
        ld a,(blsy)
        rla
        sbc a,a
        and 32
        or c
        add a,blyjump&255
        ld (bljump+2),a
        ld c,ixl
bljump: ld ix,(blyjump)
        pop af
        ld b,a
        jp (ix)

; more sideways
blflat: ld a,d
        ld (blbig),a
        ld a,e
        ld (blsmall),a
        call blslope
        ld a,(blsx)
        rla
        ld a,143                        ; right: to 143, left: to 144
        jr nc,1F
        inc a
1:      ld c,a
        ld h,128
        ld a,(blbig)
        sub c
        jr z,2F
        jr c,2F
        ld c,a
        ld a,(blbig)
        sub c
        ld (blbig),a
        ld a,d
        sub c
        jp z,blnext
        jp c,blnext
        ld d,a
        ld a,c
        call blmul
        ld hl,128
        add hl,bc
        ld a,(blsmall)
        sub h
        ld (blsmall),a
        ld h,l
2:      ld a,(blsmall)                  ; H = where between two lines; is the line in the window?
        ld l,a
        ld a,(blsy)
        rla
        ld a,(blcy)
        jr c,3F
        add a,l
        jr c,4F
        cp 224
        jr c,6F
        jr 4F
3:      sub l
        jr c,4F
        cp 224
        jr c,6F
        jp blnext
4:      ld a,h                          ; one point further in
        add a,e
        ld h,a
        jr nc,5F
        ld a,l
        dec a
        ld (blsmall),a
5:      ld a,(blbig)
        dec a
        ld (blbig),a
        dec d
        jr nz,2B
        jp blnext
6:      ld (blline1),a
        ld a,h
        push af
        ld a,(blbig)
        call blplace
        ld c,a                          ; the point in its byte, 0 to 3
        add a,a
        ld b,a
        ld a,(blsx)
        rla
        sbc a,a
        and 8
        or b
        ld b,a
        ld a,(blsy)
        rla
        sbc a,a
        and 16
        or b
        add a,blxjump&255
        ld (bljumpx+2),a
        ld c,d
        ld d,0
bljumpx: ld ix,(blxjump)
        pop af
        jp (ix)

; D = how many points of (blbig) are seen, E = (blsmall) * 256 / (blbig), 255 at most
blslope: ld a,(blbig)
        ld e,a
blseen: ld a,0
        call blmul
        ld d,b
        ld a,d
        or a
        jr nz,1F
        pop hl                          ; nothing of it
        jp blnext
1:      ld a,(blsmall)
        ld e,a
        or a
        ret z
        ld l,a
        ld h,BLLOG/256+1
        ld e,(hl)
        ld a,(blbig)
        ld l,a
        ld a,(hl)
        sub e
        ld l,a
        dec h
        ld e,(hl)
        ret
; BC = A * E
blmul:  ld b,a
        add a,e
        ld l,a
        ld a,BLQ/256
        adc a,0
        ld h,a
        ld c,(hl)
        inc h
        inc h
        ld a,b
        ld b,(hl)
        sub e
        jr nc,1F
        neg
1:      ld l,a
        ld h,BLQ/256
        ld a,c
        sub (hl)
        ld c,a
        inc h
        inc h
        ld a,b
        sbc a,(hl)
        ld b,a
        ret
; A = |x|, (blsx) its side, (blline1) the line: HL = the byte, A = the point in it, IXL its bit
blplace: ld c,a
        ld a,(blsx)
        rla
        ld a,c
        jr c,1F
        rrca
        rrca
        and 0x3F
        add a,36
        ld b,a
        ld a,c
        jr 2F
1:      add a,3
        rrca
        rrca
        and 0x3F
        ld b,a
        ld a,36
        sub b
        ld b,a
        xor a
        sub c
2:      and 3
        ld c,a
        ld hl,(blline1)
        ld h,BLYL/256
        ld a,(hl)
        inc h
        ld h,(hl)
        add a,b
        ld l,a
        ld a,h
blbase2: adc a,0
        ld h,a
        ld a,c
        ld ixl,0x80
        or a
        ret z
        ld ixl,0x40
        dec a
        ld a,c
        ret z
        ld ixl,0x20
        cp 2
        ret z
        ld ixl,0x10
        ret

blnext: ld hl,blleft
        dec (hl)
        jp nz,blline
        ld hl,0
        add hl,sp
blsp2:  ld sp,0
        ex de,hl
        ld a,(blbuf)
        call blslot
        ld (hl),e
        inc hl
        ld (hl),d
        ret

; one point a line: HL, C its byte and bit, B + E: sideways at a carry, D points.  The pieces are the lines of a row
        macro BLSIDE right
        ld a,b
        add a,e
        ld b,a
        jr nc,.n
        if right
        rrc c
        bit 3,c
        jr z,.n
        ld c,0x80
        inc hl
        else
        rlc c
        jr nc,.n
        ld c,0x10
        dec hl
        endif
.n:
        endm
        macro BLPOINT
        ld a,(hl)
        or c
        ld (hl),a
        push hl
        dec d
        jp z,blnext
        endm
        macro BLTHERE                   ; (the window's last row: no further)
        ld a,h
        and 7
        cp 7
        jr nz,.n
        ld a,l
        cp 0x98
        jp nc,blnext
.n:
        endm
blul7:  BLPOINT
        res 3,h
        BLSIDE 0
blul6:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 0
blul5:  BLPOINT
        res 3,h
        BLSIDE 0
blul4:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 0
blul3:  BLPOINT
        res 3,h
        BLSIDE 0
blul2:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 0
blul1:  BLPOINT
        res 3,h
        BLSIDE 0
blul0:  BLPOINT
        ld a,l
        add a,0xB8
        ld l,a
        ld a,h
        adc a,0x37
        ld h,a
        BLSIDE 0
        jp blul7
blur7:  BLPOINT
        res 3,h
        BLSIDE 1
blur6:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 1
blur5:  BLPOINT
        res 3,h
        BLSIDE 1
blur4:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 1
blur3:  BLPOINT
        res 3,h
        BLSIDE 1
blur2:  BLPOINT
        ld a,h
        sub 8
        ld h,a
        BLSIDE 1
blur1:  BLPOINT
        res 3,h
        BLSIDE 1
blur0:  BLPOINT
        ld a,l
        add a,0xB8
        ld l,a
        ld a,h
        adc a,0x37
        ld h,a
        BLSIDE 1
        jp blur7
bldl0:  BLPOINT
        set 3,h
        BLSIDE 0
bldl1:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 0
bldl2:  BLPOINT
        set 3,h
        BLSIDE 0
bldl3:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 0
bldl4:  BLPOINT
        set 3,h
        BLSIDE 0
bldl5:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 0
bldl6:  BLPOINT
        set 3,h
        BLSIDE 0
bldl7:  BLPOINT
        BLTHERE
        ld a,l
        add a,72
        ld l,a
        ld a,h
        adc a,0xC8
        ld h,a
        BLSIDE 0
        jp bldl0
bldr0:  BLPOINT
        set 3,h
        BLSIDE 1
bldr1:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 1
bldr2:  BLPOINT
        set 3,h
        BLSIDE 1
bldr3:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 1
bldr4:  BLPOINT
        set 3,h
        BLSIDE 1
bldr5:  BLPOINT
        ld a,h
        add a,8
        ld h,a
        BLSIDE 1
bldr6:  BLPOINT
        set 3,h
        BLSIDE 1
bldr7:  BLPOINT
        BLTHERE
        ld a,l
        add a,72
        ld l,a
        ld a,h
        adc a,0xC8
        ld h,a
        BLSIDE 1
        jp bldr0

; one point a column: C points, D the bits of this byte, A + E: a line on at a carry
        macro BLFLUSH
        ld a,(hl)
        or d
        ld (hl),a
        push hl
        ld d,0
        endm
        macro BLCOL bitno, down, across, nxt
        set bitno,d
        dec c
        jp z,blflush
        add a,e
        jr nc,.n
        ld b,a
        BLFLUSH
        if down
        ld a,h
        add a,8
        ld h,a
        and 0x38
        jr nz,.r
        ld a,h
        sub 8
        ld h,a
        BLTHERE
        ld a,l
        add a,72
        ld l,a
        ld a,h
        adc a,0xC8
        ld h,a
        else
        ld a,h
        sub 8
        ld h,a
        cpl
        and 0x38
        jr nz,.r
        ld a,l
        add a,0xB8
        ld l,a
        ld a,h
        adc a,0x3F
        ld h,a
        endif
.r:
        if across = 1
        inc hl
        endif
        if across = 2
        dec hl
        endif
        ld a,b
        jp nxt
.n:
        endm
blful3:  BLCOL 4,0,0,blful2
blful2:  BLCOL 5,0,0,blful1
blful1:  BLCOL 6,0,0,blful0
blful0:  BLCOL 7,0,2,blful3
        ld b,a
        BLFLUSH
        dec hl
        ld a,b
        jp blful3
blfur0:  BLCOL 7,0,0,blfur1
blfur1:  BLCOL 6,0,0,blfur2
blfur2:  BLCOL 5,0,0,blfur3
blfur3:  BLCOL 4,0,1,blfur0
        ld b,a
        BLFLUSH
        inc hl
        ld a,b
        jp blfur0
blfdl3:  BLCOL 4,1,0,blfdl2
blfdl2:  BLCOL 5,1,0,blfdl1
blfdl1:  BLCOL 6,1,0,blfdl0
blfdl0:  BLCOL 7,1,2,blfdl3
        ld b,a
        BLFLUSH
        dec hl
        ld a,b
        jp blfdl3
blfdr0:  BLCOL 7,1,0,blfdr1
blfdr1:  BLCOL 6,1,0,blfdr2
blfdr2:  BLCOL 5,1,0,blfdr3
blfdr3:  BLCOL 4,1,1,blfdr0
        ld b,a
        BLFLUSH
        inc hl
        ld a,b
        jp blfdr0
blflush: ld a,(hl)
        or d
        ld (hl),a
        push hl
        jp blnext
        align 64
blyjump: defw blul0,blul1,blul2,blul3,blul4,blul5,blul6,blul7
        defw blur0,blur1,blur2,blur3,blur4,blur5,blur6,blur7
        defw bldl0,bldl1,bldl2,bldl3,bldl4,bldl5,bldl6,bldl7
        defw bldr0,bldr1,bldr2,bldr3,bldr4,bldr5,bldr6,bldr7
blxjump: defw blful0,blful1,blful2,blful3
        defw blfur0,blfur1,blfur2,blfur3
        defw blfdl0,blfdl1,blfdl2,blfdl3
        defw blfdr0,blfdr1,blfdr2,blfdr3

; the ball sinks to the screen's last line: the window gets 256 lines, so its rows 64 bytes.  This screen, if it is not so yet: its disc is taken
; away, the lines' code changed (ball.py finds the places in it)
blrows64: ld a,(blbuf)
        ld e,a
        ld d,0
        ld hl,bl64is
        add hl,de
        ld a,(hl)
        or a
        ret nz
        ld (hl),1
        ld a,BLYL/256
        ld (blrow+1),a
        ld hl,blr
        ld a,(hl)
        push af
        push hl
        ld (hl),0
        call bldisc
        pop hl
        pop af
        ld (hl),a
        ld a,BLYL64/256
        ld (blrow+1),a
        ld hl,blplaces
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or a
        ret z
        ld a,(hl)
        inc hl
        ld (de),a
        jr 1B
; HL = where, A = the bytes of a row
blrowtab: ld (blrowby+1),a
        ld de,0
        ld c,28
1:      ld b,8
        push de
2:      ld (hl),e
        inc h
        ld (hl),d
        dec h
        inc l
        ld a,d
        add a,8
        ld d,a
        djnz 2B
        pop de
        ld a,e
blrowby: add a,72
        ld e,a
        jr nc,4F
        inc d
4:      dec c
        jr nz,1B
        ret
; ---- line 226
blirq:  push af
        push bc
        push de
        push hl
        ld (blspi+1),sp                 ; what was the stack may be under the lower ROM: that would be read
        ld sp,BLISTACK
        ld bc,0x7F00+BLBOTH
        out (c),c
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(garom)
        push af
        ld a,BLBOTH
        ld (garom),a
        ld a,(blshape)
        or a
        jr z,2F
        call blshp
        jr 3F
2:      ld a,(blnew)
        or a
        jr z,3F
        ld hl,(tick)
        inc hl
        ld de,(blt)
        or a
        sbc hl,de
        jr c,3F
        ld e,a
        ld a,(blnewt)
        or a
        call nz,bl64
        call blr12
        xor a
        ld (blnew),a
3:      call bltrp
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
blspi:  ld sp,0
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; the triangle's flashes (in the screens, its pens hidden): pens 1 and 3 and the sprites' 1 magenta for 6 ticks, at BLFLASH0 + 0, 12, 192, 204
bltrp:  ld a,(bltrs)
        dec a
        ret nz
        ld a,(tick)                     ; (from BLTRIN to BLTROUT: before BLFLASH0 it comes out at 214 or more)
        sub BLFLASH0-3&255              ; (3 sooner: seen when the pictures of the same tick are, as the tests count)
        cp 192
        jr c,1F
        sub 192
1:      cp 18
        jr nc,2F
        cp 6
        jr c,3F
        cp 12
        jr c,2F
3:      ld hl,BLMAG
        ld d,h
        ld e,l
        jp bltrw
2:      ld hl,0
        ld de,BLTEAL
        jp bltrw
; the triangle in or out at its tick: the work is in the lists' page (trrom)
bltri:  ld a,(bltrs)
        cp 2
        ret nc
        ld hl,(tick)
        ld de,BLTRIN
        or a
        jr z,1F
        ld de,BLTROUT
1:      or a
        sbc hl,de
        ret c
        inc a
        ld (bltrs),a
        add a,a                         ; the window 3 rows higher (7) or back (5): blshp
        neg
        add a,9
        ld (blshape),a
        ld hl,trrom
; call HL in the triangle's page (BLTRPG)
bltrj:  ld (bltrjc+1),hl
        ld a,(garom)
        push af
        ld a,(uppage)
        push af
        ld a,BLTRPG
        call blpage
bltrjc: call 0
        pop af
        call blpage
        pop af
        jp blrom
; the window of the end: 64 bytes wide, 256 lines, its first four rows the last ones of the 2 K, always empty; E = R12
bl64:   ld hl,bl64r
        ld b,0xBC
1:      ld a,(hl)
        inc hl
        or a
        jr z,2F
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        dec b
        jr 1B
2:      ld a,e
        or 3
        ld e,a
        ret
bl64r:  defb 1,32,6,32,13,0x80,0
blshape: defb 0
;            R4, R7, the next interrupt's line, the next step
blforms: defb 35,32,BLLINE,4
        defb 38,35,250,0
        defb 41,35,BLLINE,6
        defb 38,32,BLLINE,0
        defb 35,32,BLLINE,8
        defb 38,35,BLLINE,0             ; (the line kept: raised at 226 it would come again at 250, a tick too many)
blshow: defb 0x30
bltall3: defb 0
blnew:  defb 0
blnewt: defb 0                          ; that picture is in rows of 64 bytes
bltall: defb 0                          ; the one being made is
bl64is: defw 0                          ; the screens that are
blbuf:  defb 0
blat:   defw 0
blt:    defw 0
blr:    defb 0                          ; the picture: radius, the middle's line, the first line
blcy:   defb 0
bltop:  defb 0
bln:    defb 0
blhas:  ds 6
bllists: ds 4
blleft: defb 0
blbig:  defb 0
blsmall: defb 0
blsx:   defb 0
blsy:   defb 0
blline1: defb 0
bla:    defw 0
blb:    defw 0
blg:    defw 0
blp:    defw 0
blq:    defw 0
        display "main end ",$
        assert $ <= 0x8000+BLLEN
        ds 0x8000+BLLEN-$

        disp BLMORE
; the disc: only what has changed on this screen.  Half its width at each line from the middle, for every radius, is in the cartridge
bldisc: ld hl,blr
        ld a,(blbuf)
        or a
        ld de,blhas
        jr z,1F
        ld de,blhas+3
1:      push hl
        push de
        ld bc,0x0300
2:      ld a,(de)
        cp (hl)
        jr z,3F
        inc c
3:      inc hl
        inc de
        djnz 2B
        pop de
        pop hl
        ld a,c
        or a
        ret z
        call blstored                   ; a step that is there as code?
        ret c
        push hl
        push de
        ld a,(blbuf)                    ; the bytes right and left of the middle
        or a
        ld a,0x40
        jr z,4F
        ld a,0xC0
4:      ld (bqr+2),a
        ld (bql+2),a
        ld a,BLPPG
        call blpage
        pop de
        pop hl
        push hl
        push de
        call 5F
        pop de
        pop hl
        ldi                             ; now this screen has it
        ldi
        ldi
        ld a,BLNONE
        jp blrom
5:      inc de                          ; around the same middle, all of it: two lines at a time
        inc hl
        ld a,(de)
        cp (hl)
        jp nz,blrows
        cp BLMY
        jp nz,blrows
        inc de
        inc hl
        ld a,(de)
        or (hl)
        jp nz,blrows
        ld a,(blr)
        call blprof
        push hl
        ld a,(blbuf)
        or a
        ld a,(blhas)
        jr z,6F
        ld a,(blhas+3)
6:      ld c,a                          ; C = the old, B = the new radius
        call blprof
        ex de,hl
        ld a,(blr)
        ld b,a
        pop hl                          ; HL = the new, DE = the old outline
        ld iyl,BLMY
        ld iyh,BLMY-1
        ld a,0x1A                       ; ld a,(de); ld a,(hl)
        ld (bqold),a
        ld a,0x7E
        ld (bqnew),a
        ld a,b
        cp c
        jr c,7F                         ; smaller
        ld a,0xAF                       ; after the old one's last line: xor a
        ld (bqtail+1),a
        ld a,bqold&255
        ld (bqtail+3),a
        ld a,bqold/256
        ld (bqtail+4),a
        ld a,b
        sub c
        ld b,c
        jr 8F
7:      ld a,0xAF
        ld (bqtail+1),a
        ld a,bqnew&255
        ld (bqtail+3),a
        ld a,bqnew/256
        ld (bqtail+4),a
        ld a,c
        sub b
8:      ld (bqrest+1),a
        exx
bqpair: exx
bqold:  ld a,(de)
        inc de
        ld c,a
bqnew:  ld a,(hl)
        inc hl
        cp c
        jr z,1F
        ld ixl,a
        ld a,c
        exx
        ld b,a
        ld c,ixl
        call blparam
        ld a,iyl
        ld l,a
        call blrow
        ld a,iyh
        ld l,a
        call blrow
        exx
1:      inc iyl
        dec iyh
        djnz 2F
bqtail: ld a,0
        ld (bqold),a
bqrest: ld a,0                          ; so many lines only one of them has
        or a
        jr z,3F
        ld b,a
        xor a
        ld (bqrest+1),a
2:      exx
        jp bqpair
3:      exx
        ret

; the middle moves, or not all is uncovered: line by line
blrows: ld a,(blbuf)
        or a
        ld hl,blhas
        jr z,1F
        ld hl,blhas+3
1:      ld d,BLW/256
        call blfull
        ld hl,blr
        ld d,BLW/256+1
        call blfull
        ld hl,BLW
        ld d,BLW/256+1
2:      ld e,l
        ld a,(de)
        cp (hl)
        jr nz,4F
3:      inc l
        ld a,l
        cp 224
        jr nz,2B
        ret
4:      push hl
        ld b,(hl)
        ld c,a
        ld e,l
        push de
        call blparam
        pop de
        ld l,e
        push de
        call blrow
        pop de
        pop hl
        jr 3B
; HL = radius, middle's line, first line: the widths of all lines into the page D
blfull: ld a,(hl)
        ld (bfr+1),a
        inc hl
        ld a,(hl)
        ld (bfcy+1),a
        inc hl
        ld a,(hl)
        ld (bftop+1),a
        ld e,0
        xor a
1:      dup 8
        ld (de),a
        inc e
        edup
        jr nz,1B
bfr:    ld a,0
        or a
        ret z
        ld c,a
        call blprof
        push hl
bfcy:   ld a,0
        ld e,a
        cp 224
        jr nc,3F
        ld b,c
2:      ld a,(hl)                       ; from the middle down
        inc hl
        ld (de),a
        inc e
        ld a,e
        cp 224
        jr nc,3F
        djnz 2B
3:      pop hl
        ld a,(bfcy+1)
        ld e,a
        ld b,c
4:      dec e                           ; and up
        ld a,(hl)
        inc hl
        ld (de),a
        ld a,e
        or a
        jr z,bftop
        djnz 4B
bftop:  ld a,0
        or a
        ret z
        ld b,a
        ld e,0
        xor a
5:      ld (de),a
        inc e
        djnz 5B
        ret
; A = a radius: HL = its outline
blprof: or a
        ret z
        sub BLLEAST
        add a,a
        ld l,a
        ld h,0
        ld a,BLPROF&255
        add a,l
        ld l,a
        ld a,BLPROF/256
        adc a,0
        ld h,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
; B = the old, C = the new width (not the same): what blrow needs
blparam: ld h,BLPAR/256
        ld l,c
        ld a,(hl)
        ld d,a
        ld (bqr+1),a
        set 7,l
        ld a,(hl)
        ld (bql+1),a
        inc h
        ld a,(hl)
        ld (bqe2+1),a
        res 7,l
        ld a,(hl)
        ld (bqe1+1),a
        dec h
        ld a,b
        cp c
        jr nc,1F
        ld l,b                          ; wider: from the new edge inwards
        ld a,d
        sub (hl)
        add a,a
        add a,a
        ld e,a
        ld a,bqin&255
        sub e
        ld (bqj+1),a
        ld a,0x0F
        ld (bqv+1),a
        ret
1:      add a,3                         ; narrower: outwards
        ld l,a
        ld a,(hl)
        scf
        sbc a,d
        add a,a
        add a,a
        ld e,a
        ld a,bqout&255
        sub e
        ld (bqj+1),a
        xor a
        ld (bqv+1),a
        ret
; the line L: the edge's two bytes, then those beside them
blrow:  ld h,BLYL/256                   ; (or BLYL64)
        ld e,(hl)
        inc h
        ld d,(hl)
bqr:    ld hl,0
        add hl,de
        ex de,hl
bql:    ld bc,0
        add hl,bc
bqe1:   ld a,0
        ld (de),a
bqe2:   ld (hl),0
bqv:    ld a,0
bqj:    jp bqin
blplaces: defb "PLACES"                 ; address, byte; 0
        ds 41*3+2-6
        align 256
        dup 18
        dec de
        inc hl
        ld (de),a
        ld (hl),a
        edup
bqin:   ret
        dup 18
        inc de
        dec hl
        ld (de),a
        ld (hl),a
        edup
bqout:  ret
        assert bqout/256 = bqin/256

; a step of the radius that is stored as code, in one or more pieces?  DE = what this screen has, HL = blr, both kept; carry: it was, all done
blstored: push hl
        push de
        ld a,(de)
        ld b,a
        ld c,(hl)
        ld hl,blsteps
1:      ld a,(hl)
        inc hl
        or a
        jr z,3F
        cp b
        ld a,(hl)
        inc hl
        jr nz,2F
        cp c
        jr z,4F
2:      inc hl
        inc hl
        inc hl
        jr 1B
3:      pop de
        pop hl
        ret                             ; (no carry)
4:      push bc
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        call blpage
        ld hl,blstret
        push hl
        push de
        ret
blstret: ld a,BLNONE
        call blrom
        pop hl
        pop bc
        ld a,(hl)                       ; another piece?
        inc hl
        cp b
        jr nz,5F
        ld a,(hl)
        inc hl
        cp c
        jr z,4B
5:      pop de
        ld a,c
        ld (de),a
        pop hl
        scf
        ret
blpage: ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,BLUP
blrom:  ld (garom),a
        ld b,0x7F
        out (c),a
        ret
blsteps:
        include "ballstep.inc"
; the lines' addresses (without the screen's), quarter squares
bltab:
        ld hl,BLQ                       ; n * n / 4: goes up by n / 2 and, from odd to even, one more: (n * n) / 4 + (n + 1) / 2 rounded down
        ld de,0                         ; DE = the value
        ld bc,0                         ; n
4:      ld (hl),e
        inc h
        inc h
        ld (hl),d
        dec h
        dec h
        inc bc
        push hl
        ld h,b
        ld l,c
        srl h
        rr l
        add hl,de
        ex de,hl
        pop hl
        inc l
        jr nz,4B
        inc h
        ld a,h
        cp BLQ/256+2
        jr nz,4B
        ret
; ---- the axes, turned about three others: products of sines and cosines as sums
blmatrix: ld hl,(blt)
        ld de,-10380
        add hl,de
        ld b,h
        ld c,l                          ; u
        ld hl,6
        or a
        sbc hl,bc
        ld (bla),hl
        push hl
        ld hl,420
        add hl,bc
        ld (blb),hl
        ld hl,101
        add hl,bc
        add hl,hl
        add hl,hl
        ld (blg),hl
        ld b,h
        ld c,l                          ; BC = g
        pop de                          ; DE = a
        ld ix,BLANG
        ld hl,(blb)
        call blsico                     ; b
        ld hl,(blb)
        ex de,hl
        or a
        sbc hl,de                       ; HL = p = a - b, DE = b
        ld (blp),hl
        call blsico
        ld hl,(bla)
        add hl,de
        ld (blq),hl                     ; q = a + b
        call blsico
        ex de,hl
        ld hl,(blb)
        call blpair                     ; b - g, b + g
        ld hl,(bla)
        call blpair
        ld hl,(blp)
        call blpair
        ld hl,(blq)
        call blpair
        ld de,blsums                    ; nine sums of those
        ld ix,BLM
1:      ld bc,0
2:      ld a,(de)
        inc de
        cp 0xF0
        jr nc,4F
        ld l,a                          ; the word's offset, bit 0: less
        and 0xFE
        ld h,BLANG/256
        add a,BLANG&255
        ld l,a
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        dec de
        ld a,(de)
        inc de
        rrca
        jr c,3F
        add hl,bc
        ld b,h
        ld c,l
        jr 2B
3:      ld a,c
        sub l
        ld c,a
        ld a,b
        sbc a,h
        ld b,a
        jr 2B
4:      and 3
        jr z,6F
5:      sra b
        rr c
        dec a
        jr nz,5B
6:      ld (ix+0),c
        ld (ix+1),b
        inc ix
        inc ix
        ld a,ixl
        cp BLM+18&255
        jr nz,1B
        ret
blpair: push hl
        or a
        sbc hl,bc
        call blsico
        pop hl
        add hl,bc
; the sine and the cosine of HL to IX
blsico: push hl
        add hl,hl
        ld a,h
        and 3
        add a,BLSIN/256
        ld h,a
        ld a,(hl)
        ld (ix+0),a
        inc l
        ld a,(hl)
        ld (ix+1),a
        dec l
        ld a,h                          ; 128 further: 256 bytes
        sub BLSIN/256-1
        and 3
        add a,BLSIN/256
        ld h,a
        ld a,(hl)
        ld (ix+22),a
        inc l
        ld a,(hl)
        ld (ix+23),a
        inc ix
        inc ix
        pop hl
        ret
        macro S n
        defb 2*n
        endm
        macro C n
        defb 22+2*n
        endm
        macro NS n
        defb 2*n+1
        endm
        macro NC n
        defb 23+2*n
        endm
; 0 b, 1 p, 2 q, 3 b-g, 4 b+g, 5 a-g, 6 a+g, 7 p-g, 8 p+g, 9 q-g, 10 q+g; at the end of each how often it is halved
blsums: C 3
        C 4
        defb 0xF1
        S 3
        NS 4
        defb 0xF1
        S 0
        defb 0xF0
        S 6
        S 6
        NS 5
        NS 5
        C 7
        C 8
        NC 9
        NC 10
        defb 0xF2
        C 5
        C 5
        C 6
        C 6
        NS 8
        S 7
        S 10
        NS 9
        defb 0xF2
        NS 2
        NS 1
        defb 0xF1
        C 5
        C 5
        NC 6
        NC 6
        NS 10
        NS 9
        S 8
        S 7
        defb 0xF2
        S 6
        S 6
        S 5
        S 5
        C 9
        NC 10
        NC 7
        C 8
        defb 0xF2
        C 1
        C 2
        defb 0xF1

; the multiples of the axes
blmult: ld a,(blr)                      ; the lines' length: 2.5 r - 7
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        srl h
        rr l
        ld a,l
        sub 7
        ld (bllen+1),a
        ld ix,BLM
        ld iy,BLTX
        ld b,6
1:      push bc
        ld e,(ix+0)
        ld d,(ix+1)
        inc ix
        inc ix
        bit 7,d
        push af
        jr z,2F
        xor a
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
2:
bllen:  ld a,0
        ld hl,0
        ld b,8
3:      add hl,hl
        rla
        jr nc,4F
        add hl,de
4:      djnz 3B
        ld b,5
5:      srl h
        rr l
        djnz 5B
        pop af
        jr z,6F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
6:      ex de,hl                        ; DE = one step; the first is -12 of them
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ld b,25
7:      ld (iy+0),l
        ld (iy+1),h
        inc iy
        inc iy
        add hl,de
        djnz 7B
        ld a,iyl
        cp 250
        jr nz,8F
        ld iy,BLTY2
8:      pop bc
        djnz 1B
        ld b,3                          ; z: 1.6875 of it, high bytes only
9:      push bc
        ld e,(ix+0)
        ld d,(ix+1)
        inc ix
        inc ix
        ld h,d
        ld l,e
        sra d
        rr e
        add hl,de
        sra d
        rr e
        sra d
        rr e
        add hl,de
        sra d
        rr e
        add hl,de
        ex de,hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ld b,25
10:     ld (iy+0),h
        inc iy
        add hl,de
        djnz 10B
        pop bc
        djnz 9B
        ret

bltrw:  ld (ASIC_PAL+2),hl
        ld (ASIC_SPRPAL),hl
        ld (ASIC_PAL+6),de
        ret
bltrs:  defb 0                          ; the triangle: 0 not yet, 1 in the screens, 2 out again
; the frame's shape, a step at each interrupt (A = blshape, 3 to 8): 3, 4: three rows higher, as before the medal (the end);
; 7, 8: likewise, and the window three rows taller at the top, those rows the last of the 2 K (black: the triangle's tip, its sprites);
; 5, 6: back down, the window as it was.  The step's first frame is three rows shorter or longer, so that the syncs keep their times.
blshp:  ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,blforms-12
        add hl,de
        ld bc,0xBC04
        out (c),c
        ld b,0xBE                       ; (outi: B less one, then out)
        outi
        ld bc,0xBC07
        out (c),c
        ld b,0xBE
        outi
        ld a,(hl)
        inc hl
        ld (ASIC_PRI),a
        ld a,(hl)
        ld (blshape),a
        sub 6                           ; next 6: back; 8: taller; 0, 4: as it is
        ret c
        ld de,0x1C00                    ; R6 28, R13 0
        jr z,1F
        ld de,0x1F94                    ; R6 31; R12, R13: 3 rows of 36 words back (0x400 - 108 = 0x394)
        ld a,3
1:      ld (bltall3),a
        ld bc,0xBC06
        out (c),c
        inc b
        out (c),d
        ld bc,0xBC0D
        out (c),c
        inc b
        out (c),e
        ld a,(blshow)
        ld e,a
; E = R12 (and that of the window three rows higher)
blr12:  ld a,e
        ld (blshow),a
        ld a,(bltall3)
        or e
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
        ret
        display "more end ",$
        assert $ <= BLMORE+BLLEN2
        ent

; ---- in the upper ROM, after the triangle's lists (ball.py puts it there): into both screens at BLTRIN, the tip in four sprites; out at BLTROUT
        defb "TRIROM"
        disp BLTRCODE
trrom:  ld a,(bltrs)
        dec a
        jr nz,2F
        ld a,P_ASIC
        call trmap
        ld hl,0x4000                    ; sprites 0 to 3 empty
        ld de,0x4001
        ld bc,0x3FF
        ld (hl),l
        ldir
        ld hl,BLTRON
        call trasic
        ld b,0xFF
        jr trscr
2:      ld b,0x0F                       ; (the lines' bits out)
        call trscr
        ld a,P_ASIC
        call trmap
        ld hl,BLTROFF
trasic: ld bc,0xFF40
        call trput
        ld a,P_RAM
trmap:  ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
trscr:  ld hl,BLTRSCR                   ; B = what is kept of a byte
        ld c,0x40
        push bc
        call trput
        pop bc
        ld hl,BLTRSCR
        ld c,0xC0
; HL = (offset, value)..., 0xFF; C = the base's high byte, B = a mask
trput:  ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        cp 0xFF
        ret z
        add a,c
        ld d,a
        ld a,(hl)
        inc hl
        and b
        ld (de),a
        jr trput
        ; the code that adds up the corners: for the last line first
blgen:  ld de,BLGEN
        ld hl,BLDIR+3*BLMOST-3
        ld b,BLMOST
1:      push bc
        push hl
        ld bc,BLTX
        call blgen3
        pop hl
        push hl
        ld bc,BLTY
        call blgen3
        pop hl
        push hl
        ld a,0x3A                       ; ld a,(nn)
        ld (de),a
        inc de
        ld a,(hl)
        inc hl
        add a,BLTZ&255
        ld (de),a
        inc de
        ld a,BLTZ/256
        ld (de),a
        inc de
        ld a,0x21                       ; ld hl,nn
        ld (de),a
        inc de
        ld a,(hl)
        inc hl
        add a,BLTZ+25&255
        ld (de),a
        inc de
        ld a,BLTZ/256
        ld (de),a
        inc de
        ld a,0x86                       ; add a,(hl)
        ld (de),a
        inc de
        ld a,0x2E                       ; ld l,n
        ld (de),a
        inc de
        ld a,(hl)
        add a,BLTZ+50&255
        ld (de),a
        inc de
        ld a,0x86
        ld (de),a
        inc de
        ld a,0xF5                       ; push af
        ld (de),a
        inc de
        pop hl
        dec hl
        dec hl
        dec hl
        pop bc
        djnz 1B
        ex de,hl
        ld (hl),0xC3
        inc hl
        ld de,blgened
        ld (hl),e
        inc hl
        ld (hl),d
        ret
; ld hl,(nn) / ld de,(nn) / add hl,de / ld de,(nn) / add hl,de / push hl; BC = the first of the three tables; the third y is in the next page
blgen3: ld a,0x2A
        ld (de),a
        inc de
        call 2F
        ld a,0xED
        ld (de),a
        inc de
        ld a,0x5B
        ld (de),a
        inc de
        call 2F
        ld a,0x19
        ld (de),a
        inc de
        ld a,0xED
        ld (de),a
        inc de
        ld a,0x5B
        ld (de),a
        inc de
        call 2F
        ld a,0x19
        ld (de),a
        inc de
        ld a,0xE5
        ld (de),a
        inc de
        ret
2:      ld a,(hl)
        inc hl
        add a,a
        add a,c
        ld (de),a
        inc de
        ld a,b
        ld (de),a
        inc de
        ld a,c
        add a,50
        ld c,a
        cp 250
        ret nz
        ld c,0
        inc b
        ret
        ent
