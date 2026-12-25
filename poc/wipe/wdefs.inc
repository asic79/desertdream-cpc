; The raster wipe's names (README.md): its RAM, colours and macros, for the test cart (wpoc.asm) and the demo (welcome.asm).
; The includer gives WV (32 bytes of RAM) and WTAB (IM 2's table: 4 slots, I = WTAB / 256, the ASIC's IVR = WTAB & 255).

wstream equ WV                          ; the next frame's stream (from line 2)
wl1     equ WV+2                        ; its line 1: R13, R12 (E, D in wline0), scroll
wl1s    equ WV+4
wr13    equ WV+5                        ; (wwork: line 0's R13)
wpages  equ WV+6
wslot   equ WV+7                        ; the slots' ends now (bytes of band): A, B, C
wnrem   equ WV+10                       ; the drum volumes the border copies after the next frame's lines
wpic    equ WV+12                       ; (the test cart: the picture shown next, 0 to 99; HOLD)
whcnt   equ WV+14
wtick   equ WV+16
wpdone  equ WV+18                       ; (the demo: the tick the starfield's purple setup was done in)
RMJP    equ WV+28                       ; (the demo) OUT (C),C: JP (HL): another page at 0x0000 (RMR2 in C), on at HL

WROWS   equ 0xC000                      ; the rows: bank 3's first 2 KB (kgen.py's ROWHI)
WROWR12 equ 0x30                        ; R12's bank bits for them (kgen.py's ROWR12)
SPR4X   equ ASIC_SPR+4*8                ; (the line routines' names)
SPR5X   equ ASIC_SPR+5*8
SPR4M   equ ASIC_SPR+4*8+4
SPR5M   equ ASIC_SPR+5*8+4
WPAPER  equ 0x036                       ; (G R B) the Amiga's 0x306: the purple
WBANDC  equ 0x66E                       ; the band
WBRENT  equ 49                          ; bars.asm's BRENT: the raster interrupt's handler starts so many us into its line
NPIC    equ 100

        macro WWAIT1 n                  ; n us, n < 1021 (B destroyed)
        if (n) >= 5
        ld b,((n)-1)/4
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
        macro WWAIT n
        dup (n)/1000
        WWAIT1 1000
        edup
        WWAIT1 (n)%1000
        endm
        macro WCRTC r,v                 ; 14 us
        ld bc,0xBC00+(r)
        out (c),c
        ld bc,0xBD00+(v)
        out (c),c
        endm
        macro WSETV                     ; HL -> every slot of IM 2's table (the raster interrupt is the only source)
        ld (WTAB),hl
        ld (WTAB+2),hl
        ld (WTAB+4),hl
        ld (WTAB+6),hl
        endm
