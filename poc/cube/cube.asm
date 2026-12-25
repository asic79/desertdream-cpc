; Part 2's fifth scene: the cube that is not filled (cube.py).  The cube always has the same few pixels; what looks like a zoom
; is those moving apart.  So a face is traced in the small cube's own rows and columns, all in bytes (`cuface`), and two
; tables say where a column and a row are on the screen (`cutabs`).  A row of a face is then a piece of one long row of dots,
; copied with a mask at both ends; with the pixels side by side that is a plain fill.
; The positions of the corners, the colours and the distances come from a table, a picture for every second tick.
; Three pens for three faces.  The text needs one more: down to line CUSPLIT pen 3 is the text's, then the third face's;
; the text further down, beside the cube, is hardware sprites, and so is the cursor.
; The code runs at 0x8000, the text is at CUTEXTS, both copied there from a page of their own: the code patches itself.
; Screens: 0x4000 and 0xC000, 72 bytes x 224 lines.  The syncs stay as the scenes before have them (a scaler would lose the
; picture for a second), so the window begins CUTOP lines down: what is fetched above it is the memory's end and hidden, all
; pens are blue there.  The colours change by a list of raster interrupts, made anew each frame (`cufirq`).

CUTEXTS equ 0xB300                      ; behind the drums' lists
CUROWS  equ 0x9000                      ; by buffer: the rows' addresses, low, high (0: not on the screen)
CUSIDE  equ 0x9400                      ; a face's rows: the first column, from 128 on the one behind the last
CUCOL   equ 0x9500                      ; a column's byte, then (a page further each) what its mask keeps at a left, a right end
CUDOTS  equ 0x9800                      ; the long row in pen 1, then 2, 3: a page each
CULINE  equ 0x9B00                      ; the screen's lines, low, high
CUREC   equ 0x9D00                      ; 65536 / n, low, high
CUPIC   equ 0x9F00                      ; the picture's entry: 3 x 4 corners,
cuinks  equ CUPIC+24                    ; three colours,
cuz     equ CUPIC+30                    ; the distance in 1/64,
cubox   equ CUPIC+32                    ; first and last column, first and last row + 1
CUMASK  equ 0xA000                      ; by a place's low byte: what is kept at a left, at a right end; the pixel itself
cuvars  equ 0x9F40
cunew   equ cuvars                      ; 1: a picture is ready:
cuready equ cuvars+2                    ; its colours
cupens  equ cuvars+8                    ; those that are on
cuk     equ cuvars+14                   ; the buffer to draw, 0 or 1
cut     equ cuvars+16                   ; its tick
cushown equ cuvars+18                   ; (tests)
cudone  equ cuvars+20                   ; by buffer: how many letters are in it
cusz    equ cuvars+22                   ; what CUCOL is made for,
curz    equ cuvars+24                   ; by buffer: CUROWS
cuold   equ cuvars+28                   ; by buffer: the cube that is in it: first, last byte, first, last row + 1
cuspr   equ cuvars+36                   ; letters in the sprites
cuevp   equ cuvars+38                   ; the next interrupt's entry in the list
cup3    equ cuvars+40                   ; pen 3 above CUSPLIT
cuy     equ cuvars+42
cux     equ cuvars+43
cuspsav equ cuvars+60
cuwait  equ cuvars+43+16                ; so many lines after CUFRAME the colours change (the register counts to 255 only)
cuevs   equ cuvars+44                   ; (line, routine) x 5
CUFRAME equ 250                         ; the line of the frame's interrupt

cubecode: di
        ld a,P_ASIC
        call rm_set
        call dark
        xor a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld hl,cuvars
        ld de,cuvars+1
        ld bc,79
        ld (hl),a
        ldir
        ld hl,cublack                   ; the tune meanwhile, all black, at the line of the scene before
        ld (irqv),hl
        ld a,P_RAM
        ld (rompage),a
        call rm_set
        ld a,GA_MODE1_LO                ; (the screen at 0xC000 is read too)
        ld (garom),a
        call rm_set
        ei
        ld hl,0x4000
        call wipe16
        ld hl,0xC000
        call wipe16
        ld hl,0x4000                    ; the lines of the buffer at 0x4000
        ld de,CULINE
1:      ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        dec d
        ld a,h
        add a,8
        ld h,a
        bit 7,h
        jr z,2F
        ld bc,0xC000+72
        add hl,bc
