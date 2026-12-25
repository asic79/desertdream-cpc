; The raster wipe alone (poc/wipe, README.md): a cart that shows rgen.py's 100 pictures one a frame, round and round, by the
; line routines kgen.py makes (wpkern.inc) and the pictures' streams (wpdata.inc, the upper ROM's page 1), with the frame of
; wframe.inc and the setup of wsetup.inc (the demo's too).  No tune: the drum copy the lines make goes to RAM no one reads.  Built by tools/build_wipe.sh;
; tools/test_wipe.py checks it in the emulators.
; Mode 1: pen 0 the paper, pen 1 the band.  Sprites (one image each, every pixel the same pen): 0 to 3 black masks over the
; border at the window's sides (left: the hidden word and before it; right: after the last pixel), 4 and 5 the wedges' paper.
; 0 and 2 and 4 at Y 0, 1 and 3 and 5 at the picture's wedge group (its Y): a sprite shows on the right lines whether the ASIC
; counts its lines from the frame of 312 (konCePCja) or from each one-line CRTC frame (unknown) - see README.md.
        include "plus.inc"

        define WPOC
STACK   equ 0xB000
WV      equ 0xB100
WIVR    equ 0x60
WTAB    equ 0xB200+WIVR                 ; IM 2's table (I = 0xB2)

        output "page0.bin"
        org 0x0000
        di
        ld sp,STACK
        jp boot
        ds 0x38-$,0
        ei                              ; (IM 1 is never on)
        ret

        include "wdefs.inc"
        include "wsetup.inc"
        include "wframe.inc"

boot:   ld bc,0x7F00+GA_MODE1_LOUP      ; mode 1, both ROMs
        out (c),c
        ld bc,0x7F10                    ; (the border)
        out (c),c
        ld bc,0x7F54
        out (c),c
        call asic_unlock
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld bc,UROM_PORT+0x81            ; the pictures: cart page 1 at 0xC000
        out (c),c
        ld hl,crtcb                     ; the scroller's frame (welcome.asm's CRTCTAB), nothing shown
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
        call wrows
        ld hl,ASIC_PAL                  ; pens: 0 the paper, 1 the band, the rest black; the border black
        ld de,WPAPER
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld de,WBANDC
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld b,30
2:      ld (hl),0
        inc hl
        djnz 2B
        ld hl,ASIC_SPR                  ; all 16 off
        ld b,16
3:      ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        ld de,4
        add hl,de
        djnz 3B
        call wsprites
        call wmasks
        ld a,0x80
        ld (ASIC_SSCR),a
        xor a
        ld (ASIC_SPLT),a
        ld (whcnt),a
        ld hl,0
        ld (wtick),hl
        ld (wpic),hl
        call wwork                      ; picture 0 made ready
        ld a,WTAB/256
        ld i,a
        im 2
        ld a,WIVR
        ld (ASIC_IVR),a
        ld hl,wsync1                    ; the first sync: this frame's line 255 (its raster interrupt)
        WSETV
        ld a,255
        ld (ASIC_PRI),a
        ei
        halt

        include "plus_lib.inc"
crtcb:  defb 63,45,48,0x8E,38,0,0,34,0,7,0,0,0,0

        include "wpkern.inc"
        assert $ <= 0x4000

        output "page1.bin"
        org 0xC000
        include "wpdata.inc"
        assert $ <= 0x10000
