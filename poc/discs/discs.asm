; Part 2's ninth scene: two flashes, then five discs (discs.py), all live: where they are in space, their inks, their edges.
; Mode 0, 104 x 160 in a screen 72 bytes wide, two lines always alike.  Each disc is exclusive-ored with a code of its own, 1 2 4 8 15: so
; black, each disc and each two on each other have a pen each, and "in front of" or "seen through" is only a matter of inks.  Three on each
; other have the pen of the other two; when both are to be seen they are above one another, and an interrupt changes that ink between.
; Only what lies between a disc's old edges and its new ones is changed, on the screen that is seen: a disc is drawn when the beam is not
; on its way through it.  Half the width of a disc at each line comes from a table that is worked out during the flashes.
; The ROMs are off; the interrupt enters by the RAM's own 0x38.
        include "plus.inc"
        include "tunsym.inc"
        include "discs.inc"
        include "dischead.inc"
P_ASIC  equ 0xB8+7
P_RAM   equ 0xA0+7


DCNOROM equ 0x8C                        ; mode 0, both ROMs off
DCLOROM equ 0x88                        ; the lower one on
DCFRAME equ 250                         ; the interrupts' lines: the frame,
DCTOP1  equ 26                          ; then each 32
DCLIST  equ 0x0100                      ; the widths
DCCLIP  equ 0xC000                      ; tables, a page each
DCPTL   equ 0xC100                      ; by the radius x 2 + odd: where its widths are
DCPTH   equ 0xC200
DCSIN   equ 0xC300
DCP     equ 0xC400                      ; 113 x the sine
DCSQL   equ 0xC500                      ; squares
DCSQH   equ 0xC600
DCQL    equ 0xD500                      ; a quarter of them
DCQH    equ 0xD600
DCARR   equ 0xC700                      ; the edges: 5 x 2 pages, left, right, a byte for each two lines
DCLINE  equ 0xD100                      ; each second line's address
DCVARS  equ 0xD200
DCGEN   equ 0xD800                      ; the edges' code, a piece for each row (draw.asm)
ROWS    equ DCHIGH/2

        org 0x8000
        jp discrun

; ---- the interrupts
dcirq:  push af                         ; line 250
        push bc
        push de
        push hl
        ld bc,0x7F00+DCLOROM
        out (c),c
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,(garom)                    ; (the tune puts it back as it thinks it was)
        push af
        ld a,DCLOROM
        ld (garom),a
        ld a,DCFRAME
        ld (dcline),a
        ld a,(dclive)
        or a
        jr z,1F
        ld a,DCTOP1
        ld (ASIC_PRI),a
        ld hl,dctop
        ld (0x39),hl
        xor a                           ; the split only from line 26 on: the frame's last line, 311, has the low 8 bits of TOP - 1 too, and
        ld (ASIC_SPLT),a                ; after a split there the GX4000 begins the next frame at SSA, not at R12 / R13 (HW-105)
        ld a,(dcready)
        or a
        jr z,1F
        xor a
        ld (dcready),a
        ld hl,dcpens
        ld de,ASIC_PAL
        ld bc,32
        ldir
        ld hl,(dcevnew)
        ld (dcevcur),hl
1:      call dcflash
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
dctop:  push af                         ; line 26
        push bc
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld a,TOP-1                      ; six empty rows, then the window from its beginning
        ld (ASIC_SPLT),a
        ld hl,(dcfbase)
        ld bc,312
        add hl,bc
        ld (dcfbase),hl
        ld a,DCTOP1
        ld (dcline),a
        ld hl,dcev
        ld (0x39),hl
        ld hl,(dcevcur)
        jr dcnext
dcev:   push af                         ; an ink, or only where the beam is
        push bc
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
dcevc:  ld hl,0
dcevp:  ld (ASIC_PAL),hl
dcevl:  ld a,0
        ld (dcline),a
        ld hl,(dcevat)
dcnext: ld a,(hl)
        ld (ASIC_PRI),a
        ld (dcevl+1),a
        inc hl
        cp DCFRAME
        jr z,1F
        ld a,(hl)
        ld (dcevp+1),a
        inc hl
        ld a,(hl)
        ld (dcevc+1),a
        inc hl
        ld a,(hl)
        ld (dcevc+2),a
        inc hl
        ld (dcevat),hl
        jr 2F
