; The rainbow cube (poc/rainbow, README.md; the model port.py, the tables and generated code rgen.py): each picture worked out
; (rcomp) into a buffer of spans, and the pixels that change from the last picture's spans into a list (rdiff); then the list
; played into the sprites (rwrite) while the beam is off them: below the grid, from the frame before the picture's; the pens'
; colours by the raster interrupts (rkern.inc).
; Needs: RRAM (page-aligned, 0x500 bytes), the list's RAM below RLTOP (RLSIZE + RLGUARD bytes), the tables at RTAB (rtab.inc)
; readable, the ASIC page at 0x4000 whenever this runs.
;
; RAM: two buffers of spans, A and B, 0x200 bytes each: slot 1's left and right columns (64 rows each) at +0x00 and +0x40,
; slot 2's at +0x80 and +0xC0, slot 3's at +0x100 and +0x140 (a span [L, R), empty if L >= R).  rbuf: the new (1: B).

        ifndef RWEL                     ; (the cube's RAM: two span buffers, each a page and half the next; the variables)
RSPA    equ RRAM
RSPB    equ RRAM+0x200
RV      equ RRAM+0x400
RLTOP   equ RRAM+0x9C0
        endif
RLGUARD equ 0x40                        ; (the list is the stack while it is made and played: the interrupts' pushes go below)
RLSIZE  equ 0x320                       ; (port.py's pictures: at most 194 entries, 4 bytes each, and 4 bands' ends)
rtick   equ RV+0                        ; the frame's tick (rbot: from line RBLINE, the next frame's)
rbeam   equ RV+2                        ; the rows the beam has shown this frame (rq q: 3q + 3; rqtop 0; rbot 0xC0: below the grid)
rspsv   equ RV+3                        ; (the handlers' SP)
rp1     equ RV+5                        ; the handlers' colour pointers: slot s's next row
rp2     equ RV+7
rp3     equ RV+9
rc1     equ RV+11                       ; the shown picture's colours (row 0)
rc2     equ RV+13
rc3     equ RV+15
rn1     equ RV+17                       ; the next picture's, from the tick rnewt
rn2     equ RV+19
rn3     equ RV+21
rnewt   equ RV+23
rnextm  equ RV+25                       ; the next picture's m, and the shown one's (from rnewt)
rshowm  equ RV+27
rjump   equ RV+29                       ; jp: the next raster handler
rm      equ RV+32                       ; the picture being made
rang    equ RV+34                       ; its angles: 3 indices into S8 (0 to 1023)
rz      equ RV+40                       ; its distance
rd      equ RV+42                       ; a corner's
rsc     equ RV+44                       ; sin, cos of the three angles (+ 128)
rax     equ RV+50                       ; the axes: ax0 ax1 ax2 ay0 ay1 ay2 az0 az1 az2 (words, 127 = 1)
rpt     equ RV+68                       ; the corners: x, y (words, half pixels from the centre)
rvis    equ RV+100                      ; the faces drawn (1)
rzvt    equ RV+167                      ; the picture's face test bound
rlsp    equ RV+170                      ; the list's next entry (rdiff: its start; rwrite: the next band's)
rssp    equ RV+172                      ; (the stack while the list is the SP)
rwk     equ RV+174                      ; the band (16k)
rpr     equ RV+106                      ; (a product, 3 bytes)
rbuf    equ RV+109
rrng    equ RV+110                      ; each buffer's slots' rows [top, bottom): A's 3, B's 3
rstamp  equ RV+122                      ; the picture's stamp (the edges' cache)
rw0     equ RV+124                      ; its rows [rw0, rw1)
rw1     equ RV+125
rrow    equ RV+126                      ; the row's sprite address: line offset, sprite (word)
rpen    equ RV+129
rsg     equ RV+130
ri      equ RV+131                      ; m - RM0 (word)
rshp    equ RV+133                      ; SHD's 3 bytes (word)
rsl     equ RV+135                      ; the slot (0 to 2)
rfc     equ RV+136                      ; its face (0xFF: none)
rpg     equ RV+137                      ; its new arrays: page, left's offset
roff    equ RV+138
rtop    equ RV+139                      ; its rows
rbot_   equ RV+140
rfp     equ RV+141                      ; FEDGE's entry (word)
rnn1    equ RV+143                      ; the made picture's colours (to rn1 to rn3)
rnn2    equ RV+145
rnn3    equ RV+147
rtgt    equ RV+149                      ; the tick the made picture shows from
rxa     equ RV+151                      ; an edge: its ends, the upper first (words)
rya     equ RV+153
rxb     equ RV+155
ryb     equ RV+157
rmm     equ RV+159                      ; its slope (3 bytes, 8.8)
rcnt    equ RV+162
redge   equ RV+176                      ; the edges' cache, 12 x 8: stamp, j0, j1, a0 (word), m (word)