2:      inc e
        ld a,e
        cp 224
        jr nz,1B
        ld hl,CUMASK                    ; by the pixel in the byte
10:     ld a,l
        rlca
        rlca
        and 3
        ld b,a
        ld de,0x8877                    ; D = the pixel, E = what is right of it
        inc b
        jr 12F
11:     srl d
        srl e
        res 3,e
        res 7,e
12:     djnz 11B
        ld a,d
        or e
        cpl                             ; left of it
        ld (hl),a
        inc h
        ld (hl),e
        inc h
        ld a,d
        and 0xF0                        ; pen 1
        ld (hl),a
        dec h
        dec h
        inc l
        jr nz,10B
        ld hl,CUREC+1                   ; 65536 / n: 65535, then by taking off
        ld (hl),0xFF
        inc h
        ld (hl),0xFF
        ld c,2
3:      ld hl,0                         ; 16 bits of 1 00000000 00000000 / C
        ld a,1
        ld b,16
4:      add hl,hl
        add a,a
        cp c
        jr c,5F
        sub c
        inc l
5:      djnz 4B
        ld b,CUREC/256
        ld a,l
        ld (bc),a
        inc b
        ld a,h
        ld (bc),a
        inc c
        bit 7,c
        jr z,3B
        di
        ld a,P_ASIC
        call rm_set
        ld hl,CUTINK                    ; the sprites' pen 1
        ld (ASIC_PAL+34),hl
        ld hl,ASIC_SPRRAM
        ld de,ASIC_SPRRAM+1
        ld bc,12*256-1
        ld (hl),0
        ldir
        ld hl,0x4C00                    ; the cursor
        ld b,0
6:      ld a,l                          ; 8 x 8 of it
        and 0x88
        ld a,1
        jr z,7F
        xor a
7:      ld (hl),a
        inc l
        djnz 6B
        ld hl,cuplaces                  ; the letters' sprites, empty yet
        ld de,ASIC_SPR
        ld a,12
8:      ld bc,4
        ldir
        ld c,a
        ld a,SPR_X2Y1
        ld (de),a
        ld a,c
        inc de
        inc de
        inc de
        inc de
        dec a
        jr nz,8B
        ld a,P_RAM
        call rm_set
        ld bc,0xBC01                    ; 36 x 31, the first 3 rows hidden
        out (c),c
        ld bc,0xBD00+36
        out (c),c
        ld bc,0xBC06
        out (c),c
        ld bc,0xBD00+28+CUTOP/8
        out (c),c
        ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00+256-CUTOP/8*36
        out (c),c
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD33                    ; 0xC000 shows, the first picture goes to 0x4000
        out (c),c
        ei
        ld hl,tick                      ; from that line to CUFRAME, not twice in a frame
        ld a,(hl)
9:      cp (hl)
        jr z,9B
        ld b,14
8:      ld c,0
7:      dec c
        jr nz,7B
        djnz 8B
        di
        ld a,P_ASIC
        call rm_set
        ld a,CUFRAME
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        ld hl,cufirq
        ld (irqv),hl
        ei

; ---- a picture
culoop: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,cuback
        rrca
        jp c,cuaway
        call cucur
        ld hl,(tick)                    ; seen three frames from now
        ld de,3
        add hl,de
        res 0,l
        ld de,(cut)
        or a
        sbc hl,de
        jr z,culoop                     ; that one is drawn
        add hl,de
        ld (cut),hl
        ld de,CUFLASH
        or a
        sbc hl,de
        jr nc,cuflash
        ld de,CUFLASH-CUBEGIN
        add hl,de
        jr nc,culoop                    ; not yet
        srl h
        rr l
        ld d,h                          ; x 36
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        ld de,CUAT
        add hl,de
        di
        ld a,(uppage)
        push af
        ld a,CUPG
        ld b,UROM_PORT/256
        out (c),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ld de,CUPIC
        ld bc,36
        ldir
        ld a,(garom)
        ld b,0x7F
        out (c),a
        pop af
        ld b,UROM_PORT/256
        out (c),a
        ei
1:      ld a,(cunew)                    ; the last one is on the screen: the other buffer is free
        or a
        jr nz,1B
        call cuwipe
        call cuclean
        call cutabs
        call cudraw
        call cutype
        ld hl,(cut)
        ld (cushown),hl
        ld hl,cuinks
        ld de,cuready
        ld bc,6
        ldir
        ld hl,cuk
        ld a,(hl)
        xor 1
        ld (hl),a
        ld a,1
        ld (cunew),a
        jp culoop