1:      ld hl,dcirq
        ld (0x39),hl
2:      ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop bc
        pop af
        ei
        ret
; the flashes: the border and pen 0, by the tick of the frame that comes
dcflash: ld hl,(tick)
        inc hl
        ld de,DCBEGIN
        or a
        sbc hl,de
        ret nc
        add hl,de
        ld bc,0
        ld de,DCTEAL
        or a
        sbc hl,de
        jr nc,3F                        ; white to teal to black
        add hl,de
        ld de,DCFLASH
        or a
        sbc hl,de
        jr c,4F
        srl l                           ; up to white by way of violet
        ld a,l
        cp 15
        jr c,1F
        ld a,14
1:      inc a
        ld c,a
        rlca
        rlca
        rlca
        rlca
        or c
        ld c,a
        ld a,l
        cp 21
        jr c,2F
        ld a,21
2:      ld hl,dcgreen
        add a,l
        ld l,a
        ld a,0
        adc a,h
        ld h,a
        ld b,(hl)
        jr 4F
3:      ld a,l
        srl a                           ; n
        cp 30
        jr nc,4F
        ld l,a
        srl a
        ld b,a
        ld a,15
        sub b
        ld b,a                          ; green, blue
        ld c,a
        ld a,14
        sub l
        jr c,4F
        rlca
        rlca
        rlca
        rlca
        or c
        ld c,a
4:      ld (ASIC_PAL),bc
        ld (ASIC_BORDER),bc
        ret

