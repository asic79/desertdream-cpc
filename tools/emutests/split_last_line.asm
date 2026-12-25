; Does a Plus split on the frame's last line give the NEXT frame its start address?
; The frame has 312 lines; SPLT = 55 is written once and stays.  The ASIC compares eight bits, so 55 is line 311 too.
; R12 / R13 point at a screen that is all blue, SSA at one that is all red.
; Blue above, red from line 56 on: only line 55 splits.  All red: the split on line 311 began the frame at SSA.
        org 0x0000
        di
        ld sp,0xB000
        ld hl,crtc
        ld e,0
1:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,1B
        ld bc,0x7F89                    ; mode 1
        out (c),c
        ld hl,0x8000                    ; pen 1 (red): 0x8000
2:      ld (hl),0xF0
        inc hl
        ld a,h
        cp 0xC0
        jr nz,2B
3:      ld (hl),0                       ; pen 0 (blue): 0xC000
        inc hl
        ld a,h
        or a
        jr nz,3B
        ld sp,0
        ld hl,knock
        ld bc,0xBC00
        ld e,17
4:      ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,4B
        ld bc,0x7FB8                    ; the ASIC at 0x4000
        out (c),c
        xor a
        ld (0x6800),a
        ld (0x6804),a
        ld (0x6C0F),a
        ld hl,0x000F
        ld (0x6400),hl
        ld hl,0x00F0
        ld (0x6402),hl
        ld hl,0
        ld (0x6420),hl
        ld a,0x20                       ; SSA: high byte first
        ld (0x6802),a
        xor a
        ld (0x6803),a
        ld a,55
        ld (0x6801),a
stop:   jr stop
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