cuflash: ld hl,(tick)                   ; the interrupt does it: all white, then down to black
        ld de,CUFLASH+2
        or a
        sbc hl,de
        jr c,cuflash
        ld hl,0x4000                    ; nobody sees it: the buffers empty for the next scene
        call wipe16
        ld hl,0xC000
        call wipe16
1:      ld hl,(tick)
        ld de,CUEND
        or a
        sbc hl,de
        jr c,1B
        call curest
        jp dots
cuaway: call curest
        jp boleave
cuback: call boquiet
        call curest
        ld a,3
        call tosect
        jp zooms

curest: ld bc,0xBC0D
        out (c),c
        ld bc,0xBD00
        out (c),c
        ret

wipe16: ld d,h
        ld e,l
        inc e
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ret

; the old cube out of the buffer (cuk): words pushed, from each row's right end; an interrupt waits for a third of a row at most.  While
; the bar's edges are on the screen they may not wait: bytes then
cuwipe: ld a,(cuk)
        add a,a
        ld c,a
        add a,a
        ld l,a
        ld h,0
        ld de,cuold
        add hl,de
        ld a,CUROWS/256                 ; its rows' addresses
        add a,c
        ld d,a
        ld a,(hl)                       ; from this byte, even
        and 0xFE
        ld c,a
        ld (cw_x+1),a
        inc hl
        ld a,(hl)
        inc hl
        or 1
        inc a
        ld (cw_y+1),a                   ; up to this one
        sub c
        ld c,a                          ; so many: the last ones of the chain
        ld e,(hl)
        inc hl
        ld a,(hl)
        sub e
        ret z
        ld ixl,a
        ld a,72
        sub c
        ld c,a
        ld hl,(cut)
        push de
        ld de,-(CUOPEN+6)
        add hl,de
        pop de
        ld b,0
        jp nc,cw_slow
        ld h,b
        ld l,c
        srl l
        ld a,l                          ; (what lies between the thirds)
        cp 12
        ld bc,cuchain2
        jr c,1F
        ld bc,cuchain3-12
        cp 24
        jr c,1F
        ld bc,cuchain4-24
1:      add hl,bc
        ld (cw_k+1),hl
        ld (cw_sp+1),sp
        ld bc,0
cw_fast: ld a,(de)
        ld l,a
        inc d
        ld a,(de)
        dec d
        inc e
        or a
        jr z,cw_off2
        ld h,a
cw_y:   ld a,0
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        di
        ld sp,hl
cw_k:   jp 0
cuchain2: dup 12
        push bc
        edup
        ld (cuspsav),sp
        ld sp,(cw_sp+1)
        ei
        nop
        di
        ld sp,(cuspsav)
cuchain3: dup 12
        push bc
        edup
        ld (cuspsav),sp
        ld sp,(cw_sp+1)
        ei
        nop
        di
        ld sp,(cuspsav)
cuchain4: dup 12
        push bc
        edup
cw_sp:  ld sp,0
        ei
cw_off2: dec ixl
        jp nz,cw_fast
        ret
cw_slow: ld h,b
        ld l,c
        add hl,hl
        ld bc,cuchain
        add hl,bc
        ld (cw_j+1),hl
        ld b,0
cw_row: ld a,(de)
        ld l,a
        inc d
        ld a,(de)
        dec d
        inc e
        or a
        jp z,cw_off
        ld h,a
cw_x:   ld a,0
        add a,l
        ld l,a
        jr nc,cw_j
        inc h
cw_j:   jp 0
cuchain: dup 72
        ld (hl),b
        inc hl
        edup
cw_off: dec ixl
        jp nz,cw_row
        ret

; where the columns and the rows are.  A column's place counts in 1/256 of a byte, a row's in 1/256 of a line
cutabs: ld hl,(cuz)
        ld de,(cusz)
        or a
        sbc hl,de
        jp z,curows
        add hl,de
        ld (cusz),hl
        ld (cc_s+1),hl
        ld hl,CUDOTS
        ld b,72
        xor a
1:      ld (hl),a
        inc l
        djnz 1B
        ld de,(cusz)                    ; to the right from the middle
        ld hl,CUCX*64+32
        ld c,64
        call cucols
        jr 3F