; ---- the beginning
discrun: di
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld hl,0x0010                    ; (the ASIC's words: high byte first)
        ld (ASIC_SSA),hl
        ld a,DCFRAME
        ld (ASIC_PRI),a
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,DCLOROM
        ld (garom),a
        call rm_set
        ld hl,DCVARS
        ld de,DCVARS+1
        ld bc,dcvend2-DCVARS-1
        ld (hl),0
        ldir
        ld a,0xC3
        ld (0x38),a
        ld hl,dcirq
        ld (0x39),hl
        ld (irqv),hl
        ei
        ld hl,0x4000
        ld de,0x4001
        ld bc,0x3FFF
        ld (hl),l
        ldir
        ld hl,DCARR                     ; no edges yet
        ld de,DCARR+1
        ld bc,0x09FF
        ld (hl),l
        ldir
        ld hl,dccrtc
4:      ld a,(hl)
        inc hl
        ld bc,0xBC00
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld a,(hl)
        inc a
        jr nz,4B
        call dctables
        di                              ; from here on the lower ROM is off too
        ld a,DCNOROM
        ld (garom),a
        ld bc,0x7F00+DCNOROM
        out (c),c
        ei
        call dcwidths
        call dcgen
        call dcfirst
        ld hl,DCBEGIN
        ld (dct),hl
        ld hl,DCEVERY
        ld (dcstep),hl
3:      ld hl,(tick)
        ld de,DCBEGIN-2
        or a
        sbc hl,de
        jr c,3B
        ld a,1
        ld (dclive),a

; ---- a picture each DCEVERY ticks
dcloop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jr c,dcback
        rrca
        jr c,dcaway
        ld hl,(dct)
        ld de,DCEND
        or a
        sbc hl,de
        jr nc,dcaway
        call dcspace
        call dcinks
        ld hl,(dct)                     ; from here on a picture less often
        ld de,-DCSLOW
        add hl,de
        jr nc,1F
        ld a,DCTHEN
        ld (dcstep),a
1:      ld hl,(tick)                    ; not before its time
        ld de,(dct)
        or a
        sbc hl,de
        jr nc,2F
        ld hl,(dcidle)                  ; (tests: 23 us each)
        inc hl
        ld (dcidle),hl
        jr 1B
2:      ld a,1
        ld (dcready),a
        call dcdraw
        ld hl,(dct)
        ld (dcdone),hl
        ld de,(dcstep)                  ; the next one; those that are over are left out
3:      add hl,de
        push hl
        ld bc,(tick)
        add hl,de
        or a
        sbc hl,bc
        pop hl
        jr c,3B
        ld (dct),hl
        jr dcloop
dcaway: call dcleave
        jp medals
dcback: call dcleave
        call boquiet
        ld a,3
        call tosect
        jp zooms
dcleave: di
        ld a,GA_MODE1_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld (dclive),a
        ld a,DCFRAME
        ld (ASIC_PRI),a
        ld hl,dcirq
        ld (0x39),hl
        ld a,P_RAM
        call rm_set
        ei
        ret
dccrtc: defb 1,36, 6,DCHIGH/8+TOP/8, 12,0x10+DCHIGH/8*36/256, 13,DCHIGH/8*36&255, 0xFF
        assert (DCHIGH+TOP)/8*36 <= 1024                ; (the empty rows before the window lie behind it)

; what is wanted before the widths
dctables:
        ld hl,DCCLIP                    ; up to 104 itself, then 104, what is below 0 (from 192 on): 0
1:      ld a,l
        cp 192
        jr c,2F
        xor a
2:      cp DCWIDE+1
        jr c,3F
        ld a,DCWIDE
3:      ld (hl),a
        inc l
        jr nz,1B
        ld hl,0                         ; the squares: + 1, + 3, + 5
        ld bc,DCSQL
        ld de,1
2:      ld a,l
        ld (bc),a
        inc b
        ld a,h
        ld (bc),a
        push hl
        srl h
        rr l
        srl h
        rr l
        ld b,DCQH/256
        ld a,h
        ld (bc),a
        dec b
        ld a,l
        ld (bc),a
        pop hl
        ld b,DCSQL/256
        add hl,de
        inc de
        inc de
        inc c
        jr nz,2B
        ld hl,dcsine
        ld de,DCSIN
        ld bc,256
        ldir
        ld bc,DCSIN
1:      ld a,(bc)                       ; 113 x it
        ld e,a
        push bc
        ld a,113
        call mulss
        add hl,hl
        ld a,h
        pop bc
        inc b
        ld (bc),a
        dec b
        inc c
        jr nz,1B
        ret
dcfirst:
        ld hl,dcshwas                   ; no inks worked out yet
        ld b,15
2:      ld (hl),0x80
        inc hl
        djnz 2B
        ld b,5                          ; no disc yet
        ld hl,dcold
1:      ld (hl),0xFF                    ; its first row, its last, x, left is 0, right is 128
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),1
        inc hl
        ld (hl),0
        inc hl
        djnz 1B
        ld hl,dcev0
        ld (dcevcur),hl
        ld (dcevnew),hl
        ret
; half the width of each radius at each line from its middle: the largest w with (2w - 1)^2 <= r^2 - d^2.  Those for the even lines, then
; those for the odd ones, from its top to its bottom
dcwidths: ld hl,DCLIST
        ld (dcw),hl
        ld a,RMIN
1:      ld (dcr),a
        xor a
        call dcwhalf
        ld a,1
        call dcwhalf
        ld a,(dcr)
        inc a
        cp RMAX
        jr nz,1B
        ret
dcwhalf: ld c,a                         ; C = the first line
        ld a,(dcr)
        add a,a
        add a,c
        ld e,a
        ld d,DCPTL/256
        ld hl,(dcw)
        ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        ld a,(dcr)
        sub c
        srl a
        add a,c                         ; (upwards from here, downwards from here or the one before)
        push hl
        exx
        pop hl
        ld e,a
        ld d,0
        add hl,de
        ld d,h
        ld e,l
        exx
        ld a,c
        or a
        jr z,1F
        exx
        dec hl
        exx
1:      ld a,(dcr)                      ; w, for the line 0
        inc a
        srl a
        ld b,a
        ld hl,0                         ; HL = r^2 - c^2 - (2w - 1)^2
        ld a,(dcr)                      ; r odd: 2w - 1 = r; even: r - 1, so 2r - 1
        bit 0,a
        jr nz,2F
        ld l,a
        add hl,hl
        dec hl
2:      ld a,c
        or a
        jr z,4F
        dec hl                          ; less 1 for the line 1
