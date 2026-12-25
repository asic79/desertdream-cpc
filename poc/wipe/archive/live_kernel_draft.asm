; ARCHIVED, UNFINISHED (2026-12-16): the live-drawing kernel, stopped mid-way (the edge bytes at its end are not written yet,
; and the last lines are wrong: a PUSH while SP is in the screen).  Kept in case the raster version fails (README.md).
; Disk 2: the light blue wipe after the bars (wipe.py, gen.py), drawn live: each shown picture into the screen not shown, over the
; picture drawn there before, line by line: only the columns between the old span and the new.
; The kernel (wkcode) runs from RAM at WK (it keeps its state in its own operands); its tables and the pictures are in the
; cart's upper ROM page (the caller's: wtab.inc, wpics.inc), page-aligned tables first.
;
; A line: the new span's columns b (left) and c (right) from the edges (x16: column << 8 | pixel << 6), the old ones d, e from
; the screen's old table (0xFF: none).  Columns between are filled two at a time by PUSH (a chain, entered so many pushes from
; its end: one column more at the left when odd, always a column that is right or written after); the edge columns last.
;   old none:   band b+1..c-1
;   new none:   background d..e
;   b < d: band b+1..min(d, c-1)        b > d: background d..min(b-1, e)
;   c > e: band max(e, b+1)..c-1        c < e: background max(c+1, d)..e
;   then the edges: b's (left edge) and c's (right edge), one byte both when b = c
; The interrupts are off while SP is in the screen, on between two lines.

WK      equ 0x9800                      ; the RAM code: 0x9800 to 0x9FFF (bank 2, free during the wipe)
WOLDA   equ 0x9000                      ; screen A's old spans: 0x9000 the left columns (0xFF: none), 0x9100 the right
WOLDB   equ 0x9200                      ; screen B's
WCH     equ 46                          ; pushes in a chain: 92 columns

; ---- the RAM code (copied to WK)
wkcode:
        disp WK
; the chains: WCH pushes, then back to the caller (IY).  Page-aligned (WK is).
wchd:   dup WCH                         ; band: DE = 0xF0F0
        push de
        edup
        jp (iy)
        ds 0x40-$+wchd
wchb:   dup WCH                         ; the background: BC
        push bc
        edup
        jp (iy)
        ds 0x80-$+wchd

; wdraw: HL = the picture's record (ROM), A = its screen (0 A, 1 B).  From the caller's SP; interrupts on.
wdraw:  ld (wsp+1),sp
        ld (wrec+1),hl
        or a
        ld a,WOLDA>>8
        ld e,wtrA0>>8
        jr z,1F
        ld a,WOLDB>>8
        ld e,wtrB0>>8
1:      ld (wol1+1),a
        ld (wol2+1),a
        ld (wol3+1),a
        inc a
        ld (wor1+1),a
        ld (wor2+1),a
        ld (wor3+1),a
        ld a,e
        ld (wra0+1),a
        inc a
        ld (wra1+1),a
wrec:   ld hl,0
        ld a,(hl)                       ; the first line
        ld (ws0+1),a
        inc hl
        ld a,(hl)                       ; the lines
        ld (wn+1),a
        inc hl
        ld a,(hl)                       ; the lines drawn (0: 256)
        ld (wlim+1),a
        inc hl
        ld e,(hl)                       ; the first line's edges
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (wptr+1),hl                  ; the segments
        push bc
        push de
        exx
        pop hl                          ; HL' = left x16, DE' = right
        pop de
        exx
        xor a
        ld (wpairs+1),a                 ; no bits yet: a segment first
        ld (wsegr+1),a
        ld (ws+1),a                     ; line 0
        inc a
        ld (wfirst+1),a
        ld de,0xF0F0

; ---- a line: s
wline:  di
ws:     ld l,0
        ld h,wtbg>>8                    ; its strip's background, both bytes
        ld a,(hl)
        ld b,a
        ld c,a
        ld (wbgb+1),a
        inc h                           ; (wtsel) the edges' select
        ld a,(hl)
        ld (wsel1+1),a
        ld (wsel2+1),a
        ld (wsel3+1),a
