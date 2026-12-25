; Where a DMA channel's INT puts its handler in the line (disk 2's bars, poc/bars/bars.asm: each line's work starts from DMA
; channel 2's INT, in IM 2, and its colour write must land between two lines' pixels).  konCePCja runs the DMA at HSYNC + 3
; characters (its hsw count reaching 3) and takes the bus from the CPU for it; the GX4000's own timing is not known.
;
; The screen: 200 lines of a ruler (mode 1: a grey tick each character, 1 us; a wide one each 10), on dark blue.
; Channel 2: an INT on lines 20 to 199 (PAUSE, REPEAT 180, INT + LOOP), re-armed each frame by the raster interrupt at line 1.
; Its handler (IM 2, from HALT) waits D us, turns pen 0 red, then W us later blue again: on each line from 21 a red stripe
; about 10 us wide, its left edge where the handler started + D (+ the palette's own delay).  Channel 0 reads a list on
; lines 2 to 151 (LOAD R7, all off: silent), as the tune's sample channel does in the bars, and none below: if the GX4000's
; DMA takes time from the CPU, the stripe's edge moves at line 152.
; A photo of the screen gives the edge's place against the ruler; konCePCja's screenshot gives its own.
; tools/build_emutest.sh dmaint_test -> build/dmaint_test.cpr
PAL     equ 0x6400
PRI     equ 0x6800
IVR     equ 0x6805
DMA0    equ 0x6C00
DMA2    equ 0x6C08
DCSR    equ 0x6C0F
TAB     equ 0xA100                      ; IM 2's table: channel 2 at +0, the raster at +6
LIST0   equ 0xA200
LIST2   equ 0xA600
ISTACK  equ 0xBF00
D       equ 22                          ; (konCePCja: the handler at 58, so the edge at about 20 us into the next line)
W       equ 4
        macro WAIT n                    ; n us (B = 0 after)
        if (n) >= 5
        ld b,((n)-1)/4                  ; 2 + 4 x (k - 1) + 3
        djnz $
        dup ((n)-1)%4
        nop
        edup
        else
        dup n
        nop
        edup
        endif
        endm
        org 0x0000
        di
        ld sp,ISTACK
        jp start
start:  ld hl,crtc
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
        ld bc,0x7F00+0x89               ; mode 1, upper ROM off, lower ROM on
        out (c),c
        ld bc,0xF782                    ; the PPI: port A out
        out (c),c
        ld hl,aymute                    ; silence: the cart may come after a tune
        ld d,3
mute:   ld b,0xF4
        ld a,(hl)
        out (c),a
        inc hl
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld b,0xF4
        xor a
        out (c),a
        ld bc,0xF680
        out (c),c
        ld bc,0xF600
        out (c),c
        dec d
        jr nz,mute
        ld de,0xC000                    ; the ruler on every line
        ld a,8
bank:   push af
        push de
        ld a,100
rowl:   ld hl,ruler
        ld bc,20
        ldir
        dec a
        jr nz,rowl
        pop de
        ld hl,0x0800
        add hl,de
        ex de,hl
        pop af
        dec a
        jr nz,bank
        ld hl,LIST0                     ; channel 0: 150 x LOAD R7, 0x3F; STOP
        ld b,150
l0:     ld (hl),0x3F
        inc hl
        ld (hl),0x07
        inc hl
        djnz l0
        ld (hl),0x20
        inc hl
        ld (hl),0x40
        ld hl,list2
        ld de,LIST2
        ld bc,8
        ldir
        ld hl,dint
        ld (TAB),hl
        ld hl,pri
        ld (TAB+6),hl
        ld a,TAB/256
        ld i,a
        ld bc,0xBC00
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7FB8                    ; the ASIC page in (and it stays)
        out (c),c
        xor a
        ld (0x6804),a                   ; no soft scroll
        ld (0x6801),a                   ; no split
        ld (DMA0+2),a                   ; prescalers 0
        ld (DMA2+2),a
        ld a,TAB&255                    ; the vectors; DMA interrupts cleared by the acknowledge
        ld (IVR),a
        ld hl,0x000F
        ld (PAL),hl                     ; pen 0 blue
        ld hl,0x0888
        ld (PAL+2),hl                   ; pen 1 grey
        ld hl,0x0000
        ld (PAL+32),hl                  ; border black
        ld a,1
        ld (PRI),a
        ld de,0x00F0                    ; red, blue: the handler's (B is 0 after each wait)
        ld bc,0x000F
        im 2
        ei
main:   halt
        jr main

; the raster interrupt, line 1: the lists again from line 2
pri:    ld hl,LIST0
        ld (DMA0),hl
        ld hl,LIST2
        ld (DMA2),hl
        ld a,5
        ld (DCSR),a
        ei
        ret
; channel 2's interrupt
dint:   WAIT D
        ld (PAL),de
        WAIT W
        ld (PAL),bc
        ei
        ret

list2:  defw 0x1000+17,0x2000+180,0x4011,0x4020 ; PAUSE 17 (line 2 + 17: the REPEAT), INT on lines 20 to 199, STOP
aymute: defb 8,9,10
ruler:  defb 0xF0,0x00
        dup 9
        defb 0x80,0x00
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
