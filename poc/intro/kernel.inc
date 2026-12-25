; kernel.inc - the interrupt of the demo's parts: the sky's colours line by line, and at line
; 200 the flip, the palette, the tune and the pad.  It starts at 0x38 of page 0; a scene's
; page has these same bytes up to `frame`.  A part brings `fades` (what goes into inks and
; border) and two macros: FRAMEMID, its own work there; BANDHL, HL = the list of colours:
; line, colour, line, colour ... 200, colour, 0.
; ---- the raster interrupt, on its own stack; the colours as in poc/vector
isr:    ld (isp),sp
        ld sp,ISTACK
        push af
        push bc
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,(rnext)                   ; (single cart, LOWRAM: with the lower ROM out, LOWOFF 4, this runs from its copy in the
        jr 1F                           ; RAM, up to frame + 5: the same bytes, the colours' lists in the RAM; only the frame
1:      dup NOPS                        ; part puts the lower ROM in, and out again by fexit.  So the colours' interrupts, which
        nop                             ; follow a line or two apart, take no longer than without it: 8 us more each, at their
        edup                            ; end, lost the frame every other one, 2026-12-22)
        ld (ASIC_PAL),hl
        ld hl,(rptr)
        ld a,(hl)
        or a
        jr z,frame
        ld (ASIC_PRI),a
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (rptr),hl
        ld (rnext),bc
iret:   ld a,(rompage)          ; back to the page it came from: a scene's has these same
        ld b,0x7F               ; bytes up to `frame` at the same place
        out (c),a
        pop hl
        pop bc
        pop af
        ld sp,(isp)
        ei
        ret
        ifdef LOWRAM
fexit:  out (c),a               ; the frame part's end: the lower ROM as LOWOFF says (out: this is in the RAM too), then iret
        pop de
        jp iret
        endif
frame:
        ifdef LOWRAM
        ld a,(garom)            ; (B 0x7F: the lower ROM in, from its copy in the RAM or from itself, the same)
        out (c),a
        assert $ == frame+5     ; (flight.asm copies up to here)
        endif
        push de                 ; line 200: the flip, the palette, the tune
        ld hl,vtime
        inc (hl)
        ld a,(newr12)
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
        ld hl,nowr12
        cp (hl)
        ld (hl),a
        jr z,1F
        ld hl,garom             ; a new picture: in its own mode.  Only that: the ROMs are the main
        ld a,(newga)            ; program's, that may be reading one (off in the middle of it: the crash of HW-119)
        xor (hl)
        and 3
        xor (hl)
        ld (hl),a
1:      call fades
        ld hl,inks              ; pens 0 (the top's) to 3, the border
        ld de,ASIC_PAL
        ld bc,8
        ldir
        ld hl,(border)
        ld (ASIC_BORDER),hl
        FRAMEMID
        ld hl,(tick)
        inc hl
        ld de,TUNELEN
        or a
        sbc hl,de
        add hl,de
        jr c,1F
        ld hl,0                 ; the tune starts again, and the pictures
1:      ld (tick),hl
        BANDHL
        ld a,(hl)
        ld (ASIC_PRI),a
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (rnext),bc
        ld (rptr),hl
        call music
        ifndef FINAL                    ; (the final cart reads no pad)
        ld a,(vtime)
        rrca
        call c,pad
        endif
        ifdef LOWRAM
        ld a,(LOWOFF)           ; (4: the lower ROM out again, the main program's code is in the RAM)
        ld hl,garom
        or (hl)
        ld b,0x7F
        jp fexit
        else
        pop de
        jp iret
        endif
