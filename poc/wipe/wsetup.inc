; The raster wipe's untimed part (README.md): the rows and sprites made ready; in the demo (WPOC not defined) also its start
; from the purple, the tune's call from the wipe's page, the hold and the fade.  In the lower ROM's page 0 (wpoc.asm, welcome.asm).

; ---- the rows: all paper, the common row's band (a store loop: under a ROM, ldir would read the ROM); the slots empty
wrows:  ld hl,WROWS
        ld bc,0x0480
        xor a
        call wfill
        ld hl,WROWS+2*46
        ld bc,2*46
        ld a,0xF0
        call wfill
        xor a
        ld (wslot),a
        ld (wslot+1),a
        ld (wslot+2),a
        ret
wfill:  ld (hl),a                       ; A into BC bytes from HL
        inc hl
        dec bc
        ld e,a
        ld a,b
        or c
        ld a,e
        jr nz,wfill
        ret

; ---- the sprites (the ASIC's page in): 0 to 3 black masks over the border at the window's sides, 4 and 5 the wedges' paper;
; all made ready, all off (wenter or the test cart's start switches the masks on)
wsprites:
        ld hl,ASIC_SPRRAM               ; masks: pen 1; papers: pen 2
        ld bc,4*256
        ld a,1
        call wfill
        ld bc,2*256
        ld a,2
        call wfill
        ld hl,0
        ld (ASIC_SPRPAL),hl
        ld hl,WPAPER
        ld (ASIC_SPRPAL+2),hl
        ld hl,wsprset
        ld de,ASIC_SPR
        ld bc,6*8
        ldir
        ret
wsprset:
        defw 0x3D0,0                    ; 0: left mask, Y 0 (x4 by x4: mode 2 pixels -48 to 15)
        defb 0,0,0,0
        defw 0x3D0,0                    ; 1: the same at the wedges' Y
        defb 0,0,0,0
        defw 720,0                      ; 2: right mask (display pixel 360 on)
        defb 0,0,0,0
        defw 720,0
        defb 0,0,0,0
        defw 0,0                        ; 4, 5: the paper, off
        defb 0,0,0,0
        defw 0,0
        defb 0,0,0,0
wmasks: ld a,0x0F                       ; the masks on
        ld (ASIC_SPR+0*8+4),a
        ld (ASIC_SPR+1*8+4),a
        ld (ASIC_SPR+2*8+4),a
        ld (ASIC_SPR+3*8+4),a
        ret

        ifndef WPOC
; ---- the demo: from the starfield's purple (stars.asm's sexit: plain frames of 39 rows, all pens purple, the tune by the raster
; interrupt at line 255, IM 1: wpurple) to the wipe (wframe.inc, the cart's page W6PAGE).  wready: the rows, the sprites, the
; trampoline.  In the frame before WSTART: at line 30 the frame cut at line 255 and the VSYNC at the next frame's row 2 (R4 = 31,
; R7 = 2: the bars' border frame of 7 rows follows); at line 254 the wipe's page (wenter: R6 = 0 after line 255's pixels, R4 = 6
; from line 256, the border, the tune)
WPDLY   equ 540                         ; (calibrated) the purple's tune so many us after its interrupt: at the line the wipe's has
wready: call wrows
        di
        ld a,RMR2_P0_ASIC
        call rm_set
        call wsprites
        ld a,RMR2_P0
        call rm_set
        ld hl,0x49ED                    ; OUT (C),C: JP (HL)
        ld (RMJP),hl
        ld a,0xE9
        ld (RMJP+2),a
        ei
        ret
wpurple:
        WWAIT WPDLY
        call d2frame
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,(tick)
        ld de,WSTART-1
        or a
        sbc hl,de
        jp nz,irqend
        ld a,30                         ; (the next frame's line 30)
        ld (ASIC_PRI),a
        ld hl,wcut
        ld (irqgo),hl
        jp irqend
wcut:   WCRTC 7,2                       ; (row 3: no VSYNC in this frame)
        WCRTC 4,31
        ld a,254
        ld (ASIC_PRI),a
        ld hl,wpentry
        ld (irqgo),hl
        jp irqend
wpentry:
        ld bc,0x7F00+W6RMR2             ; (the stack and the kernel's pushes dropped)
        ld hl,wenter
        jp RMJP
; the tune, from the wipe's page (wtune there: RMR2 page 0, here)
wtune0: call d2frame
        ld bc,0x7F00+W6RMR2
        pop hl
        jp RMJP

; ---- the hold and the fade (the original: the band flat to frame 124, the window white at 125, 0x111 darker a frame, black at
; 140: the starfield): plain frames of 39 rows from the next, all pens one colour, changed in the VSYNC; the tune by the raster
; interrupt again (IM 1, stars.asm's sfr0: its line to SFLINE 5 lines a frame); the cart's block 1 (the starfield's pages), its
; first text, the rows cleared (the starfield's screen B).  From wborder: the border after the last picture, its tune played
; (about line 265 to 290; the ASIC's page in, the interrupts off)
whold:  ld sp,STACK
        ld de,WBANDC                    ; all pens the band, the sprites off, the soft scroll none (the display is off to line 311)
        call wpens
        xor a
        ld (ASIC_SPR+0*8+4),a
        ld (ASIC_SPR+1*8+4),a
        ld (ASIC_SPR+2*8+4),a
        ld (ASIC_SPR+3*8+4),a
        ld (SPR4M),a
        ld (SPR5M),a
        ld a,0x80
        ld (ASIC_SSCR),a
        ld a,54                         ; line 310 (its VSYNC over)
        ld (ASIC_PRI),a
        ld hl,whold2
        WSETV
        ei
        halt
WH6     equ 32                          ; (calibrated)
whold2: ld sp,STACK                     ; line 310, WBRENT us in: the plain frame's R7 (row 2 past)
        WCRTC 7,34
        WWAIT WH6
        WCRTC 6,32                      ; after line 311's pixels (konCePCja shows from the write on; a CRTC from the frame's start)
        WWAIT 3*64+16                   ; the next frame's line 3: 39 rows
        WCRTC 4,38
        ld a,255
        ld (s_pri),a
        ld (ASIC_PRI),a
        xor a                           ; the tune copies its own volumes from here; the next list's now
        ld (b_on),a
        ld a,(b_page)
        ld b,UROM_PORT/256
        out (c),a
        ld hl,(b_src)
        ld de,(b_dst)
        ld bc,311
1:      ldi
        inc de
        jp pe,1B
        ld a,RMR2_P0
        call rm_set
        ld hl,sfr0
        ld (irqgo),hl
        im 1
        ei
        ld a,(0x3FFF-PBLK1)             ; the cart's block 1 (PicoGX): the same page 0, the starfield's pages, the tune
        call stext                      ; text 1
        ld hl,WROWS                     ; the rows gone (the starfield's screen B: all zero, as sexit left it)
        ld bc,0x0480
        xor a
        call wfill
4:      ld b,0xF5                       ; each VSYNC: the next frame's colour
5:      in a,(c)
        rra
        jr nc,5B
        ld hl,(tick)
        ld de,-WSTART-NPIC-25
        add hl,de
        ld de,WBANDC
        jr nc,6F                        ; (before frame 125: the band)
        ld a,l                          ; 0xFFF - 0x111 m
        cp 15
        jp nc,sblack                    ; black: the starfield (stars.asm)
        ld e,a
        add a,a
        add a,a
        add a,a
        add a,a
        add a,e
        cpl
        ld e,a
        and 15
        ld d,a
6:      di
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        call wpens
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ei
        ld b,0xF5                       ; (the VSYNC over)
7:      in a,(c)
        rra
        jr c,7B
        jr 4B

wpens:  ld hl,ASIC_PAL                  ; DE into pens 0 to 15 (the ASIC's page in)
        ld b,16
1:      ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        djnz 1B
        ret
        endif