wra0:   ld h,0                          ; its address + 1 (the chains' end: + column + 1)
        ld a,(hl)
        inc a
        ld (wrow+1),a
wra1:   ld h,0
        ld a,(hl)
        jr nz,1F
        inc a
1:      ld (wrow+2),a
        ld a,l
ws0:    sub 0                           ; s - s0
        jp c,wempty
wn:     cp 0
        jp nc,wempty
; ---- a line of the band: its edges (the first as the record has them, the others stepped)
wfirst: ld a,0
        or a
        jr z,wstep
        xor a
        ld (wfirst+1),a
        jp wcols
wstep:  exx
wpairs: ld a,0                          ; bit pairs left in the byte
        or a
        jr nz,2F
wsegr:  ld a,0                          ; the segment's lines left
        or a
        jr nz,1F
wptr:   ld hl,0                         ; a segment: its lines, qL, qL + 64, qR, qR + 64
        ld a,(hl)
        inc hl
        ld (wsegr+1),a
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (wqL+1),bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (wqL1+1),bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (wqR+1),bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (wqR1+1),bc
        ld (wptr+1),hl
        ld a,(wsegr+1)
1:      ld hl,(wptr+1)                  ; the next byte of bits
        ld c,(hl)
        inc hl
        ld (wptr+1),hl
        ld hl,wbits+1
        ld (hl),c
        cp 4                            ; its pairs: the segment's lines left, 4 at most
        jr c,3F
        ld a,4
3:      ld hl,(wcur+1)                  ; (HL' back)
        jr 4F
2:      ld (wcur+1),hl
        ld hl,(wcur+1)
4:      dec a
        ld (wpairs+1),a
        ld a,(wsegr+1)
        dec a
        ld (wsegr+1),a
        jr nz,5F
        xor a
        ld (wpairs+1),a                 ; the segment's last line: its byte's other bits are padding
5:
wbits:  ld a,0
        add a,a
wqL:    ld bc,0
        jr nc,1F
wqL1:   ld bc,0
1:      add hl,bc
        add a,a
wqR:    ld bc,0
        jr nc,2F
wqR1:   ld bc,0
2:      ex de,hl
        add hl,bc
        ex de,hl
        ld (wbits+1),a
        ld (wcur+1),hl
        exx
        ld a,(wbgb+1)                   ; BC again: the background
        ld b,a
        ld c,a
; ---- the columns: b, c new; d, e old
wcols:  exx
        ld a,h
        ld (wb1+1),a                    ; (b and c into the code below)
        ld ixh,a
        ld a,d
        ld ixl,a
        exx
        ld a,(ws+1)
        ld l,a
wol1:   ld h,0
        ld a,(hl)                       ; d
        ld (hl),ixh
        cp 0xFF
        jp z,wnone
        ld (wd1+1),a
        ld (wd2+1),a
        ld (wd3+1),a
        ld (wd4+1),a
wor1:   ld h,0
        ld a,(hl)                       ; e
        ld (hl),ixl
        ld (we1+1),a
        ld (we2+1),a
        ld (we3+1),a
        ld (we4+1),a
; the left
        ld a,ixh                        ; b
wd1:    cp 0
        jr z,wright
        jr c,wlgrow
        dec a                           ; b > d: background d..min(b - 1, e)
we1:    cp 0
        jr c,1F
        ld a,(we1+1)
1:
wd2:    ld l,0
        ld iy,wright
        jp wfbg
wlgrow: ld a,ixl                        ; b < d: band b + 1..min(d, c - 1)
        dec a
wd3:    cp 0
        jr c,1F
        ld a,(wd3+1)
1:      ld l,ixh
        inc l
        ld iy,wright
        jp wfband
; the right
wright: ld a,ixl                        ; c
we2:    cp 0
        jr z,wedges
        jr c,wrshr
        ld a,ixh                        ; c > e: band max(e, b + 1)..c - 1
        inc a
we3:    cp 0
        jr nc,1F
        ld a,(we3+1)
1:      ld l,a
        ld a,ixl
        dec a
        ld iy,wedges
        jp wfband
wrshr:  ld a,ixl                        ; c < e: background max(c + 1, d)..e
        inc a
wd4:    cp 0
        jr nc,1F
        ld a,(wd4+1)
1:      ld l,a
we4:    ld a,0
        ld iy,wedges
        jp wfbg
; the edges
wedges: ld hl,(wrow+1)                  ; the line's address + 1
        dec hl
        exx
        ld a,l                          ; the left's pixel << 6
        ld b,e                          ; the right's
        exx
wsel1:  or 0
        ld c,a                          ; (C: the left's index; B is the background, put back after)
        ld a,ixh
        cp ixl
        jr z,wboth
        add a,l                         ; the left's column
        ld l,a
        jr nc,1F
        inc h
1:      ld a,c
        push hl                         ; (no: SP is in the screen) - see below
