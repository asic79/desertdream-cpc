; Where the Plus sound DMA reads its list (2026-12-21): from RAM always, or through the CPU's map?
; The same address, 0xB300, holds two lists: in RAM "PAUSE 10, LOAD R0 0x55, STOP", in this cart's page 0 (mapped
; at 0x8000 by RMR2 0xB0 while the channel runs) "PAUSE 10, LOAD R0 0xAA, STOP".  After some frames the CPU reads
; the AY's R0 back and shows it in the border:
;   green  0x55: the DMA read RAM             red   0xAA: the DMA read the ROM mapped there
;   white  anything else (the LOAD never came)
; (konCePCja reads "as the CPU would": red.  The disk 2 creature, poc/creature, maps a ROM page at 0x8000 while
; its tune's DMA lists, at 0x8B00 and 0xB300, run.)  The test's code runs from RAM at 0xC000 (the upper ROM off): RMR2 moves page 0.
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
        ld bc,0x7F89            ; mode 1, lower ROM on, upper off
        out (c),c
        ld bc,0x7F10
        out (c),c
        ld bc,0x7F54            ; border black while it runs
        out (c),c
        ld bc,0xBC00            ; unlock
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld hl,ramlist           ; the RAM's list at 0xB300
        ld de,0xB300
        ld bc,6
        ldir
        ld hl,code              ; the test's code to 0xC000
        ld de,0xC000
        ld bc,code_e-code
        ldir
        jp 0xC000

code:
        disp 0xC000
        ld bc,0x7FB8            ; the ASIC's page in
        out (c),c
        ld hl,0xB300
        ld (0x6C00),hl          ; channel 0: the list, every line
        xor a
        ld (0x6C02),a
        ld a,1
        ld (0x6C0F),a           ; go: its first fetch is the PAUSE both lists share
        ld bc,0x7FB0            ; page 0 at 0x8000 (the ASIC's page out)
        out (c),c
        ld hl,0                 ; about 0.3 s
1:      dec hl
        ld a,h
        or l
        jr nz,1B
        ld bc,0x7FA0            ; page 0 back at 0x0000
        out (c),c
        ld bc,0xF782            ; the PPI: port A out (a cart boots with every port in)
        out (c),c
        ld bc,0xF400            ; select R0
        out (c),c
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld bc,0xF792            ; port A in
        out (c),c
        ld bc,0xF640            ; read
        out (c),c
        ld b,0xF4
        in a,(c)
        ld bc,0xF600
        out (c),c
        ld bc,0xF782            ; port A out
        out (c),c
        ld e,0x52               ; green
        cp 0x55
        jr z,2F
        ld e,0x4C               ; red
        cp 0xAA
        jr z,2F
        ld e,0x4B               ; white
2:      ld bc,0x7F10
        out (c),c
        out (c),e
        jr $
        ent
code_e:

ramlist: defw 0x100A, 0x0055, 0x4020
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE

        block 0x3300-$,0
romlist: defw 0x100A, 0x00AA, 0x4020
