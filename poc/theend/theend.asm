; Disk 1's last scene (theend.py): THE END falls in and bounces, OF PART I slides over it, then the picture of the second disk.
; Mode 1, 72 bytes a line.  The text lies in the RAM as it is in the end, both words over each other: pen 1 THE END, pen 2 OF PART I, pen 3 both.
; It falls by the CRTC's start, the ASIC's split and its vertical scroll; 0xC000 is empty, for what is over and under it.  OF PART I is there all
; the time, its pens just look like what is under it; what slides are 15 sprites, with half the detail; the flash hides that they are changed for it.
; The disk: three pens of its own on each line, in step with the beam as the picture of the skull, and 16 sprites for what has more colours.
enk     equ 0xBC70                      ; level's number, its way: 0 no less than that, 1 so much less
enmode  equ 0xBC71
ENLINE  equ 242                         ; the interrupt
ENSPRT  equ 0x9000                      ; the sprites' dots, two a byte: the text's, the disk's
ENCOL   equ 0x9000                      ; later the disk's colours: the sprites' inks, then three for each line
ENLUT   equ 0x9600
ENSIZE  equ 2*(ENINKS+3*ENDISKH)        ; a table of them for each step of the fade in the empty RAM, and a black one
ENSTEPS equ 11
        ifndef ENINSTEP
ENINSTEP equ 20                         ; us from the interrupt over the disk to the colours of its first line
        endif

theend: di
        ld a,P_ASIC
        call rm_set
        call dark
        ld hl,toend
        call reshape
theend1: call bostill                    ; (the ball comes here, its frame has that shape)
        ld a,ENPG
        ld hl,ENSPR
        ld de,ENSPRT
        call unpack
        ld hl,ENSPRT
        call ensprites
        ld a,ENPG
        ld hl,ENTEXT
        ld de,0x4000
        call unpack
        ld hl,0xC000
        xor a
1:      ld (hl),a
        inc l
        jr nz,1B
        inc h
        jr nz,1B
        di
        ld hl,enirq
        ld (irqv),hl
        ld a,P_ASIC
        call rm_set
        ld a,ENLINE
        ld (ASIC_PRI),a
        ld a,P_RAM
        call rm_set
        ei
enwait: ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jr c,enback
        rrca
        jr c,enaway
        ld hl,(tick)
        ld de,ENBLACK
        or a
        sbc hl,de
        jr c,enwait
        jp endisks
; up: the tune's screen, down: the opening
enback: call boquiet
        ld a,6
        call tosect
        jp boleave
enaway: call boquiet
        ld b,0
        jp away
toend:  defb 33, 4, 7,35, 4,38, 6,30, 1,36, 2,44, 12,0x30, 13,0, 0xFF

; HL = 2 K of dots, two a byte -> the sprites
ensprites: ld a,P_ASIC
        ld (rompage),a
        call rm_set
        ld de,ASIC_SPRRAM
1:      ld a,(hl)
        inc hl
        ld (de),a
        inc e
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc de
        bit 4,d
        jr z,1B
        ld a,P_RAM
        ld (rompage),a
        jp rm_set

; ---- each frame: what the next one shows, the tune, the pad
enirq:  push af
        push bc
        push de
        push hl
        ld bc,0x7F00+P_ASIC
        out (c),c
        call enshow
        call tune
        ld a,(tick)
        rrca
        call c,pad
        ld a,(rompage)
        ld b,0x7F
        out (c),a
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
enshow: ld hl,(tick)
        inc hl
        push hl
        ld de,-ENFALL
        add hl,de
        jr c,1F
        pop hl                          ; nothing yet, nothing more