4:      bit 7,h                         ; too wide?
        jr z,5F
        ld a,b
        or a
        jr z,5F
        dec b                           ; + 8w with the new w
        ld d,0
        ld a,b
        add a,a
        add a,a
        rl d
        add a,a
        rl d
        ld e,a
        add hl,de
        jr 4B
5:      ld a,b
        exx
        ld (hl),a
        dec hl
        ld (de),a
        inc de
        exx
        ld a,c                          ; two lines on: - (4c + 4)
        add a,a
        ld e,a
        ld d,0
        sla e
        rl d
        inc de
        inc de
        inc de
        inc de
        or a
        sbc hl,de
        inc c
        inc c
        ld a,(dcr)
        cp c
        jr nc,4B
        exx
        ld (dcw),de
        exx
        ret

; ---- arithmetic
; HL = A x E, both signed: ((a + b)^2 - (a - b)^2) / 4
mulss:  ld c,a
        xor e
        ld b,a                          ; (its sign)
        bit 7,c
        jr z,1F
        xor a
        sub c
        ld c,a
1:      ld a,e
        or a
        jp p,2F
        neg
2:      ld e,a
        add a,c
        ld l,a
        ld a,e
        sub c
        jr nc,3F
        neg
3:      ld c,a
        ld h,DCQL/256
        ld e,(hl)
        inc h
        ld d,(hl)                       ; DE: the sum's
        ld l,c
        ld a,(hl)
        dec h
        ld l,(hl)
        ld h,a                          ; HL: the difference's
        bit 7,b
        jr nz,4F
        ex de,hl
4:      or a
        sbc hl,de
        ret
; HL = A x E, no signs, their sum no more than 255
muluu:  ld c,a
        add a,e
        ld l,a
        ld a,e
        sub c
        jr nc,1F
        neg
1:      ld c,a
        ld h,DCQL/256
        ld e,(hl)
        inc h
        ld d,(hl)
        ld l,c
        ld a,(hl)
        dec h
        ld l,(hl)
        ld h,a
        ex de,hl
        or a
        sbc hl,de
        ret
; HL = DE (signed) x A (not)
mulsu:  ld hl,0
        dup 8
        add hl,hl
        add a,a
        jr nc,$+3
        add hl,de
        edup
        ret
; A = the A x E of the sines >> 7
mul7:   call mulss
        add hl,hl
        ld a,h
        ret
; grey: (HL), a place on the ring, x dcsk (mul7), + dcox (dcrx) or from dcoy (dcry) -> A; HL, BC kept
dcrx:   call dcring
        ld e,a
        ld a,(dcox)
        add a,e
        ret
dcry:   call dcring
        ld e,a
        ld a,(dcoy)
        sub e
        ret
dcring: push hl
        push bc
        ld e,(hl)
        ld a,(dcsk)
        call mul7
        pop bc
        pop hl
        ret
; the two places as they were (A 0) or grey's calls (A not 0): dcplx, dcply
dcpatch: ld hl,dcplx
        or a
        jr nz,1F
        ld (hl),0x3A                    ; ld a,(dcox): add a,(hl)
        inc hl
        ld (hl),dcox&255
        inc hl
        ld (hl),dcox/256
        inc hl
        ld (hl),0x86
        ld hl,dcply
        ld (hl),0x3A                    ; ld a,(dcoy): sub (hl)
        inc hl
        ld (hl),dcoy&255
        inc hl
        ld (hl),dcoy/256
        inc hl
        ld (hl),0x96
        ret
1:      ld (hl),0xCD                    ; call dcrx: nop
        inc hl
        ld (hl),dcrx&255
        inc hl
        ld (hl),dcrx/256
        inc hl
        ld (hl),0
        ld hl,dcply
        ld (hl),0xCD                    ; call dcry: nop
        inc hl
        ld (hl),dcry&255
        inc hl
        ld (hl),dcry/256
        inc hl
        ld (hl),0
        ret

