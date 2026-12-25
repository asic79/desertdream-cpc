; fadegen.inc - single cart: part 2's skull tables (picture.py's picgen.inc) made in the RAM from the full colours' one in the cart
; (PICBPG, PICBAT): ending.asm makes them a table a frame in part 1's black, picture.asm the rest at its start (a pad's way in).
; RAM: PICT, PICM, PICNB the maps; FG_N how many are made.  Writes the RAM at 0xC000, and banks 6 and 7 by way of 0x4000 (C6, C7).
FG_N    equ 0x8FDF                      ; (after egypt.asm's LOWOFF)
PICT    equ 0x9800                      ; a byte's two nibbles as the level has them
PICM    equ 0x9900                      ; the larger of a byte's two nibbles
PICNB   equ 0x9A00                      ; a nibble as the level has it
; all those left
fgall:  ld a,(FG_N)
        cp PICN
        ret nc
        call fgone
        jr fgall
; the next one (FG_N); the upper ROM's page and on/off as they were after
fgone:  ld a,(uppage)
        push af
        ld a,(garom)
        push af
        and 0xF7                        ; (the upper ROM in: garom, as the interrupt's tune puts it back)
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,PICBPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        call fgmaps
        ld hl,PICBAT                    ; its head: in the first 64 KB
        ld e,(ix+5)
        ld d,(ix+6)
        ld bc,32
        call fgcopy
        ld a,(ix+2)                     ; the rest: where its configuration puts it
        ld b,0x7F
        out (c),a
        ld e,(ix+3)
        ld d,(ix+4)
        ld bc,PICWORDS-32
        call fgcopy
        ld bc,0x7FC0
        out (c),c
        ld hl,FG_N
        inc (hl)
        pop bc                          ; B: garom as it was: its bit 3, the rest as it is now
        ld a,(garom)
        xor b
        and 0xF7
        xor b
        ld (garom),a
        ld b,0x7F
        out (c),a
        pop af
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ret
; IX = its picgen entry; the maps
fgmaps: ld a,(FG_N)
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de                       ; 7 bytes each
        ld de,picgen
        add hl,de
        push hl
        pop ix
        ld hl,PICM
1:      ld a,l
        and 15
        ld c,a
        ld a,l
        rrca
        rrca
        rrca
        rrca
        and 15
        cp c
        jr nc,2F
        ld a,c
2:      ld (hl),a
        inc l
        jr nz,1B
        ld hl,PICNB
        ld c,0                          ; C: the nibble
3:      ld a,(ix+0)
        or a
        jr z,5F                         ; 0: black
        dec a
        jr nz,4F
        ld a,c                          ; 1: none darker than k
        cp (ix+1)
        jr nc,5F
        ld a,(ix+1)
        jr 5F
4:      dec a
        ld a,c
        jr nz,5F                        ; 3: as it is
        sub (ix+1)                      ; 2: k darker, down to 0
        jr nc,5F
        xor a
5:      ld (hl),a
        inc l
        inc c
        ld a,c
        cp 16
        jr nz,3B
        ld hl,PICT
6:      ld a,l
        and 15
        ld e,a
        ld d,PICNB/256
        ld a,(de)
        ld c,a
        ld a,l
        rrca
        rrca
        rrca
        rrca
        and 15
        ld e,a
        ld a,(de)
        rlca
        rlca
        rlca
        rlca
        or c
        ld (hl),a
        inc l
        jr nz,6B
        ret
; BC words from HL (the cart) to DE: through PICT (modes 0, 2, 3 map a 0 to 0: green's high nibble too); mode 1 leaves a colour all of whose nibbles are below 3 as it is
fgcopy: ld a,(ix+0)
        dec a
        jr z,fgraise
1:      push bc
        ld b,PICT/256
        ld c,(hl)
        ld a,(bc)
        ld (de),a
        inc hl
        inc de
        ld c,(hl)
        ld a,(bc)
        ld (de),a
        inc hl
        inc de
        pop bc
        dec bc
        ld a,b
        or c
        jr nz,1B
        ret
fgraise: push bc
        ld c,(hl)                       ; red and blue
        inc hl
        ld b,PICM/256
        ld a,(bc)
        cp (hl)                         ; green
        jr nc,2F
        ld a,(hl)
2:      cp 3
        ld a,c
        jr c,3F
        ld b,PICT/256
        ld a,(bc)
        ld (de),a
        inc de
        ld b,PICNB/256                  ; (green: a nibble alone, the high one 0)
        ld c,(hl)
        ld a,(bc)
        jr 4F
3:      ld (de),a
        inc de
        ld a,(hl)
4:      ld (de),a
        inc de
        inc hl
        pop bc
        dec bc
        ld a,b
        or c
        jr nz,fgraise
        ret