2:      ld h,CUCOL/256                  ; beyond the edge
        ld l,c
        ld (hl),71
        inc h
        ld (hl),0xFF
        inc h
        ld (hl),0
        inc c
3:      bit 7,c
        jr z,2B
        ld hl,0                         ; to the left
        or a
        ld de,(cusz)
        sbc hl,de
        ld (cc_s+1),hl
        ex de,hl
        ld hl,CUCX*64+32
        add hl,de
        ld a,0x0D                       ; DEC C
        ld (cc_c),a
        ld c,63
        call cucols
        ld a,0x0C                       ; INC C
        ld (cc_c),a
        jr 5F
4:      ld h,CUCOL/256
        ld l,c
        ld (hl),0
        inc h
        ld (hl),0
        inc h
        ld (hl),0xFF
        dec c
5:      bit 7,c
        jr z,4B
        ld hl,CUDOTS                    ; the same in pen 2, in pen 3
        ld de,CUDOTS+256
        ld b,72
6:      ld a,(hl)
        ld c,a
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc d
        or c
        ld (de),a
        dec d
        inc e
        inc l
        djnz 6B
curows: ld a,(cuk)
        add a,a
        ld c,a
        ld b,0
        ld hl,curz
        add hl,bc
        ld de,(cuz)
        ld a,e
        cp (hl)
        jr nz,1F
        inc hl
        ld a,d
        cp (hl)
        ret z
        dec hl
1:      ld (hl),e
        inc hl
        ld (hl),d
        ld a,c
        rrca                            ; 0 or 1 -> bit 7 of the addresses
        rrca
        and 0x80
        ld (cr_b+1),a
        ld a,c
        add a,CUROWS/256
        ld b,a
        ld h,a                          ; rows that are not on the screen: high 0
        inc h
        ld l,0
        xor a
2:      ld (hl),a
        inc l
        jp p,2B
        ex de,hl                        ; a step: distance x 4, beyond 255 lines none
        add hl,hl
        add hl,hl
        ld a,(cuz+1)
        cp 0x40
        jr c,3F
        ld hl,0xFFFF
3:      ld (cr_s+1),hl
        push hl
        ld hl,CUCY*256+128
        ld c,64
        call currow
        pop de
        ld a,0x0D                       ; DEC C
        ld (cr_c),a
        ld hl,CUCY*256+128
        or a
        sbc hl,de
        ex de,hl                        ; (HL = the step)
        push af
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ld (cr_s+1),hl
        pop af
        ex de,hl
        ld c,63
        ld a,0x38                       ; JR C: upwards a step that does carry is a good one
        call nc,currup
        ld a,0x0C
        ld (cr_c),a
        ret
currup: ld a,0x30                       ; JR NC
        ld (cr_j),a
        call currow
        ld a,0x38
        ld (cr_j),a
        ret
; HL = a line x 256, C = its row, B = the rows' page
currow: ld e,h
        ld d,CULINE/256
        ld a,(de)
        ld (bc),a
        inc b
        inc d
        ld a,(de)
cr_b:   or 0
        ld (bc),a
        dec b
cr_s:   ld de,0
        add hl,de
cr_j:   jr c,1F                         ; or NC
        ld a,h
        cp 223
        ret nc
cr_c:   inc c                           ; or DEC C
        jp p,currow
1:      ret
; HL = a byte x 256, C = its column: there it is, and a dot in the long row
cucols: ld a,h
        cp 72
        ret nc
        ld b,CUCOL/256
        ld (bc),a
        inc b
        ld e,l
        ld d,CUMASK/256
        ld a,(de)
        ld (bc),a
        inc b
        inc d
        ld a,(de)
        ld (bc),a
        inc d
        ld a,(de)
        ld d,h
        ld e,l
        ld l,h
        ld h,CUDOTS/256
        or (hl)
        ld (hl),a
        ex de,hl
cc_s:   ld de,0
        add hl,de
cc_c:   inc c                           ; or DEC C
        jp p,cucols
        ret