; ---- the five in space at (dct), and as they are seen
dcspace: ld hl,(dct)
        ld de,DCSIT
        or a
        sbc hl,de
        jp c,dcfall
        add hl,de
        ld de,DCRING
        or a
        sbc hl,de
        jp c,dcmorph
        add hl,de
        ld a,l
        sub DCOFF&255
        ld (dca),a
        ld l,a
        ld h,DCSIN/256
        ld a,(hl)
        ld (dcs),a
        ld a,l
        add a,64
        ld l,a
        ld a,(hl)
        ld (dcc),a
        ld a,(dca)                      ; the ring's middle is not the eye's: 11 above it, and turns too
        add a,a
        ld (dca2),a
        ld l,a
        ld e,(hl)
        ld a,11
        push hl
        call mul7
        neg
        ld (dcox),a
        pop hl
        ld a,l
        add a,64
        ld l,a
        ld h,DCSIN/256
        ld e,(hl)
        ld a,11
        call mul7
        ld (dcoy),a
        ld hl,(dct)                     ; grey: the ring closes (dcsk = 3 x (DCEND - the tick), DCKMIN at least) and goes further
        ld de,DCGREY+1                  ; (dcdeep = DCDEEP x (the tick - DCGREY)); before: both 0, the places as they were
        or a
        sbc hl,de
        jr nc,3F
        ld a,(dcsk)                     ; (not grey: as it was; put back once, if a run got there before)
        or a
        jr z,2F
        xor a
        ld (dcdeep),a
        jr 1F
3:      ld a,l                          ; L: the tick - DCGREY - 1
        inc a
        ld e,a
        dup DCDEEP-1
        add a,e
        edup
        ld (dcdeep),a
        ld a,DCEND-DCGREY-1
        sub l
        ld e,a
        add a,a
        add a,e
        cp DCKMIN                       ; (no nearer: all five on each other would be pen 0, black)
        jr nc,1F
        ld a,DCKMIN
