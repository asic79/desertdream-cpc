; The desert's last part, the third 512 KB block of the .xpr: the second (poc/egypt) goes over to it while
; the blast is black.  The tune goes on as it does there: its data are in the same pages, its
; variables where the opening has them (shared.inc).
; Four views (ending.py): the door in the pyramid, the ship, the missiles, the chase.  Their pictures come from
; two pages that run at 0x0000: flight.asm's pyramids and ship.asm's ship; each has its own tables in
; the same RAM, put there at the cut.  The missiles are hardware sprites (melon.asm).  The flashes and the last
; fade are the interrupt's: at their very frame.
; RAM as in poc/egypt.  Build: tools/build_part1.sh
        define SIDV                     ; (music.inc: the melody as pulses by the sound DMA)
        define SCENEROM                 ; (music.inc: the main program reads the upper ROM too)
        include "plus.inc"
        include "shared.inc"
VARS    equ 0x8E00
NOPS    equ 20
ISTACK  equ 0xBF00
WINTOP  equ 16                          ; the window: 160 lines from here on
BLUE    equ 0x0F39                      ; the sky (colours here: blue, red, green, a nibble each)
        org 0x0000
        di
        ld sp,0xBFFE
        jp start
        ds 0x38-$
LOWOFF  equ 0x8FDE                      ; (egypt.asm's: this kernel's head is that page's, so it has LOWRAM too; 0 here always)
        define LOWRAM
        macro FRAMEMID
        call melframe
        endm
        macro BANDHL
        ld hl,(bandp)
        ld a,(flash)
        or a
        jr z,1F
        ld hl,oneband
1:
        endm
        include "kernel.inc"

; ---- from the interrupt, for the frame that begins: the pictures' colours, or one for all: black before
; the first flash, white in a flash and until there is a picture, and in the end from white to black
fades:  call allone
        ld a,0
        jr nc,1F
        ld (oneband+1),hl
        ld (oneband+4),hl
        ld (inks+2),hl
        ld (inks+4),hl
        ld (inks+6),hl
        inc a
        jr 2F
1:      ld hl,(vinks)
        ld de,inks+2
        ld bc,6
        ldir
        ld h,a
        ld l,a
2:      ld (flash),a
        ld (inks),hl
        ld (border),hl
        ret
; carry: HL = the one colour
allone: ld de,(tick)
        inc de                          ; (it is for the frame that begins)
        ld hl,BEGIN-1
        or a
        sbc hl,de
        ccf
        ld hl,0
        ret c
        ld hl,CRASH-1
        sbc hl,de
        jr c,3F
        ld a,(shown)
        or a
        ld hl,0x0FFF
        scf
        ret z
        ld hl,BEGIN+FULL-1
        sbc hl,de
        ccf
        jr c,1F
        ld hl,FLASH-1
        or a
        sbc hl,de
        ret nc
        ld hl,FLASH+FULL-1
        or a
        sbc hl,de
        ccf
        ret nc
1:      ld hl,0x0FFF
        ret
3:      ld hl,-CRASH+6                  ; 15 steps, 8 ticks each, from the tenth on
        add hl,de
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,16
        sub l
        jr c,4F
        inc h
        dec h
        jr nz,4F
        cp 16
        jr c,5F
        dec a
        jr 5F
4:      xor a
5:      ld h,a
        rlca
        rlca
        rlca
        rlca
        or h
        ld l,a
        scf
        ret

; ---- come from the other block, right after a frame's interrupt; the tune's lists play on
start:  ld a,i                          ; a reset with this block in the slot: the opening first
        rla
        ld a,0
        ld hl,0x3FFF
        jp nc,goblock
        ld a,RMR2_P0
        ld (rompage),a
        ld b,0x7F
        out (c),a
        ld a,GA_MODE1_LO
        ld (garom),a
        ld (newga),a
        out (c),a
        xor a
        ld (LOWOFF),a
        ld (FG_N),a                     ; (part 2's skull tables: none made yet, fadegen.inc)
        ld hl,VARS
        ld de,VARS+1
        ld bc,varend-VARS-1
        ld (hl),0
        ldir
        ld hl,onerom                    ; black everywhere, whatever is on the screen
        ld de,oneband
        ld bc,7
        ldir
        ld hl,oneband
        ld (bandp),hl                   ; (until there is a picture)
        inc hl
        inc hl
        inc hl
        ld (rptr),hl                    ; the next interrupt's
        ld hl,0
        ld (rnext),hl
        ld a,1
        ld (flash),a
        ld a,15
        ld (white),a
        ld hl,lists
        ld (b_to),hl
        ld hl,skies
        ld (colours),hl
        ld hl,farrom
        ld de,farcode
        ld bc,farend-farrom
        ldir
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_PAL
        ld de,ASIC_PAL+1
        ld bc,33
        ld (hl),0
        ldir
        ld a,WINTOP-2
        ld (ASIC_PRI),a
        call meloff                     ; no sprites
        ld a,RMR2_P0
        call rm_set
        ld a,25                         ; all rows
        ld bc,0xBC06
        out (c),c
        inc b
        out (c),a
        ld hl,(tick)
        ld (f_was),hl
        im 1
        ei

; ---- the colours, if anything about them changed, and the next picture
main:   call controls
        ld hl,(tick)
        ld de,ENDFROM                   ; before this block: the pad, or the tune began again
        or a
        sbc hl,de
        jp c,back
        ld hl,(tick)                    ; all is black, the tune is over: part 2
        ld de,PART2
        or a
        sbc hl,de
        jp nc,topart2
        call whiteness
        ld hl,fresh
        ld a,(hl)
        or a
        jr z,1F
        ld (hl),0
        call allbands
        call viewpens
        call useband
        ld hl,(pensto)
        ld (vinks),hl
        ld hl,vtime                     ; (until it is in use: a picture that is ready may bring the next)
        ld a,(hl)
2:      cp (hl)
        jr z,2B
        call whiter                     ; the sprites' with the pens', not before them
1:      ld hl,(tick)                    ; (single cart: in the black no more pictures, but part 2's skull tables, one a frame)
        ld de,FADEGO
        or a
        sbc hl,de
        jr c,3F
        ld a,(FG_N)
        cp PICN
        call c,fgone
        jr 4F
3:      call flight
        ld a,(drew)                     ; (it has waited for its frame)
        or a
        jr nz,main
4:      ld hl,vtime
        ld a,(hl)
1:      cp (hl)
        jr z,1B
        jr main

; (white): no colour is darker than that: 15 in a flash, from then on a step less every 3 ticks
whiteness: ld hl,(tick)
        ld de,FLASH
        or a
        sbc hl,de
        jr nc,1F
        ld de,FLASH-BEGIN
        add hl,de
        jr c,1F
        ld hl,0
1:      ld de,FULL-3                    ; (the first step: one less)
        ld b,15
        or a
        sbc hl,de
        jr c,3F
        ld de,3
2:      or a
        sbc hl,de
        jr c,3F
        djnz 2B
3:      ld a,b
        ld hl,white
        cp (hl)
        ret z
        ld (hl),a
        ld a,1
        ld (fresh),a
        ret

; one picture
flight: ld a,(m_done)                   ; nothing more to draw
        or a
        jp nz,still
        ld hl,(tick)                    ; it will show about as long from now as the last one took
        ld de,(f_was)
        ld (f_was),hl
        push hl
        or a
        sbc hl,de
        ld a,h
        or a
        ld a,l
        pop hl
        jr nz,1F
        cp 24
        jr c,2F
1:      ld a,2
2:      ld e,a
        ld d,0
        add hl,de
        ld (f_tick),hl
        ld de,CRASH
        or a
        sbc hl,de
        jr c,1F
        ld a,1
        ld (m_done),a
        jr still
1:      call whichview
        ld a,(newr12)                   ; the buffer not seen, or not for long (the pages wait)
        rlca
        rlca
        and 0x80
        xor 0xC0
        ld (buf),a
        ld a,(coming)                   ; whose page
        or a
        jr z,still
        ld e,a
        ld d,0
        ld hl,engines-1
        add hl,de
        ld a,(hl)
        ld hl,engine
        cp (hl)
        jr z,1F
        ld (hl),a
        push af
        if ENFLYSET = ENFLYPG+1 && ENSHIPSET = ENSHIPPG+1
        add a,0x80+1                    ; another one than before: what it wants in the RAM (from the upper ROM: the next page)
        else
        cp ENFLYPG                      ; (the single cart: its setup page, the cart's, ending.py's)
        ld a,0x80+ENFLYSET
        jr z,ensetd
        ld a,0x80+ENSHIPSET
ensetd:
        endif
        ld de,0xC100
        call farup
        pop af
1:      add a,0xA0
        call farcode
        ld a,(drew)
        or a
        ret z
        ld a,(coming)
        ld hl,shown
        cp (hl)
        call nz,newview
        call allbands
        call viewpens
        ld a,(buf)                      ; all of it from the next frame on
        rrca
        rrca
        and 0x30
        ld c,a
        ld a,(coming)
        ld e,a
        ld d,a
        ld hl,(b_to)
        ld ix,(pensto)
        di                              ; (far less than a line: the colours' interrupt may wait)
        ld (bandp),hl
        ld a,c
        ld (newr12),a
        ld (vinks),ix
        ld (shown),de                   ; (m_view)
        ei
        ld a,l
        xor LISTLEN
        ld l,a
        ld (b_to),hl
        ret
still:  xor a
        ld (drew),a
        ret

; the list made last: from the next frame on; and a window all in one colour
onerom: defb WINTOP-2
        defw 0
        defb 200
        defw 0
        defb 0

        include "bands.inc"

; from RAM: a scene's page, A = 0xA0 + its number
farrom: ld (rompage),a
        ld b,0x7F
        out (c),a
        call 0x100
        ld a,RMR2_P0
        ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
farend:
        include "farup.inc"

farrom_: ld (garom),a
        ld b,0x7F
        out (c),a
        ret

        include "melon.asm"
FADEGO  equ 11860                       ; (ending.py's BLACK + 3: all black)
        include "picgen.inc"
        include "fadegen.inc"

; part 2's first page, in this block; for good
topart2: di
        ld a,0xA0+PART2PAGE
        call farcode
; ---- the pad: up / down the tune's section
controls: ld hl,pad_new
        di
        ld c,(hl)
        ld (hl),0
        ei
        ld a,(sect)
        bit 0,c
        jr z,3F
        dec a
        jp p,5F
        ld a,NSECT-1
        jr 5F
3:      bit 1,c
        ret z
        inc a
        cp NSECT
        jr nc,topart2                   ; (down from the last one)
5:      ld (sect),a
        di
        ld l,a
        ld h,0
        add hl,hl
        ld de,sectat
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (tick),de
        ld hl,-TUNE0                    ; (block 0's sections: that block finds them in the tune itself, as it comes in; their page need
        add hl,de                       ; not be in this block, the single cart has another disk's there, and the tune plays on till then)
        call c,seek
        xor a
        ld (m_done),a
        ei
        ret
; an earlier one's: the desert's if it is in it, the opening's
back:   call nomelon
        ld a,(sect)
        ld hl,(tick)
        ld de,FIRST
        or a
        sbc hl,de
        ld hl,0x3FFE
        jr nc,2F
        di                              ; silence
        ld a,RMR2_P0_ASIC
        call rm_set
        xor a
        ld (ASIC_DCSR),a
        ld a,RMR2_P0
        call rm_set
        ld e,10
1:      ld c,e
        xor a
        call psgw
        dec e
        ld a,e
        cp 7
        jr nz,1B
        ld a,(sect)
        ld hl,(tick)                    ; (the tune came round by itself: its first section)
        ld b,a
        ld a,h
        or a
        ld a,b
        ld hl,0x3FFF
        jr nz,2F
        ld a,(tick)
        cp 100
        ld a,b
        jr nc,2F
        xor a
2:      jp goblock

        include "blocks.inc"
        include "plus_lib.inc"
        include "music.inc"
        include "mtables.inc"
        include "egypt.inc"
        include "ending.inc"
        assert $ <= 0x3FFC
        ds 0x4000-$

        org VARS
lists:  ds 128                          ; two, LISTLEN apart
LISTLEN equ 64
; flight.asm's (flysym.inc) at the same places in egypt.asm and ending.asm: one page of its code serves both (single cart)
horizon: defb 0
spread: defb 0
style:  defb 0                          ; 1: a text is there (none in the ending)
drew:   defb 0
top:    defb 0                          ; the first line of the window a new picture has changed
buf:    defb 0
f_was:  defw 0
f_tick: defw 0
bandp:  defw 0                          ; the interrupt's,
b_to:   defw 0                          ; the next one
oneband: ds 7
edge:   defw 0                          ; above and below the window
white:  defb 0
fresh:  defb 0                          ; the colours are to be made again
colours: defw 0
engine: defb 0                          ; whose tables are in the RAM
farcode: ds farend-farrom
shown:  defb 0                          ; the view seen, 1 to 4; 0: none (melon.asm)
m_view: defb 0                          ; its stream goes on up to this one
coming: defb 0                          ; the one being made
v_cut:  defw 0                          ; it may be made ready from then on,
v_from: defw 0                          ; shown from then on
flash:  defb 0                          ; 1: all is white
pens:   ds 12                           ; a picture's three, twice:
pensto: defw 0                          ; those made next,
vinks:  defw 0                          ; those seen
m_tick: defw 0                          ; the stream's next piece: for which tick,
m_mpage: defb 0                         ; where
m_ptr_: defw 0
m_done: defb 0                          ; 1: the last picture is seen
m_busy: defb 0                          ; 1: the main program is at it
m_x:    defw 0                          ; the missiles' places,
m_y:    defb 0
m_x2:   defw 0                          ; 
m_y2:   defb 0
m_lay:  defw 0                          ; the sprites there are; those of the last frame
m_last: defw 0
m_r12:  defb 0                          ; (the melon's)
varend:
        assert $ <= 0x8F00
        assert (lists&127) == 0
