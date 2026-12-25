; disk 2's opening's scene (opening.asm alone; welcome.asm with OPJOIN: in the RAM from OBASE, copied by ojoin)
ostart:
        di
; a black hold in disk 2's screen before its first picture: ASiC's OSSC takes 1 to 2 s to take a new screen shape (disk 1's
; last to disk 2's), and missed half of the shutter (their report, 2026-12-23).  D2HOLD frames, by the PPI's VSYNC bit
        ifndef D2HOLD
        define D2HOLD 125
        endif
        ld e,D2HOLD
        ld b,0xF5
7:      in a,(c)                        ; (out of the VSYNC, then into it)
        rra
        jr c,7B
8:      in a,(c)
        rra
        jr nc,8B
        dec e
        jr nz,7B
        ld a,GA_MODE1_LOUP              ; mode 1, the upper ROM in (the data; the tune puts it back so)
        ld (garom),a
        call rm_set
        ld a,RMR2_P0_ASIC
        call rm_set
        ld a,0x80                       ; the first 8 pixels under the border (as WELCOME's)
        ld (ASIC_SSCR),a
        ld hl,oret
        ld (irqgo),hl
        im 1
        ld hl,OSTART
        ld (tick),hl
        ld hl,ASIC_SPRRAM               ; the sprites, their places, the inks all 0, as gen.py has them before START (the ASIC
        ld bc,0x1000                    ; does not clear them; nor do the scenes before)
        call ozero
        ld hl,ASIC_SPR
        ld bc,0x80
        call ozero
        ld hl,ASIC_PAL
        ld bc,0x40
        call ozero
        ld ix,octrl                     ; START's screen from the next frame (its writes take ~3), its writes, all before
        ld iy,octrl                     ; anything is shown
        ld a,(iy+16)                    ; (START's block: opage's)
        ld (opb+1),a
        ld a,(ix+1)
        call or12
        call oplayb
        call oplaya
        ld a,RMR2_P0_ASIC
        call rm_set
        ld a,255                        ; (START's first frame whole: from the next)
        ld (ASIC_PRI),a
        ei
        halt
        ld a,ODY-2
        ld (ASIC_PRI),a
        ld bc,0x7F00+GA_MODE1_LOUP+0x10
        out (c),c
        ld iy,octrl+OCTRL
        jp oframe

; the interrupt (kernel.inc's at 0x38: the ASIC's page in): back, still DI
oret:   pop hl
        pop de
        pop bc
        pop af
        ret

; ---- a frame: IX its record, IY the next tick's
oframe: ld a,(ix+0)
        or a
        jp nz,osframe
        ld a,ODY-2
        ld (ASIC_PRI),a
        ld l,(ix+2)                     ; this frame's table
        ld h,(ix+3)
        ld (otabp),hl
        ld a,(iy+16)                    ; the next tick's records: its block after the HALT (osw), and in opage
        ld (osw+1),a
        ld (opb+1),a
        call opage0                     ; its page (the block stays the tune's until the HALT)
        ld l,(iy+9)
        ld h,(iy+10)
        exx
        ld a,(iy+11)
        ld c,a
        neg
        add a,ODH
        ld b,a
        ei
        halt
osw:    ld a,(0x3FFF)                   ; (its block: oupg's; 4 us of ENINSTEP)
        dup ENINSTEP-4
        nop
        edup
        ld sp,(otabp)
ol1:    pop hl                          ; the first ODH - n lines: the pens (64 us a line)
        ld (ASIC_PAL+2),hl
        pop hl
        ld (ASIC_PAL+4),hl
        pop hl
        ld (ASIC_PAL+6),hl
        ld a,8
1:      dec a
        jr nz,1B
        nop
        nop
        nop
        djnz ol1
        ld b,c                          ; (the lines after 3 us later)
        jp ol2
ol2:    pop hl                          ; the last n: the pens, then a record
        ld (ASIC_PAL+2),hl
        pop hl
        ld (ASIC_PAL+4),hl
        pop hl
        ld (ASIC_PAL+6),hl
        exx
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ldi
        ldi
        ldi
        ldi
        ldi
        exx
        nop
        djnz ol2
odend:  ld sp,STACK
        ld hl,0                         ; below the disk: black
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+4),hl
        ld (ASIC_PAL+6),hl
        ld a,(iy+1)                     ; the next frame's screen
        call or12
        call oplba
        call oadvance
        jp onext

; ---- a frame of the rectangle: pen 0 its colour on its lines
osframe:
        ld a,(iy+16)                    ; (the next tick's block: opage's)
        ld (opb+1),a
        ld a,(ix+12)                    ; its first line (0: from the top, set before; 0xFF: lines 1, 2, by the B code before)
        or a
        jr z,1F
        cp 0xFF
        jr z,1F
        sub 2                           ; (the interrupt two lines before: it wakes the next line, ~38 us in)
        ld (ASIC_PRI),a
        ei
        halt
        dup SINSTEP
        nop
        edup
        ld l,(ix+14)
        ld h,(ix+15)
        ld (ASIC_PAL),hl
1:      call oplaya
        call oadvance
        ifdef OPJOIN                    ; (disk 2: at END the welcome's, from this frame's top on: its clock at the next line 255)
        ld hl,(tick)
        ld de,OEND
        or a
        sbc hl,de
        jp z,ojdone
        endif
osa:    ld a,(ix+13)                    ; the line after its last (0: to the bottom)
        or a
        jr z,2F
        sub 2
        ld (ASIC_PRI),a
        ei
        halt
        dup SINSTEP
        nop
        edup
        ld hl,0
osl2:   ld (ASIC_PAL),hl
2:      ld a,255                        ; after the last line: the next frame's pen 0 and sprites
        ld (ASIC_PRI),a
        ei
        halt
os255:  ld hl,0
        ld a,(iy+12)
        or a
        jr nz,3F
        ld l,(iy+14)
        ld h,(iy+15)
3:      ld (ASIC_PAL),hl
        call oplayb
onext:  ld de,OCTRL
        add ix,de
        add iy,de
        ld hl,(tick)
        ld de,OEND
        or a
        sbc hl,de
        jp nz,oframe
        ifdef OPJOIN
ohold:  jp ojdone                       ; (disk 2: the welcome from END, welcome.asm)
        else
ohold:  ld a,255                        ; (the cart alone) purple, the tune
        ld (ASIC_PRI),a
        ei
        halt
        call oadvance
        ld hl,(tick)
        ld de,OHOLD
        or a
        sbc hl,de
        jr c,ohold
        jp 0
        endif

; BC bytes from HL: 0
ozero:  ld (hl),0
        ld d,h
        ld e,l
        inc de
        dec bc
        ldir
        ret

; the next tick's page and block (the cart's: its data may be in any block; interrupts off: a block's page 0 at 0x38 need
; not be disk 2's; oplayb, oplaya put the tune's block back, before any HALT or the tune)
opage:
opb:    ld a,(0x3FFF)                   ; (its block: 0x3FFF - n, the low byte the record's, oframe's or osframe's)
opage0: ld a,(iy+4)                     ; ... its page only
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret
; RMR2 = A (rm_set, but from here: page 0 may be another block's)
orm:    push bc
        ld bc,GA_PORT
        out (c),a
        pop bc
        ret

; the next frame's R12 (A; R13 0)
or12:   ld bc,0xBC0C
        out (c),c
        inc b
        out (c),a
        ld bc,0xBC0D
        out (c),c
        inc b
        xor a
        out (c),a
        ret

; the clock; from tick 1 the tune (its frame tick - 1), as kernel.inc's d2frame
oadvance:
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,(tick)
        inc hl
        ld (tick),hl
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z
        jp music

; the next tick's writes B, A: gen.py's code in the upper ROM (A with the ASIC's page in; it ends with the RAM's, if it writes RAM)
oplayb: call opage
        ld l,(iy+5)
        ld h,(iy+6)
        call ojphl
ohome:  ld a,(0x3FFF-TUNEBLK)           ; the tune's block again: from the RAM (the ROM's code is its block's: it changes under it)
        ret
oplaya: call opage
        ld a,RMR2_P0_ASIC
        call orm
        ld l,(iy+7)
        ld h,(iy+8)
        call ojphl
        ld a,(0x3FFF-TUNEBLK)
        ret
ojphl:  jp (hl)
; ... both, after the raster's lines (oframe): its block in since osw, its page since the HALT; each in step with the beam as
; when oplayb and oplaya set them (their pages, rm_set from page 0: B from 39 us after the call, A 66 us after B's RET)
oplba:  ld b,4                          ; (18 us: 2 + 4 x 4 - 1, 1)
        djnz $
        nop
        ld l,(iy+5)
        ld h,(iy+6)
        call ojphl
        ld b,5                          ; (23 us: 2 + 5 x 4 - 1, 2)
        djnz $
        nop
        nop
        ld a,RMR2_P0_ASIC
        call orm
        ld l,(iy+7)
        ld h,(iy+8)
        call ojphl
        ld a,(0x3FFF-TUNEBLK)
        ret

        ifdef OPJOIN
otabp:  defw 0
        endif
