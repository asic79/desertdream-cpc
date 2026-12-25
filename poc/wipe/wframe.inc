; The raster wipe's frame (README.md): in the test cart's page 0 (wpoc.asm, WPOC defined), in the demo the cart's page W6PAGE
; with the routines and pictures (welcome.asm).  The frame is the bars' (poc/bars/bars.asm): lines 0 to 255 each a CRTC frame of
; its own (R4 = 0, R9 = 0), lines 256 to 311 one ordinary frame of 7 rows (VSYNC at line 272), its raster interrupt at line 310
; (its line 54) the sync.  Line 0's row, R12 and scroll are written in the border; line 1's in line 0 (wline0); then routine i
; (wpkern.inc) makes line i, from CPU 2 us into line i - 1, the stream's last record (WEND) back to wborder.

; ---- the border's work for picture HL (0 to 99): its directory entry (11 bytes, kgen.py): the stream; line 0's R13, scroll;
; line 1's; their pages; the wedges' Y; the drum volumes left to the border; the slots' prep
wwork:  ld d,h
        ld e,l
        add hl,hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,hl
        add hl,bc
        add hl,de                       ; 11 n
        ld de,wdir
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (wstream),de
        ld a,(hl)                       ; line 0: its R13 now (the CRTC takes it at line 0's start), its scroll
        ld (wr13),a
        inc hl
        ld a,(hl)
        ld (ASIC_SSCR),a
        inc hl
        ld e,(hl)                       ; line 1's
        inc hl
        ld a,(hl)
        ld (wl1s),a
        inc hl
        ld a,(hl)                       ; the pages: line 0's in bit 0, line 1's in bit 1
        ld (wpages),a
        inc hl
        rra
        push af
        rra
        ld a,WROWR12/2                  ; (line 1's R12 into D)
        rla
        ld d,a
        ld (wl1),de
        pop af
        ld a,WROWR12/2
        rla
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
        dec b
        inc c
        out (c),c
        inc b
        ld a,(wr13)
        out (c),a
        ld a,(hl)                       ; the wedges' Y: sprites 1, 3, 5
        inc hl
        ld (ASIC_SPR+1*8+2),a
        ld (ASIC_SPR+3*8+2),a
        ld (ASIC_SPR+5*8+2),a
        ld a,(hl)
        inc hl
        ld (wnrem),a
        ld a,(hl)                       ; the slots' prep, if any
        inc hl
        ld h,(hl)
        ld l,a
        or h
        ret z
; the slots made ready: n x (slot, its end, its end byte), then A's and B's ends after the frame.  Each is a band of e bytes and
; its end byte, so from where it is: band up to the new end, or paper back from the old, then the new end byte
wprep:  push hl
        pop ix
        ld b,(ix+0)
        inc ix
1:      push bc
        ld e,(ix+0)                     ; the slot
        ld d,0
        ld hl,wslot
        add hl,de
        ld c,(hl)                       ; its end now
        ld a,(ix+1)                     ; the new
        ld (hl),a
        ld hl,wbase
        add hl,de
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)                       ; DE its first byte
        ld l,a
        ld h,0
        add hl,de
        push hl                         ; the new end's byte
        ld l,c
        ld h,0
        add hl,de                       ; the old's
        sub c
        jr z,4F
        jr c,3F
        ld b,a                          ; grown: band from the old end to the new
        ld a,0xF0
        call wfast
        jr 4F
3:      neg                             ; shrunk: paper after the new end to the old
        ld b,a
        pop hl
        push hl
        inc hl
        xor a
        call wfast
4:      pop hl
        ld a,(ix+2)
        ld (hl),a
        ld bc,3
        add ix,bc
        pop bc
        djnz 1B
        ld a,(ix+0)
        ld (wslot),a
        ld a,(ix+1)
        ld (wslot+1),a
        ret
wbase:  defw WROWS+W_REGA,WROWS+W_REGB,WROWS+W_REGC   ; the slots' first bytes (wpkern.inc, from rgen.py)
; A into B bytes from HL (1 to 90; 4 us a byte)
wfast:  push hl
        ld hl,wfast1+2*90
        ld c,b
        ld b,0
        or a
        sbc hl,bc
        sbc hl,bc
        ex (sp),hl
        ret
wfast1: dup 90
        ld (hl),a
        inc hl
        edup
        ret

; ---- the sync: the raster interrupt at line 310 (the border's line 54), or at line 255 of a plain frame before the first (wsync1)
        ifdef WPOC
wsync1: WWAIT (310-255)*64
        endif
wsync:  WCRTC 6,1                       ; 14: the next frames shown (this one's row 6)
        ld de,(wl1)                     ; 6
        ld a,(wl1s)                     ; 4
        ifdef WPOC
        exx                             ; 8: the drum copy (here to RAM no one reads)
        ld hl,0x9000
        ld de,0x9800
        exx
        else
        ds 8,0                          ; (the demo's were set in the border)
        endif
        WWAIT 2*64+1-WBRENT-14-6-4-8-3
        jp wline0                       ; 3
; line 0, 1 us in: the one-line frames from here (R9 = 0, R4 = 0); line 1's R12, R13; its scroll after line 0's pixels
wline0: ld bc,0xBC09                    ; 24
        out (c),c
        inc b
        out (c),0
        dec b
        ld c,4
        out (c),c
        inc b
        out (c),0
        dec b                           ; 23: R12, R13 (R13 left selected, B = 0xBD)
        ld c,12
        out (c),c
        inc b
        out (c),d
        dec b
        inc c
        out (c),c
        inc b
        out (c),e
        ld (ASIC_SSCR),a                ; 4: at CPU 52 (char 60)
        ld sp,(wstream)                 ; 6
        ds 5,0
        ret                             ; 3: routine 2 from CPU 2 of line 1

; ---- the frame's end (WEND jumps here, line 256 about 4 us in): the border
wborder:
        ld sp,STACK
        ifdef WPOC
        ld hl,(wtick)
        inc hl
        ld (wtick),hl
        ld hl,(wpic)                    ; the next: 0 to 99 round
        ifdef HOLD                      ; (a test: each picture HOLD frames)
        ld a,(whcnt)
        dec a
        jp p,4F
        endif
        inc hl
        ld a,l
        cp NPIC
        jr c,1F
        ld l,0
1:      ld (wpic),hl
        ifdef HOLD
        ld a,HOLD-1
4:      ld (whcnt),a
        endif
        call wwork
        else
        ld a,(wnrem)                    ; the rest of this frame's drum list (the lines copied the others), before the tune
        ld c,a                          ; starts it; 63 volumes' time whatever the rest (the tune at the same line each frame)
        ld a,64
        sub c
1:      nop                             ; (64 - n) x 7 - 1 us
        nop
        nop
        dec a
        jr nz,1B
        ld hl,wdrum1+3*64
        ld b,0
        sbc hl,bc
        sbc hl,bc
        sbc hl,bc
        push hl
        exx
        ret
wdrum1: dup 64
        ldi
        inc de
        edup
        exx
wb2:    call wtune                      ; the tune (the clock one on: its volumes for the next lines)
        ld hl,(tick)                    ; the next picture: tick - WSTART
        ld de,-WSTART
        add hl,de
        ld a,h
        or a
        jr nz,wthold
        ld a,l
        cp NPIC
        jr nc,wthold
        call wwork
        ld a,(b_page)                   ; the lines' drum copy: where the tune put it
        ld b,UROM_PORT/256
        out (c),a
        exx
        ld hl,(b_src)
        ld de,(b_dst)
        exx
        endif
        ld a,54                         ; the sync: line 310
        ld (ASIC_PRI),a
        ld hl,wsync
        WSETV
        ei
        halt

        ifndef WPOC
wthold: ld bc,0x7F00+RMR2_P0_ASIC       ; the hold (wsetup.inc, page 0)
        ld hl,whold
        jp RMJP
wtune:  ld bc,0x7F00+RMR2_P0_ASIC       ; d2frame in page 0 (wsetup.inc's wtune0 comes back)
        ld hl,wtune0
        jp RMJP
; from the purple's line 255 (wsetup.inc's wpentry): this frame cut there, its border frame of 7 rows from line 256
WE6     equ 5                           ; (calibrated)
WE4     equ 20
WETUNE  equ 455
wenter: ld sp,STACK                     ; (line 255 about 28 us in)
        WWAIT WE6
        WCRTC 6,0                       ; after line 255's pixels: not shown from line 256
        WWAIT WE4
        WCRTC 4,6                       ; line 256 begun: this frame 7 rows
        ld a,GA_MODE1_LOUP              ; mode 1 (the tune writes garom)
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld hl,WBANDC                    ; pen 1 the band (pen 0 the paper: the purple's; the rest unused)
        ld (ASIC_PAL+2),hl
        ld a,0x0F                       ; the masks on
        ld (ASIC_SPR+0*8+4),a
        ld (ASIC_SPR+1*8+4),a
        ld (ASIC_SPR+2*8+4),a
        ld (ASIC_SPR+3*8+4),a
        ld a,1                          ; the lines copy the drum volumes (music.inc's BARSDMA)
        ld (b_on),a
        ld a,WTAB&255
        ld (ASIC_IVR),a
        ld a,WTAB/256
        ld i,a
        im 2
        WWAIT WETUNE                    ; (the tune at the line it has in the wipe's frames)
        jp wb2
        endif
