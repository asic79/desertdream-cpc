; Does the Plus's sound DMA stop the CPU while it works?  (Disk 2's bars, HW-146; HW-142 showed that a channel's LOAD makes
; the DMA's INT come about 9 us later on a GX4000.)  konCePCja stops the CPU for the whole of the DMA's work each line.
;
; The screen: 200 lines of the ruler (as dmaint_test) on dark blue.  Each frame the raster interrupt at line 1 starts channel 0
; (a LOAD on each of lines 2 to 151, silent), then a loop timed by counting, 64 us a pass, one pass a line: pen 0 red for
; about 10 us, then blue, on 196 lines.  If the DMA takes no time from the CPU the red stripe is straight from top to bottom.
; If it takes some on each line it reads, the stripe leans right in the top three quarters of the screen (by the time taken
; each line: 1 us a line in konCePCja), then runs straight below.
; tools/build_emutest.sh dmastall_test -> build/dmastall_test.cpr
PAL     equ 0x6400
PRI     equ 0x6800
DMA0    equ 0x6C00
DCSR    equ 0x6C0F
LIST0   equ 0xA200
ISTACK  equ 0xBF00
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
        ds 0x38-$,0
        jp pri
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
        ld (DMA0+2),a                   ; prescaler 0
        ld hl,0x000F
        ld (PAL),hl                     ; pen 0 blue
        ld hl,0x0888
        ld (PAL+2),hl                   ; pen 1 grey
        ld hl,0x0000
        ld (PAL+32),hl                  ; border black
        ld a,1
        ld (PRI),a
        im 1
        ei
main:   halt
        jr main

; the raster interrupt, line 1: channel 0 from line 2, then the stripe
pri:    ld hl,LIST0
        ld (DMA0),hl
        ld a,1
        ld (DCSR),a
        ld de,0x00F0                    ; red
        ld hl,0x000F                    ; blue
        ld c,196
1:      ld (PAL),de                     ; 6
        WAIT 4
        ld (PAL),hl                     ; 5
        WAIT 45
        dec c                           ; 1
        jr nz,1B                        ; 3: 64 a pass
        ei
        ret

aymute: defb 8,9,10
ruler:  defb 0xF0,0x00
        dup 9
        defb 0x80,0x00
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
