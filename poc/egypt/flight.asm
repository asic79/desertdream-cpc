; The flight over the pyramids, all of it live: the eye's place and angle from the path's table
; (flight.py), three pyramids and their shadows turned, put into perspective, cut and filled.
; A cart page of its own that runs at 0x0000, as poc/intro/ship.asm does, whose polygons these are
; (faces.inc, polyfast.inc); the page after it fills the RAM once, the pages after that are the
; texts that stand over a moving picture.
; 0x100: one picture, into the buffer (buf), for the tick (f_tick) -> (drew), (horizon), (spread).
; RAM: 0x8000-0x8BFF line tables and corners (polyfast.inc), 0x8C00 SL, 0x9000 polygons cut,
; 0x9200 variables, 0x9400 the filler.  1/8 metre; angles as sine and cosine, 1.15.
        define NOSINES
        define BELOW                    ; polygons may reach below the window
        include "plus.inc"
        include "flysym.inc"            ; what it uses of page 0
        ifdef ENDING
        ifndef UNI
        define ENDONLY
        endif
        endif
        ifdef UNI                       ; the melon's and the ending's in one page (single cart): their data (unidata.py), which
        define MELON                    ; one at a run time: (f_end), 1 the ending's (its setup page sets it)
        include "unidata.inc"
KEY     equ 0x0800                      ; (the melon's; the ending's 0)
        else
        ifdef ENDING                    ; the last part's (poc/ending): as the melon's, the ship is the door
        define MELON
        include "enddata.inc"
KEY     equ 0
        else
        ifdef MELON                     ; the melon's views: another path, and a ship (melon.py)
        include "melondata.inc"