endark: ld hl,0
        ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+4),hl
        ld (ASIC_PAL+6),hl
        ld (ASIC_PAL+34),hl
        ld a,l
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld h,0x10                       ; (the disk's screen)
        jp encrtc
1:      ld a,h                          ; where: the line after its last one
        or a
        jr nz,2F
        ld a,l
        cp ENTOPS
        jr nc,2F
        ld de,entops
        add hl,de
        ld a,(hl)
        jr 3F
2:      ld a,ENREST+ENHIGH
3:      sub ENHIGH
        jr c,4F
        ld b,a                          ; wholly in: the empty RAM, from its first line on the text
        dec a
        ld (ASIC_SPLT),a
        ld hl,0x0010                    ; (high byte first)
        xor a
        sub b
        and 7
        jr nz,$+4
        ld h,36                         ; (else the scroll has the row before it too)
        ld (ASIC_SSA),hl
        ld hl,0x3000
        jr 6F
4:      neg                             ; so many lines are still above the screen
        ld b,a
        ld a,ENHIGH
        sub b
        jr z,5F
        dec a
5:      ld (ASIC_SPLT),a                ; after the last line the empty RAM
        ld hl,0x0030
        ld (ASIC_SSA),hl
        ld a,b
        rrca
        rrca
        rrca
        and 31
        inc a
        ld l,a                          ; x 36
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld a,h
        or 0x10
        ld h,a
        ld a,b
        cp ENHIGH
        jr nz,5F
        ld hl,0x3000
5:      and 7
6:      rlca
        rlca
        rlca
        rlca
        ld (ASIC_SSCR),a
        call encrtc
; the inks
        pop hl
        ld de,-ENBLACK
        push hl
        add hl,de
        pop hl
        jp c,endark
        push hl
        ld de,-ENLAND
        add hl,de
        pop de                          ; DE = the tick
        jr c,7F
        ld hl,ENBLUE
        ld a,e
        sub ENFLASH&255                 ; (the flash is two ticks)
        cp 2
        jr nc,8F
        ld a,d
        cp ENFLASH/256
        jr nz,8F
        ld hl,0x0FFF
8:      ld (ASIC_PAL+2),hl
        ld (ASIC_PAL+6),hl
        ld hl,0
        ld (ASIC_PAL+4),hl
        ld hl,ENGREEN
        ld (ASIC_PAL+34),hl
        ex de,hl
        ld de,-ENSLIDE
        add hl,de
        ret nc
        add hl,hl                       ; the sprites: where PART begins
        ld de,enedges
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld hl,enplaces
        ld de,ASIC_SPR
        ld a,ENSPRS
; A sprites from the list HL on (across, down, zoom), BC more to the right
enplace: push af
        ld a,(hl)
        add a,c
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        adc a,b
        ld (de),a
        cp 3                            ; right of the window
        inc hl
        inc e
        ld a,(hl)
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        inc hl
        jr c,1F
        xor a
1:      ld (de),a
        inc e
        inc e
        inc e
        inc e
        pop af
        dec a
        jr nz,enplace
        ret
7:      ld b,16                         ; it is there: no sprites any more
        ld de,8
        push hl
        ld hl,ASIC_SPR+4
9:      ld (hl),d
        add hl,de
        djnz 9B
        pop hl
        push hl                         ; HL = the ticks since then
        ld de,ENLAND-ENFADE
        add hl,de
        jr c,1F
        pop hl
        srl l                           ; from white down to its own
        ld a,15
        sub l
        jr nc,$+3
        xor a
        ld hl,enk
        ld (hl),a
        inc hl
        ld (hl),0
        ld hl,ENBLUE
        jr 2F
1:      pop de
        ld a,l                          ; all darker, a step each tick
        ld hl,enk
        ld (hl),a
        inc hl
        ld (hl),1
        ld hl,ENBLUE
        call enlevel
2:      ld (ASIC_PAL+2),hl
        ld hl,ENGREEN
        call enlevel
        ld (ASIC_PAL+4),hl
        ld hl,ENBOTH
        call enlevel
        ld (ASIC_PAL+6),hl
        ret
encrtc: ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        ld bc,0xBC0D
        out (c),c
        inc b
        out (c),l
        ret
; the colour HL by (enk), (enmode)
enlevel: ld a,(enk)
        ld c,a
        ld a,l
        call enbyte
        ld l,a
        ld a,h
        call enbyte
        and 15
        ld h,a
        ret
enbyte: ld d,a
        call ennib
        ld e,a
        ld a,d
        rrca
        rrca
        rrca
        rrca
        call ennib
        rlca
        rlca
        rlca
        rlca
        or e
        ret
ennib:  and 15
        ld b,a
        ld a,(enmode)
        or a
        ld a,b
        jr nz,1F
        cp c
        ret nc
        ld a,c
        ret
1:      sub c
        ret nc
        xor a
        ret

; ---- the disk
endisks: ld a,ENPG
        ld hl,ENDISK
        ld de,0x4000
        call unpack
        ld hl,ENSPRT+0x800
        call ensprites
        di
        ld a,P_ASIC
        call rm_set
        ld hl,endisk
        ld de,ASIC_SPR
        ld bc,0
        ld a,16
        call enplace
        ld a,P_RAM
        call rm_set
        ld bc,0xBC06
        out (c),c
        ld bc,0xBD00+28
        out (c),c
        ei
        ld a,ENPG
        ld hl,ENINK
        ld de,ENCOL
        call unpack
        xor a
        ld (enmode),a
        ld de,0xC000                    ; a table for each step, from light to its own
        ld a,13
1:      ld (enk),a
        push de
        ld c,a
        ld hl,ENLUT                     ; each byte at this step
2:      ld a,l
        call enbyte
        ld (hl),a
        inc l
        jr nz,2B
        pop de
        ld hl,ENCOL
        ld b,ENLUT/256
3:      ld c,(hl)
        inc hl
        ld a,(bc)
        ld (de),a
        inc de
        ld c,(hl)
        inc hl
        ld a,(bc)
        and 15
        ld (de),a
        inc de
        ld a,h
        cp (ENCOL+ENSIZE)/256
        jr nz,3B
        ld a,l
        cp (ENCOL+ENSIZE)&255
        jr nz,3B
        ld hl,-ENSIZE                   ; the first ink is black
        add hl,de
        ld (hl),0
        inc hl
        ld (hl),0
        ld a,(enk)
        dec a
        cp 13-ENSTEPS
        jr nz,1B
        assert ENSIZE*(ENSTEPS+1) <= 0x4000
4:      ld hl,(tick)
        ld de,ENDISKT-1
        or a
        sbc hl,de
        jr c,4B
        di                              ; from here on no interrupt but the one over the disk
        ld a,GA_MODE1_LO
        ld (garom),a
        call rm_set
        ld a,P_ASIC
        ld (rompage),a
        call rm_set
        ld hl,aret
        ld (irqv),hl
        ld a,ENDISKY-2
        ld (ASIC_PRI),a
enframe: ld sp,STACK
        ei                              ; (one that has come meanwhile goes)
        nop
        nop
        di
        ld hl,(tick)                    ; the table for the frame that comes (its tick: it is counted after the disk)
        ld de,-ENDISKT
        add hl,de
        ld a,ENSTEPS                    ; (black)
        jr nc,2F
        ld a,h
        or a
        ld a,ENSTEPS-1
        jr nz,2F
        cp l
        jr c,2F
        ld a,l
2:      ld hl,0xC000
        ld de,ENSIZE
        or a
        jr z,4F
3:      add hl,de
        dec a
        jr nz,3B
4:      ld de,ASIC_PAL+34
        ld bc,2*ENINKS
        ldir
        ei
        halt
; in step
        dup ENINSTEP
        nop
        edup
        ld sp,hl
        ld b,ENDISKH
1:      pop hl                          ; 64 us
        ld (ASIC_PAL+2),hl
        pop hl
        ld (ASIC_PAL+4),hl
        pop hl
        ld (ASIC_PAL+6),hl
        ld a,8
2:      dec a
        jr nz,2B
        nop
        nop
        nop
        djnz 1B
        ld sp,STACK
        call tune
        ld a,(tick)
        rrca
        call c,pad
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        rrca
        jp c,enback
        rrca
        jp c,enaway
        ld hl,(tick)
        ld de,TUNEEND
        or a
        sbc hl,de
        jp nc,enaway                    ; the tune's end: the demo again
        jp enframe
