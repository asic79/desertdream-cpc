; Disk 2's first scene (welcome.py): purple from the tune's frame 54 (from 0), the scroller's frames 0 to 1055 with the tune's
; frames from WFIRST on.
; Mode 0, 45 words a line, the first under the border (the soft scroll's bit 7): the original's 352 pixels.  The band of letters is a
; ring in bank 3 (1024 words in each of the CRTC's 2 KB), shown by the ASIC's split from line 103 to 150; the lines above and below
; show a part of the same ring that is empty.  It moves by the split's address (a word, 8 of the original's pixels, every 4 frames)
; and the soft scroll between; the word that comes in at the right is the strip's (welcome.py: the text as the band shows it, in the
; cartridge's pages from WSTRIP).  The star: three hardware sprites, where it is and where it was the two frames before.  The letters'
; 5 colours and the star's come from tables by the star's place (welcome.py).
; Build: tools/build_welcome.sh
        include "plus.inc"
        include "pmap.inc"              ; (the cart's pages and blocks: poc/cart/pmap.py)
GA_MODE0_LO   equ 0x88              ; mode 0, lower ROM on, upper off
GA_MODE0_LOUP equ 0x80                  ; mode 0, both on
        ifndef WFIRST
WFIRST  equ 161                         ; the tune's frame with the scroller's frame 0
        endif
WPURPLE equ 54
LBAND   equ 102                         ; the split: from line 103 the band (it shows a line late), from 151 the empty ring again
LBACK   equ 150
LIRQB   equ 120                         ; the interrupts: in the band, and on the last line
LIRQF   equ 255
WBUF    equ 0x5000                      ; the strip's group unpacked: 4 words, 384 bytes (bank 1: unused here)
ZSV     equ zsv
WEMPTY  equ 316                         ; the empty part: from 7 rows of 45 + 1 after the band's start
PURPLE  equ 0x0036                      ; the original's 0x306 as the ASIC has it (red << 4 | blue, green)
SCROLLX equ 0x80                        ; the soft scroll's bit 7: the border 16 half pixels wider at the left
HIDDEN  equ 300                         ; a sprite's Y below the screen

        define BARSDMA                  ; (music.inc: the bars copy the volumes)
        define STARS                    ; (bars.asm: the starfield after)
        ; SDIAG (ASFLAGS=-DSDIAG, a hardware test's build): stars.asm, kernel.inc: the step the starfield reached, shown after a restart
SDIAGM  equ 0x87F8                      ; (its marker: "DSRT", the step; RAM nothing else uses)
        ifdef SLAGT                     ; (SLAGT, a test build's: stars.asm's SLAG, the border red while the stars' picture is late;
        ifndef SMEAS                    ; not the demo: AceDL showed it to ASiC, 2026-12-20.  SMEAS: the border as the frame's
        define SLAG                     ; timeline instead)
        endif
        endif
        ifndef NOWIPE
        define WIPE                     ; (the light-blue wipe after the bars, poc/wipe: block 0's page W6PAGE)
        define RCUBE                    ; (the rainbow cube after the stars, poc/rainbow: block 2's page RCPAGE)
RCPAGE  equ PG2_31
        define BALLS                    ; ("BY THE WAY..." and the balls from BTAKE, poc/balls: page 0's b0.inc, block 2's BPAGE)
        define TUNNEL                   ; (the dot tunnel from TTAKE, poc/dottunnel: page 0's tentry, block 2's TPPAGE)
        define CREATURE                 ; (the golden creature from CTAKE, poc/creature: page 0's centry, block 2's CPAGE)
        define SINEDOTS                 ; (SINEDOTS 3D from STAKE, poc/sinedots: page 0's sentry, block 1's SPAGE)
        define FLOOR                    ; (the chequered floor after SINEDOTS, poc/floor: page 0's fentry0, block 1's FPAGE)
        define LOGO                     ; (the KEFRENS logo after the floor, poc/logo: block 0's LPAGE)
        define CREDITS                  ; (the credits after the logo, poc/credits: the same page, after the logo's code)
        endif
        include "kernel.inc"
        ifdef WIPE
WSTART  equ 2227                        ; its picture 0 shown in the frame after this tick's border (the original's, from the recording)
W6PAGE  equ PG0_6
W6RMR2  equ RMR2_P0_ASIC+W6PAGE
WTAB    equ BTAB                        ; (the bars' table and their runs' RAM: over by then)
WV      equ BREC
        include "wdefs.inc"
        endif

; ---- the interrupts
wband:  ld a,LBACK                      ; after the band: the empty ring
        ld (ASIC_SPLT),a
        ld hl,(ssablank)
        ld a,h
        ld (ASIC_SSA),a
        ld a,l
        ld (ASIC_SSA+1),a
        ld a,LIRQF
        ld (ASIC_PRI),a
        ld hl,wframe
        ld (irqgo),hl
        jp irqend
wframe: ld a,LBAND                      ; the frame after this one: its split, scroll, colours, sprites
        ld (ASIC_SPLT),a
        ld hl,(nssa)
        ld a,h
        ld (ASIC_SSA),a
        ld a,l
        ld (ASIC_SSA+1),a
        ld hl,(nblank)
        ld (ssablank),hl
        ld bc,0xBC0C                    ; the lines above the band (the CRTC takes it at the frame's start)
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        ld a,(nsscr)
        ld (ASIC_SSCR),a
        ld hl,npen
        ld de,ASIC_PAL
        ld bc,12
        ldir
        ld hl,nspal
        ld de,ASIC_SPRPAL
        ld c,18
        ldir
        ld hl,trail                     ; three sprites: X, Y
        ld de,ASIC_SPR
        ld a,3
1:      ld bc,4
        ldir
        ld c,4
        ex de,hl
        add hl,bc
        ex de,hl
        dec a
        jr nz,1B
        ld a,LIRQB
        ld (ASIC_PRI),a
        ld hl,wband
        ld (irqgo),hl
        call d2frame
        ld a,1
        ld (vflag),a
        jp irqend

; ---- the scene
CRTCTAB defb 63,45,48,0x8E,38,0,32,34,0,7,0,0,0x30+(WEMPTY>>8),WEMPTY&255
d2scene:
        ld a,RMR2_P0_ASIC
        call rm_set
        ld hl,wt_star                   ; the star's three sprites: 16 x 8 pixels of 256
        ld de,ASIC_SPRRAM
        ld a,3
1:      ld bc,128
        ldir
        ex de,hl
        ld bc,128
        add hl,bc
        ex de,hl
        dec a
        jr nz,1B
        ld a,SPR_X2Y1
        ld (ASIC_SPR+4),a
        ld (ASIC_SPR+12),a
        ld (ASIC_SPR+20),a
        ld hl,wt_pen67
        ld de,ASIC_PAL+12
        ld bc,4
        ldir
        ld a,LIRQF
        ld (ASIC_PRI),a
        ld a,RMR2_P0
        call rm_set
        ld hl,wt_phase
        ld de,wph
        ld bc,8
        ldir
        ld hl,HIDDEN
        ld (trail+2),hl
        ld (trail+6),hl
        ld (trail+10),hl
        ld hl,0x3000
        ld (nssa),hl
        ld hl,0x3000+WEMPTY
        ld (nblank),hl
        ld (ssablank),hl
        ld a,SCROLLX
        ld (nsscr),a
        ld hl,wframe
        ld (irqgo),hl
        im 1
        ld bc,0x7F00+GA_MODE0_LO+0x10   ; no interrupt waiting from before: the first is at line 255
        out (c),c
        ei

wloop:  ld hl,vflag                     ; the frame's interrupt: what it set shows from the next frame on
1:      ld a,(hl)                       ; (meanwhile: the bars' first frames into the extra RAM, a step at a time)
        or a
        jr nz,2F
        call zfill
        ld hl,vflag
        jr 1B
2:      ld (hl),0
        ld hl,(tick)                    ; then the bars (poc/bars)
        ld de,BSETUP
        or a
        sbc hl,de
        jp nc,bsetup
        ld hl,(tick)                    ; the tune's frame that sounds with the next picture (the interrupt that counts
        push hl                         ; the clock to s plays the tune's frame s - 1)
        ld de,WPURPLE
        or a
        sbc hl,de
        ld hl,0
        jr c,2F
        ld hl,PURPLE
2:      ld (npen),hl
        pop hl                          ; and its frame of the scroller: that one is made now
        ld de,-WFIRST
        add hl,de
        bit 7,h
        jr nz,wloop
        ld de,WFRAMES
        or a
        sbc hl,de
        add hl,de
        jr nc,wloop
        push hl
        call wnext
        pop hl
        dec hl                          ; the frame that shows next: its last before the ring moves?
        ld a,l
        and 3
        jr nz,wloop
        bit 7,h
        jr nz,wloop
        srl h                           ; (it has a scroll of 0: the word at the left is under the border)
        rr l
        srl h
        rr l
        inc hl
        call wcol
        jr wloop

; 128 KB: a step of the bars' runs into the extra RAM (bzjobs: 4 packed streams, one a bank at 0x4000, RAM configs 0xC4 to 0xC7),
; the upper ROM and the bank in for it, the scroller's again after; nothing once all are done.  Interrupts on: theirs need neither.
ZBYTES  equ 32                          ; a step's bytes (a step: 10000 T-states at most)
zfill:  ld a,(zj_lim)                    ; (the bars' 4 jobs, then dramz's: zj_lim of them, from the starfield on)
        add a,4
        ld b,a
        ld a,(zj_n)
        cp b
        ret nc
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,bzjobs
        add hl,de
        ld a,(zj_go)
        or a
        jr nz,1F
        inc a
        ld (zj_go),a
        push hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,0x4000
        call zsinit
        pop hl
1:      ld a,(uppage)                   ; (the scene's upper ROM and mode: again after the step)
        push af
        ld a,(garom)
        push af
        di
        ld a,(hl)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        and 0xF7                        ; (the upper ROM in)
        ld (garom),a
        ld b,0x7F
        out (c),a
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ld (ramcfg),a                   ; (the tune's reader of an extra bank puts it back)
        out (c),a
        ei
        ld bc,(zj_bud)                  ; (0, as the RAM's clearing leaves it: ZBYTES)
        ld a,b
        or c
        jr nz,7F
        ld bc,ZBYTES
7:      call zstep
        pop bc                          ; B: the mode as it was
        pop de                          ; D: the upper ROM's page
        push af
        di
        xor a
        ld (ramcfg),a
        ld a,b
        ld (garom),a
        ld bc,0x7FC0
        out (c),c
        out (c),a
        ld a,d
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        pop af
        ret nz
        xor a
        ld (zj_go),a
        ld hl,zj_n
        inc (hl)
        ret
; all the steps left (the bars' setup: before it reads them)
zdone:  call zfill
        ld a,(zj_n)
        cp 4
        jr c,zdone
        ret
        include "bzjobs.inc"
        include "dramz.inc"             ; (right after: the tune's samples into the extra RAM, poc/music/pack.py's ram)
        include "unzxs.inc"

; HL = a place of the ring: the strip's word HL + 43 into it at the right of each line of the band, the word HL - 2 empty
wcol:   ld (wp),hl
        ld de,43
        add hl,de
        ld a,l                          ; the strip packed in groups of 4 words (welcome.py): its group into WBUF if not there
        and 3
        ld c,a                          ; C: the word in its group
        srl h
        rr l
        srl h
        rr l
        inc l                           ; L: its group + 1 (wgrp's 0: none yet)
        ld a,(wgrp)
        cp l
        jr z,2F
        ld a,l
        ld (wgrp),a
        push bc
        dec l
        ld h,0
        add hl,hl
        ld de,0xC000+WSOFF
        add hl,de                       ; the group's offset, in the table at the strip's start (WSOFF into its page)
        di
        ld a,WSTRIPC+0x80
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE0_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ei
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,0xC000+WSOFF
        add hl,de
        ld de,WBUF
        call unzxp
        pop bc
2:      ld l,c
        ld h,0
        add hl,hl                       ; x 96
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,WBUF
        add hl,de
        ld (wsrc),hl
        ld a,WSTRIPC+0x80
        di
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE0_LOUP
        ld (garom),a
        ld b,0x7F
        out (c),a
        ei
        ld ix,wt_lines
        ld b,48
3:      push bc
        ld l,(ix+1)
        ld h,(ix+2)
        ld de,(wp)
        add hl,de
        ld a,h
        and 3
        ld h,a
        add hl,hl
        ld a,h
        add a,(ix+0)
        ld h,a
        ex de,hl
        ld hl,(wsrc)
        ldi
        ldi
        ld (wsrc),hl
        ld bc,3
        add ix,bc
        pop bc
        djnz 3B
        di
        ld a,GA_MODE0_LO
        ld (garom),a
        ld b,0x7F
        out (c),a
        ei
        ld hl,(wp)                      ; the word that has gone by
        dec hl
        dec hl
        ld a,h
        and 3
        ld h,a
        add hl,hl
        ld a,h
        add a,0xC0
        ld h,a
        ld b,8
4:      xor a
        ld (hl),a
        inc l
        ld (hl),a
        dec l
        ld a,h
        add a,8
        ld h,a
        djnz 4B
        ret

; HL = a frame: its scroll, colours, star
wnext:  push hl
        inc hl                          ; its place: (frame + 3) / 4
        inc hl
        inc hl
        srl h
        rr l
        srl h
        rr l
        ld a,l                          ; the soft scroll: 2 x (8 x place - 2 x frame) half pixels
        add a,a
        add a,a
        pop de
        push de
        sub e
        add a,a
        add a,a
        and 15
        or SCROLLX
        ld (nsscr),a
        ld a,h
        and 3
        or 0x30
        ld h,a
        ld (nssa),hl
        ld de,WEMPTY
        add hl,de
        ld a,h
        and 3
        or 0x30
        ld h,a
        ld (nblank),hl
        pop hl
        call wfade
        ld ix,npen+2                    ; the letters' colours by the star's place in the frame before
        ld a,(wd1)
        ld hl,wt_pen1
        call wpen
        ld a,(wd1)
        ld hl,wt_pen2
        call wpen
        ld a,(wd0)
        ld hl,wt_pen3
        call wpen
        ld a,(wd1)
        ld hl,wt_pen4
        call wpen
        ld a,(wd0)
        ld hl,wt_pen5
        call wpen
        ld hl,(wph)                     ; the star's place now: two sums of sines
        call wsin
        ld c,a
        ld hl,(wph+2)
        call wsin
        add a,c
        ld (wd1),a
        ld hl,(wph+4)
        call wsin
        ld c,a
        ld hl,(wph+6)
        call wsin
        add a,c
        ld (wd0),a
        ld hl,(wph)                     ; the phases: +4, +5, +4 (+1 if the last one carries), -5, of 512
        ld de,4
        add hl,de
        call wmask
        ld (wph),hl
        ld hl,(wph+2)
        ld de,5
        add hl,de
        call wmask
        ld (wph+2),hl
        ld hl,(wph+4)
        ld de,4
        add hl,de
        ex de,hl
        ld hl,(wph+6)
        ld bc,-5
        add hl,bc                       ; (carry: it was 5 or more)
        jr nc,1F
        inc de
1:      call wmask
        ld (wph+6),hl
        ex de,hl
        call wmask
        ld (wph+4),hl
        ld hl,trail+7                   ; the trail one on, then the star's new place
        ld de,trail+11
        ld bc,8
        lddr
        ld a,(wd0)
        ld l,a
        ld h,0
        add hl,hl
        ld de,wt_sprx
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (trail),de
        ld a,(wd1)
        ld l,a
        ld h,0
        ld de,0x24-0x29
        add hl,de
        ld (trail+2),hl
        ret
wpen:   ld e,a                          ; A = a place, HL = a table -> its colour at (IX), IX on
        ld d,0
        add hl,de
        add hl,de
        ld a,(hl)
        ld (ix+0),a
        inc hl
        ld a,(hl)
        ld (ix+1),a
        inc ix
        inc ix
        ret
wmask:  ld a,h
        and 1
        ld h,a
        ret
wsin:   ld de,wt_sine                   ; HL = a phase -> A = its sine
        add hl,de
        ld a,(hl)
        ret
; HL = the frame: the star's colours, a step in each 6 frames from 0 to 95, out from 960
wfade:  ld de,960
        or a
        sbc hl,de
        jr c,1F
        inc hl                          ; 16 + (frame - 960 + 1) / 6
        call wdiv6
        add a,16
        jr 3F
1:      add hl,de
        ld de,96
        or a
        sbc hl,de
        ld a,16
        jr nc,3F
        add hl,de
        inc hl                          ; (frame + 1) / 6
        call wdiv6
3:      ld l,a                          ; x 18
        ld h,0
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,wt_fade
        add hl,de
        ld de,nspal
        ld bc,18
        ldir
        ret
wdiv6:  ld a,l                          ; L -> A = L / 6
        ld b,-1
1:      inc b
        sub 6
        jr nc,1B
        ld a,b
        ret

        include "bars.asm"
        include "stars.asm"
        ifdef WIPE
        include "wsetup.inc"
        endif
        include "bars.inc"
        ifdef BALLS
        include "b0.inc"
        endif
        include "plus_lib.inc"
        include "music.inc"
        include "mtables.inc"
        include "wdata.inc"
        include "sdata.inc"
        define UZSHARE
        include "unzxp.inc"             ; (packed pieces: the starfield's text 1, the creature's frame code)
        ifdef OPJOIN
; disk 2 from its opening (poc/opening, the single cart): its scene and table (omod.bin, block 0's page OMPG at OMAT) into the RAM
; from OBASE, run there (kernel.inc's d2start comes here); at its END (WPURPLE) the welcome's scene, as the opening left the screen
ojoin:  ld bc,UROM_PORT+0x80+OMPGC
        out (c),c
        ld bc,0x7F80                    ; (mode 0, both ROMs in)
        out (c),c
        ld hl,0xC000+OMAT
        ld de,OBASE
        ld bc,OMEND-OBASE
        ldir
        jp ostart
ojdone: di
        ld (OSCR),sp                    ; the opening's RAM back to zeros, as d2start left it (the starfield's variables and vectors are
        ld sp,OBASE+OZERO*16            ; there, 0xB700 to 0xBB08); from the top down, by the stack, 4 ms (not below OBASE: the SID's)
        ld hl,0
        ld b,OZERO
3:      dup 8
        push hl
        edup
        djnz 3B
        ld sp,(OSCR)
        ld (OSCR),hl
        ld a,RMR2_P0_ASIC               ; the sprites off, the inks black but pen 0 (as d2start left them for the welcome)
        call rm_set
        ld hl,ASIC_SPR
        ld b,0x80
1:      ld (hl),0
        inc hl
        djnz 1B
        ld hl,ASIC_PAL+2                ; (pen 0 the purple)
        ld b,32
2:      ld (hl),0
        inc hl
        djnz 2B
        ld a,RMR2_P0                    ; (the scroll: the opening's 0x80, the welcome's first 8 pixels under the border too)
        call rm_set
        ld a,GA_MODE0_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE0_LO
        out (c),c
        ld a,0x80+PG0_0                 ; (page 0: disk 2's 0 in every block)
        ld (uppage),a
        ld bc,UROM_PORT+0x80+PG0_0
        out (c),c
        ld hl,PURPLE                    ; (the next frame's pen 0, as wloop would have set it from WPURPLE)
        ld (npen),hl
        jp d2scene
        endif
        ifdef D1HOP                     ; (the single cart: a power-on starts in its block 0, disk 1's block 0 with this one's
d2hop:  ld a,(0x3FFB)               ; block 1: disk 1's kernel, at its lower page D1KPG (pmap.inc); disk 2 comes to page 0 of
        cp D1BLK                        ; its own block 0 (disk 1's end: picture.asm), never this block's but by a reset)
        jp nz,d2start
        call asic_unlock
        ld hl,d2hops
        ld de,0xBF00
        ld bc,d2hope-d2hops
        ldir
        jp 0xBF00
d2hops: ld bc,0x7F00+0xA0+D1KPG
        out (c),c
        jp 0
d2hope:
        endif
        assert $ <= 0x3FFB              ; (0x3FFB: the block's number, by the build; 0x3FFC-0x3FFF the PicoGX's)
        ds 0x4000-$

        ifdef OPJOIN                    ; the opening's scene for the RAM (the build lays omod.bin into block 0's page OMPG at OMAT)
OBASE   equ 0xB400                      ; (to 0xBFFF: free until the welcome; the tune's D2SID and the bars' below)
OSCR    equ 0x87F8                      ; (gen.py's SCRATCH: the loop's spare writes)
OZERO   equ (OMEND-OBASE+15)/16         ; (the zeroing's steps of 16 bytes: to OBASE + 16 OZERO)
ENINSTEP equ 10
SINSTEP equ 8
        output "omod.bin"
        org OBASE
        include "opening.inc"
        include "oscene.inc"
OMEND:
        outend
        assert OMEND <= 0xC000 && OBASE + 16*OZERO <= 0xC000 && OZERO < 256
        endif

        org VARS
        D2VARS
vflag:  defb 0
nssa:   defw 0                          ; the next frame's: the band's address,
nblank: defw 0                          ; the empty ring's,
ssablank: defw 0                        ; (this frame's)
nsscr:  defb 0                          ; the soft scroll,
npen:   ds 12                           ; pens 0 to 5,
nspal:  ds 18                           ; the star's 9 colours,
trail:  ds 12                           ; its 3 sprites: X, Y
wp:     defw 0
wsrc:   defw 0
wgrp:   defb 0                          ; the strip's group in WBUF, + 1
zsv:    ds 12                           ; unzxs.inc's state (ZSV)
zj_n:   defb 0                          ; zfill: the stream (0 to 3; 4: all done), started?
zj_go:  defb 0
zj_bud: defw 0                          ; a step's bytes, 0: ZBYTES (the starfield's fewer, its pictures not held up)
zj_lim: defb 0                          ; (the jobs after the bars' allowed: the starfield's DRAMN)
wph:    ds 8                            ; the star's four phases
wd0:    defb 0                          ; its place across, down
wd1:    defb 0
        ifdef BALLS
btaken: defb 0                          ; (b0.inc) slate has taken the interrupts
bvf:    defb 0                          ; a frame's interrupt has been
bscrok: defb 0                          ; the text's screen written:
bscr:   defw 0                          ; its R12, R13
bzsp:   defw 0
bzn:    defb 0
bzmax:  defb 0
bline:  defb 0                          ; the balls (b0.inc): the line
bxor:   defb 0                          ; the screen: 0 A, 0x80 B (the high byte's)
bn:     defb 0                          ; the picture being drawn
bnready: defb 0                         ; pictures ready
bshown: defb 0                          ; the picture shown + 1
blc:    defb 0
bsp:    defw 0
bcb:    defb 0
bcs:    defb 0                          ; the ball's lines past the window: the first, the last
bce:    defb 0
bclips: ds 8
b23:    defb 0
bse:    defb 0
bsf:    defb 0
bsde:   defw 0
bsref:  ds 4                            ; the picture's list: block, page, address
bblk:   defb 2                          ; the main loop's block
boa:    defb 0                          ; (then bob)
bob:    defb 0
bna:    defb 0                          ; (then bnz)
bnz:    defb 0
bnb:    defw 0
bnf:    defw 0
btmp:   defb 0
bmkb:   ds 3                            ; (bmsp's)
bmkf:   ds 3
bmsb    equ bmkb+2
bmsf    equ bmkf+2
bmxb:   defb 0
bmxf:   defb 0
bmcol:  defb 0
bmf:    defb 0
bmm:    defb 0
bbk:    ds 8                            ; the back ball, then the front (b0.inc's BB_)
bfr:    ds 8
        endif
        assert $ <= STACK-0x500

        ifdef WIPE                      ; ---- block 0's page W6PAGE: the wipe's tables, routines, frame and pictures (poc/wipe)
        output "wipe6.bin"
        org 0x0000
        include "wpkern.inc"
        include "wframe.inc"
        include "wpdata.inc"
        assert $ <= 0x3FFC              ; (the PicoGX: reads at 0x3FFD to 0x3FFF of page 0 switch blocks; kept clear here too)
        outend
        endif

        ifdef RCUBE                     ; ---- block 2's page RCPAGE: the rainbow cube's tables and code (poc/rainbow), the upper ROM
        output "cube31.bin"
        include "rtab.inc"
        include "rwel.inc"
        outend
        endif

        ifdef TUNNEL                    ; ---- block 2's page TPPAGE: the dot tunnel's part (poc/dottunnel), the upper ROM
        output "tun30.bin"
        org 0xC000
        include "tpart.inc"
        assert $ <= 0xC000+10384        ; (the stars' third table after it: poc/stars/gen.py, b2free.txt)
        outend
        endif

        ifdef CREATURE                  ; ---- block 2's page CPAGE: the creature's part (poc/creature), the upper ROM: laid in the
        output "cre1.bin"               ; page's free room (tools/build_welcome.sh; single cart: from 0x1300, after the opening's page 0,
        org 0xC000+0x1300               ; which shares the page)
        include "cpart.inc"
        assert $ <= 0xC000+12996-16
        outend
        output "cfram.bin"              ; the creature's frame code, packed into cpart.inc's cfram (tools/build_welcome.sh)
        org CFRAM
        include "ckern.inc"
        assert $ <= 0x8000
        outend
        endif

        ifdef SINEDOTS                  ; ---- block 1's page SPAGE: SINEDOTS 3D's part (poc/sinedots), the upper ROM
        output "sd16.bin"
        org 0xC000
        include "stitle.inc"            ; (its stgen.inc first: spart.inc's STAKE)
        include "spart.inc"
        assert $ <= 0x10000
        outend
        endif

        ifdef FLOOR                     ; ---- block 1's page FPAGE: the floor's part (poc/floor), the upper ROM: in the page's free
        output "fl11.bin"               ; room (tools/build_welcome.sh)
        org 0xC000+FPOFF
        include "fpart.inc"
        assert $ <= 0x10000
        outend
        endif

        ifdef LOGO                      ; ---- block 0's page LPAGE: the KEFRENS logo's part (poc/logo), the upper ROM: in the page's
        output "lg17c.bin"              ; free room (tools/build_welcome.sh)
        org 0xC000+LPOFF
        include "lpart.inc"
        ifdef CREDITS
        include "crpart.inc"
        endif
        assert $ <= 0x10000
        outend
        endif

        ifdef BALLS                     ; ---- block 2's page BPAGE: the balls' part (poc/balls), the upper ROM
        output "balls16.bin"
        org 0xC000
        include "bpart.inc"
        outend
        endif