KEY     equ 0x0800                      ; (no entry of the other page's)
        else
        include "flightdata.inc"
KEY     equ 0
        endif
        endif
        endif
SC      equ 0x8800                      ; the corners on the screen (ship.asm): flag, line, x
RAW     equ 0x8900                      ; y, x, z as seen
SL      equ 0x8C00                      ; y line, x 1/8 pixel, both whole words
PL      equ 0x9000
VARS    equ 0x9200
FILL    equ 0x9400
CUTAT   equ 6*NCORN
        org 0x0000
        incbin "block1_0.bin",0,frame   ; the interrupt's head and tail, as in page 0
        ds 0x100-$
        call place
        ld hl,(entry)                   ; what both buffers hold already?
        ifdef MELON
        ifdef UNI
        ld a,(f_end)
        or a
        jr nz,7F
        endif
        ld de,KEY
        add hl,de
7:
        endif
        ld a,(style)                    ; (whether a text is there, in its bit 14)
        rrca
        rrca
        or h
        ld h,a
        ld a,(buf)
        rlca
        ld de,(key_a)
        ld bc,(key_b)
        jr nc,1F
        ld de,(key_b)
        ld bc,(key_a)
1:      or a                            ; DE the buffer's drawn next, BC the one seen
        sbc hl,de
        add hl,de
        jr nz,2F
        sbc hl,bc
        add hl,bc
        jr nz,2F
        xor a
        ld (drew),a
        ret
2:      ld a,1
        ld (drew),a
        ld a,d                          ; a text in it that goes now?  (its bit 14 1, the new one's 0)
        cpl
        or h
        and 0x40
        ld (keeps),a
        ld a,d                          ; no text in it, or nothing is known of it: all its rows anew
        cpl
        and 0xC0
        cp 0x80
        ld a,255
        jr z,5F
        xor a
5:      ld (rows),a
        ld a,(buf)
        rlca
        jr nc,3F
        ld (key_b),hl
        jr 4F
3:      ld (key_a),hl
4:      ld hl,160                       ; nothing yet: the faces widen it as they come
        ld (b_min),hl
        ld hl,80
        ld (b_left),hl
        xor a
        ld (vis),a
        call picture                    ; all that needs no screen,
        ld hl,nowr12                    ; until the last picture is seen, and this buffer free
        ld a,(newr12)
1:      cp (hl)
        jr nz,1B
        ld hl,box_a
        ld a,(buf)
        rlca
        jr nc,1F
        ld hl,box_b
1:      ld a,(hl)                       ; from here down nothing of the old picture is left
        ld (old),a
        ld a,(keeps)
        or a
        call z,union
        call clear
        call draw
        ld hl,b_min                     ; held in the window
        ld de,160*256+160
        ld a,d
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      inc hl
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      dec hl                          ; the first line the two pictures have changed
        ld a,(old)
        cp (hl)
        jr c,1F
        ld a,(hl)
1:      ld hl,rows
        and (hl)
        ld (top),a
        jr keepbox
; the box at (HL) also holds a text's
union:  ld a,10
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      inc hl
        ld a,152
        cp (hl)
        jr c,1F
        ld (hl),a
1:      inc hl
        ld a,2
        cp (hl)
        jr nc,1F
        ld (hl),a
1:      inc hl
        ld a,70
        cp (hl)
        ret c
        ld (hl),a
        ret
keepbox: ld hl,b_min
        ld de,box_a
        ld a,(buf)
        rlca
        jr nc,1F
        ld de,box_b
1:      dup 4
        ldi
        edup
        ret

; ---- (f_tick) -> the path's entry, the eye's place, the horizon's line and the ground's spread
place:  ld hl,stretch
        ifdef UNI
        ld a,(f_end)
        or a
        jr z,7F
        ld hl,stretch_e
7:
        endif
        ld bc,0                         ; the entry so far: at rest at a stretch's end
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(f_tick)
        or a
        sbc hl,de                       ; ticks in it
        ex (sp),hl
        jr c,3F                         ; not begun
        ld a,(hl)                       ; its end
        inc hl
        push hl
        ld h,(hl)
        ld l,a
        or a
        sbc hl,de                       ; its length
        ld b,h
        ld c,l
        pop hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)                       ; its first entry
        inc hl
        ex (sp),hl
        or a
        sbc hl,bc
        add hl,bc
        jr c,2F
        ld h,b
        ld l,c
2:      srl h
        rr l
        add hl,de
        ld b,h
        ld c,l
        pop hl
        jr 1B
3:      pop hl
        ld (entry),bc
        ld h,b                          ; x 12
        ld l,c
        add hl,hl
        add hl,bc
        add hl,hl
        add hl,hl
        ifdef UNI
        ld a,(f_end)                    ; the ending's: from the upper ROM
        or a
        jr z,7F
        ld de,E_PATH
        add hl,de
        ld de,f_tmp
        ld bc,12
        call romcopy
        ld hl,f_tmp
        jr 8F
7:
        endif
        ld de,pathdata
        add hl,de
8:      ld de,eye
        ld bc,10
        ldir
        ld a,(hl)
        ld (horizon),a
        inc hl
        ld a,(hl)
        ld (spread),a
        ret
stretch: STRETCHES
        ifdef UNI
stretch_e: STRETCHES_E
; HL in the upper ROM's page EDPG (the ending's records) -> DE, BC bytes.  The interrupt's music reads its own pages through it, and
; puts back uppage and garom: so these first; the colours' interrupt never waits more than a few instructions
romcopy: ld a,(uppage)
        ld (rc_pg),a
        ld a,(garom)
        ld (rc_ga),a
        ld a,i                          ; (the interrupts as they were, on or off: read again if off, an
        jp pe,2F                        ; interrupt taken during the first read clears it)
        ld a,i
2:      push af
        push bc
        di
        ld a,0x80+EDPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        and 0xF7                        ; (the upper ROM in)
        ld (garom),a
        ld b,0x7F
        out (c),a
        pop bc
        pop af
        push af
        jp po,1F
        ei