; the faces into the buffer (cuk)
cudraw: ld a,(cuk)                      ; what will be there
        add a,a
        ld c,a
        add a,CUROWS/256
        ld (cd_rows+1),a
        ld a,c
        add a,a
        ld e,a
        ld d,0
        ld hl,cuold
        add hl,de
        ex de,hl
        ld hl,cubox
        ld b,CUCOL/256
        ld c,(hl)
        inc hl
        ld a,(bc)
        ld (de),a
        inc de
        ld c,(hl)
        inc hl
        ld a,(bc)
        ld (de),a
        inc de
        ldi
        ldi
        ld a,CUDOTS/256
        ld (cd_pen+1),a
        ld hl,CUPIC
        call cuface
        ld hl,cd_pen+1
        inc (hl)
        ld hl,CUPIC+8
        call cuface
        ld hl,cd_pen+1
        inc (hl)
        ld hl,CUPIC+16

; HL = four corners, clockwise
cuface: ld a,(hl)
        or a
        ret z                           ; (there is no such face)
        ld de,cucorn
        ld bc,8
        ldir
        ld hl,cucorn                    ; the first one again
        ldi
        ldi
        ld hl,cucorn
        ld ix,0xFF00                    ; IXH = the first row, IXL = the last + 1
        ld b,4
1:      push bc
        ld c,(hl)                       ; from C, B to E, D
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        dec hl
        push hl
        ld a,b
        cp ixh
        jr nc,2F
        ld ixh,a
2:      cp ixl
        jr c,3F
        ld ixl,a
3:      call cuedge
        pop hl
        pop bc
        djnz 1B
        ld a,ixl                        ; (IXL = the row from here on, IXH = how many)
        sub ixh
        ret z
        ld c,ixh
        ld ixh,a
        ld ixl,c
cd_row: ; ---- a row
cd_rows: ld h,0
        ld a,ixl
        ld l,a
        ld e,(hl)
        inc h
        ld a,(hl)
        or a
        jp z,cd_next                    ; not on the screen
        ld d,a
        ld h,CUSIDE/256
        ld b,(hl)                       ; the first column
        set 7,l
        ld l,(hl)                       ; the one behind the last
        ld a,b
        cp l
        jp nc,cd_next
        dec l
        ld c,l
        ld h,CUCOL/256
        ld l,b
        ld a,(hl)                       ; its byte
        ld l,c
        sub (hl)                        ; less the last one's
        add a,a                         ; two bytes of code each
        ld (cd_j+1),a
        inc h
        inc h
        ld c,(hl)                       ; the mask at the right end
        dec h
        ld l,b
        ld b,c
        ld c,(hl)                       ; at the left end
        dec h
        ld l,(hl)                       ; HL = in the long row, DE = on the screen
cd_pen: ld h,0
        ld a,l
        add a,e
        ld e,a
        adc a,d
        sub e
        ld d,a
        ld a,(cd_j+1)
        or a
        jr z,cd_one
        ld a,(de)
        xor (hl)
        and c
        xor (hl)
        ld (de),a
        inc l
        inc de
        ld c,0xFF                       ; (B stays as it is)
cd_j:   jp cdchain
cd_one: ld a,b                          ; both ends in a byte
        or c
        ld c,a
        ld a,(de)
        xor (hl)
        and c
        xor (hl)
        ld (de),a
        jp cd_next
        ds (0x172-($&255))&255          ; so that the code behind the LDIs begins at 254 of a page
cdchain equ $&0xFF00
        dup 70
        ldi
        edup
        assert ($&255) == 254
        ld a,(de)
        xor (hl)
        and b
        xor (hl)
        ld (de),a
cd_next: inc ixl
        dec ixh
        jp nz,cd_row
        ret

; an edge, from C, B to E, D: into the left or the right side
cuedge: ld a,d
        cp b
        ret z
        ld h,0x80                       ; downwards: the right one
        jr nc,1F
        ld h,0
        ld a,c                          ; always from the upper end
        ld c,e
        ld e,a
        ld a,b
        ld b,d
        ld d,a
1:      ld a,d
        sub b
        ld l,a                          ; so many rows
        ld iyl,a
        ld a,h
        add a,b
        ld (ce_to+1),a
        ld h,CUREC/256
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a                          ; 65536 / rows
        ld a,e
        sub c
        push af
        jr nc,2F
        neg
2:      ld b,c                          ; B = where it begins
        ex de,hl
        ld hl,0                         ; A x DE / 256: from the top bit down, HL and C
        ld c,a
        ld a,b
        ld (ce_u+1),a
        ld a,c
        ld bc,0x0800                    ; A:HL would be 24 bits: shift right instead
