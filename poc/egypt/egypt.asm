; The desert, the second 512 KB block of the .xpr: the opening (poc/intro) goes over to it while
; all is white.  The tune goes on: its data are in the same pages here, its variables where the
; opening has them (shared.inc, from intro.sym), so nothing of it is set up again.
; The background is colours by lines (poc/desert), worked out live from where the horizon is and
; how high the eye: pen 0 only.
; The flight over the pyramids is a page of its own (flight.asm); here its colours, its typed
; texts and the change of pictures.
; RAM: 0x8E00 variables, 0x8F00 those of the opening, 0x8400 line addresses, 0xA400 the sound
; DMA's lists, stacks below 0xC000; the screens are 0x4000 and 0xC000; the rest is the flight's.
; Build: tools/build_part1.sh
        define SIDV                     ; (music.inc: the melody as pulses by the sound DMA)
        include "plus.inc"
        include "shared.inc"
VARS    equ 0x8E00
LINES_  equ 0x8400
NOPS    equ 20
ISTACK  equ 0xBF00
        ifdef FLYSETPGL
fly_setpg equ FLYSETPGL                 ; (the build's own page, for tools/test_flight.py: FLYSETPG is the cart's)
        else
fly_setpg equ FLYSETPG                  ; (the build's, for tools/test_flight.py)
        endif
fly_setorg equ FLYSETORG
LOWOFF  equ 0x8FDE                      ; 4: the main program's code is in the RAM under the lower ROM (kernel.inc's LOWRAM; flight.asm's
                                        ; UNIRAM and farup.inc's before it); the ending's kernel has the same
RAMCODE equ 0xB400                      ; rtcode.asm's code in the RAM (after the sound's lists, 0xA400 + 3 x 0x500): its jumps
RT_IDLE equ RAMCODE                     ; (from the flight's setup on, flying 2)
RT_NEED equ RAMCODE+3
RT_RUN  equ RAMCODE+6
FBUF    equ 0xA200                      ; the far ship's picture unpacked (512 bytes: under the sound's lists, after the flight's FILL)
WINTOP  equ 16                          ; the window: 160 lines from here on
BLUE    equ 0x0F39                      ; the sky (colours here: blue, red, green, a nibble each)
        org 0x0000
        di
        ld sp,0xBFFE
        jp start
        ds 0x38-$
        define LOWRAM
        macro FRAMEMID
        call melframe
        call blframe
        endm
        macro BANDHL
        ld hl,(bandp)
        ld a,(flash)
        or a
        jr z,1F
        ld hl,wband                     ; (its copy in the RAM: the colours' interrupts read it with the lower ROM out too)
1:
        endm
        include "kernel.inc"

; the text: its white and its shadow leave the sky's colour step by step
fades:  ld a,(bl_on)                    ; the blast's colours are its own
        or a
        ret nz
        call flashes
        ld a,(seen)                     ; the flight's
        or a
        jr z,1F
        ld a,(flash)
        or a
        ld hl,0x0FFF
        jr nz,4F
        ld hl,(vinks)
        ld de,inks+2
        ld bc,6
        ldir
        jr 3F
1:      ld a,(goal)
        ld hl,level
        cp (hl)
        jr z,2F
        jr c,1F
        ld a,(hl)                       ; in: a step every other frame; out: each
        inc a
        ld bc,(tick)
        bit 0,c
        jr z,2F
        ld (hl),a
        jr 2F
1:      dec (hl)
2:      ld a,(hl)
        ld (f_lv),a
        ld a,(white)                    ; all white still
        cp 15
        ld hl,0x0FFF
        jr z,4F
        ld hl,(f_lv)
        ld h,0
        add hl,hl                       ; three colours, made beforehand for each step
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,textinks
        add hl,de
        ld de,inks+2
        ld bc,6
        ldir
        jr 3F
4:      ld (inks+2),hl
        ld (inks+4),hl
        ld (inks+6),hl
3:      ld hl,(edge)
        ld (inks),hl
        ld (border),hl
        ret

whiteband: defb WINTOP-2                ; a flash: the window's colours
        defw 0x0FFF
        defb WINTOP-2+160
        defw 0
        defb 200
        defw 0
        defb 0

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
        ld hl,VARS
        ld de,VARS+1
        ld bc,varend-VARS-1
        ld (hl),0
        ldir
        xor a                           ; (rtcode.asm's: none of its code in the RAM yet; the flight's setup puts it there)
        ld (LOWOFF),a
        ld hl,whiteband                 ; (the flash's list in the RAM: kernel.inc's LOWRAM)
        ld de,wband
        ld bc,10
        ldir
        ld hl,0x0FFF                    ; white everywhere, whatever is on the screen
        ld (edge),hl
        ld (rnext),hl
        ld (bandp),hl                   ; (below)
        ld a,15
        ld (white),a
        ld hl,lists
        ld (b_to),hl
        ld hl,skycairo
        ld (colours),hl
        ld hl,farrom
        ld de,farcode
        ld bc,farend-farrom
        ldir
        call allbands
        call useband                    ; (rnext, and the next interrupt's line from the list)
        ld hl,(bandp)
        inc hl
        inc hl
        inc hl
        ld (rptr),hl
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,ASIC_PAL
        ld b,17
1:      ld (hl),0xFF
        inc hl
        ld (hl),0x0F
        inc hl
        djnz 1B
        ld a,WINTOP-2
        ld (ASIC_PRI),a
        ld hl,ASIC_SPR+4                ; no sprites
        ld de,8
        ld b,16
1:      ld (hl),0
        add hl,de
        djnz 1B
        ld a,RMR2_P0
        call rm_set
        ld a,25                         ; all rows
        ld bc,0xBC06
        out (c),c
        inc b
        out (c),a
        ld hl,script
        ld (evp),hl
        ld hl,0
        ld (last),hl
        im 1
        ei
        ld hl,0                         ; lines: 8 a character row of 80 bytes
        ld de,LINES_
        ld b,200
2:      ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        dec d
        inc e
        ld a,h
        add a,8
        ld h,a
        bit 6,a
        jr z,3F
        push bc
        ld bc,0xC050
        add hl,bc
        pop bc
3:      djnz 2B
        ld hl,0x4000
        call empty
        ld hl,0xC000
        call empty

; ---- what the script says; then the colours, if anything about them changed
main:   call controls
        ld hl,(tick)
        ld de,FIRST                     ; before this block: the tune began again
        or a
        sbc hl,de
        jp c,back
        add hl,de
        ld de,ENDFROM
        sbc hl,de
        jp nc,goending
        add hl,de
        ld de,(last)
        ld (last),hl
        or a
        sbc hl,de
        jr nc,ev
        ld hl,script
        ld (evp),hl
ev:     ld hl,(evp)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(last)
        or a
        sbc hl,de
        pop hl
        jr c,nomore
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (evp),hl
        ld b,0
        ld hl,acts
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld bc,ev
        push bc
        jp (hl)
nomore: ld a,(bl_on)
        or a
        jr z,1F
        call blast
        jr 3F
1:      call farship
        call whiteness
        ld hl,fresh
        ld a,(hl)
        or a
        jr z,1F
        ld (hl),0
        call allbands
        call viewpens
        call useband
        call whiter
        ld hl,vtime                     ; (until it is in use: a picture that is ready may bring the next)
        ld a,(hl)
2:      cp (hl)
        jr z,2B
1:      ld a,(flying)
        cp 2
        jr nz,1F
        call flight
        ld a,(drew)                     ; (it has waited for its frame)
        or a
        jp nz,main
1:
3:      ld hl,vtime
        ld a,(hl)
        push af
        ld a,(flying)                   ; (single cart: a step of a typed text's unpacking, rtcode.asm)
        cp 2
        call z,RT_IDLE
        pop af
        ld hl,vtime
1:      cp (hl)
        jr z,1B
        jp main

A_EDGE  equ 0
A_VIEW  equ 2
A_TEXT  equ 4
A_GOAL  equ 6
A_FLY   equ 8
A_BLAST equ 10
acts:   defw edges,view,text,goals,fly,blasts
        macro EV when,what,arg
        defw when
        defb what
        defw arg
        endm
script: EV 0,A_FLY,0
        EV 0,A_EDGE,0x0FFF
        EV 0,A_GOAL,0
        EV 0,A_VIEW,v_cairo
        EV 0,A_TEXT,0
        EV 4325,A_EDGE,0
        EV 4366,A_TEXT,cairo
        EV 4368,A_GOAL,15
        EV 4420,A_FLY,1                 ; (what it wants in the RAM)
        EV 5016,A_GOAL,0
        EV 5032,A_TEXT,1
        EV 5032,A_FLY,2
        EV 9040,A_BLAST,1               ; (all is white)
        EV 0xFFFF,0,0
; a view: the horizon's line in the window, the eye's height (egypt.py), the colours
v_cairo: defb 112,HCAIRO
        defw skycairo

edges:  di
        ld (edge),de
        ei
fresh1: ld a,1
        ld (fresh),a
        ret
view:   ex de,hl
        ld a,(hl)
        ld (horizon),a
        inc hl
        ld a,(hl)
        ld (spread),a
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (colours),hl
        jr fresh1
goals:  ld a,e
        ld (goal),a
        ret

; (white): 15, from WHITE on a step less every 2 ticks: no colour is darker than that; from MELWHITE
; on a step more every 2, + 0x80: so much is added to each
whiteness: ld hl,(tick)
        ld de,MELWHITE
        or a
        sbc hl,de
        jr c,3F
        srl h
        rr l
        ld a,h
        or a
        ld a,0x80+15
        jr nz,2F
        ld a,l
        cp 15
        jr c,4F
        ld a,15
4:      or 0x80
        jr 2F
3:      ld hl,(tick)
        ld de,WHITE
        or a
        sbc hl,de
        ld a,15
        jr c,2F
        srl h
        rr l
        ld a,h
        or a
        jr nz,1F
        ld a,14
        sub l
        jr nc,2F
1:      xor a
2:      ld hl,white
        cp (hl)
        ret z
        ld (hl),a
        cp 0x80
        jp c,fresh1
        and 15                          ; what is around the window too
        ld h,a
        rlca
        rlca
        rlca
        rlca
        or h
        ld l,a
        ld (edge),hl
        jp fresh1

        include "bands.inc"

; ---- DE = a text: line, byte, bytes wide, lines, then its pixels; into both screens, in the
; sky's colour still; 0 = none, both empty; 1 = the caption taken away
text:   ld a,d
        or e
        jr nz,1F
        ld hl,0x4000
        call empty
        ld hl,0xC000
        jp empty
1:      dec de
        ld a,d
        or e
        ld (t_wipe),a                   ; 0: so
        inc de
        jr nz,1F
        ld de,cairo
1:      push de
        ld a,0x40
        call 2F
        pop de
        ld a,0xC0
2:      ld (t_buf),a
        ex de,hl
        ld a,(hl)                       ; line
        inc hl
        ld iyl,a
        ld a,(hl)
        inc hl
        ld iyh,a
        ld c,(hl)                       ; bytes
        inc hl
        ld b,(hl)
        inc hl
3:      push bc
        ld d,LINES_/256
        ld e,iyl
        ld a,(de)
        add a,iyh
        ld b,a
        inc d
        ld a,(de)
        adc a,0
        ld d,a
        ld a,(t_buf)
        or d
        ld d,a
        ld e,b
        ld b,0
        ld a,(t_wipe)
        or a
        jr nz,4F
        ld h,d
        ld l,e
        inc de
        dec bc
        ld (hl),a
4:      ldir
        inc iyl
        pop bc
        djnz 3B
        ret
; HL = a screen
empty:  ld d,h
        ld e,1
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ret

; ================================================================ the flight
; E = 0: none; 1: make ready; 2: from here on, over empty screens
fly:    ld a,e
        ld (flying),a
        dec a
        jr z,2F
        dec a
        jr z,1F
        xor a
        ld (seen),a
        call nomelon
        jp blastoff
1:      ld hl,skies
        ld (colours),hl
        ld hl,(tick)
        ld (f_was),hl
        ret
2:      ld a,0x80+FLYSETPG              ; its code and tables for the RAM (from the upper ROM: in the far ship's
        ld de,FLYSETORG                 ; second page, single cart; the build's -D)
        jp farup
; one picture, or a letter
flight: ld hl,(tick)                    ; it will show about as long from now as the last one took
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
        call whichview
        ld a,(m_done)                   ; nothing more to draw
        or a
        jr z,1F
        xor a
        ld (drew),a
        ret
1:      call whichtext
        ld a,(newr12)                   ; the buffer not seen, or not for long (flight.asm waits)
        rlca
        rlca
        and 0x80
        xor 0xC0
        ld (buf),a
        ld a,(coming)
        or a
        ld a,0xA0+FLYPAGE
        jr z,1F
        ld a,0xA0+MELCODE
1:      call farcode
        ld a,(drew)
        or a
        jr z,still
        call letters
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
        ld a,1
        di                              ; (far less than a line: the colours' interrupt may wait)
        ld (seen),a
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
        ld hl,(f_tick)                  ; the last picture: the fade to white goes on at every frame
        ld de,MELEND
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (m_done),a
        ret
; nothing moves: the text goes on in both
still:  ld hl,(tick)
        ld (f_tick),hl
        call whichtext
        ld a,(style)
        or a
        ret z
        ld ix,typed_a
        ld c,0x40
        call typing
        ld ix,typed_b
        ld c,0xC0
        jp typing

; (f_tick) -> (style): 1 if a text is there, (t_of) its record, (t_due) how much of it
whichtext: ld hl,texts
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        inc a
        jr z,3F                         ; the last
        push hl
        ld hl,(f_tick)
        or a
        sbc hl,de
        ld b,h
        ld c,l                          ; since its begin
        pop hl
        jr c,3F
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(f_tick)
        or a
        sbc hl,de
        pop hl
        jr c,2F
        ld de,5                         ; over
        add hl,de
        jr 1B
2:      ld (t_of),hl
        inc hl
        inc hl
        inc bc
        ld a,b
        or a
        ld a,(hl)                       ; all of it at most
        jr nz,2F
        cp c
        jr c,2F
        ld a,c
2:      ld (t_due),a
        ld a,1
        ld (style),a
        ret
3:      xor a
        ld (style),a
        ret

; ---- over the new picture all the letters so far: as code if there are pages of it
letters: ld ix,typed_a
        ld a,(buf)
        ld c,a
        rlca
        jr nc,1F
        ld ix,typed_b
1:      ld (ix+0),0
        ld a,(style)
        or a
        ret z
        ld hl,(t_of)
        inc hl
        inc hl
        ld a,(t_due)
        cp (hl)
        jr nz,typing
        inc hl
        ld d,(hl)                       ; the first page, how many
        inc hl
        ld e,(hl)
        inc e
        dec e
        jr z,typing
        ld (ix+0),a
2:      push de                         ; piece D: tpieces, its page and where it starts
        ld l,d
        ld h,0
        ld b,h
        ld c,l
        add hl,hl
        add hl,bc
        ld bc,tpieces
        add hl,bc
        ld a,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        bit 7,a
        jr z,1F
        and 1                           ; (in the RAM: RAM0 / RAM1, flight.py; there all of it now, if not yet)
        call RT_NEED
        call RT_RUN
        jr 3F
1:      ld (farcode+farcall+1-farrom),bc
        add a,0xA0
        call farcode
3:
        ld hl,0x100
        ld (farcode+farcall+1-farrom),hl
        pop de
        inc d
        dec e
        jr nz,2B
        ret
; IX = a buffer's: how much is typed there, where the next is, its byte and line; C = the buffer
typing: ld a,(ix+0)
        or a
        jr nz,1F
        ld hl,(t_of)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (ix+1),e
        ld (ix+2),d
        ld (ix+3),TEXTX
        ld (ix+4),TEXTY
1:      ld a,(t_due)
        cp (ix+0)
        ret z
        ret c
        inc (ix+0)
        ld l,(ix+1)
        ld h,(ix+2)
        ld a,(hl)
        inc hl
        ld (ix+1),l
        ld (ix+2),h
        or a
        jr nz,2F
        ld (ix+3),TEXTX
        ld a,(ix+4)
        add a,PITCH
        ld (ix+4),a
        jr 1B
2:      sub 2
        call nc,letter
        inc (ix+3)
        inc (ix+3)
        jr 1B
; A = a letter: 10 lines of 8 pixels, white (pen 1), its shadow (pen 2) one to the right and down
letter: ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        ld de,font
        add hl,de
        ld b,11
        ld d,(ix+4)
        ld e,0                          ; E = the line above, one to the right
1:      push bc
        ld a,b
        dec a
        jr z,2F                         ; (the last: the shadow alone)
        ld a,(hl)
2:      ld (l_white),a
        ld b,a
        cpl
        and e
        ld (l_dark),a
        srl b
        ld e,b                          ; (for the next line)
        push hl
        push de
        ld l,d
        ld h,LINES_/256
        ld a,(hl)
        add a,(ix+3)
        ld e,a
        inc h
        ld a,(hl)
        adc a,0
        or c
        ld h,a
        ld l,e
        ld a,(l_white)                  ; the left four
        and 0xF0
        ld e,a
        ld a,(l_dark)
        rrca
        rrca
        rrca
        rrca
        and 0x0F
        call four
        inc hl
        ld a,(l_white)
        rlca
        rlca
        rlca
        rlca
        and 0xF0
        ld e,a
        ld a,(l_dark)
        and 0x0F
        call four
        pop de
        pop hl
        pop bc
        inc hl
        inc d
        djnz 1B
        ret
; E = white << 4, A = shadow: four pixels over what is at HL
four:   or e
        ret z
        ld e,a
        rrca
        rrca
        rrca
        rrca
        or e                            ; which of them, in both nibbles
        cpl
        and (hl)
        or e
        ld (hl),a
        ret
; from RAM: a scene's page, A = 0xA0 + its number
farrom: ld (rompage),a
        ld b,0x7F
        out (c),a
farcall: call 0x100                     ; (a typed text's piece: patched)
        ld a,RMR2_P0
        ld (rompage),a
        ld b,0x7F
        out (c),a
        ret
farend:
        include "farup.inc"

; ================================================================ the ship far off
; pictures from pages FARPAGE on (far.py), each for its tick, three sprites of half pixels: one is
; made ready in the three not seen, and shown right after the frame's interrupt, long before the
; picture's first line
farship: ld hl,(tick)
        ld de,FARSHIP
        or a
        sbc hl,de
        jr c,nofar
        ld de,FARTIME
        sbc hl,de
        jr nc,nofar
        ld a,RMR2_P0_ASIC
        ld (rompage),a
        call rm_set
        ld a,(farset)
        or a
        call z,farinit
        ld a,(farmany)
        or a
        jr z,farnext
        ld hl,(tick)
        ld de,(fardue)
        sbc hl,de
        jr c,farend_
        ld hl,ASIC_SPR+4                ; its time: these on, the others off
        ld de,ASIC_SPR+24+4
        ld c,a
        ld a,(farset)
        dec a
        jr z,1F
        ex de,hl
1:      xor 1
        inc a
        ld (farset),a
        ld b,3
2:      ld a,c
        or a
        jr z,3F
        dec c
        ld a,SPR_X1Y1
3:      ld (hl),a
        xor a
        ld (de),a
        ld a,l
        add a,8
        ld l,a
        ld a,e
        add a,8
        ld e,a
        djnz 2B
        xor a
        ld (farmany),a
farnext: ld a,(farpg)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        call farrom_
        call farmake
        ld a,GA_MODE1_LO
        call farrom_
farend_: ld a,RMR2_P0
        ld (rompage),a
        jp rm_set
farrom_: ld (garom),a
        ld b,0x7F
        out (c),a
        ret
nofar:  ld a,(farset)
        or a
        ret z
        xor a
        ld (farset),a
        ld (farmany),a
        ld a,RMR2_P0_ASIC
        ld (rompage),a
        call rm_set
        call farnone
        jr farend_
farnone: ld hl,ASIC_SPR+4
        ld de,8
        ld b,6
1:      ld (hl),d
        add hl,de
        djnz 1B
        ret
farinit: call farnone                   ; its colours; six empty sprites
        ld hl,farinks
        ld de,ASIC_SPRPAL
        ld bc,30
        ldir
        ld hl,0x4000
        ld de,0x4001
        ld bc,0x5FF
        ld (hl),0
        ldir
        ld hl,0xC000
        ld (farptr),hl
        ld a,0x80+FARPAGE
        ld (farpg),a
        ld a,1
        ld (farset),a
        ret
; the next picture, or the last one whose time has come, into the sprites not seen
farmake: ld hl,(farptr)
1:      ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl                          ; HL at its tick
        ld a,b
        inc a
        ret z                           ; there are no more
        dec a
        or c
        jr nz,2F
        ld a,(farpg)                    ; the page's end
        inc a
        ld (farpg),a
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld hl,0xC000
        jr 1B
2:      push hl
        add hl,bc                       ; the one after it
        ld (farptr),hl
        ld a,(hl)
        inc hl
        or (hl)
        jr z,3F                         ; (in the next page)
        ld a,(hl)
        inc a
        jr z,3F
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,(tick)
        or a
        sbc hl,de
        jr c,3F
        pop hl                          ; is due too: this one is too late
        ld hl,(farptr)
        jr 1B
3:      pop hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (fardue),de
        ld e,(hl)                       ; x
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)                       ; line
        inc hl
        ld b,(hl)                       ; sprites
        inc hl
        ld a,b
        ld (farmany),a
        ld a,(hl)                       ; lines
        inc hl
        push hl
        push af
        push bc
        ld hl,ASIC_SPR
        ld a,(farset)
        dec a
        jr z,4F
        ld l,ASIC_SPR+24&255
4:      ld (hl),e
        inc l
        ld (hl),d
        inc l
        ld (hl),c
        inc l
        ld (hl),0
        ld a,l
        add a,5
        ld l,a
        ld a,e
        add a,16
        ld e,a
        jr nc,5F
        inc d
5:      djnz 4B
        pop bc
        pop af
        pop hl
        push af                         ; (single cart: its lines packed, unpacked into FBUF: far.py)
        push bc
        ld de,FBUF
        call unzxp
        pop bc
        pop af
        ld hl,FBUF
        add a,a                         ; its lines are 8 bytes
        add a,a
        add a,a
        ld c,a
        ld de,0x4000
        ld a,(farset)
        dec a
        jr z,6F
        ld d,0x43
6:      push bc
        ld b,c
7:      ld a,(hl)                       ; (a sprite's pixel is the low four bits)
        ld (de),a
        inc e
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc e
        inc hl
        djnz 7B
        pop bc
        ld e,0
        inc d
        djnz 6B
        ret

        include "melon.asm"
        include "blast.asm"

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
        jr c,5F
        xor a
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
        ld hl,0xFFFF                    ; the script from its start, up to there
        ld (last),hl
        ei
        ret
; the opening's again: silence, then the other block
back:   call blastoff
        di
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
        jr nz,2F
        ld a,l
        cp 100
        ld a,b
        jr nc,2F
        xor a
2:      ld hl,0x3FFF
        jp goblock

ramtx:  ds 8                            ; RAM0, RAM1: the page (0x80 + n), the stream's address, 0 (ramtext.py; rtcode.asm reads it)

        if GBPLAIN
        include "blocks.inc"
        endif
        include "plus_lib.inc"
        include "unzxp.inc"
        include "music.inc"
        include "mtables.inc"
        include "egypt.inc"
        include "texts.inc"
        include "far.inc"
        include "melon.inc"
        include "blast.inc"
        include "textat.inc"
        if !GBPLAIN
        include "blocks.inc"            ; (the single cart's goblock is longer: here, past mtables.inc's alignment)
        endif
        assert $ <= TXT0AT              ; (the rest: a typed text's code, flight.py's TSLOTS)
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
wband:  ds 10                           ; (whiteband's copy)
bandp:  defw 0                          ; the interrupt's,
b_to:   defw 0                          ; the next one
edge:   defw 0                          ; above and below the window, and the border
white:  defb 0
fresh:  defb 0                          ; the colours are to be made again
colours: defw 0
level:  defb 0                          ; the text's, 0 to 15
goal:   defb 0
f_lv:   defw 0
t_buf:  defb 0
t_wipe: defb 0
flying: defb 0
seen:   defb 0                          ; the inks: 0 the caption's, 1 the flight's
t_of:   defw 0
t_due:  defb 0
l_white: defb 0
l_dark: defb 0
typed_a: ds 5
typed_b: ds 5
farcode: ds farend-farrom
farset: defb 0                          ; the far ship: which three sprites are next, 1 or 2; 0: it is not there
farpg:  defb 0                          ; the next picture: its page, where
farptr: defw 0
fardue: defw 0                          ; the one made ready: its tick,
farmany: defb 0                         ; its sprites; 0: none is ready
shown:  defb 0                          ; the melon's view seen, 1 to 4; 0: none (melon.asm)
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
m_x:    defw 0                          ; the melon's place,
m_y:    defb 0
m_x2:   defw 0                          ; the far ship's
m_y2:   defb 0
m_lay:  defw 0                          ; the sprites there are; those of the last frame
m_last: defw 0
m_r12:  defb 0                          ; the picture the melon was last moved with, on the ship
bl_on:  defb 0                          ; 1: the blast's screen (blast.asm)
bl_lv:  defb 0                          ; its colours are so white, or dark
bl_new: defb 0                          ; 1: there are new ones,
bl_cols: defw 0                         ; here
bl_r4:  defb 0                          ; the length of one frame
varend:
        assert $ <= 0x8F00
        assert (lists&127) == 0