1:      ldir
        ld a,(rc_ga)
        ld b,a
        di
        ld a,(garom)                    ; (its bit 3 as it was; the mode the interrupt's)
        xor b
        and 0xF7
        xor b
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,(rc_pg)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        pop af
        ret po
        ei
        ret
        endif

; ---- the box this buffer's picture had, emptied; an interrupt writes two bytes under SP: the
; last pair of a line is written by hand
clear:  ld a,(buf)
        rlca
        ld ix,box_a
        ld b,FADR/256
        jr nc,1F
        ld ix,box_b
        ld b,FADR2/256
1:      ld a,(ix+3)                     ; columns: even ones
        sub (ix+2)
        ret z
        ret c
        rrca
        ld e,a
        ld d,0
        ld hl,clpush+41
        or a
        sbc hl,de
        ld (cl_j),hl
        ld a,(ix+1)
        sub (ix+0)
        ret z
        ret c
        ld (cl_n),a
        ld a,159                        ; the addresses, from its first line's on, backward
        sub (ix+0)
        ld l,a
        ld h,0
        add hl,hl
        inc hl
        ld a,h
        add a,b
        ld h,a
        ld c,(ix+3)
        ld a,(cl_n)
        ld b,a
        ld ix,(cl_j)
        ld (cl_sp),sp
2:      ld d,(hl)
        dec hl
        ld a,(hl)
        dec hl
        add a,c
        ld e,a
        jr nc,3F
        inc d
3:      ex de,hl
        ld sp,hl
        ex de,hl
        exx
        ld de,0
        jp (ix)
clpush: dup 40
        push de
        edup
        ld hl,0
        add hl,sp
        ld sp,(cl_sp)
        dec hl
        ld (hl),e
        dec hl
        ld (hl),e
        exx
        djnz 2B
        ret

; ================================================================ one picture
; HL = the word at (a) x the word at (b) / 65536, signed
        macro MUL a,b
        ld de,(a)
        ld bc,(b)
        call smul                       ; (IX is lost)
        endm
picture: MUL sun_x,e_cos                ; the sun's way as seen, 1/4096
        push hl
        MUL sun_z,e_sin
        pop de
        ex de,hl
        or a
        sbc hl,de
        ld (s_x),hl
        MUL sun_x,e_sin
        push hl
        MUL sun_z,e_cos
        pop de
        add hl,de
        ld (s_z),hl
        xor a
        ld (anyout),a
        ld a,(horizon)                  ; a line's middle: 16 x its number + 8, + 8 to round
        inc a
        ld l,a
        ld h,0
        dup 4
        add hl,hl
        edup
        ld (mid),hl
        ld ix,pyr0
        ld iy,RAW
        call pyramid
        ld (depth),hl
        ld ix,pyr1
        ld iy,RAW+36
        call pyramid
        ld (depth+2),hl
        ld ix,pyr2
        ld iy,RAW+72
        call pyramid
        ld (depth+4),hl
        ifdef MELON
        call shipseen
        endif
        call order
        ld hl,vis                       ; the shadows, then the pyramids, the farthest first
        ld (visp),hl
        ld hl,sorted
        ld b,3
1:      ld a,(hl)
        inc hl
        cp 0xFF
        jr z,2F
        push hl
        push bc
        call shadow
        pop bc
        pop hl
2:      djnz 1B
        ld hl,sorted
        ld b,3
1:      ld a,(hl)
        inc hl
        cp 0xFF
        jr z,2F
        push hl
        push bc
        call facing
        pop bc
        pop hl
2:      djnz 1B
        ld hl,(visp)
        ifdef MELON
        ld de,(sh_list)                 ; the ship, over them all
1:      ld a,(de)
        ld (hl),a
        inc de
        inc l
        or a
        jr nz,1B
        dec l
        endif
        ld (hl),0
        ret
sun_x:  defw SUNX
sun_z:  defw SUNZ

; ---- IX = a pyramid, IY = its corners: turned, put on the screen -> HL = how far its middle is;
; -32768 if all of it is behind
pyramid: ld (rec),ix
        ld l,(ix+0)
        ld h,(ix+1)
        ld de,(e_x)
        or a
        sbc hl,de
        ld (ix+P_DX),l                  ; (the records are in RAM)
        ld (ix+P_DX+1),h
        ex de,hl
        ld l,(ix+2)
        ld h,(ix+3)
        ld bc,(e_z)
        or a
        sbc hl,bc
        ld (ix+P_DZ),l
        ld (ix+P_DZ+1),h
        ld b,0                          ; both as large as may be
        dup 3
        ld a,d                          ; under 8192 both?
        add a,0x20
        cp 0x40
        jr nc,1F
        ld a,h
        add a,0x20
        cp 0x40
        jr nc,1F
        add hl,hl
        sla e
        rl d
        inc b
        edup
1:      ld a,b
        ld (more),a
        ld (t_x),de
        ld (t_z),hl
        ; z = x sin + z cos
        MUL t_x,e_sin
        push hl
        MUL t_z,e_cos
        pop de
        add hl,de
        call less
        ld (c_z),hl
        ld de,1600                      ; 200 m behind: nothing of it, nor its shadow
        add hl,de
        bit 7,h
        jr z,1F
        ld hl,0x8000
        ret
1:      MUL t_x,e_cos
        push hl
        MUL t_z,e_sin
        pop de
        ex de,hl
        or a
        sbc hl,de
        call less
        ld (c_x),hl
        bit 7,h                         ; out of sight, left or right, even its shadow?
        jr z,1F
        call minus
1:      ld de,(c_z)                     ; |x| - z x 160 / FOCAL
        dup 3
        sra d
        rr e
        edup
        push de
        dup 3
        sra d
        rr e
        edup
        or a
        sbc hl,de                       ; z / 64
        pop de
        add hl,de                       ; - z / 8
        sla e
        rl d
        sla e
        rl d
        or a
        sbc hl,de                       ; z / 2
        ld ix,(rec)
        ld e,(ix+18)
        ld d,(ix+19)
        or a
        sbc hl,de
        jp m,1F
        ld hl,0x8000
        ret
1:
        ld ix,(rec)
        ld e,(ix+6)                     ; half the base along and across
        ld d,(ix+7)
        push de
        ld bc,(e_cos)
        call smul
        call eighth
        ld (h_c),hl
        pop de
        ld bc,(e_sin)
        call smul
        call eighth
        ld (h_s),hl
        ld de,(h_c)
        add hl,de
        ld (h_p),hl                     ; cos + sin
        ex de,hl
        ld de,(h_s)
        or a
        sbc hl,de
        ld (h_m),hl                     ; cos - sin
        ; corners: x -+ ..., see flight.py: (-1,-1) x: - c + s, z: - s - c ...
        ld hl,(c_x)
        ld de,(h_m)
        or a
        sbc hl,de
        ld (iy+2),l
        ld (iy+3),h
        ld hl,(c_x)
        add hl,de
        ld (iy+14),l                    ; (1,1): c - s
        ld (iy+15),h
        ld hl,(c_z)
        add hl,de
        ld (iy+22),l                    ; (-1,1): - s + c
        ld (iy+23),h
        ld hl,(c_z)
        or a
        sbc hl,de
        ld (iy+10),l                    ; (1,-1): s - c
        ld (iy+11),h
        ld hl,(c_x)
        ld de,(h_p)
        add hl,de
        ld (iy+8),l                     ; (1,-1): c + s
        ld (iy+9),h
        ld hl,(c_x)
        or a
        sbc hl,de
        ld (iy+20),l                    ; (-1,1): - c - s
        ld (iy+21),h
        ld hl,(c_z)
        add hl,de
        ld (iy+16),l                    ; (1,1): s + c
        ld (iy+17),h
        ld hl,(c_z)
        or a
        sbc hl,de
        ld (iy+4),l                     ; (-1,-1)
        ld (iy+5),h
        ld hl,(c_x)                     ; the top
        ld (iy+26),l
        ld (iy+27),h
        ld hl,(c_z)
        ld (iy+28),l
        ld (iy+29),h
        ld ix,(rec)
        ld l,(ix+10)                    ; the shadow's tip
        ld h,(ix+11)
        push hl
        ex de,hl
        ld bc,(s_x)
        call smul
        ld de,(c_x)
        add hl,de
        ld (iy+32),l
        ld (iy+33),h
        pop de
        ld bc,(s_z)
        call smul
        ld de,(c_z)
        add hl,de
        ld (iy+34),l
        ld (iy+35),h
        ld hl,(e_h)                     ; on the ground: as far below the eye as it is high
        ld (iy+0),l
        ld (iy+1),h
        ld (iy+6),l
        ld (iy+7),h
        ld (iy+12),l
        ld (iy+13),h
        ld (iy+18),l
        ld (iy+19),h
        ld (iy+30),l
        ld (iy+31),h
        ld ix,(rec)
        ld e,(ix+8)
        ld d,(ix+9)
        or a
        sbc hl,de
        ld (iy+24),l
        ld (iy+25),h
        ld b,6
1:      push bc
        call project
        ld de,6
        add iy,de
        pop bc
        djnz 1B
        ld hl,(c_z)
        ret
        ifdef UNI
; ---- the door (the ending's, f_end): for each of the first entries its corners as seen, and whether there is one
doorseen: ld hl,e_nofaces
        ld (sh_list),hl
        ld hl,(entry)
        ld de,NDOOR
        or a
        sbc hl,de
        ret nc
        add hl,de
        ld d,h                          ; x 24
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,E_DOOR                    ; (from the upper ROM)
        add hl,de
        ld de,f_tmp
        ld bc,24
        call romcopy
        ld a,(f_tmp+1)                  ; (that high: none)
        cp 0x7F
        ret z
        ld hl,f_tmp
        ld de,RAW+6*NPYR
        ld bc,24
        ldir
        ld hl,doorface
        ld (sh_list),hl
        ld iy,RAW+6*NPYR
        ld b,4
1:      push bc
        call project
        ld de,6
        add iy,de
        pop bc
        djnz 1B
        ret
        endif
        ifdef ENDONLY                   ; (the ending's page alone, before UNI)
; ---- the door: for each of the first entries its corners as seen, and whether there is one
shipseen: ld hl,nofaces
        ld (sh_list),hl
        ld hl,(entry)
        ld de,NDOOR
        or a
        sbc hl,de
        ret nc
        add hl,de
        ld d,h                          ; x 24
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,doorat
        add hl,de
        inc hl                          ; (that high: none)
        ld a,(hl)
        dec hl
        cp 0x7F
        ret z
        ld de,RAW+6*NPYR
        ld bc,24
        ldir
        ld hl,doorface
        ld (sh_list),hl
        ld iy,RAW+6*NPYR
        ld b,4
1:      push bc
        call project
        ld de,6
        add iy,de
        pop bc
        djnz 1B
        ret
        else
        ifdef MELON
; ---- the ship: its corners as seen are one list for a view, its place another for each entry
shipseen:
        ifdef UNI
        ld a,(f_end)
        or a
        jp nz,doorseen
        endif
        ld hl,(entry)
        ld de,NSHIP
        or a
        sbc hl,de
        ld ix,noship
        jr nc,2F
        ld ix,ship0
        ld hl,(entry)
        ld de,NSHIP0
        or a
        sbc hl,de
        jr c,1F
        ld ix,ship1
1:      ld hl,(entry)
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,shipat
        add hl,de
        ld de,sh_y
        ld bc,6
        ldir
2:      ld e,(ix+0)                     ; its faces, for the list
        ld d,(ix+1)
        ld (sh_list),de
        ld a,(ix+2)
        or a
        ret z
        ld b,a
        inc ix
        inc ix
        inc ix
        ld iy,RAW+6*NPYR
3:      push bc
        ld de,(sh_y)
        call shadd
        ld de,(sh_x)
        call shadd
        ld de,(sh_z)
        call shadd
        ld bc,-6
        add iy,bc
        push ix
        call project
        pop ix
        ld bc,6
        add iy,bc
        pop bc
        djnz 3B
        ret
shadd:  ld l,(ix+0)
        ld h,(ix+1)
        add hl,de
        ld (iy+0),l
        ld (iy+1),h
        inc ix
        inc ix
        inc iy
        inc iy
        ret
        endif
        endif

; HL x 2 >> (more), rounded
less:   ld a,(more)
        or a
        jr z,2F
        dec a
        ret z
        ld b,a
1:      sra h
        rr l
        djnz 1B
        ret nc
        inc hl
        ret
2:      add hl,hl
        ret
eighth: ld de,4
        add hl,de
        dup 3
        sra h
        rr l
        edup
        ret

; ---- IY = a corner as seen (RAW: y, x, z) -> SC, SL
project: ld e,(iy+4)
        ld d,(iy+5)
        ld a,d
        add a,0x80
        cp 0x80+NEARHI
        jr nc,1F
        ld a,iyl
        ld l,a
        ld h,SC/256
        ld a,255                        ; behind
        ld (hl),a
        ld (anyout),a
        ret
1:      ld c,(iy+2)
        ld b,(iy+3)
        ld l,(iy+0)
        ld h,(iy+1)
        ; both nearer the middle than it is far: so they grow with it
        push hl
        bit 7,h
        jr z,1F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
1:      or a
        sbc hl,de
        ld h,b
        ld l,c
        jr nc,wide
        bit 7,h
        jr z,1F
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
1:      or a
        sbc hl,de
        jr nc,wide
        pop hl
        jr 2F
1:      sla e
        rl d
        sla c
        rl b
        add hl,hl
2:      bit 6,d
        jr z,1B
        push hl                         ; y
        push bc                         ; x
        ld a,d                          ; the reciprocal / 2
        rlca
        rlca
        rlca
        rlca
        ld b,a
        and 0xF0
        ld l,a
        ld a,b
        and 3
        ld h,a
        ld a,e
        rrca
        rrca
        rrca
        rrca
        and 0x0E
        or l
        ld l,a
        ld de,RECTAB
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        srl b
        rr c
        ld (rcp),bc
        pop de
        call smul                       ; 1/16 pixel
        sra h
        rr l
        ld de,160*8
        add hl,de
        pop de
        push hl
        ld bc,(rcp)
        call smul
        ld de,(mid)
        add hl,de
        dup 4
        sra h
        rr l
        edup
        pop de
        jr 3F
wide:   pop hl                          ; by the long way
        call recip
        ld e,(iy+2)
        ld d,(iy+3)
        ld c,(iy+0)
        ld b,(iy+1)
        call toscr
; HL = the line, DE = x
3:      ld a,iyl
        ld ixl,a
        ld ixh,SL/256
        ld (ix+0),l
        ld (ix+1),h
        ld (ix+2),e
        ld (ix+3),d
        ld ixh,SC/256
        ld b,0                          ; B = the flag
        bit 7,h
        jr z,1F
        inc b                           ; above
1:      push de
        ld de,LINE0
        add hl,de
        pop de
        ld (ix+1),l
        ld a,h
        or a
        jr z,1F
        set 2,b                         ; its line in no byte: to be cut
        rlca
        jr c,2F
        set 4,b                         ; below
        jr 2F
1:      ld a,l
        cp LINE0+160
        jr c,2F
        set 4,b
2:      ld a,d
        rlca
        jr nc,1F
        set 1,b                         ; left
        jr 2F
1:      ld a,d
        cp 0x0A
        jr c,2F
        set 3,b                         ; right
2:      ld a,d                          ; its x in 127 bytes?
        add a,0x10
        cp 0x20
        jr c,1F
        set 2,b
1:      ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (ix+2),l
        ld (ix+3),h
        ld (ix+0),b
        ld a,(anyout)
        or b
        ld (anyout),a
        ret

; DE = x, BC = y, by the reciprocal -> DE = screen x, 1/8 pixel, HL = line
toscr:  push bc
        call persp
        ld hl,160*8
        add hl,de
        ex (sp),hl
        ex de,hl
        call persp
        ex de,hl
        ld de,(mid)                     ; / 2: 1/8 pixel here
        sra d
        rr e
        add hl,de
        dup 3
        sra h
        rr l
        edup
        pop de
        ret

; ---- (depth) -> (sorted): the three, the farthest first; 0xFF = all behind
order:  ld hl,0x0001
        ld (sorted),hl
        ld a,2
        ld (sorted+2),a
        ld b,3
        ld hl,sorted                    ; three passes over two pairs: neighbours change places
1:      push bc
        ld hl,sorted
        call twoof
        ld hl,sorted+1
        call twoof
        pop bc
        djnz 1B
        ld hl,sorted
        ld b,3
2:      ld a,(hl)
        call deep
        ld a,d
        cp 0x80
        jr nz,3F
        ld a,e
        or a
        jr nz,3F
        ld (hl),0xFF
3:      inc hl
        djnz 2B
        ret
twoof:  push hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld a,b
        call deep
        push de
        ld a,c
        call deep
        pop hl
        or a
        sbc hl,de                       ; the second's less the first's
        ld a,h
        jp po,1F
        xor 0x80
1:      rlca
        pop hl
        ret c
        ld (hl),b
        inc hl
        ld (hl),c
        ret
; DE = the depth of pyramid A; HL kept
deep:   push hl
        add a,a
        ld hl,depth
        add a,l
        ld l,a
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ret

; ---- A = a pyramid: its record in IX
record: ld ix,pyr0
        or a
        jr z,1F
        ld ix,pyr1
        dec a
        jr z,1F
        ld ix,pyr2
1:      ld (rec),ix
        ret
; its shadow into the list
shadow: call faceat
        ld c,3
add:    ld a,c                          ; E = the face, C = its shade
        ifdef MELON
        ifdef UNI
        ld hl,f_end                     ; (the ending's: none)
        bit 0,(hl)
        jr nz,1F
        endif
        ld hl,(entry)                   ; the pens are others from the third view on
        ld bc,THIRD
        or a
        sbc hl,bc
        jr nc,1F
        add a,4
1:
        endif
        ld hl,(visp)
        ld (hl),e
        inc hl
        ld (hl),a
        inc hl
        ld (visp),hl
        ret
faceat: ld e,a                          ; x 35: five faces of 7 bytes
        add a,a
        add a,a
        add a,a
        add a,e                         ; 9
        add a,a
        add a,a
        sub e
        add a,f_0&255
        ld e,a
        ret
; those of its faces the eye sees: it is farther from the middle, that way, than
; the base is wide, less as it is higher
facing: push af
        call record
        pop af
        call faceat
        ld a,e
        ld (faces1),a
        ld e,(ix+12)                    ; base / height
        ld d,(ix+13)
        ld bc,(e_h)
        call smul
        add hl,hl
        ex de,hl
        ld ix,(rec)
        ld l,(ix+4)
        ld h,(ix+5)
        or a
        sbc hl,de
        ld (least),hl
        ld l,(ix+P_DZ)
        ld h,(ix+P_DZ+1)
        call towards
        ld a,7
        ld c,(ix+14)
        call c,seeit
        ld l,(ix+P_DX)
        ld h,(ix+P_DX+1)
        call minus
        call towards
        ld a,14
        ld c,(ix+15)
        call c,seeit
        ld l,(ix+P_DZ)
        ld h,(ix+P_DZ+1)
        call minus
        call towards
        ld a,21
        ld c,(ix+16)
        call c,seeit
        ld l,(ix+P_DX)
        ld h,(ix+P_DX+1)
        call towards
        ld a,28
        ld c,(ix+17)
        ret nc
seeit:  ld hl,faces1
        add a,(hl)
        ld e,a
        jp add
minus:  xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ret
; carry if HL > (least), signed
towards: ex de,hl
        ld hl,(least)
        or a
        sbc hl,de
        ld a,h
        jp po,1F
        xor 0x80
1:      rlca
        ret

        include "faces.inc"

; ================================================================ tables
        include "math.inc"
        ifdef UNI
        align 256                       ; (both parts' patterns: more than 8 can hold)
        else
        align 8
        endif
PATTAB: PATTERNS
        assert PATTAB/256 == ($-1)/256
        ds (0x800-$)&0x7FF
SQPAGE: SQUARES_LO
SQLO    equ SQPAGE+256                  ; n x n / 4 for n = - 256 to 511
MSKTAB: MASKS
        SQUARES_HI
SQHI    equ SQLO+0x400
        SHIPREC
        SHIPDIV
        assert DIV8T/256 == ($-1)/256
        defb 0                          ; (a face's low byte is never 0)
        if ($&255)+FACELEN > 256
        ds -$&255
        defb 0
        endif
f_hull0: FACES
        assert f_hull0/256 == ($-1)/256
pathdata: PATHDATA
        ifdef MELON
        SHIPS
        endif
        ifdef ENDING
        assert $ <= 0x4000
        else
        include "textat.inc"            ; (the rest: a typed text's code, flight.py's TSLOTS)
        ifdef MELON
        assert $ <= MELTXT
        else
        assert $ <= FLYTXT
        endif
        endif
        ds 0x4000-$

; ================================================================ the page after it: what goes to RAM, run from the upper ROM
        ifdef SETORG                    ; (single cart: in another page's free room, from SETORG)
        org SETORG
        else
        org 0xC000                      ; (farup: page 0 stays the lower ROM)
        ds 0x100
        endif
        ifdef SETORG                    ; (single cart: egypt's rtcode.asm into the RAM, and the interrupt's head into the RAM at 0:
        ld hl,rtimg                     ; the lower ROM is page 0)
        ld de,0xB400
        ld bc,rtimgend-rtimg
        ldir
        ld hl,0
        ld de,0
        ld bc,frame+5                   ; (to the frame part's switch of the lower ROM: kernel.inc's LOWRAM)
        ldir
        endif
        ld hl,s_b
        ld de,FILL
        ld bc,e_b-FILL
        ldir
        ld hl,VARS
        ld de,VARS+1
        ld bc,VAREND-VARS-1
        ld (hl),0
        ldir
        ld hl,pyrs
        ld de,pyr0
        ld bc,pyrend-pyrs
        ldir
        ld hl,0xFFFF
        ld (key_a),hl
        ld (key_b),hl
        ifdef ENDING                    ; UNI: the ending's in the melon's page (single cart); f_end not in VARS
        ifdef UNI
        ld a,1
        ld (f_end),a
        ld a,E_PATOFF
        ld (f_pat),a
        endif
        else
        xor a                           ; (the melon's, and the flight's: one setup page for both)
        ld (f_end),a
        endif
        ifdef ENDING                    ; another page's pictures are in both buffers: all of them goes
        ld hl,whole
        ld de,box_a
        ld bc,8
        ldir
        ld hl,0xFFFF
        endif
        ld a,l
        ld (p_grey),a
        ld a,LINE0
        ld (line0),a
        ld hl,FADR+318                  ; line 0's
        ld de,LTLO2
        ld b,160
1:      ld a,(de)
        ld (hl),a
        set 3,h                         ; FADR2: 0x8A00 for 0x8600
        res 2,h
        ld (hl),a
        inc l
        inc d
        ld a,(de)
        dec d
        or 0x80
        ld (hl),a
        res 3,h
        set 2,h
        and 0x7F
        ld (hl),a
        dec hl
        dec hl
        dec hl
        inc e
        djnz 1B
        ret
        ifdef ENDING
whole:  defb 0,160,0,80, 0,160,0,80
        endif
pyrs:   PYRAMID0
        ds 4
        PYRAMID1
        ds 4
        PYRAMID2
        ds 4
pyrend:
        align 256
LTLO2:  LINETABS
        ifdef SETORG
rtimg:  incbin "rtcode.bin"
rtimgend:
        endif
s_b:    phase FILL
        include "polyfast.inc"
        ds (256-254-$)&255
        dup 255                         ; an edge, a line a step: SP into the line table
        push hl
        add hl,de
        edup
edendf: jp (iy)
        assert (edendf&255) == 0
        ds -$&255
MSKR:   MASKS
e_b:
        assert $ <= 0xA400
        dephase
        ds 0x10000-$                     ; (the page's end: 0xFFFF)

P_DX    equ 20                          ; in a record: from the eye to its middle
P_DZ    equ 22
        org VARS
vis:    ds 48
pyr0:   ds 24                           ; x, z, half the base, that x 16, height, x 16, base / height, shades, how far it reaches
pyr1:   ds 24
pyr2:   ds 24
entry:  defw 0
key_a:  defw 0                          ; what each buffer holds
key_b:  defw 0
keeps:  defb 0
rows:   defb 0
old:    defb 0
eye:
e_x:    defw 0
e_z:    defw 0
e_h:    defw 0
e_sin:  defw 0
e_cos:  defw 0
s_x:    defw 0
s_z:    defw 0
mid:    defw 0
t_x:    defw 0
t_z:    defw 0
c_x:    defw 0
c_z:    defw 0
h_c:    defw 0
h_s:    defw 0
h_p:    defw 0
h_m:    defw 0
rcp:    defw 0
least:  defw 0
rec:    defw 0
more:   defb 0
faces1: defb 0
depth:  ds 6
        assert depth/256 == ($-1)/256
sorted: ds 3
anyout: defb 0
line0:  defb 0
way:    defb 0
visp:   defw 0
p_grey: defb 0
f_pat:  defb 0                          ; (after p_grey: faces.inc with UNI) the patterns' start, the ending's E_PATOFF
c_f:    defw 0
b_min:  defb 0
b_max:  defb 0
b_left: defb 0
b_right: defb 0                 ; (b_min, b_max, b_left, b_right in a row)
box_a:  ds 4                    ; first line, past the last, first column, past the last
box_b:  ds 4
cl_j:   defw 0
cl_n:   defb 0
cl_sp:  defw 0
f_cnt:  defb 0
f_out:  defw 0
c_in:   defw 0
c_to:   defw 0
c_edge: defw 0
c_axis: defb 0
c_d0:   defw 0
c_d1:   defw 0
c_v0:   defw 0
cutlist: ds 24
        assert cutlist/256 == ($-1)/256
prR:    defw 0
prK:    defb 0
sh_y:   defw 0                          ; the ship's place (melon.py), its faces
sh_x:   defw 0
sh_z:   defw 0
sh_list: defw 0
VAREND:
        assert $ <= FILL
        assert $ <= 0x9300              ; (above: the ship's, ship.asm's; the ending switches between both and keeps them)
UNIRAM  equ 0x8FC0                      ; UNI's, above the kernels' shared variables (intro.asm: assert there)
f_end   equ UNIRAM                      ; UNI: 1 the ending's (its setup page), 0 the melon's
f_tmp   equ UNIRAM+1                    ; (romcopy's: the ending's record, 24 bytes)
rc_pg   equ UNIRAM+25
rc_ga   equ UNIRAM+26
