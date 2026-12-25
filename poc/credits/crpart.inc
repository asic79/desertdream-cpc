; ---- disk 2's credits (poc/credits: credits.py the model, crgen.py the tables): block 0's page LPAGE after the logo's code, the upper
; ROM; from the logo's border of tick CEN (lpart.inc's hook).  The original: hires text in two planes rising a line a step, a step
; every two frames (its long frames), a text line drawn below the picture every 20 steps (10 for an empty one), for ever.
; The Plus: mode 2 (the original's hires pixel is the Plus's), 88-byte rows, the text's pixels lit where one plane is (crgen.py).
; The frames: A (lines 296 to 167: 23 rows, R4 22) shows bank 0's ring, B (168 to 295: 16 rows, R4 15, R6 13: its rows 0 to 12, to
; line 271; its VSYNC at row 13, 272) bank 3's.  A ring is a bank's 2 KB a plane: the CRTC's MA wraps there (bits 10 and 11 not
; wired), so the rows run round it; A's frame starts at line t (row t >> 3, the vertical soft scroll t & 7), B's at line t of its own.
; R9 is 7 throughout; R4, R6, R7 and R12/R13 are written in the frames' rows 6 (the raster interrupt at 48: crha, crhb) and B's line
; 70 (crhc), the soft scroll in the border (B's 106: crhd), each far from where it counts.  The picture's window: line 296 is its line 0 (the original's 0 is 299).
; Each step (crhc's frame and the main loop's): A's line t + 2 black (it leaves the top: the window's lines 0 to 2 stay black), B's
; line t + 103 black (B's lines 99 to 103 stay black), the new line into B's t + 98 (the window's 282: the original's 279), and the
; line that left B's top 99 steps ago drawn again into A's t + 183.  Nothing on the screen is read: the ROMs lie over both banks.
; The tune's routine runs from the main loop with the interrupts on; the interrupts (in the RAM: the tune switches the upper ROM)
; keep the ASIC's page in, as the tune writes the ASIC (its SID voice's DMA) while they come.
; The port's addition at the text's end (crgen.py, crpic.py): "CONVERSION BY ASiC", "WITH ASSISTANCE FROM" and a picture, a line a step from its runs in block 0's
; free room (crpicl, in the RAM: it pages them in), its orange square in the 16 sprites (4 x 4, X x 2), put in a sprite a frame after
; the banks' clear (crspu).  The sprites show over the window's lines 0 to 282 only: off at B's line 96 (croff), on with their Y in
; the border (crhd); the window's top 3 lines are black, so the square shows 3 lines above the picture as it leaves.  The text's tables are in the RAM (CRTXT: the bars' old room), copied in a piece a frame from
; the entry (crcpy).
        include "crgen.inc"
CRRAM    equ 0x8000                      ; (bank 2's first 2 KB: the bars' rows, free since)
CRBUF    equ CRRAM                        ; the line being drawn, 88 bytes
CRZERO   equ CRRAM+0x100                  ; 88 zeros
CRV      equ CRRAM+0x80                   ; the variables
crtt      equ CRV                          ; the step (each ring's line at the window's top), 16 bits
crmaa    equ CRV+2                        ; A's R13, R12 (the step shown)
crmab    equ CRV+4                        ; B's
crssc    equ CRV+6                        ; the SSCR (the vertical soft scroll)
crnaa    equ CRV+7                        ; the next step's
crnab    equ CRV+9
crnss    equ CRV+11
crfl     equ CRV+12                       ; a frame's border: 1 crhc came, 2 the main loop took it, 0 crhd came (line 274)
crstp    equ CRV+13                       ; its frame is a step's first
crph     equ CRV+14                       ; 0 before the first step, then 2 in a step's first frame, 1 in its second
crli1    equ CRV+15                       ; the tape's cursor for B's new line: the text line, its line
crp1     equ CRV+16
crli2    equ CRV+17                       ; and for A's (99 steps behind)
crp2     equ CRV+18
crdel    equ CRV+19                       ; steps before A's cursor moves
crclr    equ CRV+20                       ; frames of the banks' clear left
crpsrc   equ CRV+21                       ; (crput's)
crpbase  equ CRV+23                       ; (crender's)
crty     equ CRV+25                       ; the square's top (the window's line, signed) and its sprites' magnification: shown,
crmag    equ CRV+27
crnty    equ CRV+28                       ; and the next step's
crnmag   equ CRV+30
crcpn    equ CRV+31                       ; the copy list's next entry
crspp    equ CRV+33                       ; the sprites' stream (page CRSPG), the next sprite's pixels (0x5000: all in)
crspd    equ CRV+35
crrow    equ CRV+37                       ; croff's sprites: the low byte of the first one's magnification (rows j, j + 1), shown
crnrow   equ CRV+38                       ; and next
crprow   equ CRV+39                       ; taken at the step's start, given to croff with the sprites' Y (crhd)
crnA     equ CRV+40                       ; the next step's rows (bit r: row r) whose A Y crha writes (the window's 91 to 127; crhd the rest),
crnB0    equ CRV+41                       ; whose B Y crab0 writes (above 128, or from 184), the row on the A/B join for crab1 (255: none)
crnB1    equ CRV+42
crA      equ CRV+43                       ; and the shown step's
crB0     equ CRV+44
crB1     equ CRV+45
crby     equ CRV+46                       ; crab1's Y (B's, of its row)
CRVN     equ 48
CRTY0    equ 281+CRSQY                    ; the square's top the step after the picture's line 0 is drawn (the window's 282)
CRPRI1   equ 144                          ; (A's row 18)
CRISR    equ CRRAM+0x200                  ; the interrupts' code
        assert CRV+CRVN <= CRZERO && CRZERO+88 <= CRISR

; ---- the hook's: the logo's border of tick CEN, after the tune (the list from line 248, PAUSE 38: its INT at line 287)
crentry: ld hl,crtrans
        ld (irqgo),hl
        ei
        halt

; ---- channel 2's INT: LSA us into line 287 (the logo's border, rows of one line): rows of 8 from line 288 (R9 at its start, as
; the logo's at line 8), its row the frame's last (R4 40): A from 296
crtrans: FCRTC 6,30                      ; 14 (dark here still: VCC 40 >= 30; AceDL's from VCC 0)
        BWAIT1 51-LSA-14
        FCRTC 9,7                       ; 14: at line 288's start
        FCRTC 4,40
        FCRTC 7,31                      ; (A has no VSYNC: B's R7 13, crhb's)
        FCRTC 12,0                      ; A's start: bank 0, line 0
        FCRTC 13,0
        xor a
        ld (ASIC_SSCR),a
        ld (ASIC_SPLT),a
        ld (ASIC_PRI),a
        ld (b_dma2),a                   ; channel 2 off, its interrupt cleared
        ld a,(ASIC_DCSR)
        and 3
        or 0x10
        ld (ASIC_DCSR),a
        ld a,0x82                       ; mode 2 (the tune puts it back from garom)
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld hl,0
        ld (ASIC_PAL),hl                ; pens 0 and 1 black (1 white once the banks are clear)
        ld (ASIC_PAL+2),hl
        ld (ASIC_BORDER),hl
        ld ix,ASIC_SPR                  ; no sprites; their X: the square's columns
        ld de,8
        ld b,16
1:      xor a
        ld (ix+4),a
        sub b                           ; (-b) & 3: sprite 16 - b's column
        and 3
        rrca
        rrca
        rrca
        add a,CRSX0&255
        ld (ix+0),a
        ld a,CRSX0/256
        adc a,0
        ld (ix+1),a
        add ix,de
        djnz 1B
        ld hl,crspal
        ld de,ASIC_SPRPAL
        ld bc,2*CRSPALN
        ldir
        ld hl,crisr0                    ; the interrupts' code into the RAM
        ld de,CRISR
        ld bc,crisr1-crisr0
        ldir
        ld a,CRPRI1                     ; A's first raster interrupt: past the copy above (AceDL: ends at A's line ~100), before A's
        ld (ASIC_PRI),a                 ; row 22 ends (R4 22 by then); crha1 puts 48 back
        ld hl,crha1
        ld (irqgo),hl
        ld hl,CRZERO
        ld de,CRZERO+1
        ld bc,87
        ld (hl),0
        ldir
        ld hl,CRV
        ld de,CRV+1
        ld bc,CRVN-1
        ld (hl),0
        ldir
        ld hl,0x7FFF                    ; (no square: far below)
        ld (crty),hl
        ld (crnty),hl
        ld a,(ASIC_SPR+4)&255           ; croff's rows: 0 and 1 until a step says (never 0: the X registers)
        ld (crrow),a
        ld (crnrow),a
        ld (crprow),a
        ld hl,crcpl
        ld (crcpn),hl
        ld hl,CRSPA
        ld (crspp),hl
        ld hl,ASIC_SPRRAM
        ld (crspd),hl
        ld a,CRLI0                      ; the tape's cursors: the same start, A's 99 steps later
        ld (crli1),a
        ld (crli2),a
        ld a,CRP0
        ld (crp1),a
        ld (crp2),a
        ld a,99
        ld (crdel),a
        ld a,8
        ld (crclr),a
        call crnext                      ; step 0's (t 0: as above), shown from now
        ld hl,(crnab)
        ld (crmab),hl
        ld sp,STACK
        ei
        call crvolr                      ; the logo's last frame's volumes (b_on 1: its lines would have copied them)
        xor a
        ld (b_on),a                     ; (the tune copies them from now)
        inc a
        ld (m_ext),a                    ; (and crha starts the lists: mstart)

; ---- the main loop: a frame's border (crhc), then the step's line at the top, the tune, the banks' clear (the first 8 frames: steps 0 and 1 draw nothing, the first text is step 2's),
; the step's other lines
crloop:  halt
        ld a,(crfl)                     ; 1: crhc came (2: taken; 0: crhd too, line 274)
        dec a
        jr nz,crloop
        ld a,2
        ld (crfl),a
        ld a,(crstp)
        or a
        call nz,crstep0
        call d2frame
        ld a,(crclr)
        or a
        call nz,crclear
        ld hl,(crcpn)                   ; a piece of the RAM's tables a frame
        ld a,(hl)
        or a
        call nz,crcpy
        ld a,(crclr)                    ; a sprite a frame once the banks are clear
        or a
        jr nz,1F
        ld a,(crspd+1)
        cp (ASIC_SPRRAM+0x1000)/256
        call nz,crspu
1:      ld a,(crstp)
        or a
        call nz,crstep1
        jr crloop

; the step's first: A's line t + 2 black (it showed at line 299 in the step before; 298 now)
crstep0: ld de,(crtt)
        inc de
        inc de
        xor a
        ld hl,CRZERO
        call crput
        ld hl,(crnA)                    ; then the step's rows for crhd (line 274), crha and crab0 (crcls; in crhc they made it 25 us
        ld (crA),hl                     ; longer: this put came later and line 257 showed half of it in konCePCja, tick 14390)
        ld a,(crnB1)
        ld (crB1),a
        ret

; the step's other lines, then t + 1's registers
crstep1: ld hl,(crtt)                      ; B's t + 103 black
        ld de,103
        add hl,de
        ex de,hl
        ld a,0xC0
        ld hl,CRZERO
        call crput
        ld hl,crdel                      ; A's t + 183: the line that left B's top
        ld a,(hl)
        or a
        jr z,1F
        dec (hl)
        jr 3F
1:      ld a,(crli2)
        ld hl,crp2
        ld c,(hl)
        call crender
        jr z,2F
        ld hl,(crtt)
        ld de,183
        add hl,de
        ex de,hl
        xor a
        ld hl,CRBUF
        call crput
2:      ld hl,crli2
        call cradv
3:      ld a,(crli1)                     ; B's t + 98: the new line
        ld hl,crp1
        ld c,(hl)
        call crender
        jr z,4F
5:      ld a,(crfl)                     ; (its place shows black at line 267 of this frame: after crhd, line 274, crfl 0)
        or a
        jr nz,5B
        ld hl,(crtt)
        ld de,98
        add hl,de
        ex de,hl
        ld a,0xC0
        ld hl,CRBUF
        call crput
4:      ld a,(crp1)                     ; the square's top the next step: CRTY0 after the picture's line 0, then a line up a step
        or a
        jr nz,6F
        ld a,(crli1)
        call crlw
        dec hl
        ld a,h
        or l
        jr nz,6F
        ld hl,CRTY0+1
        ld (crnty),hl
6:      ld hl,(crnty)
        dec hl
        ld (crnty),hl
        ld de,CRSQH-1                   ; shown while its lines meet the window's 0 to 282
        add hl,de
        ld de,-(282+CRSQH)
        add hl,de
        ld a,SPR_X2Y1
        jr nc,7F
        xor a
7:      ld (crnmag),a
        ld hl,283                       ; croff's rows: the one on the window's line 283 and the next (rows 0 and 1 if the square
        ld de,(crnty)                   ; is lower, 2 and 3 if row 3 is on it or it is higher)
        or a
        sbc hl,de
        ld a,0
        jr c,8F
        ld a,h
        or a
        ld a,2
        jr nz,8F
        ld a,l
        rrca
        rrca
        rrca
        rrca
        and 15
        cp 3
        jr c,8F
        ld a,2
8:      rrca
        rrca
        rrca
        add a,(ASIC_SPR+4)&255
        ld (crnrow),a
        call crcls
        ld hl,crli1
        call cradv
        ld hl,(crtt)
        inc hl
        ld (crtt),hl
        xor a
        ld (crstp),a
; t's registers (from crtt) for crhc: A's and B's R13 and R12, the SSCR
crnext:  ld hl,(crtt)
        ld a,l
        and 7
        add a,a
        add a,a
        add a,a
        add a,a
        ld (crnss),a
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        call cr88
        srl h                           ; MA: the row's word
        rr l
        ld (crnaa),hl
        ld a,h
        or 0x30                         ; (bank 3)
        ld h,a
        ld (crnab),hl
        ret

; The square's rows for the next step (crnty).  A sprite's Y is the CRTC frame's line (VCC x 8 + RA: AceDL, the CPC wiki; a split
; shows it in each frame): A's Y is the window's line, B's 184 less (A has 184 lines; a Y wraps at 512, so a row on the join shows
; its lower part from B's line 0).  A row is given A's Y in B's border (crhd) where it cannot show in B's lines 106 to 127, else
; in A's line 48 (crha: the window's 91 to 127); B's Y in A's line 150 (crab0) when it ended in A by then or starts in B (its B Y
; is then at A's lines 0 to 114, gone by), on the join (the window's 169 to 183) between A's last line and B's first (crab1); a
; row from 128 to 168 needs no B Y (128 and more never shows in B's 128 lines).  w = the row's window line + 64.
crcls:  ld hl,(crnty)
        ld de,64
        add hl,de
        xor a
        ld (crnA),a
        ld (crnB0),a
        dec a
        ld (crnB1),a
        ld bc,0x0001                    ; B: the row, C: its bit
1:      ld a,h
        or a
        jr nz,3F                        ; (w >= 256: in B)
        ld a,l
        cp 155
        jr c,3F
        cp 192
        jr c,2F
        cp 233
        jr c,4F
        cp 248
        jr nc,3F
        ld a,b
        ld (crnB1),a
        jr 4F
2:      ld a,(crnA)
        or c
        ld (crnA),a
3:      ld a,(crnB0)
        or c
        ld (crnB0),a
4:      ld de,16
        add hl,de
        sla c
        inc b
        bit 2,b
        jr z,1B
        ret

; HL = (88 A) & 2047: row A's place in its ring
cr88:    ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        add hl,de
        add hl,de
        ld a,h
        and 7
        ld h,a
        ret

; 88 bytes from HL to the ring's line DE (A: 0x00 bank 0, A's; 0xC0 bank 3, B's): its plane (DE & 7) at row DE >> 3; past the
; ring's end, on at its start
crput:   ld (crpsrc),hl
        ld b,a
        ld a,e
        and 7
        add a,a
        add a,a
        add a,a
        add a,b
        ld b,a                          ; the plane's first page
        ld a,e
        srl d
        rra
        srl d
        rra
        srl d
        rra
        push bc
        call cr88
        pop bc
        ld a,h
        add a,b
        ld d,a
        ld e,l                          ; DE: the line's start
        ld a,h
        cp 7
        jr nz,1F
        ld a,l
        cp 0x100-87
        jr c,1F
        neg                             ; the bytes to the ring's end
        ld c,a
        ld a,88
        sub c
        push af
        ld b,0
        ld hl,(crpsrc)
        ldir
        ld a,d                          ; (DE: the plane's page + 8)
        sub 8
        ld d,a
        pop af
        ld c,a
        ldir
        ret
1:      ld hl,(crpsrc)
        ld bc,88
        ldir
        ret

; A = text line, C = its line: CRBUF as the Plus shows it, NZ; Z if black (an empty text line or its lines 13 to 19)
crender:
        call crlw
        or h
        ret z
        ld a,h                          ; (1: the picture's line C)
        or a
        jp z,crpicl
        ld a,c
        cp 13
        jr c,1F
        xor a
        ret
1:      push hl                         ; IX: the line's bytes
        pop ix
        ld hl,crpat                     ; its patterns: crpat + 2 crng x line
        ld de,2*crng
        or a
        jr z,2F
        ld b,a
3:      add hl,de
        djnz 3B
2:      ld (crpbase),hl
        ld hl,CRBUF
        xor a
        ld b,88
4:      ld (hl),a
        inc l
        djnz 4B
        ld e,(ix+0)                     ; DE: the byte (in CRBUF), C: the shift
        ld d,CRBUF/256
        ld c,(ix+1)
        inc ix
        inc ix
.ch:    ld a,(ix+0)
        inc ix
        cp 255
        jr z,.end
        or a
        jr z,.adv                       ; (the space)
        push af
        add a,a
        ld hl,(crpbase)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
        inc hl
        ld l,(hl)
        ld h,a                          ; HL: the pattern
        xor a
        ld b,c
        inc b
        jr 6F
5:      srl h
        rr l
        rra
6:      djnz 5B
        ld b,a
        ld a,(de)
        or h
        ld (de),a
        inc e
        ld a,(de)
        or l
        ld (de),a
        inc e
        ld a,(de)
        or b
        ld (de),a
        dec e
        dec e
        pop af
.adv:   add a,crwid&255                 ; the shift + the width: on so many bytes
        ld l,a
        ld h,crwid/256
        ld a,c
        add a,(hl)
        ld c,a
        rra
        rra
        rra
        and 31
        add a,e
        ld e,a
        ld a,c
        and 7
        ld c,a
        jr .ch
.end:   or a                            ; (NZ: 255)
        ret

; A = text line: HL its crlin word, A its low byte
crlw:   ld l,a
        ld h,0
        add hl,hl
        ld de,crlin
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

; the cursor at HL (text line, line) a step on
cradv:   ld a,(hl)
        inc hl
        inc (hl)
        ld c,(hl)
        push hl
        call crlw
        ld b,10
        or h
        jr z,1F
        ld b,20
        ld a,h
        or a
        jr nz,1F
        ld b,CRPH
1:      pop hl
        ld a,c
        cp b
        ret nz
        ld (hl),0
        dec hl
        ld a,(hl)
        inc a
        cp CRNL
        jr c,2F
        xor a
2:      ld (hl),a
        ret

; an eighth of the banks black (32 KB: crclr 8 to 1, ~130 lines a frame), the stack in them a 256-byte piece at a time, the interrupts off meanwhile
crclear: dec a
        ld (crclr),a
        add a,a
        ld l,a
        ld h,0
        ld de,crcltop
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (crpsrc),sp
        ld de,0
        ld c,16
1:      di
        ld sp,hl
        dup 128
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(crpsrc)
        ei
        dec c
        jp nz,1B
        ld a,(crclr)
        or a
        ret nz
        ld hl,0x0FFF                    ; clear: pen 1 white
        ld (ASIC_PAL+2),hl
        ret
crcltop: defw 0x1000,0x2000,0x3000,0x4000,0xD000,0xE000,0xF000,0x0000

; ---- the interrupts' code (in the RAM at CRISR: the tune switches the upper ROM): the ASIC's page stays in
crisr0:
        disp CRISR
; the first A's interrupt (line CRPRI1): PRI 48 again for the frames after, then as crha.  The copy of this code (crtrans, ~6 ms)
; ends past A's line 48: AceDL (as the ASIC) raises no interrupt for a PRI written past its line, so that A kept R4 40 (41 rows,
; its VSYNC at row 31): two frames of 286 and 311 lines, ASiC's OSSC lost its sync (their report, 2026-12-23)
crha1:   ld a,48
        ld (ASIC_PRI),a
; A's line 48: its R4, R6, R7; B's start
crha:    FCRTC 4,22
        FCRTC 6,30
        FCRTC 7,31
        ld hl,(crmab)
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        ld a,(crmag)                    ; no square: no Y to write (the main loop keeps its time: a half-drawn line at 14390)
        or a
        jr nz,2F
        ld hl,crhb                      ; (B's line 48 next, PRI 48 as it is)
        ld (irqgo),hl
        call mstart                     ; the drums' list a frame apart to the line, before the tune's call (the main loop's,
        jp crxit                        ; at line 57 or 68): as the tune would start it, its 311 lines done by the next
2:      ld a,(crA)                      ; A's Y of the rows at the window's 91 to 127 (crcls)
        ld c,a
        ld hl,(crty)
        ld de,16
        dup 4,cy
        rr c
        jr nc,1F
        dup 4,cx
        ld (ASIC_SPR+8*(4*cy+cx)+2),hl
        edup
1:      add hl,de
        edup
        ld a,150
        ld (ASIC_PRI),a
        ld hl,crab0
        ld (irqgo),hl
        call mstart                     ; (as above)
        jp crxit
; A's line 150: B's Y (the window's line - 184) of the rows crcls says, and crab1's row
crab0:  ld a,(crB0)
        ld c,a
        ld hl,(crty)
        ld de,-184
        add hl,de
        push hl
        ld de,16
        dup 4,cy
        rr c
        jr nc,1F
        dup 4,cx
        ld (ASIC_SPR+8*(4*cy+cx)+2),hl
        edup
1:      add hl,de
        edup
        pop hl
        ld de,crabx                     ; crab1's: none, or row r's writes and its Y
        ld a,(crB1)
        cp 4
        jr nc,2F
        add a,a
        ld e,a
        ld d,0
        ex de,hl
        ld bc,crabt
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex de,hl                        ; DE: the row's writes, HL: the Y of row 0 in B
        ld a,(crB1)
        or a
        jr z,4F
        ld bc,16
3:      add hl,bc
        dec a
        jr nz,3B
4:      ld (crby),hl
2:      ld (crabj+1),de
        ld a,182
        ld (ASIC_PRI),a
        ld hl,crab1
        ld (irqgo),hl
        jp crxit
; PRI 182 (entered at line 183's HCC ~20): the row on the join, its 4 writes (5 us apart) between its end on A's last line (183,
; ~HCC 30) and its start on B's first (~HCC 23): from HCC ~43 to B's ~2 (konCePCja, cache/work/chk/crabprobe.py; PRI 181 with a
; wait of 25 put them in line 182 and 183: A's last line lost the row, in both emulators)
crab1:  ld hl,(crby)
        BWAIT1 15
crabj:  jp crabx
crabt:  defw crab0w,crab1w,crab2w,crab3w
crab0w: dup 4,cx
        ld (ASIC_SPR+8*(0+cx)+2),hl
        edup
        jr crabx
crab1w: dup 4,cx
        ld (ASIC_SPR+8*(4+cx)+2),hl
        edup
        jr crabx
crab2w: dup 4,cx
        ld (ASIC_SPR+8*(8+cx)+2),hl
        edup
        jr crabx
crab3w: dup 4,cx
        ld (ASIC_SPR+8*(12+cx)+2),hl
        edup
crabx:  ld a,48
        ld (ASIC_PRI),a
        ld hl,crhb
        ld (irqgo),hl
        jp crxit
; B's line 48: its R4, R6 (its rows 0 to 12), R7 (its VSYNC at row 13, line 272)
crhb:    FCRTC 4,15
        FCRTC 6,13
        FCRTC 7,13
        ld a,70
        ld (ASIC_PRI),a
        ld hl,crhc
        ld (irqgo),hl
        jp crxit
; B's line 70 (line 238: the main loop's tune well before the VSYNC, as the logo's): a new step every two frames from tick CSTEP0 - 2's;
; A's start (latched at its top)
crhc:    ld a,(crph)
        or a
        jr nz,1F
        ld hl,(tick)
        ld de,-(CSTEP0-2)               ; (its frame shown at CSTEP0, as tools/test_credits.py counts)
        add hl,de
        ld a,h
        or l
        jr nz,3F
        ld a,1
1:      xor 3
        ld (crph),a
        cp 2
        jr nz,3F
        ld hl,(crnaa)
        ld (crmaa),hl
        ld hl,(crnab)
        ld (crmab),hl
        ld a,(crnss)
        ld (crssc),a
        ld hl,(crnty)
        ld (crty),hl
        ld a,(crnmag)
        ld (crmag),a
        ld a,(crnrow)
        ld (crprow),a
        ld a,1
        ld (crstp),a
3:      ld hl,(crmaa)
        ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        ld a,96
        ld (ASIC_PRI),a
        ld hl,croff
        ld (irqgo),hl
        ld a,1
        ld (crfl),a
        jp crxit0                       ; (crhc: the main loop's first put is due soon after it, line 257: no time for irmr; the tune runs later)
; B's line 96: the sprites off from the window's line 283 (B's 99): only the two rows that can show there, the one on it first, its 4
; writes (5 us apart) between the square's end on line 282 and its start on 283: they may land from ~62 to ~9 us before that start,
; and land ~35 before it (measured in konCePCja by the late (B's 97, wait 10) and early (B's 96, wait 10) ends; tools/test_credits.py)
croff:  ld a,(crrow)
        ld l,a
        ld h,ASIC_SPR/256
        ld de,8
        xor a
        BWAIT1 40
        dup 8
        ld (hl),a
        add hl,de
        edup
        ld a,106
        ld (ASIC_PRI),a
        ld hl,crhd
        ld (irqgo),hl
        jp crxit
; B's line 106 (the border, line 274: past its last shown line, 271): the soft scroll (taken at each line's start)
crhd:   ld a,(crssc)
        ld (ASIC_SSCR),a
        xor a
        ld (crfl),a
        ld a,(crprow)                   ; croff's rows go with the Y (they show from the next frame)
        ld (crrow),a
        ld a,(crA)                      ; A's Y (the window's line) of the rows crha does not write (crcls)
        ld c,a
        ld hl,(crty)
        ld de,16
        dup 4,cy
        rr c
        jr c,1F
        dup 4,cx
        ld (ASIC_SPR+8*(4*cy+cx)+2),hl
        edup
1:      add hl,de
        edup
        ld a,(crmag)                    ; on again (the square in the window: over its lines 0 to 282, the 3 black ones too)
        dup 16,n
        ld (ASIC_SPR+8*n+4),a
        edup
        ld a,48
        ld (ASIC_PRI),a
        ld hl,crha
        ld (irqgo),hl
crxit:   ld a,(irmr)                     ; (the ASIC's page as the main program had it: out while the tune reads an extra bank)
        ld b,0x7F
        out (c),a
crxit0: pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; the volumes of the frame after (b_src, b_dst, b_page: the tune's with b_on 1)
crvolr:  ld a,(b_page)
        ifdef DLATE                     ; (an extra bank's part, pack.py's late: the logo had it as the RAM's configuration)
        cp 0xC4
        jr c,3F
        ld (ramcfg),a
        ld a,RMR2_P0                    ; (an interrupt meanwhile: the ASIC's page out again after it, music.inc's irmr)
        ld (irmr),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld a,(ramcfg)
        out (c),a
        ld hl,(b_src)
        ld de,(b_dst)
        ld bc,311
1:      ldi
        inc de
        jp pe,1B
        ld a,RMR2_P0_ASIC
        ld (irmr),a
        xor a
        ld (ramcfg),a
        ld bc,0x7FC0
        out (c),c
        ld c,RMR2_P0_ASIC
        out (c),c
        ret
3:      ld c,a                          ; (the logo's bank, if it had one: the RAM's plain configuration again)
        xor a
        ld (ramcfg),a
        ld a,c
        ld bc,0x7FC0
        out (c),c
        endif
        ld b,UROM_PORT/256
        out (c),a
        ld hl,(b_src)
        ld de,(b_dst)
        ld bc,311
1:      ldi
        inc de
        jp pe,1B
        ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        ret
; C = the picture's line: CRBUF from its runs (crpchk: its page, from page 17; crpix: its address), NZ
crpicl: ld hl,crpchk+1
1:      ld b,(hl)
        inc hl
        ld a,c
        cp (hl)
        inc hl
        jr nc,1B
        ld l,c
        ld h,0
        add hl,hl
        ld de,CRPIX
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,b
        ld b,UROM_PORT/256
        out (c),a
        ld hl,CRBUF
        xor a
        ld b,88
2:      ld (hl),a
        inc l
        djnz 2B
        ld l,CRPB0
3:      ld a,(de)                       ; skip << 4 | count, the count's bytes; 0xFF ends
        inc de
        cp 0xFF
        jr z,5F
        ld b,a
        rrca
        rrca
        rrca
        rrca
        and 15
        add a,l
        ld l,a
        ld a,b
        and 15
        jr z,3B
        ld c,a
        ld b,0
        ex de,hl
        ldir
        ex de,hl
        jr 3B
5:      ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        or a
        ret
; a sprite's pixels from the stream ((count - 1) << 3 | pen)
crspu:  ld a,CRSPG
        ld b,UROM_PORT/256
        out (c),a
        ld de,(crspp)
        ld hl,(crspd)
1:      ld a,(de)
        inc de
        ld c,a
        rrca
        rrca
        rrca
        and 31
        inc a
        ld b,a
        ld a,c
        and 7
2:      ld (hl),a
        inc l
        djnz 2B
        ld a,l
        or a
        jr nz,1B
        inc h
        ld (crspd),hl
        ld (crspp),de
        ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        ret
; HL: the copy list's entry (page, source, destination, length): copied, the next one in crcpn
crcpy:  ld a,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (crcpn),hl
        pop hl
        push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ldir
        ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        ret
        ent
crisr1:
        assert CRISR+crisr1-crisr0 <= CRRAM+0x800

        include "crdata.inc"
