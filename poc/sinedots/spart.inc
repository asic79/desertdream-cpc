; ---- SINEDOTS 3D's dots (poc/sinedots, sgen.py): block 1's page SPAGE as the upper ROM, from page 0's sentry (the creature's end).
; A picture every 2 frames: picture m (sgen.py's records) into screen m & 1 once picture m - 1 shows, shown at tick STS + 2 m.
; Screens: A bank 3, B bank 0 (both under a ROM: written only), lines 200 to 231 of each from bank 2's first 640 bytes of each 2 KB
; (A's 0-319, B's 320-639) by the ASIC's split.  Bank 1: the surface's heights (SWAVE), the line tables (SLT), the records (SREC),
; the erase lists (pushed by the rows' code: A's below 0x8000, B's below 0x7800).  Each row's code (page SROWPG, sgen.py) with the
; interrupts off; between the rows they are on (the interrupt at line 255: the tune, the picture due).
SPAGE   equ PG1_16
SROWPG  equ PG1_15
SRECPG  equ PG1_19
SRECOFF equ 0x2A00                      ; (page 19's free room: build_welcome.sh)
SREC    equ 0x5D00                      ; the records in RAM: 4 bytes a picture
SZBUD   equ 256                         ; sahead: bytes of heights unpacked a picture with nothing drawn (8 before a surface),
SZWAIT  equ 64                          ; and a step of them in the wait loop meanwhile (2 ms)
SLISTA  equ 0x8000
SLISTB  equ 0x7800
SRAM    equ 0x8300                      ; the RAM code and variables (bank 2's free 0x8300-0x87FF)
SISTACK equ 0x8800                      ; the interrupt's stack (down from here)
STAKE   equ STSTART                     ; (the creature's cend2 waits for this tick, then page 0's sentry: the title)


        include "sgen.inc"

; ---- from sentry (block 1 now, this page in): the screens, the tables, then the pictures
sstartq:                                ; (from the title: SQUICK 1)
sstart: di
        ld sp,STACK
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,ASIC_PAL                  ; pens and border black
        ld b,34
1:      ld (hl),0
        inc hl
        djnz 1B
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        dec a
        ld (ASIC_PRI),a                 ; the interrupt: line 255
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,sram
        ld de,SRAM
        ld bc,sram_e-sram
        ldir
        ld hl,sdidle
        ld (irqgo),hl
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,0x80+SPAGE
        ld (uppage),a
        SCRTC 1,40
        SCRTC 6,29
        SCRTC 9,7
        SCRTC 12,0
        SCRTC 13,0
        ei
        ld a,(SQUICK)                   ; (from the title: the screens clear already)
        or a
        jr nz,sfilled
        ld hl,0x4000                    ; bank 0 (B), bank 3 (A): 0
        ld b,64
        call sfill
        ld hl,0x0000
        ld b,64
        call sfill
        ld hl,0x8000+640+128            ; bank 2's first 640 of each 2 KB and the scratch line: 0
        ld b,8
2:      push bc
        push hl
        ld b,3
        call sfill
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 2B
sfilled: xor a
        ld (SQUICK),a
        ld hl,sltab                     ; the line tables
        ld de,SLT
        ld bc,1024
        ldir
        ld hl,0xC000+SRECOFF            ; the records
        ld de,SREC
        ld bc,SRECLEN
        ld a,0x80+SRECPG
        call scopy
        ld hl,srowent                   ; the rows' entries (page SROWPG) into RAM
        ld de,sdrent
        ld bc,3*SNR
3:      inc hl
        ldi
        ldi
        jp pe,3B
        ld hl,0xC000                    ; surface 0's heights, unpacked (page 18, sgen.py's swave1r.bin): 1.7 frames, not sload's 10
        ld de,SWAVE
        ld bc,SND*256
        ld a,0x80+PG1_18
        call scopy
        xor a                           ; (as sload 0 leaves it: loaded, sahead's surface none)
        ld (sloaded),a
        ld a,0xFF
        ld (slsurf),a
        ld hl,0                         ; nothing to erase, nothing shown
        ld (snrow),hl
        ld (snext),hl
        ld (sready),hl
        ld (sdlate),hl
        ld (sm),hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld a,199                        ; the split: line 200 on from bank 2 (it comes a line later)
        ld (ASIC_SPLT),a
        ld a,0x20
        ld (ASIC_SSA),a
        ld a,0xA0
        ld (ASIC_SSA+1),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld hl,sirq
        ld (irqgo),hl

; ---- the pictures
sdmain:  ld hl,(sm)
        ld de,SNPIC
        or a
        sbc hl,de
        jp nc,sdone
1:      ld a,(slok)                     ; (meanwhile: sahead's heights, SWAVE not in use)
        or a
        call nz,slwait
        ld hl,(snext)                   ; screen m & 1 free: picture m - 1 shown (snext >= m)
        ld de,(sm)
        or a
        sbc hl,de
        jr c,1B
sdgo:   ld hl,(sm)                      ; its record
        add hl,hl
        add hl,hl
        ld de,SREC
        add hl,de
        ld (srecp),hl
        ld a,(sm)
        and 1
        ld (sdbuf),a
        call serase
        ld ix,(srecp)
        ld a,(ix+2)
        and 63
        cp SNR
        jr nz,2F
        call sahead                     ; nothing drawn: the next surface's heights, if another's
        jr 4F
2:      xor a                           ; (SWAVE in use again: sload finishes sahead's)
        ld (slok),a
        ld a,(ix+2)                     ; its surface's heights
        rlca
        rlca
        and 3
        ld hl,sloaded
        cp (hl)
        call nz,sload
        call swcalc
        call sddraw
4:      ld ix,(srecp)                   ; its pens for the interrupt (screen m & 1's)
        ld l,(ix+3)
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        ld de,spals
        add hl,de
        ld de,spal
        ld a,(sdbuf)
        or a
        jr z,5F
        ld de,spal+6
5:      ld bc,6
        ldir
        ld hl,(sm)
        inc hl
        ld (sm),hl
sdmade: ld (sready),hl                  ; (the interrupt shows pictures below sready)
        jp sdmain
sdone:  ld hl,(snext)                   ; the last shown, then black
        ld de,SNPIC
        or a
        sbc hl,de
        jr c,sdone
        ld hl,sdidle
        ld (irqgo),hl
        ifdef FLOOR
        jp fentry0                      ; the floor (poc/floor)
        else
        jr $
        endif

; the rows' wave rows (SWLIST + r, r0 to SNR - 1): WT_r[(RSU[p] + RSU[q]) >> 1]; p, q step by the surface's dp, -10
swcalc: ld ix,(srecp)
        ld a,(ix+2)
        ld e,a
        and 63
        ld (sr0),a
        ld c,-6
        bit 6,e
        jr z,1F
        ld c,-8
1:      bit 7,e
        jr z,2F
        ld c,-8
2:      ld a,c
        ld (sdp),a
        ld a,(sr0)
        ld e,a
        ld d,0
        ld iy,SWLIST
        add iy,de
        add a,swt/256
        ld d,a                          ; D: row r's WT page
        ld b,(ix+0)                     ; B: p, C: q
        ld c,(ix+1)
        ld a,(sr0)
        neg
        add a,SNR
        ld e,a                          ; E: rows
3:      ld h,srsu/256
        ld l,b
        ld a,(hl)
        ld l,c
        add a,(hl)
        rra
        ld l,a
        ld h,d
        ld a,(hl)
        ld (iy+0),a
        inc iy
        inc d
        ld a,(sdp)
        add a,b
        ld b,a
        ld a,c
        sub 10
        ld c,a
        dec e
        jr nz,3B
        ret

; a picture with nothing to draw: the next drawn one's surface (within 16 pictures), if another's, 8 of its pages more
sahead: ld ix,(srecp)
        ld b,16
1:      ld de,4
        add ix,de
        ld a,(ix+2)
        and 63
        cp SNR
        jr nz,2F
        djnz 1B
        ret
2:      ld a,(ix+2)
        rlca
        rlca
        and 3
        ld hl,sloaded
        cp (hl)
        ret z
        ld hl,slsurf
        cp (hl)
        jr z,3F
        ld (hl),a                       ; (a new one: from its first page)
        xor a
        ld (slpart),a
        ld (slgo),a
3:      ld a,1                          ; (SWAVE free till the next picture drawn: the wait loop's steps too, slwait)
        ld (slok),a
        ld bc,SZBUD
; BC bytes at most of surface slsurf's heights (unpacking a piece of 2 KB at once: 2.3 frames)
slstep: push bc
        ld a,(slgo)                     ; a piece (8 pages, packed: sgen.py's swave*.bin) under way?
        or a
        jr nz,5F
        ld a,(slpart)
        ld c,a
        ld a,(slsurf)
        call swpsrc                     ; HL: piece slpart, A: its page, DE: where
        ld (slpg),a
        call zsinit
        ld a,1
        ld (slgo),a
5:      pop bc
        ld a,(slpg)
        call szstep
        ret nz
slnext: xor a                           ; (the piece done)
        ld (slgo),a
        ld a,(slpart)
        ld c,a
        call slsum
        ld a,(slpart)
        add a,8
        ld (slpart),a
        cp SND
        ret c
        ld a,(slsurf)                   ; (the last one: it is loaded)
        ld (sloaded),a
        xor a
        ld (slok),a
        ret
; the wait loop's: a few of the heights sahead loads (SZWAIT bytes: the picture due seen soon after)
slwait: ld bc,SZWAIT
        jr slstep
; surface A's heights into SWAVE (from its page's free room): its pieces one after another
sload:  ld (sloaded),a
        ld c,0
        ld hl,slsurf                    ; (sahead's surface: from its next piece; its pieces before it unpacked)
        cp (hl)
        ld (hl),0xFF                    ; (sahead's pieces of another are overwritten: none of its done)
        jr nz,1F
        ld (hl),a
        push af
        ld a,(slgo)
        or a
        jr z,2F
        ld a,(slpg)                     ; (its piece under way: the rest of it)
        ld bc,0xFFFF
        call szstep
        call slnext
2:      pop af
        ld hl,slpart
        ld c,(hl)
        ld b,a
        ld a,c
        cp SND
        ld a,b
        ret nc
1:      push af
        push bc
        call swpiece
        pop bc
        push bc
        call slsum
        pop bc
        pop af
        ld b,a
        ld a,c
        add a,8
        ld c,a
        cp SND
        ld a,b
        jr c,1B
        ret
; the piece from page C unpacked: each page's steps added up (sgen.py packs a page's differences: half the blocks to unpack)
slsum:  ld a,c
        add a,SWAVE/256
        ld h,a
        ld a,SND
        sub c
        cp 8
        jr c,1F
        ld a,8
1:      ld c,a
2:      ld l,0
        xor a
        ld b,64
3:      add a,(hl)
        ld (hl),a
        inc l
        add a,(hl)
        ld (hl),a
        inc l
        add a,(hl)
        ld (hl),a
        inc l
        add a,(hl)
        ld (hl),a
        inc l
        djnz 3B
        inc h
        dec c
        jr nz,2B
        ret
; surface A's piece from page C (0, 8, 16, 24) unpacked to SWAVE + 256 C; the upper ROM's page SPAGE again after
swpiece: call swpsrc
        jp szcopy                       ; (from the RAM: this code is in the upper ROM, whose page that changes)
; surface A's piece from page C: HL the packed piece, A its page (0x80 + page), DE: SWAVE + 256 C
swpsrc: ld e,a
        call swsrc                      ; HL its heights, A their page (BC, DE kept)
        push af
        push hl
        ld a,e
        add a,a
        add a,a                         ; 4 pieces a surface
        ld l,c
        srl l
        srl l
        srl l
        add a,l
        add a,a
        ld l,a
        ld h,0
        ld de,swz
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        add hl,de                       ; HL: the packed piece
        ld a,SWAVE/256
        add a,c
        ld d,a
        ld e,0
        pop af
        ret
        include "swz.inc"               ; swz: each surface's 4 pieces' offsets (sgen.py)
; surface A's heights: HL, A (0x80 + their page); BC, DE kept
swsrc:  ld hl,0xC000+0x2300
        cp 1
        ld a,0x80+PG1_14
        ret z
        ld a,0x80+PG1_17
        ret nc
        ld hl,0xC000+0x0A00
        ld a,0x80+PG1_14
        ret

; B x 256 bytes below HL: 0 (pushes, the interrupts off for each 256)
sfill:  ld (sfsp),sp
        ld de,0
1:      di
        ld sp,hl
        dup 128
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(sfsp)
        ei
        dec b
        jp nz,1B
        ret

; the RSU page, the rows' WT pages, the palettes, the line tables (sgen.py's)
        align 256
srsu:
swt     equ srsu+256
        incbin "stab.bin"
spals   equ srsu+SPALAT
sltab:  incbin "sltab.bin"

; ---- in RAM (SRAM): the interrupt, the rows' and the erase's drivers, the copy, the variables
sram:
        disp SRAM
; the raster interrupt (line 255; from 0x38, the ASIC's page in): the tune, then the picture due if it is ready
sirq:   ld (sisp),sp
        ld sp,SISTACK
        call d2frame
        ld hl,(snext)                   ; due: tick >= STS + 2 snext (and snext < SNPIC)
        ld de,SNPIC
        or a
        sbc hl,de
        jr nc,9F
        ld hl,(snext)
        add hl,hl
        ld de,STS
        add hl,de
        ex de,hl
        ld hl,(tick)
        or a
        sbc hl,de
        jr c,9F
        ld hl,(snext)                   ; ready: snext < sready
        ld de,(sready)
        or a
        sbc hl,de
        jr c,1F
        ld hl,(sdlate)                   ; (late: tools/test_sinedots.py)
        inc hl
        ld (sdlate),hl
        jr 9F
1:      ld a,(snext)
        and 1
        ld c,0x30                       ; A: bank 3, its bottoms at bank 2's 0
        ld e,0x00
        ld hl,spal
        jr z,2F
        ld c,0x00                       ; B: bank 0, its bottoms at bank 2's 320
        ld e,0xA0
        ld hl,spal+6
2:      ld b,0xBC
        ld a,12
        out (c),a
        inc b
        out (c),c
        ld a,0x20
        ld (ASIC_SSA),a
        ld a,e
        ld (ASIC_SSA+1),a
        ld de,ASIC_PAL+2
        ld bc,6
        ldir
        ld hl,(snext)
        inc hl
        ld (snext),hl
9:      ld sp,(sisp)
        jp irqend
; before the pictures and after them: the tune
sdidle:  ld (sisp),sp
        ld sp,SISTACK
        call d2frame
        ld sp,(sisp)
        jp irqend

; the rows r0 to SNR - 1 (far first) into screen sdbuf (its line tables, its erase list), the interrupts off for each row
sddraw:  ld (sdsp),sp
        ld a,(sdbuf)
        or a
        ld hl,SLISTA
        ld a,SLT/256
        jr z,1F
        ld hl,SLISTB
        ld a,SLT/256+2
1:      ld (sdlt),a
        ld a,0x80+SROWPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld sp,hl
        ld a,SNR-1
        ld (srow_r),a
2:      ld a,(srow_r)
        ld l,a
        ld h,0
        ld de,SWLIST
        add hl,de
        ld e,(hl)
        ld l,a
        ld h,0
        add hl,hl
        ld bc,sdrent
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld d,SWAVE/256-1
        ld a,(sdlt)
        ld b,a
        ld iy,sdret
        di
        jp (hl)
sdret:  ei
        ld a,(sr0)
        ld b,a
        ld a,(srow_r)
        cp b
        jr z,4F
        dec a
        ld (srow_r),a
        jr 2B
4:      ld a,(sdbuf)                     ; the list's end, the rows drawn
        ld e,a
        ld d,0
        ld hl,slistend
        add hl,de
        add hl,de
        ex de,hl
        ld hl,0
        add hl,sp
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        ld hl,snrow
        ld a,(sdbuf)
        ld e,a
        ld d,0
        add hl,de
        ld a,SNR
        sub b
        ld (hl),a
        ld sp,(sdsp)
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret

; screen sdbuf's dots of its picture before: 0 (its erase list, from its end)
serase: ld hl,snrow
        ld a,(sdbuf)
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        ld (hl),0
        or a
        ret z
        ld b,a
        ld hl,slistend
        add hl,de
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld (sdsp),sp
        ld sp,hl
        xor a
1:      dup SND
        pop hl
        ld (hl),a
        edup
        djnz 1B
        ld sp,(sdsp)
        ret

; the packed piece at HL in page A (0x80 + page) unpacked to DE (unzxp: the lower ROM); the upper ROM's page SPAGE again after
szcopy: ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        call unzxp
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret
; BC bytes at most of the piece under way (zsinit's), its page A (0x80 + page) in the upper ROM -> Z: done; SPAGE again after
szstep: ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        call zstep
        push af
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        pop af
        ret
; BC bytes from page A (0x80 + page) at HL to DE; the upper ROM's page SPAGE again after
scopy:  ld (uppage),a
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ldir
        ld a,0x80+SPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret

sisp:   defw 0
sdsp:   defw 0
sfsp:   defw 0
sm:     defw 0                          ; the picture being made
snext:  defw 0                          ; the next to show (the pictures below it shown)
sready: defw 0                          ; the pictures below it made
sdlate:  defw 0                          ; (the frames a picture due was not ready: tools/test_sinedots.py)
srecp:  defw 0
sdbuf:   defb 0
sr0:    defb 0
sdp:    defb 0
sdlt:   defb 0
srow_r: defb 0
sloaded: defb 0
slsurf: defb 0xFF                       ; the surface sahead loads, its pages done
slpart: defb 0
slok:   defb 0                          ; sahead's heights may be unpacked in the wait loop
slgo:   defb 0                          ; sahead's piece under way (zsinit's: its state in zsv)
slpg:   defb 0                          ; its page
snrow:  defb 0,0                        ; each screen's rows drawn (its erase list's)
slistend: defw 0,0                      ; each screen's list's end (its SP after the rows)
spal:   ds 12                           ; each screen's picture's pens 1 to 3
sdrent:   ds 2*SNR                        ; the rows' entries (page SROWPG)
SWLIST: ds SNR                          ; the rows' E (128 + w)
        ent
sram_e:
        assert SRAM+sram_e-sram <= SISTACK-64
