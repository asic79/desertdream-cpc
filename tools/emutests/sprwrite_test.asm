; Sprite RAM rewritten during display (2026-12-20): the 16 sprites all pen 1 (white), 4 x 4 at x4 / y2
; magnification (256 x 128), then the CPU rewrites every sprite pixel with the same value (1) for ever, the beam
; or no beam.  A black speck in the white = the display losing a pixel to the CPU's write (AceDL showed such
; specks in the rainbow cube, poc/rainbow, whose writer rewrites rows just after the beam).  Paper black,
; border blue.
        org 0x0000
        di
        ld sp,0xC000
        ld hl,crtc
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld bc,0x7F00
        ld a,0x89
        out (c),a
        xor a
        out (c),a
        ld a,0x54               ; pen 0 black
        out (c),a
        ld a,0x10
        out (c),a
        ld a,0x44               ; border dark blue
        out (c),a
        ld hl,0xC000            ; paper: pen 0
        ld bc,0x3FC0
clr:    ld (hl),0
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,clr
        ld bc,0xBC00            ; unlock, page the ASIC in
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00
        ld a,0xB8
        out (c),a
        ld hl,0x4000            ; all 16 sprites: pen 1
        ld de,0x4001
        ld bc,0x0FFF
        ld (hl),1
        ldir
        ld de,0x6000            ; attributes: X, Y (words), mag x4 / y2
        ld c,0                  ; row
ar:     ld b,0                  ; column
ac:     ld a,b                  ; X = 64 + 64 b
        inc a
        rrca
        rrca
        ld l,a
        and 0x3F
        ld h,a
        ld a,l
        and 0xC0
        ld l,a
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld a,c                  ; Y = 40 + 32 c
        rrca
        rrca
        rrca
        add a,40
        ld (hl),a
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0x0E
        inc hl
        inc hl
        inc hl
        inc hl
        ex de,hl
        inc b
        ld a,b
        cp 4
        jr nz,ac
        inc c
        ld a,c
        cp 4
        jr nz,ar
        ld hl,0x0FFF            ; sprite pen 1 white
        ld (0x6422),hl
        xor a
        ld (0x6800),a
loop:   ld hl,0x4000            ; the same values again, for ever
        ld de,0x4001
        ld bc,0x0FFF
        ldir
        jr loop
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