3:      rra                             ; from the low bit up: HL = (HL + bit x DE) / 2
        jr nc,4F
        add hl,de
4:      rr h
        rr l
        djnz 3B
        ex de,hl
        pop af
        jr nc,5F
        xor a                           ; to the left
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
5:
ce_u:   ld h,0
        ld l,128
ce_to:  ld bc,CUSIDE
6:      ld a,h
        ld (bc),a
        add hl,de
        inc c
        dec iyl
        jp nz,6B
        ret

; the text has had its time: out of the buffer (cuk) with it, once
cuclean: ld hl,(cut)
        ld de,-CUOFF
        add hl,de
        ret nc
        ld a,(cuk)
        ld e,a
        ld d,0
        ld hl,cudone
        add hl,de
        ld a,(hl)
        or a
        ret z
        ld (hl),d
        ld a,e
        rrca
        ld c,a
        ld hl,CULINE
1:      push hl
        ld e,(hl)
        inc h
        ld a,(hl)
        or c
        ld d,a
        ld h,d
        ld l,e
        inc e
        ld (hl),0
        push bc
        ld bc,23
        ldir
        pop bc
        pop hl
        inc l
        ld a,l
        cp CUSPLIT
        jr nz,1B
        ret

; the letters that are not there yet; with the dots all over them, all again
cutype: ld a,(cuk)
        ld e,a
        ld d,0
        ld hl,cudone
        add hl,de
        push hl
        ld de,(cut)
        ld hl,-CUSPREAD
        add hl,de
        jr c,cuagain
        call cumany                     ; C = the letters that should be there
        pop hl
        ld b,(hl)
        ld (hl),c
        ld a,c
        sub b
        ret z
        ret c
        ld c,b
        ld b,a
2:      push bc
        ld a,c
        call cuplace
        jr nc,3F
        call cuglyph
3:      pop bc
        inc c
        djnz 2B
        ret
cuagain: ld hl,-CUOFF
        add hl,de
        pop hl
        ret c                           ; gone for good
        ld (hl),CULEN
        ld a,(cuk)
        rrca
        ld c,a
        ld hl,cupaint
1:      ld a,(hl)
        or a
        ret z
        or c
        ld d,a
        inc hl
        ld b,(hl)
        inc hl
2:      ld e,(hl)
        inc hl
        ld a,(de)
        or (hl)
        ld (de),a
        inc hl
        djnz 2B
        jr 1B

; DE = a tick -> C = the letters there are by then
cumany: ld hl,-CUTYPE
        add hl,de
        ld c,0
        ret nc
        srl h
        rr l
        ld c,l
        ld a,h
        or a
        jr nz,1F
        ld a,l
        cp CULEN+1
        ret c
1:      ld c,CULEN
        ret

; A = the number of a letter -> its column and row in (cux), (cuy), HL = its 8 bytes, carry; no carry: nothing to see
cuplace: ld hl,0                        ; H = the row, L = the column
        ld de,cutext
        ld b,a
        or a
        jr z,2F
1:      ld a,(de)
        inc de
        inc l
        cp 254
        jr nz,3F
        inc h
        ld l,0
3:      djnz 1B
2:      ld (cuy),hl
        ld a,(de)
        cp 254
        ret nc
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,cufont
        add hl,de
        scf
        ret

; HL = a letter: into the buffer, if it is one of the upper rows
cuglyph: ld a,(cuy+1)
        cp CUSPLIT/8
        ret nc
        push hl
        ld l,a                          ; 72 bytes a row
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
        ld a,(cuy)
        add a,a
        add a,CUTX/4
        ld e,a
        ld a,(cuk)
        rrca
        or 0x40
        ld d,a
        add hl,de
        ex de,hl
        pop hl
        ld b,7
1:      ld a,(hl)
        and 0xF0
        ld c,a
        rrca
        rrca
        rrca
        rrca
        or c
        ld c,a
        ld a,(de)
        or c
        ld (de),a
        inc de
        ld a,(hl)
        and 0x0F
        ld c,a
        rlca
        rlca
        rlca
        rlca
        or c
        ld c,a
        ld a,(de)
        or c
        ld (de),a
        dec de
        ld a,d
        add a,8
        ld d,a
        inc hl
        djnz 1B
        ret