; ---- the raster interrupt (IM 2: every slot of the table): to the handler in force
        ifndef RWEL                     ; (in welcome.asm: RAM stubs, rstub and rqret, map the cube's page in and back out)
rint:   push af
        jp rjump
rqend:  pop af
        ei
        ret
        else
rqend   equ rqret
        endif

        include "rkern.inc"

; ---- rmul: A = (a * b) >> 7 for B = a + 128, C = b + 128 (a, b -127 to 127): quarter squares
rmul:   ld a,b
        sub c
        ld l,a
        ld a,(QL>>8)+1
        sbc a,0
        ld h,a
        ld e,(hl)
        inc h
        inc h
        ld d,(hl)
        ld a,b
        add a,c
        ld l,a
        ld a,QL>>8
        adc a,0
        ld h,a
        ld a,(hl)
        inc h
        inc h
        ld h,(hl)
        ld l,a
        or a
        sbc hl,de
        add hl,hl
        ld a,h
        ret

; ---- rdz: DE = DZ(HL) (HL -256 to 255)
rdz:    ld a,h
        add a,(DZL>>8)+1
        ld h,a
        ld e,(hl)
        inc h
        inc h
        ld d,(hl)
        ret

; ---- rproj: HL = 2 K v / d toward zero (HL = v, -255 to 255; DE = d, d > |2 K v| >> 8, d < 32768)
rproj:  xor a
        bit 7,h
        jr z,1F
        sub l
        ld l,a
        ld a,1
1:      ld (rsg),a
        ld h,PK2>>8
        ld b,(hl)
        dec h
        ld c,(hl)
        dec h
        ld a,(hl)
        ld h,b
        ld l,c
        ld b,8
2:      add a,a
        adc hl,hl
        sbc hl,de
        jr nc,3F
        add hl,de
        djnz 2B
        jr 4F
3:      inc a
        djnz 2B
4:      ld l,a
        ld h,0
        ld a,(rsg)
        or a
        ret z
        xor a
        sub l
        ld l,a
        sbc a,a
        ld h,a
        ret

        macro RVIS off,f                ; (DE = T)
        ld hl,(rax+off)
        ld b,h
        ld c,l
        or a
        sbc hl,de                       ; n - T
        ld a,h
        rlca
        and 1
        xor 1
        ld (rvis+f),a
        xor a                           ; -n - T
        ld h,a
        ld l,a
        sbc hl,bc
        or a
        sbc hl,de
        ld a,h
        rlca
        and 1
        xor 1
        ld (rvis+f+1),a
        endm

; ---- rcomp: picture rm (angles rang) into the new buffer; its colours to rnn1 to rnn3
        macro RMUL x,y                  ; A = (x * y) >> 7 (bytes + 128)
        ld a,(x)
        ld b,a
        ld a,(y)
        ld c,a
        call rmul
        endm
        macro SXHL                      ; HL = A (signed)
        ld l,a
        rla
        sbc a,a
        ld h,a
        endm
        macro SXDE
        ld e,a
        rla
        sbc a,a
        ld d,a
        endm
RS0     equ rsc
RC0     equ rsc+1
RS1     equ rsc+2
RC1     equ rsc+3
RS2     equ rsc+4
RC2     equ rsc+5
RT1     equ rpr                         ; s0 s1 and c0 s1 (+ 128)
RT2     equ rpr+1

rcomp:  ld a,(rbuf)
        xor 1
        ld (rbuf),a
        ld hl,rstamp
        inc (hl)
        jr nz,1F                        ; (a byte: at 256 pictures back to 1, every entry's stamp cleared; else an edge last
        inc (hl)                        ; cached 256 pictures before, or never (0), passed as this picture's: picture 224,
        ld hl,redge                     ; tick 4642, came out empty, ASiC saw it, 2026-12-20)
        ld b,12
        xor a
2:      ld (hl),a
        ld de,8
        add hl,de
        djnz 2B
1:
        ld hl,(rm)
        ld de,-RM0
        add hl,de
        ld (ri),hl
        ld d,h
        ld e,l
        add hl,hl
        push hl
        add hl,de
        ld de,SHD
        add hl,de
        ld (rshp),hl
        pop hl
        push hl
        ld de,ZVT
        add hl,de
        ld a,(hl)
        ld (rzvt),a
        pop hl
        ld de,ZTAB
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (rz),de
        ld ix,rang                      ; the sines
        ld iy,rsc
        ld b,3
1:      ld l,(ix+0)
        ld a,(ix+1)
        add a,S8>>8
        ld h,a
        ld a,(hl)
        ld (iy+0),a
        ld a,h
        sub (S8>>8)-1
        and 3
        add a,S8>>8
        ld h,a
        ld a,(hl)
        ld (iy+1),a
        inc ix
        inc ix
        inc iy
        inc iy
        djnz 1B
        RMUL RS0,RS1                    ; the axes (port.axes)
        xor 0x80
        ld (RT1),a
        RMUL RC0,RS1
        xor 0x80
        ld (RT2),a
        RMUL RC1,RC2                    ; ax
        SXHL
        ld (rax+0),hl
        RMUL RC1,RS2
        neg
        SXHL
        ld (rax+2),hl
        ld a,(RS1)
        ld b,a
        ld a,128                        ; -s1: -127 to 128 (a word: 128 when s1 = -128)
        sub b
        ld l,a
        sbc a,a
        ld h,a
        ld (rax+4),hl
        RMUL RC0,RS2                    ; ay
        SXHL
        push hl
        RMUL RT1,RC2
        SXDE
        pop hl
        or a
        sbc hl,de
        ld (rax+6),hl
        RMUL RC0,RC2
        SXHL
        push hl
        RMUL RT1,RS2
        SXDE
        pop hl
        add hl,de
        ld (rax+8),hl
        RMUL RS0,RC1
        neg
        SXHL
        ld (rax+10),hl
        RMUL RT2,RC2                    ; az
        SXHL
        push hl
        RMUL RS0,RS2
        SXDE
        pop hl
        add hl,de
        ld (rax+12),hl
        RMUL RS0,RC2
        SXHL
        push hl
        RMUL RT2,RS2
        SXDE
        pop hl
        or a
        sbc hl,de
        ld (rax+14),hl
        RMUL RC0,RC1
        SXHL
        ld (rax+16),hl

        include "rcorn.inc"             ; the corners

        ld a,(rzvt)                     ; the faces drawn (port.visible): slot s's pair on axis 2 - s's depth n (a word,
        ld e,a                          ; -128 to 128), face 2s if n >= T, face 2s + 1 if -n >= T
        ld d,0
        RVIS 16,0
        RVIS 10,2
        RVIS 4,4

        xor a                           ; the slots
rcs:    ld (rsl),a
        add a,a
        ld e,a
        ld d,0
        ld hl,rvis
        add hl,de
        ld a,(hl)
        or a
        ld a,e
        jr nz,1F
        inc hl
        ld a,(hl)
        or a
        ld a,0xFF
        jr z,1F
        ld a,e
        inc a
1:      ld (rfc),a
        ld hl,(rshp)                    ; its colours: RAMPC + 128 x the face's shade (none: 0)
        ld a,(rsl)
        add a,l
        ld l,a
        jr nc,2F
        inc h
2:      ld b,(hl)
        ld a,(rfc)
        cp 0xFF
        jr nz,3F
        ld b,0
3:      rra
        ld a,b
        jr nc,4F
        rrca
        rrca
        rrca
        rrca
4:      and 15
        rra                             ; H = RAMPC's page + shade / 2, L = 128 x (shade & 1)
        ld h,a
        ld a,0
        rra
        ld l,a
        ld a,h
        add a,RAMPC>>8
        ld h,a
        ld a,(rsl)
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,rnn1
        add hl,de
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        call rslot
        ifdef RHOOK                     ; (welcome.asm: the stars' step between the slots, ~5 ms apart)
        call RHOOK
        endif
        ld a,(rsl)
        inc a
        cp 3
        jr c,rcs
        ld hl,rrng                      ; the list's rows: all slots' of both buffers
        ld bc,0x0640
        ld e,0
1:      ld a,(hl)
        inc hl
        cp (hl)
        jr nc,2F
        cp c
        jr nc,3F
        ld c,a
3:      ld a,(hl)
        cp e
        jr c,2F
        ld e,a
2:      inc hl
        djnz 1B
        ld a,c
        ld (rw0),a
        ld a,e
        ld (rw1),a
        jp rdiff

; ---- rslot: slot rsl's face rfc into the new buffer's arrays; the rows it leaves emptied; its rows to rrng
rslot:  ld a,(rbuf)                     ; its arrays: page, left's offset
        add a,a
        add a,RSPA>>8
        ld b,a
        ld a,(rsl)
        ld c,0
        cp 1
        jr nz,1F
        ld c,0x80
1:      cp 2
        jr nz,2F
        inc b
2:      ld a,b
        ld (rpg),a
        ld a,c
        ld (roff),a
        ld a,64
        ld (rtop),a
        xor a
        ld (rbot_),a
        ld a,(rfc)
        cp 0xFF
        jp z,rsempty
        ld l,a                          ; its edges: FEDGE + 12 f
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        ld de,FEDGE
        add hl,de
        ld (rfp),hl
        ld b,4
rse:    push bc
        ld hl,(rfp)
        ld a,(hl)                       ; the edge
        inc hl
        ld c,(hl)                       ; its corners in the face's order
        inc hl
        ld b,(hl)
        inc hl
        ld (rfp),hl
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,redge
        add hl,de
        push hl
        pop ix
        ld a,(rstamp)
        cp (ix+0)
        jr z,1F
        push bc
        call redgec
        pop bc
1:      ld a,(ix+1)
        cp (ix+2)
        jp nc,rsnext
        ld l,b                          ; the right side if it goes down (y of the second > the first's), else the left
        ld h,0
        add hl,hl
        add hl,hl
        ld de,rpt+2
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        push de
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        ld de,rpt+2
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        or a
        sbc hl,de                       ; y(second) - y(first)
        ld a,(roff)
        jp m,2F
        jr z,2F
        add a,0x40
2:      add a,(ix+1)                    ; DE -> the array's row j0
        ld e,a
        ld a,(rpg)
        ld d,a
        ld a,(rtop)                     ; the rows
        cp (ix+1)
        jr c,3F
        ld a,(ix+1)
        ld (rtop),a
3:      ld a,(rbot_)
        cp (ix+2)
        jr nc,4F
        ld a,(ix+2)
        ld (rbot_),a
4:      ld a,(ix+2)
        sub (ix+1)
        ld l,(ix+3)
        ld h,(ix+4)
        ld c,(ix+5)
        ld b,(ix+6)
        bit 0,(ix+7)                    ; inside the grid all along: no clipping, straight-line code
        jr z,8F
        neg
        add a,64
        add a,a
        add a,a
        ld iyl,a
        ld iyh,rstepu>>8
        call rjpiy
        jp rsnext
8:      exx
        ld b,a
        exx
5:      ld a,h                          ; a row: its column, 0 to 64
        or a
        jp m,6F
        cp 65
        jr c,7F
        ld a,64
        jr 7F
6:      xor a
7:      ld (de),a
        inc e
        add hl,bc
        exx
        dec b
        exx
        jr nz,5B
rsnext: pop bc
        dec b
        jp nz,rse
        ld a,(rtop)
        ld b,a
        ld a,(rbot_)
        cp b
        jr z,rsempty
        jr nc,rsfill
rsempty:xor a
        ld (rtop),a
        ld (rbot_),a
rsfill: ld a,(rbuf)                     ; the rows of this buffer's last use that this picture leaves: emptied
        ld b,a
        add a,a
        add a,b
        ld b,a
        ld a,(rsl)
        add a,b
        add a,a
        ld e,a
        ld d,0
        ld hl,rrng
        add hl,de
        push hl
        ld a,(hl)                       ; [old top, min(old bottom, top))
        inc hl
        ld b,(hl)
        ld c,a
        ld a,(rtop)
        ld d,a
        ld a,(rbot_)
        ld e,a
        cp d
        jr nz,1F
        ld d,64                         ; (none now: all the old rows)
        ld e,64
1:      ld a,b
        cp d
        jr c,2F
        ld a,d
2:      call rclr                       ; C to A
        ld a,e                          ; [max(old top, bottom), old bottom)
        cp c
        jr nc,3F
        ld a,c
3:      ld c,a
        ld a,b
        call rclr
        pop hl
        ld a,(rtop)
        ld (hl),a
        inc hl
        ld a,(rbot_)
        ld (hl),a
        ret
; rows [C, A) of the slot's arrays emptied (keeps B, D, E)
rclr:   cp c
        ret c
        ret z
        sub c
        push bc
        ld b,a
        ld a,(rpg)
        ld h,a
        ld a,(roff)
        add a,c
        ld l,a
1:      ld (hl),0
        set 6,l
        ld (hl),0
        res 6,l
        inc l
        djnz 1B
        pop bc
        ret

; ---- redgec: the edge from corner C to corner B into the cache entry at IX (port.edge, rows clipped to 0 to 64)
redgec: ld a,(rstamp)
        ld (ix+0),a
        ld a,b
        push af
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        ld de,rpt
        add hl,de
        ld de,rxa
        ldi
        ldi
        ldi
        ldi
        pop af
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,rpt
        add hl,de
        ld de,rxb
        ldi
        ldi
        ldi
        ldi
        ld hl,(rya)                     ; the upper end first
        ld de,(ryb)
        or a
        sbc hl,de
        jp z,reempty
        jp m,1F
        ld hl,(rxa)
        ld de,(rxb)
        ld (rxb),hl
        ld (rxa),de
        ld hl,(rya)
        ld de,(ryb)
        ld (ryb),hl
        ld (rya),de
1:      ld hl,(rya)                     ; j0 = (ya + 129) >> 2, t = 3 - ((ya + 129) & 3)
        ld de,129
        add hl,de
        ld a,l
        and 3
        ld (rcnt),a
        sra h
        rr l
        sra h
        rr l
        ld (ix+1),l
        ld hl,(ryb)
        add hl,de
        sra h
        rr l
        sra h
        rr l
        ld a,l                          ; j1: empty if <= 0, or j0 >= 64, or j0 >= j1
        or a
        jp z,reempty
        jp m,reempty
        cp 65
        jr c,2F
        ld a,64
2:      ld (ix+2),a
        ld a,(ix+1)
        cp 64
        jr c,3F
        bit 7,a
        jp z,reempty
3:      ld a,(ix+1)                     ; (signed j0 < j1)
        ld b,a
        ld a,(ix+2)
        sub b
        jp z,reempty
        jp m,reempty
        ld hl,(rxb)                     ; dx, dy
        ld de,(rxa)
        or a
        sbc hl,de
        push hl
        ld hl,(ryb)
        ld de,(rya)
        or a
        sbc hl,de
        ld b,h
        ld c,l
        pop hl
        ld a,c                          ; m = floor(dx 256 / dy)
        dec a
        or b
        jr nz,4F
        ld a,h                          ; dy 1: dx 256
        ld (rmm+2),a
        ld a,l
        ld (rmm+1),a
        xor a
        ld (rmm),a
        jp 7F
4:      ld a,h
        ld (rsg),a
        bit 7,h
        jr z,5F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
5:      ld h,l                          ; |dx| 256 / dy: an edge's |dx| and dy are below 256 (port.py's pictures: 174, 170),
        ld l,0                          ; so 16 steps on A, unrolled
        xor a
        rept 16
        add hl,hl
        rla
        jr c,$+5                        ; (past 255: more than dy)
        cp c
        jr c,$+4
        sub c
        inc l
        endr
        ex de,hl                        ; DE = the quotient, HL = the rest
        ld l,a
        ld h,0
        ld a,(rsg)
        bit 7,a
        jr nz,6F
        ld (rmm),de
        xor a
        ld (rmm+2),a
        jr 7F
6:      ld a,h                          ; -(q + (rest != 0))
        or l
        jr z,61F
        inc de
61:     xor a
        sub e
        ld (rmm),a
        ld a,0
        sbc a,d
        ld (rmm+1),a
        sbc a,a
        ld (rmm+2),a
7:      ld hl,(rxa)                     ; S = xa 256 + 33279 + t m: C:B:L (high, middle, low)
        ld a,l
        add a,0x81
        ld b,a
        ld a,h
        adc a,0
        ld c,a
        ld l,0xFF
        ld a,(rcnt)                     ; t = 3 - ((ya + 129) & 3)
        xor 3
        jr z,9F
        ld e,a
8:      ld a,(rmm)
        add a,l
        ld l,a
        ld a,(rmm+1)
        adc a,b
        ld b,a
        ld a,(rmm+2)
        adc a,c
        ld c,a
        dec e
        jr nz,8B
9:      sra c                           ; a0 = S >> 2
        rr b
        rr l
        sra c
        rr b
        rr l
        ld h,b
        ld a,(ix+1)                     ; j0 -1: one row on
        bit 7,a
        jr z,10F
        ld de,(rmm)
        add hl,de
        ld (ix+1),0
10:     ld (ix+3),l
        ld (ix+4),h
        ld a,(rmm)
        ld (ix+5),a
        ld a,(rmm+1)
        ld (ix+6),a
        ld (ix+7),0                     ; both ends' x in -126 to 126: every row's column in 0 to 63
        ld hl,(rxa)
        call 11F
        ret nc
        ld hl,(rxb)
        call 11F
        ret nc
        ld (ix+7),1
        ret
11:     ld de,126                       ; (carry if HL + 126 < 253)
        add hl,de
        ld de,253
        or a
        sbc hl,de
        ret
reempty:xor a
        ld (ix+1),a
        ld (ix+2),a
        ret

rjpiy:  jp (iy)

; ---- the list's entries, pushed (the SP is the list while rdiff makes it, downward; rwrite pops them): a run's piece in one
; sprite, 4 bytes: its first pixel's address (popped into DE), its entry into rxfill, 2 (16 - n) for n pixels (C), the pen (B)
        macro RADDR sr                  ; HL: column sr's pixel of the row at rrow: rrow + 256 (sr >> 4) + (sr & 15)
        ld hl,(rrow)
        ld a,sr
        and 15
        or l
        ld l,a
        ld a,sr
        rrca
        rrca
        rrca
        rrca
        and 15
        add a,h
        ld h,a
        endm
        macro RPEN zp                   ; H: the pen (0, or rpen's)
        if zp
        ld h,0
        else
        ld a,(rpen)
        ld h,a
        endif
        endm
        macro EMIT sr,tr,zp             ; the run [sr, tr) (sr < tr; sr changed; keeps the others but A, HL)
81:     ld a,tr
        dec a
        xor sr
        and 0xF0
        jr z,82F
        RPEN zp                         ; (it crosses a sprite's edge: the piece to it, n = 16 - (sr & 15))
        ld a,sr
        and 15
        add a,a
        ld l,a
        push hl
        RADDR sr
        push hl
        ld a,sr
        or 15
        inc a
        ld sr,a
        jr 81B
82:     RPEN zp
        ld a,sr
        sub tr
        add a,16
        add a,a
        ld l,a
        push hl
        RADDR sr
        push hl
        endm

; ---- the writer's row.  A row's spans touch end to end (the model's check), so each slot paints only what it gains
; (new \ old), and only the old union outside the new is cleared: a pixel one slot leaves inside the new union another
; gains.  The new union (IYL, IYH) is kept per row in the buffer's spare half page (+0x180 left, +0x1C0 right) for the
; next picture.  (An empty span is any L >= R; the gains and the clears are disjoint, so their order is free.)
        macro RWSLOT nb,ob,pg,offl,pens
        ld a,ixl                        ; (the row)
        or offl
        ld l,a
        ld h,(nb+pg)
        ld b,(hl)                       ; new [B, C)
        set 6,l
        ld c,(hl)
        ld a,b
        cp c
        jp nc,9F                        ; (empty: nothing gained)
        ld h,(ob+pg)
        ld e,(hl)                       ; old [D, E)
        res 6,l
        ld d,(hl)
        cp iyl                          ; the new union: IYL, IYH
        jr nc,1F
        ld iyl,a
1:      ld a,c
        cp iyh
        jr c,2F
        ld iyh,a
2:      ld a,d                          ; an empty old: all of it gained
        cp e
        jr c,3F
        ld d,c
        ld e,c
3:      ld a,d
        cp b
        jr nz,4F
        ld a,e
        cp c
        jp z,9F
4:      ld a,ixl
        add a,pens&255
        ld l,a
        ld h,pens>>8
        ld a,(hl)
        ld (rpen),a
        ld a,c                          ; D = min(C, D): the gain [B, D)
        cp d
        jr nc,5F
        ld d,a
5:      ld a,b                          ; E = max(B, E): the gain [E, C)
        cp e
        jr c,6F
        ld e,a
6:      ld a,b
        cp d
        jr nc,7F
        EMIT b,d,0
7:      ld a,e
        cp c
        jr nc,9F
        EMIT e,c,0
9:
        endm

        macro RWUNION nb,ob
        ld a,ixl
        or 0x80
        ld l,a
        ld h,(nb+1)
        ld a,iyl
        ld b,a
        ld (hl),a
        set 6,l
        ld a,iyh
        ld c,a
        ld (hl),a
        ld h,(ob+1)
        ld e,(hl)                       ; the old union [D, E)
        res 6,l
        ld d,(hl)
        ld a,d
        cp e
        jp nc,9F
        ld a,b                          ; the new empty: all of it cleared
        cp c
        jr c,1F
        EMIT d,e,1
        jp 9F
1:      ld a,e                          ; B = min(E, B): the clear [D, B)
        cp b
        jr nc,2F
        ld b,a
2:      ld a,d                          ; C = max(D, C): the clear [C, E)
        cp c
        jr c,3F
        ld c,a
3:      ld a,d
        cp b
        jr nc,4F
        EMIT d,b,1
4:      ld a,c
        cp e
        jr nc,9F
        EMIT c,e,1
9:
        endm

        macro RWROW nb,ob
        ld iy,0x0040                    ; (the union: none yet)
        RWSLOT nb,ob,0,0x00,PENS
        RWSLOT nb,ob,0,0x80,PENS+64
        RWSLOT nb,ob,1,0x00,PENS+128
        RWUNION nb,ob
        endm

        macro RDIFF nb,ob               ; bands 3 to 0 (pushed: played 0 to 3), each: its end, its rows [max(rw0, 16k),
        ld a,48                         ; min(rw1, 16k + 16))
        ld (rwk),a
71:     ld hl,RXEND&255
        push hl
        push hl
        ld a,(rwk)
        ld c,a
        ld a,(rw0)
        cp c
        jr nc,72F
        ld a,c
72:     ld ixl,a
        ld a,c
        add a,16
        ld b,a
        ld a,(rw1)
        cp b
        jr c,73F
        ld a,b
73:     ld ixh,a
74:     ld a,ixl
        cp ixh
        jp nc,76F
        ld b,a                          ; the row's sprites: 0x40 + 4 (j >> 4), line offset 16 (j & 15)
        and 15
        rlca
        rlca
        rlca
        rlca
        ld l,a
        ld a,b
        and 0x30
        rrca
        rrca
        add a,0x40
        ld h,a
        ld (rrow),hl
        RWROW nb,ob
        inc ixl
        ifdef RHOOK                     ; (welcome.asm: the stars' step every 8 rows; it keeps IX)
        ld a,ixl
        and 7
        jr nz,75F
        ld (rlsp),sp
        ld sp,(rssp)
        call RHOOK
        ld sp,(rlsp)
75:
        endif
        jp 74B
76:     ld a,(rwk)
        sub 16
        ld (rwk),a
        jp nc,71B
        ld (rlsp),sp
        ld sp,(rssp)
        ret
        endm

; ---- rdiff: the list of the pixels that change, old buffer's spans to the new's, rows [rw0, rw1)
rdiff:  ld (rssp),sp
        ld sp,RLTOP
        ld a,(rbuf)
        or a
        jp nz,rdB
        RDIFF (RSPA>>8),(RSPB>>8)
rdB:    RDIFF (RSPB>>8),(RSPA>>8)

; ---- rwrite: the list played into the sprites from the new picture's tick (rbot, line RBLINE of the frame before), band by
; band (band k: sprites 4k to 4k + 3, rows 16k to 16k + 15, lines 64 + 32k to 95 + 32k), each while the beam is off it: a sprite
; loses its pixels on screen while the CPU writes it (GX4000 HW-155).  Below the grid (rbot's 0xC0, to rqtop: the list's whole
; time, ~4 ms, fits), else a band above the beam, or past it (late: the band shows the old shape a frame).  While a band plays,
; its entries are the stack.
rwrite: xor a
        ld (rwk),a
1:      ld a,(rwk)
        ld c,a
        add a,16
        ld b,a
        ld hl,(rtick)
        ld de,(rnewt)
        or a
        sbc hl,de
        jp m,4F                         ; (the old picture's frame: wait)
        ld a,(rbeam)
        cp b                            ; below the grid, or past the band (late)
        jr nc,5F
        add a,16                        ; or a band above it
        cp c
        jr c,5F
4:      ifdef RHOOK                     ; (welcome.asm: the stars' step while waiting)
        call RHOOK
        endif
        jr 1B
5:      ld (rssp),sp
        ld sp,(rlsp)
        ld h,rxfill>>8
        jp rxnext
rwband: ld (rlsp),sp                    ; (RXEND: the band's end)
        ld sp,(rssp)
        ld a,(rwk)
        add a,16
        ld (rwk),a
        cp 64
        jr c,1B
        ret

; ---- the stepping's straight-line code (rslot): 64 rows, entered at row 64 - n (HL the column 8.8, BC the slope, DE the array)
        align 256
rstepu: dup 64
        ld a,h
        ld (de),a
        inc e
        add hl,bc
        edup
        ret

; ---- the list's player: an entry's n pixels of pen A from DE, entered at 2 (16 - n), then the next entry
        align 256
rxfill: dup 16
        ld (de),a
        inc e
        edup
rxnext: pop de                          ; an entry: DE the first pixel, C the entry here, B the pen (H: this page)
        pop bc
        ld l,c
        ld a,b
        jp (hl)
RXEND:  jp rwband
