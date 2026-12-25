; PicoGX self-check cart (2026-11-24) - verdict bands on screen.
; Mode 1, pens: 0 black, 1 white, 2 green, 3 red.  Char rows:
;  0-2  A device present   green = save read differs from the ROM signature
;  3-5  B write + readback green = the 8 written bytes read back
;  6-8  C stop -> ROM      green = after stop, page 0 shows the ROM again
;  9-11 D kept from before green = the pattern was already there at boot
;       (a second power-up); black on a first run
;  13   E1 raw: the 8 save bytes read at boot (offset 0x100) - bits
;  15   E2 raw: save offsets 0x108-0x10F after the write (what follows the
;       data: are the stop command's bytes 3C C4 07 stored?) - bits
;  bits: white = 1, black = 0, MSB first, red separators.
LOG     equ 0x9000              ; +0 boot read 8, +8 readback 16, +24 ROM 8
RAMCODE equ 0x8000
        org 0x0000
        di
        ld sp,0xC000
        ld hl,rc_src
        ld de,RAMCODE
        ld bc,rc_len
        ldir
        call RAMCODE            ; the PicoGX sequence, from RAM
        jp draw
        ds 0x100-$,0
sig:    defb "ROMSIG01"

draw:   ld hl,crtc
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
        ld hl,inks
        ld e,0
ink:    out (c),e
        ld a,(hl)
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 4
        jr nz,ink
        ld a,0x10
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000            ; clear to black
        ld bc,0x3FC0
clr:    ld (hl),0
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,clr
        ; A: boot read != ROM signature
        ld hl,LOG
        ld de,sig
        call cmp8               ; Z = equal
        ld c,0x0F               ; green
        jr nz,a_ok
        ld c,0xFF               ; red
a_ok:   ld a,0
        call band3
        ; B: readback == pattern
        ld hl,LOG+8
        ld de,pattern_rom
        call cmp8
        ld c,0x0F
        jr z,b_ok
        ld c,0xFF
b_ok:   ld a,3
        call band3
        ; C: after stop == ROM signature
        ld hl,LOG+24
        ld de,sig
        call cmp8
        ld c,0x0F
        jr z,c_ok
        ld c,0xFF
c_ok:   ld a,6
        call band3
        ; D: the boot read already held the pattern
        ld hl,LOG
        ld de,pattern_rom
        call cmp8
        ld c,0x0F
        jr z,d_ok
        ld c,0x00
d_ok:   ld a,9
        call band3
        ld a,13
        ld hl,LOG
        call bits8
        ld a,15
        ld hl,LOG+16
        call bits8
halt_:  jr halt_

cmp8:   ld b,8
cm:     ld a,(de)
        cp (hl)
        ret nz
        inc hl
        inc de
        djnz cm
        ret                     ; Z set: all equal
; A = first char row, C = fill byte: three char rows
band3:  ld b,3
b3:     push bc
        push af
        call row_fill
        pop af
        pop bc
        inc a
        djnz b3
        ret
; A = char row, C = byte: all 8 raster lines, 80 bytes each
row_fill:
        call row_addr           ; HL = the row's ra-0 address
        ld d,8
rf1:    push hl
        ld b,80
rf2:    ld (hl),c
        inc hl
        djnz rf2
        pop hl
        ld a,h
        add a,8
        ld h,a
        dec d
        jr nz,rf1
        ret
row_addr:                       ; A = row -> HL = 0xC000 + row * 80
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; *16
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl               ; *64
        add hl,de               ; *80
        ld de,0xC000
        add hl,de
        ret
; A = char row, HL = 8 bytes: each bit one screen byte, a red separator
bits8:  push hl
        call row_addr
        ex de,hl                ; DE = the screen row
        pop hl
        ld c,8                  ; bytes
bb1:    ld a,(hl)
        inc hl
        ld b,8
bb2:    rlca
        push af
        ld a,0xF0               ; white
        jr c,bb3
        xor a                   ; black
bb3:    call put8
        pop af
        djnz bb2
        push af
        ld a,0xFF               ; red separator
        call put8
        pop af
        dec c
        jr nz,bb1
        ret
put8:   push de                 ; A -> the byte at DE on all 8 raster lines
        push bc
        ld b,8
p8:     ld (de),a
        push af
        ld a,d
        add a,8
        ld d,a
        pop af
        djnz p8
        pop bc
        pop de
        inc de
        ret

rc_src:
        phase RAMCODE
        ld bc,5                 ; read: the save at boot
        call cmd
        ld hl,0x0100
        ld de,LOG
        ld bc,8
        ldir
        ld bc,7
        call cmd
        ld bc,6                 ; write: 0x100 pad bytes, then the pattern
        call cmd
        ld b,0
        ld de,0x100
pad:    ld c,0xEE
        ld a,(bc)
        dec de
        ld a,d
        or e
        jr nz,pad
        ld hl,pattern
        ld e,8
wr:     ld c,(hl)
        ld a,(bc)
        inc hl
        dec e
        jr nz,wr
        ld bc,7
        call cmd                ; stop = commit to the SD card
        ld bc,5
        call cmd
        ld hl,0x0100            ; read back 16 bytes (the pattern + what follows)
        ld de,LOG+8
        ld bc,16
        ldir
        ld bc,7
        call cmd
        ld hl,0x0100            ; normal mode: the ROM again
        ld de,LOG+24
        ld bc,8
        ldir
        ret
cmd:    ld a,(0x133C)
        ld a,(0x25C4)
        ld a,(bc)
        ret
pattern: defb 0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88
        dephase
rc_len  equ $-rc_src
pattern_rom: defb 0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
inks:   defb 0x54,0x4B,0x52,0x4C
