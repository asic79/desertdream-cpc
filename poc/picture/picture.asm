; Part 2's first scene, the still picture (picture.py), in a page of the .xpr's third block that runs at 0:
; poc/ending comes here in the black at part 1's end, interrupts off.  The screen is the 32K from 0 on, 74 x 272
; bytes in mode 0.  Nothing moves, so the Z80 does nothing but colours: in step with the beam, 64 us a
; line, it changes three pens before each line's picture begins; what is left of a frame is the tune's.  A
; fade costs nothing: each of its steps has the colours of all lines as a table of its own, read by POP.
; After it, until there is more: a screen to listen to the tune on, then the opening.   Build: tools/build_part1.sh
        define SCENEROM
        define MUSWAS 0xBC60            ; what the AY has in R7 to R10 (music.inc)
        include "plus.inc"
        include "shared.inc"
        include "piclines.inc"
VARS    equ 0x8E00
STACK   equ 0xBFFE
P_ASIC  equ 0xB8+7                      ; RMR2: this page at 0, the ASIC's registers or the RAM at 0x4000
P_RAM   equ 0xA0+7
GA_M0   equ 0x80                        ; mode 0, both ROMs
GA_M1   equ GA_MODE1_LOUP
scrtop  equ 0xBC00                      ; the scenes' own variables
scrline equ 0xBC01
spsave  equ 0xBC03
irqv    equ 0xBC05
piccfg  equ 0xBC07                      ; (the skull: its table's RAM configuration)
        ifndef INSTEP
INSTEP  equ 28                          ; us from the interrupt of line 1 to the colours of line 3: 41 to 51 are clean on konCePCja
        endif
        org 0x0000
        ds 0x38-$
        push hl                         ; the interrupt: where (irqv) says; the picture's is only HALT's end
        ld hl,(irqv)
        ex (sp),hl
aret:   ret
        ds 0x100-$
start:  di
        ld sp,STACK
        ld hl,aret
        ld (irqv),hl
        ld a,P_ASIC
        ld (rompage),a
        call rm_set
        xor a                           ; no sound lists, no sprites, all black
        ld (ASIC_DCSR),a
        ld hl,ASIC_PAL
        ld de,ASIC_PAL+1
        ld bc,63
        ld (hl),a
        ldir
        ld hl,ASIC_SPR+4
        ld bc,16*256+8
1:      ld (hl),0
        ld a,l
        add a,c
        ld l,a
        djnz 1B
        ld a,P_RAM
        call rm_set
        ld a,GA_M0
        ld (garom),a
        call rm_set
        ld a,SKULLPG2                   ; the sprites' pixels, by way of the RAM
        ld hl,SKULL2
        ld de,0x4000
        call unpack
        ld a,P_ASIC
        call rm_set
        ld a,P_RAM
        ld hl,0x4000
1:      ld b,0x7F
        out (c),a                       ; read from the RAM,
        ld c,(hl)
        ld a,P_ASIC                     ; written to the ASIC, two a byte
        out (c),a
        push hl
        ld a,h
        and 7
        ld h,a
        add hl,hl
        set 6,h
        ld (hl),c
        inc l
        ld a,c
        rrca
        rrca
        rrca
        rrca
        ld (hl),a
        pop hl
        inc hl
        ld a,h
        cp 0x48
        ld a,P_RAM
        jr nz,1B
        ld hl,picspr
        ld de,ASIC_SPR
        ld a,16
2:      ld bc,4
        ldir
        ex de,hl
        ld (hl),SPR_X2Y1
        ld c,4
        add hl,bc
        ex de,hl
        dec a
        jr nz,2B
        ld a,P_RAM
        call rm_set
        ld a,SKULLPG0                   ; the RAM under this page is written only: by way of 0x4000
        ld hl,SKULL0
        ld de,0x4000
        call unpack
        ld hl,0x4000
        ld de,0
        ld b,h
        ld c,l
        ldir
        ld a,SKULLPG1
        ld hl,SKULL1
        ld de,0x4000
        call unpack
        call fgall                      ; (single cart: the tables part 1's black has not made yet: fadegen.inc)
        ld a,GA_M0+8                    ; (the upper ROM out: the tables are in the RAM at 0xC000)
        ld (garom),a
        call rm_set
; the screen's other shape, the syncs 312 lines apart all the time: this frame five rows shorter, the next
; sync five rows later in its frame
        ld hl,totall
        call reshape
        ld hl,0
        ld (tick),hl
        ld (sect),hl
        ld a,1
        ld (musmode),a
        ld a,P_ASIC
        call rm_set
        call seek
        ld hl,-1
        ld (tick),hl                    ; (the first frame: 0)

; ---- a frame: under the picture, some 2.5 ms: the tune, the next frame's table
frame:  ld bc,0x7FC0                    ; (the first 64 KB again: the table may have had banks 6 and 7 in)
        out (c),c
        ld sp,STACK
        ei                              ; (one that has come meanwhile goes)
        nop
        nop
        di
        ld hl,(tick)
        inc hl
        ld (tick),hl
        call music
        ld a,(tick)
        rrca
        call c,pad
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        ld hl,(tick)
        ld de,PICEND+1
        or a
        sbc hl,de
        jp nc,scrolls                   ; the next scene
        rrca                            ; up: part 1's last section, down: the next scene
        ld b,7
        jp c,away
        rrca
        jr nc,1F
        ld a,1
        call tosect
        jp scrolls
1:
        call whichone                   ; A = the table
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,pictabs                   ; (single cart: in the RAM, fadegen.inc's: its configuration, its lines, its head)
        add hl,de
        ld a,(hl)
        ld (piccfg),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        push de
        ld de,ASIC_PAL                  ; the pens as the first line has them, the border, the sprites'
        ld bc,64
        ldir
        pop hl
        ld a,(piccfg)
        ld c,a
        ld b,0x7F
        ld a,1
        ld (ASIC_PRI),a
        ei
        halt
; in step: line 1, every frame at the same microsecond
        out (c),c                       ; (its lines' RAM: 4 us)
        dup INSTEP-4
        nop
        edup
        ld sp,hl
        macro LINE one,two,three
        pop hl
        ld (ASIC_PAL+one),hl
        pop hl
        ld (ASIC_PAL+two),hl
        pop hl
        ld (ASIC_PAL+three),hl
        ld b,9
        djnz $
        nop
        nop
        nop
        endm
        PICLINES
        jp frame

; A = a section of the tune: there
tosect: ld (sect),a
        ld l,a
        ld h,0
        add hl,hl
        ld de,sect2at
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (tick),de
        jp seek
; from a later scene back to the first
topicture: xor a                        ; (the later scenes had the tables' RAM: made again)
        ld (FG_N),a
        call dark
        ld hl,toflat
        call reshape
        jp start

        include "scroll.asm"
        include "board.asm"
        include "zoom.asm"
        include "theend.asm"

; the next scenes' code, from its page into the RAM
cubes:  call ramcode
        ld hl,CUCAT
        ld de,0x8000
        ld bc,cubeend-0x8000
        ldir
        ld de,CUTEXTS
        ld bc,cutextend-CUTEXTS
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        jp cubecode
dots:   call ramcode
        ld hl,CUCAT+cubeend-0x8000+cutextend-CUTEXTS
        ld de,0x8000
        ld bc,dotsend-0x8000
        ldir
        ld de,DTMORE
        ld bc,dtmoreend-DTMORE
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        jp dotcode
curves: call ramcode
        ld hl,CUCAT+cubeend-0x8000+cutextend-CUTEXTS+dotsend-0x8000+dtmoreend-DTMORE
        ld de,0x8000
        ld bc,curvesend-0x8000
        ldir
        ld de,cv.CVMORE
        ld bc,cvmoreend-cv.CVMORE
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        jp cv.curvecode
; the tunnel's code for its lines into the RAM under the ROM, while the word before it stands; it is unpacked in the buffer nobody sees
; (the unpacker reads its own output).  A = that buffer, 0 or 1; 0x9000 to 0xA3FF is free
tunlines: push af
        ld a,TNBPG
        call rampage
        ld hl,TNBAT
        ld de,0x9000
        ld bc,TNBLEN
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ei
        pop af
        ld de,0x4000
        or a
        jr z,1F
        ld d,0xC0
1:      push de
        ld hl,0x9000
        call unzxp
        pop hl
        ld de,TNCODE
        ld bc,TNCLEN
        ldir
        ret
        assert TNBLEN <= 0x1400
tunnels: ld a,TNPG
        call rampage
        ld hl,TNAT
        ld de,0x8000                    ; (the three pieces of tunnel.asm)
        ld bc,0x0900
        ldir
        ld de,0x9590
        ld bc,0x0670
        ldir
        ld de,0x2800
        ld bc,0x0900
        ldir
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        jp 0x8000
; the discs' code, while the tune plays on
discs:  call bostill
        ld a,DCPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld hl,DCAT
        ld de,0x8000
        ld bc,DCLEN1
        ldir
        ld de,0x9000
        ld bc,DCLEN2
        ldir
        jp 0x8000
; the medal's: with no black frame between, if it goes on by itself
medals: ld a,MDPG
        call rampage
        ld hl,MDAT
        ld de,0x8000
        ld bc,MDLEN
        ldir
        jp 0x8000
; the ball's, while the tune plays on
balls:  call bostill
        ld a,BLPG
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld hl,BLAT
        ld de,0x8000
        ld bc,BLLEN
        ldir
        ld de,BLMORE
        ld bc,BLLEN2
        ldir
        jp 0x8000
ramcode: ld a,CUCPG
rampage: di
        ld b,UROM_PORT/256
        ld (uppage),a
        out (c),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ret

; ---- the screen after it: the tune goes on; left, right: its sections
choice: call dark
        ld a,P_RAM
        call rm_set
        ld bc,0x7FC0                    ; (single cart: the tune's screen into the RAM at 0xC000 here, where the skull's tables were)
        out (c),c
        ld a,GA_M0
        ld (garom),a
        call rm_set
        ld a,SKULLPG3
        ld hl,SKULL3
        ld de,0x4000
        call unpack
        ld hl,0x4000
        ld de,0xC000
        ld b,h
        ld c,l
        ldir
        ld a,GA_MODE1_LO
        ld (garom),a
        call rm_set
        ld hl,toflat
        call reshape
        ld a,P_ASIC
        call rm_set
        ld ix,0                         ; IXL = the tune's section: the last one that has begun
        ld hl,sect2at+2
5:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(tick)
        or a
        sbc hl,de
        pop hl
        jr c,6F
        inc ixl
        ld a,ixl
        cp NSECT-1
        jr nz,5B
6:
        ld hl,0xFFFF
        ld (ASIC_PAL+2),hl
        ld hl,0x0A88
        ld (ASIC_PAL+6),hl
1:
        ld b,0xF5
3:      in a,(c)
        rra
        jr c,3B
4:      in a,(c)
        rra
        jr nc,4B
        ld hl,(tick)
        inc hl
        ld (tick),hl
        ld de,ENBEGIN
        or a
        sbc hl,de
        jp nc,theend                    ; the last scene
        call music
        call pad
        ld hl,pad_new
        ld a,(hl)
        ld (hl),0
        ld c,a
        ld b,7
        rrca
        jr c,away
        bit 1,c                         ; down: the last scene too
        ld a,NSECT-1
        jr nz,9F
        ld a,ixl
        bit 2,c
        jr z,8F
        dec a
        jp m,1B
        jr 9F
8:      bit 3,c
        jr z,1B
        inc a
        cp NSECT
        jr nc,1B
9:      ld ixl,a
        call tosect
        jp 1B

; B = the section: the screen as everyone else has it, then the first block
away:   push bc
        call dark
        xor a
        ld (ASIC_DCSR),a
        ld e,10
2:      ld c,e
        xor a
        call psgw
        dec e
        ld a,e
        cp 7
        jr nz,2B
        ld a,P_RAM
        call rm_set
        ld a,GA_MODE1_LO
        call rm_set
        ld hl,toflat
        call reshape
        pop af
        or 0x80
        ld i,a
        ld hl,gostub
        ld de,STUB
        ld bc,gostubend-gostub
        ldir
        jp STUB
; (blocks.inc's goblock, but this is not page 0: that one has to be at 0 first, for the switch and after it)
        ifdef PMAPINC
D2BLKN  equ D2BLK
D1BLKN  equ PBLK0
        else
D2BLKN  equ 0
D1BLKN  equ 0
        endif
gostub: ld bc,0x7F00+0xA0                ; (the cart's page 0: the PicoGX's read is of it)
        out (c),c
        ld a,i
        and 0x7F
        jr nz,1F
        ld a,(0x3FFF-D2BLKN)            ; section 0, the end: disk 2's kernel there, D2BLK's, or the opening again (disk 1's own cart)
        jp 0
1:      ld a,(0x3FFF-D1BLKN)            ; a section of part 1 (up): disk 1's block 0, its kernel goes on to it (the single cart:
        jp 0                            ; disk 2's page 0 there hops to it, I kept)
gostubend:
; no colours, no sprites
dark:   ld hl,ASIC_PAL
        ld de,ASIC_PAL+1
        ld bc,63
        ld (hl),0
        ldir
        ld hl,ASIC_SPR+4
        ld bc,16*256+8
1:      ld (hl),0
        ld a,l
        add a,c
        ld l,a
        djnz 1B
        ret

; (tick) -> A = which of the tables
whichone: ld hl,(tick)
        ld de,PICIN
        or a
        sbc hl,de
        ld a,0
        ret c
        ld de,PICOUT-PICIN
        sbc hl,de
        jr nc,1F
        add hl,de                       ; from 14 down to 0
        ld de,PICSTEP
        ld b,14
        jr 2F
1:      ld de,PICSTEP2                  ; then 1 to 14 steps darker
        ld b,13
        call 2F
        cp 15
        ret z
        push af
        ld hl,(tick)
        ld de,PICEND
        or a
        sbc hl,de
        pop bc
        ld a,0
        ret nc
        ld a,b
        add a,15
        ret
2:      ld c,1                          ; 1 + HL / DE, B more at most
3:      or a
        sbc hl,de
        ld a,c
        ret c
        inc c
        djnz 3B
        ld a,c
        ret

; HL = this frame's rows - 1, the milliseconds until the next one has begun, then registers and values, 0xFF
reshape: ld b,0xF5                      ; a sync's begin
1:      in a,(c)
        rra
        jr c,1B
2:      in a,(c)
        rra
        jr nc,2B
        ld bc,0xBC04
        out (c),c
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        ld b,(hl)
        inc hl
3:      ld c,0
4:      dec c                           ; 256 x 4 us
        jr nz,4B
        djnz 3B
5:      ld a,(hl)
        cp 0xFF
        ret z
        inc hl
        ld bc,0xBC00
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        jr 5B
totall: defb 33, 4, 7,35, 4,38, 6,34, 1,37, 2,44, 12,0x0C, 13,0, 0xFF
toflat: defb 43, 7, 7,30, 4,38, 6,25, 1,40, 2,46, 12,0x30, 13,0, 0xFF

; A = a page (0x80 and more), HL in it -> DE
unpack: ld b,UROM_PORT/256
        out (c),a
        ld (uppage),a
        jp unzxp

        include "blocks.inc"
        include "plus_lib.inc"
        include "unzxp.inc"
        include "tune2/mtables.inc"     
        include "music.inc"
        include "picture.inc"
        include "picgen.inc"
        include "fadegen.inc"
        include "scroll.inc"
        include "board.inc"
        include "zoom.inc"
        include "cube.inc"
        include "tunnel.inc"
        include "dischead.inc"
        include "medhead.inc"
        include "ballhead.inc"
        include "theend.inc"
        assert $ <= 0x3FFC
        ds 0x4000-$
        disp 0x8000                     ; what runs in the RAM: behind the page in the file
        include "cube.asm"
cubeend:
        ent
        disp CUTEXTS
        include "cubetext.inc"
cutextend:
        ent
        disp 0x8000
        include "dots.asm"
dotsend:
        ent
        disp DTMORE
        include "../dots/setup.asm"
dtmoreend:
        ent
        disp 0x8000
        include "curves.asm"
curvesend:
        ent
        disp cv.CVMORE
        include "../curves/setup.asm"
cvmoreend:
        ent
        assert cubeend-0x8000+cutextend-CUTEXTS+dotsend-0x8000+dtmoreend-DTMORE+curvesend-0x8000+cvmoreend-cv.CVMORE <= CUROOM
        assert cutextend <= scrtop && dtmoreend <= scrtop && cvmoreend <= scrtop