; the lower rows' letters into the sprites, the cursor to its place
cucur:  ld de,(tick)
        ld hl,-CUOFF
        add hl,de
        jp c,cugone
        ld hl,-CUTYPE
        add hl,de
        ret nc
        call cumany
        ld a,(cuspr)
        cp c
        jr z,cublink
        jr nc,cublink
        ld b,a
        inc a
        ld (cuspr),a
        ld a,b
        call cuplace
        jr nc,1F
        call cuspix
1:      ld a,(cuspr)
        call cuplace                    ; the cursor: where the next one goes
        ld hl,(cuy)                     ; L = the column, H = the row
        ld a,(cuspr)
        cp CULEN
        jr nz,2F
        ld hl,11*256
2:      ld a,h
        add a,a
        add a,a
        add a,a
        add a,CUTOP
        ld (cucy_+1),a
        ld h,0
        add hl,hl                       ; 8 pixels, 16 of the sprites'
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,CUTX*2
        add hl,de
        di
        ld a,P_ASIC
        call rm_set
        ld (ASIC_SPR+12*8),hl
cucy_:  ld hl,0
        ld (ASIC_SPR+12*8+2),hl
        ld a,SPR_X2Y1
        ld (ASIC_SPR+12*8+4),a
        ld a,P_RAM
        call rm_set
        ei
        jr cucur
cublink: ld a,c                         ; all is said: it goes on and off
        cp CULEN
        ret c
        ld a,e
        rlca
        rlca
        rlca
        and 1
        ld e,SPR_X2Y1
        jr z,1F
        ld e,0
1:      di
        ld a,P_ASIC
        call rm_set
        ld a,e
        ld (ASIC_SPR+12*8+4),a
2:      ld a,P_RAM
        call rm_set
        ei
        ret
cugone: di
        ld a,P_ASIC
        call rm_set
        ld hl,ASIC_SPR+4
        ld de,8
        ld b,13
3:      ld (hl),d
        add hl,de
        djnz 3B
        jr 2B

; HL = a letter of the rows from CUSPLIT on: into its sprite
cuspix: ld a,(cuy+1)
        sub CUSPLIT/8
        ret c
        ld d,0x40
        cp 2                            ; six sprites for two rows
        jr c,1F
        ld d,0x46
        sub 2
1:      rrca                            ; the lower one: 8 lines further down
        ld e,a
        ld a,(cuy)
        srl a
        jr nc,2F
        set 3,e
2:      add a,d
        ld d,a
        di
        ld a,P_ASIC
        call rm_set
        ld b,8
3:      ld c,(hl)
        inc hl
        push bc
        ld b,8
4:      xor a
        rl c
        rla
        ld (de),a
        inc e
        djnz 4B
        ld a,e
        add a,8
        ld e,a
        pop bc
        djnz 3B
        ld a,P_RAM
        call rm_set
        ei
        ret

cuplaces:
        dup 6,n_
        defw (CUTX+16*n_)*2, CUTOP+CUSPLIT
        edup
        dup 6,n_
        defw (CUTX+16*n_)*2, CUTOP+CUSPLIT+16
        edup

; ---- interrupts.  The frame's, below the picture
cublack: push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        jp cutune
cufirq: push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,cuwait
        ld a,(hl)
        ld (hl),0
        or a
        jr z,8F
9:      ld b,14
        djnz $
        nop
        nop
        nop
        dec a
        jr nz,9B
        ld b,6
        djnz $
8:      ld de,(tick)
        ld hl,-(CUFLASH-1)              ; the flash
        add hl,de
        jp c,cuwhite
        ld hl,CUOPEN-2                  ; the next frame: how far is the bar?
        or a
        sbc hl,de
        jr nc,1F
        ld hl,0
1:      add hl,hl
        ld c,l                          ; C = so many lines up and down
        ld a,h
        or a
        jr nz,2F
        ld a,c
        cp CUTOP+CUCY-3
        jr c,3F
2:      ld hl,0                         ; nothing yet: all black
        ld (ASIC_PAL+32),hl
        call cuall
        ld hl,cuevs
        jr cuhang
3:      ld hl,CUBLUE                    ; blue up to the window, whatever is there
        ld (ASIC_PAL+32),hl
        call cuall
        ld hl,CUTINK                    ; pen 3 is the text's up there, as long as there is one
        ld (cup3),hl
        ld (ASIC_PAL+6),hl              ; (there is none of it in what is hidden)
        ld hl,-(CUOFF+4)
        add hl,de
        jr nc,4F
        ld hl,CUBLUE
        ld (ASIC_PAL+6),hl