1:      ld (dcsk),a
        call dcpatch                    ; (the places: as they were, A 0, or grey's calls)
2:
        ld hl,(dct)                     ; how far the ring is
        ld de,NEARER
        or a
        sbc hl,de
        ld de,735
        jr c,1F
        add hl,hl
        ex de,hl
        sbc hl,de                       ; (no carry: add hl,hl)
        ld de,NEAREST
        jr c,1F
        or a
        sbc hl,de
        add hl,de
        jr c,1F
        ex de,hl
1:      ld a,(dcdeep)
        add a,e
        ld e,a
        adc a,d
        sub e
        ld d,a
        ld (dcmid),de
        xor a
        ld (dck),a
2:      ld hl,dcangle                   ; a disc: where on the ring
        add a,l
        ld l,a
        jr nc,$+3
        inc h
        ld a,(dca2)
        add a,(hl)
        ld l,a
        ld h,DCP/256
dcplx:  ld a,(dcox)                     ; (grey: call dcrx, nop; dcspace's, each picture)
        add a,(hl)
        ld (dcx1),a
        ld a,l
        add a,64
        ld l,a
dcply:  ld a,(dcoy)                     ; (grey: call dcry, nop)
        sub (hl)
        ld (dcy1),a
        ld e,a                          ; tilted
        ld a,(dcs)
        call mul7
        ld (dcz1),a                     ; behind the middle
        ld a,(dcy1)
        ld e,a
        ld a,(dcc)
        call mul7
        ld (dcy2),a
        ld e,a                          ; and turned back
        ld a,(dcs)
        call mulss
        push hl
        ld a,(dcx1)
        ld e,a
        ld a,(dcc)
        call mulss
        pop de
        add hl,de
        add hl,hl
        ld a,h
        call dcsext
        ld (dcpx),hl
        ld a,(dcx1)
        ld e,a
        ld a,(dcs)
        call mulss
        push hl
        ld a,(dcy2)
        ld e,a
        ld a,(dcc)
        call mulss
        pop de
        or a
        sbc hl,de
        add hl,hl
        ld a,h
        call dcsext
        ld (dcpy),hl
        ld a,(dcz1)
        ld e,a
        ld a,126                        ; its shade: (14 - behind) / 28, downwards
        sub e
        ld b,-5
3:      inc b
        sub 28
        jr nc,3B
        ld a,(dck)
        ld hl,dcshade
        add a,l
        ld l,a
        ld (hl),b
        ld a,e
        call dcsext
        ld de,(dcmid)
        add hl,de
        ld (dcpz),hl
        call dcsee
        ld hl,dck
        ld a,(hl)
        inc a
        ld (hl),a
        cp 5
        jp nz,2B
        ret
dcsext: ld l,a
        rla
        sbc a,a
        ld h,a
        ret
; they fall, one after the other
dcfall: xor a
1:      ld (dck),a
        ld l,a
        ld h,0
        ld e,a
        ld d,0
        add hl,hl
        add hl,hl
        add hl,de
        ld de,dcrow
        add hl,de                       ; its beginning, X, Z
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (dcpx),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (dcpz),de
        ld hl,(dct)
        ld de,-DCBEGIN
        add hl,de
        ld a,l
        sub c
        jr c,3F                         ; not yet
        srl a
        cp 32
        jr c,2F
        ld a,32
2:      add a,a
        ld e,a
        ld d,0
        ld hl,dcdrop
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,(dck)
        or a
        jr nz,4F
        bit 7,d
        jr z,4F
        ld hl,320                       ; (the first one: no more than 16 bits)
        add hl,de
        jr c,4F
        ld de,-320
4:      ld (dcpy),de
        call dcsee
        jr 5F
3:      call dcsee0
5:      ld a,(dck)
        inc a
        cp 5
        jr nz,1B
        ret
; from the row into the ring.  HL = the tick from there on, - 64
dcmorph: ld a,l
        add a,64
        ld c,a
        and 7
        ld (dcn),a
        ld a,c
        and 0xF8
        add a,a                         ; 16 bytes a step
        ld e,a
        ld d,0
        ld hl,dckeys
        add hl,de
        ld ix,dcv
        ld b,8
1:      push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        push hl
        ld bc,15
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        push de
        or a
        sbc hl,de
        ex de,hl
        ld a,(dcn)
        call mulsu
        dup 3
        sra h
        rr l
        edup
        pop de
        add hl,de
        ld (ix+0),l
        ld (ix+1),h
        inc ix
        inc ix
        pop hl
        inc hl
        pop bc
        djnz 1B
        xor a
        ld (dck),a
        ld hl,0
        ld (dcpx),hl
        ld hl,(dcv)
        ld de,(dcv+2)
        call 2F
        ld hl,(dcv+4)                   ; blue, orange to the left; red, green to the right
        call 3F
        ld hl,(dcv+10)
        call 4F
        ld hl,(dcv+10)
        ld (dcpx),hl
        call 5F
        ld hl,(dcv+4)
        ld (dcpx),hl
        jr 6F
3:      call 7F
6:      ld hl,(dcv+6)
        ld de,(dcv+8)
        jr 2F
4:      call 7F
5:      ld hl,(dcv+12)
        ld de,(dcv+14)
2:      ld (dcpy),hl
        ld (dcpz),de
        call dcsee
        ld hl,dck
        inc (hl)
        ret
7:      ex de,hl
        ld hl,0
        or a
        sbc hl,de
        ld (dcpx),hl
        ret

; the disc (dck) at (dcpx), (dcpy), (dcpz) as it is seen: dcn_ + 8k: its rows from, to, x, radius, y (2), z (2)
dcsee0: call dcrec                      ; not to be seen
        ld (hl),0xFF
        inc hl
        ld (hl),0
        inc hl
        inc hl
        ld (hl),0
        inc hl
        inc hl
        inc hl
        ld a,0x7F
        ld (hl),a
        inc hl
        ld (hl),a
        ret
dcrec:  ld a,(dck)
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,dcnew
        add hl,de
        ret
dcsee:  ld de,(dcpz)                    ; 45796 / z
        ld hl,DCF/256
        ld a,DCF&255
        dup 8
        add a,a
        adc hl,hl
        sbc hl,de                       ; (no carry: it is small)
        jr nc,$+5
        add hl,de
        jr $+3                          ; a 0
        inc a
        edup
        ld (dcscale),a
        ld de,(dcpx)
        call mulsu
        ld a,h
        add a,CX
        ld (dcsx),a
        ld a,(dcscale)
        ld de,(dcpy)
        call mulsu
        ld a,l
        rla
        ld a,h
        adc a,a
        ld l,a
        sbc a,a
        ld h,a
        ld de,CY
        add hl,de
        ld (dcsy),hl
        ld a,(dcscale)
        srl a
        ld (dcsr),a
        ld c,a
        ld b,0
        push hl                         ; the first row: (y - r + 1) / 2, the last: (y + r) / 2, within the window
        or a
        sbc hl,bc
        inc hl
        sra h
        rr l
        bit 7,h
        jr z,4F
        ld hl,0
4:      ld a,h
        or a
        jr nz,8F
        ld a,l
        cp ROWS
        jr nc,8F
        ld d,a
        pop hl
        add hl,bc
        sra h
        rr l
        bit 7,h
        jr nz,9F
        ld a,h
        or a
        jr nz,5F
        ld a,l
        cp ROWS
        jr c,6F
5:      ld a,ROWS-1
6:      ld e,a
        cp d
        jr c,9F
7:      push de
        call dcrec
        pop de
        ld (hl),d
        inc hl
        ld (hl),e
        inc hl
        ld a,(dcsx)
        ld (hl),a
        inc hl
        ld a,(dcsr)
        ld (hl),a
        inc hl
        ld de,(dcsy)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld de,(dcpz)
        ld (hl),e
        inc hl
        ld (hl),d
        ret
8:      pop hl
9:      ld de,0xFF00                    ; in none
        jr 7B

        include "inks.asm"
        assert $ <= 0x8000+DCLEN1
        ds 0x9000-$                     ; (0x8E00 to 0x8FFF is the tune's)
        include "draw.asm"
        include "disdata.inc"
dcend:
        display "the discs: ",/D,0x9000+DCLEN2-$," left"
        assert $ <= 0x9000+DCLEN2
DCALL   equ $-0x8000                    ; (DCLEN in picture.asm is the room)

        org DCVARS
dcline: defb 0                          ; the last interrupt's line; + the frames before it x 312
dcfbase: defw 0
dclive: defb 0
dcready: defb 0                         ; the inks and the list of the interrupts for the next frame
dcevcur: defw 0
dcevnew: defw 0
dcevat: defw 0
dcstep: defw 0                          ; ticks a picture
dct:    defw 0                          ; the tick of the picture being made, of the last one that is done
dcdone: defw 0
dcidle: defw 0
dcw:    defw 0
dcr:    defb 0
dck:    defb 0
dca:    defb 0
dca2:   defb 0
dcs:    defb 0
dcc:    defb 0
dcox:   defb 0
dcdeep: defb 0                          ; grey: the ring so much further (0 before)
dcsk:   defb 0                          ; the ring's scale while grey (0: none)
dcoy:   defb 0
dcmid:  defw 0
dcx1:   defb 0
dcy1:   defb 0
dcy2:   defb 0
dcz1:   defb 0
dcpx:   defw 0
dcpy:   defw 0
dcpz:   defw 0
dcn:    defb 0
dcv:    ds 16
dcscale: defb 0
dcsx:   defb 0
dcsy:   defw 0
dcsr:   defb 0
dcnew:  ds 40                           ; as they are to be: 8 bytes each (dcsee)
dcold:  ds 25                           ; as they are on the screen: rows from, to, x, left is all 0, right all 128
dctime: ds 10                           ; how many lines' time each took
dcleft: defb 0                          ; those still to do, a bit each
        align 16
dcshade: ds 5
        align 64
dccol:  ds 15                           ; red, green, blue of each
dcshwas: ds 15                          ; the shade they are worked out for, at each third one
        align 32
dcpens: ds 32
dcsplit: ds 16                          ; line, pen, ink
dcsplits: defb 0
dcpair: defw 0
dclow:  defw 0
dchigh: defw 0
dcm1:   defb 0
dcm2:   defb 0
dcm3:   defb 0
dcstage: defb 0
dcq:    defb 0
dclists: ds 2*48
dcside: defb 0
dcmake: ds 8
dcsp:   defw 0
dcvend:
        align 256
dctwo:  ds 0xA8                         ; which two touch
dcvend2:
        assert $ <= DCQL
