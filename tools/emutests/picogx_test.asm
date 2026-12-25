; PicoGX save-channel test cart (2026-11-24).  Log at 0x9000:
;  +0  8 bytes: save offset 0x100 read at boot (read mode)
;  +8  8 bytes: the same after writing the pattern (+ commit)
;  +16 8 bytes: cart page 0 offset 0x100 in normal mode (the ROM signature)
;  +24 0x5A = done
LOG     equ 0x9000
RAMCODE equ 0x8000
        org 0x0000
        di
        ld sp,0xC000
        ld hl,rc_src
        ld de,RAMCODE
        ld bc,rc_len
        ldir
        jp RAMCODE
        ds 0x100-$,0
sig:    defb "ROMSIG01"

rc_src:
        phase RAMCODE
        ld bc,5                 ; read mode
        call cmd
        ld hl,0x0100
        ld de,LOG
        ld bc,8
        ldir
        ld bc,7
        call cmd                ; stop
        ld bc,6                 ; write mode: 0x100 pad bytes, then the pattern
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
        ld a,(bc)               ; B = 0: page 0 at 0x0000
        inc hl
        dec e
        jr nz,wr
        ld bc,7
        call cmd                ; stop = commit
        ld bc,5
        call cmd
        ld hl,0x0100
        ld de,LOG+8
        ld bc,8
        ldir
        ld bc,7
        call cmd
        ld hl,0x0100            ; normal mode: the ROM again
        ld de,LOG+16
        ld bc,8
        ldir
        ld a,0x5A
        ld (LOG+24),a
        halt
cmd:    ld a,(0x133C)           ; the three consecutive reads (code in RAM)
        ld a,(0x25C4)
        ld a,(bc)
        ret
pattern: defb 0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88
        dephase
rc_len  equ $-rc_src