4:      ld hl,cuevs                     ; ---- what happens further down
        ld a,c
        or a
        jr nz,5F
        ld a,CUTOP-3                    ; no bar (a line early: `cuwipe` may delay it, and that line is empty)
        ld de,cuupper
        call cuput
        ld a,CUTOP+CUSPLIT-2
        ld de,culower
        call cuput
        jr cuhang
5:      ld a,CUTOP+CUCY                 ; the bar from line B
        sub c
        ld b,a
        cp CUTOP+4
        jr c,6F
        ld a,CUTOP-3
        ld de,cuupper
        call cuput
        ld a,b
        cp CUTOP+CUSPLIT+4
        jr c,6F
        ld a,CUTOP+CUSPLIT-2
        ld de,culower
        call cuput
6:      ld a,b
        sub 2
        ld de,cubar
        call cuput
        ld a,CUTOP+CUCY                 ; to line A
        add a,c
        cp CUFRAME+2
        jr nc,7F                        ; the frame's interrupt makes it blue
        sub 2
        ld de,cubare
        call cuput
        jr cuhang
7:      sub CUFRAME+1
        ld (cuwait),a
cuhang: ld a,CUFRAME
        ld de,cufirq
        call cuput
        ld hl,cuevs
        call cunext
        ld a,(cunew)
        or a
        jr z,2F
        ld hl,cuready
        ld de,cupens
        ld bc,6
        ldir
        xor a
        ld (cunew),a
        ld a,(cuk)                      ; the buffer to draw next: the other one is seen
        or a
        ld bc,0xBC0C
        out (c),c
        ld bc,0xBD33
        jr z,1F
        ld c,0x13
1:      out (c),c
2:      ld de,(tick)                    ; no text any more: pen 3 is the third face's up there too
        ld hl,-(CUOFF+4)
        add hl,de
        jr nc,cutune
        ld hl,(cupens+4)
        ld (cup3),hl
cutune: call tune
        ld a,(tick)
        rrca
        call c,pad
cuout:  ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
; HL = the frames since the one before the first white one
cuwhite: ld a,15
        sub l
        jr nc,1F
        xor a
1:      ld l,a
        rlca
        rlca
        rlca
        rlca
        or l
        ld d,l
        ld e,a
        ld hl,ASIC_PAL
        ld b,4
2:      ld (hl),e
        inc l
        ld (hl),d
        inc l
        djnz 2B
        ld (ASIC_PAL+32),de
        ld hl,cuevs
        ld a,23                         ; from now on where nobody sees the step
        ld (cuwait),a
        jp cuhang

cuall:  ld (ASIC_PAL),hl
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+4),hl
        ld (ASIC_PAL+6),hl
        ret
cuput:  ld (hl),a
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ret
; HL = the next entry of the list
cunext: ld a,(hl)
        inc hl
        ld (ASIC_PRI),a
        ld a,(hl)
        inc hl
        ld (irqv),a
        ld a,(hl)
        inc hl
        ld (irqv+1),a
        ld (cuevp),hl
        ret

; the line before the window: its colours
cuupper: push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,(cup3)
        ld de,(cupens)
        ld bc,(cupens+2)
        ld (ASIC_PAL+6),hl
        ld (ASIC_PAL+2),de
        ld (ASIC_PAL+4),bc
cuevend: ld hl,(cuevp)
        call cunext
        jp cuout
; the line before CUSPLIT: pen 3 is the third face's from now on
culower: push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,(cupens+4)
        ld b,CUW2
        djnz $
        ld (ASIC_PAL+6),hl
        jr cuevend
; the line before the bar: black
cubar:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,0
        ld b,CUW3
        djnz $
        ld (ASIC_PAL+32),hl
        call cuall
        jr cuevend
; the line before its end: all colours
cubare: push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        ld hl,CUBLUE
        ld de,(cupens)
        ld bc,(cupens+2)
        ld (ASIC_PAL+32),hl
        ld (ASIC_PAL),hl
        ld (ASIC_PAL+2),de
        ld (ASIC_PAL+4),bc
        ld hl,(cupens+4)
        ld (ASIC_PAL+6),hl
        jr cuevend
CUW2    equ 1                           ; so that the writes fall into the line's blanking
CUW3    equ 3

cucorn: ds 10
        assert $ <= VARS
