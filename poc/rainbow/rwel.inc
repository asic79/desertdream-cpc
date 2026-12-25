; The rainbow cube in welcome.xpr (poc/rainbow, README.md): block 2's page RCPAGE, the upper ROM: rgen.py's tables, then this
; code.  welcome.asm includes it in its own output (cube31.bin, org 0xC000).  The stars (poc/stars) go on around it: from
; picture SPCUBE - 2 their main loop comes here (cgo, stars.asm), and from then on it calls theirs one step at a time
; (chook, in page 0: it maps this page back in).  The interrupts: slate (line 255) as before; then the cube's ramp (RQ0 on, through
; the RAM stub rstub: this page in, and back out by rqret), rbot (RBLINE), the stars' frame (line SFCUBE: the tune, the next picture).
RSPA    equ 0xA400                      ; (bank 2's free RAM through the starfield: measured, 2026-12-17)
RSPB    equ 0xA600
RV      equ 0xB480
RLTOP   equ 0xA000                      ; (the writer's list, below: bank 2's 0x9B00 to 0x9FFF, which no part touches from the
                                        ; cube's start to the stars' end, measured 2026-12-21)
        define RWEL                     ; (rcube.inc: this RAM, the RAM stubs)
        define RHOOK chook
        ifndef RPER
        define RPER RPERM
        endif
SFCUBE  equ RBLINE+10                   ; the stars' frame (the tune) after rbot

        macro RBTICK                    ; rbot: the next frame's tick, the kernel's (d2frame counts it at SFCUBE)
        ld hl,(tick)
        inc hl
        endm
        macro RBEND                     ; rbot's end: the stars' frame next, then (slate) rqtop
        ld a,RTLINE
        ld (c_pri),a
        ld a,SFCUBE
        ld (ASIC_PRI),a
        ld hl,fstub
        SETV
        ld a,1
        ld (s_arm),a
        endm

        org 0xC000
        incbin "rtab.bin",0,RTEND-0xC000
        include "rcube.inc"

; ---- from cgo (stars.asm): this page in, the ASIC's page at 0x4000; the interrupts on
cinit:
5:      call sclr1                      ; the cube's RAM and sprites: what the stars' idle time left (stars.asm), the stars'
        jr z,6F                         ; step between pieces
        call chook
        jr 5B
6:      call chook                      ; the ramp from picture SPCUBE + 1, the last to erase a full one (its stars' stretches
        ld hl,(s_m)                     ; of 32 with the interrupts off would make the ramp miss its lines)
        ld de,SPCUBE+1
        or a
        sbc hl,de
        jr c,6B
        ld a,8                          ; that one: 8 stars a stretch (~130 us with the interrupts off)
        ld (sgch),a
        ld hl,UDE-8*8
        ld (sgdent),hl
        ld hl,UEE-8*4
        ld (sgeent),hl
        ld a,0xC3                       ; the raster: rbot first
        ld (rjump),a
        ld hl,rbot
        ld (rjump+1),hl
        ld hl,RAMPC
        ld (rc1),hl
        ld (rc2),hl
        ld (rc3),hl
        ld hl,(tick)
        ld (rtick),hl
        ld hl,RTP0
        ld (rtgt),hl
        ld hl,RM0
        ld (rm),hl
        ld a,RBLINE                     ; the stars' frame (sframe) now hands the next frame to rbot, then to the ramp
        ld (c_pri),a
        ld a,1                          ; (before the sprites: sframe no longer turns them off)
        ld (cmode),a

        ld hl,ASIC_PAL+0x22             ; sprite pens 1 to 15 black
        ld b,30
1:      ld (hl),0
        inc hl
        djnz 1B
        ld ix,ASIC_SPR                  ; 4 x 4 at x 112 (mode 2's 224), line 64, x 4 across, x 2 down
        ld de,64
3:      ld hl,224
        ld b,4
4:      ld (ix+0),l
        ld (ix+1),h
        ld (ix+2),e
        ld (ix+3),d
        ld (ix+4),SPR_X4Y2
        push bc
        ld bc,8
        add ix,bc
        ld bc,64
        add hl,bc
        pop bc
        djnz 4B
        ld hl,32
        add hl,de
        ex de,hl
        ld a,e
        cp 64+4*32
        jr c,3B

        jr cmain
; ---- the pictures (rpoc.asm's main), the stars' steps in the waits
cmain:  ifdef BALLS                     ; (the balls' part from BTXT: poc/balls/b0.inc)
        ld hl,(tick)
        ld de,BTXT
        or a
        sbc hl,de
        jp nc,bgo
        endif
        call chook
        ld hl,(rm)
        ld de,RM1
        or a
        sbc hl,de
        jr nc,cmain                     ; (all shown: the last stays)
        ld hl,(rtick)                   ; a picture late by its whole time (RPER) is skipped, so the pictures keep the tune's
        inc hl                          ; time; one less late is shown late (at rtick + 2 at the earliest: made, then written)
        inc hl
        ex de,hl
        ld hl,(rtgt)
        ld bc,RPER
        add hl,bc
        or a
        sbc hl,de
        jp p,5F
        call cnext
        jr cmain
5:      call rcomp
1:      call chook                      ; the last picture's colours taken (rtick >= rnewt)
        ld hl,(rtick)
        ld de,(rnewt)
        or a
        sbc hl,de
        jp m,1B
        di
        ld hl,(rnn1)
        ld (rn1),hl
        ld hl,(rnn2)
        ld (rn2),hl
        ld hl,(rnn3)
        ld (rn3),hl
        ld hl,(rm)
        ld (rnextm),hl
        ld hl,(rtick)                   ; (late after all: a tick after the current one)
        inc hl
        ex de,hl
        ld hl,(rtgt)
        or a
        sbc hl,de
        add hl,de
        jp p,4F
        ex de,hl                        ; (rtgt stays: the grid of the pictures' ticks)
4:      ld (rnewt),hl
        ei
2:      call chook                      ; two frames before its: the rows written as the beam leaves them, a frame early (a
        ld hl,(rnewt)                   ; row's new shape shows a frame in the old colours, which change little; late rows
        dec hl                          ; would tear the shape instead)
        ld de,(rtick)
        or a
        sbc hl,de
        jr z,3F
        jp p,2B
3:      call rwrite
        call cnext
        jp cmain
; the next picture: its tick, its angles
cnext:  ld hl,(rtgt)
        ld de,RPER
        add hl,de
        ld (rtgt),hl
        ld hl,(rm)                      ; the next picture: its angles
        inc hl
        ld (rm),hl
        ld hl,(rang)
        ld de,RDA0
        add hl,de
        ld a,h
        and 3
        ld h,a
        ld (rang),hl
        ld hl,(rang+2)
        ld de,RDA1
        add hl,de
        ld a,h
        and 3
        ld h,a
        ld (rang+2),hl
        ld hl,(rang+4)
        ld de,RDA2
        add hl,de
        ld a,h
        and 3
        ld h,a
        ld (rang+4),hl
        ret
        assert $ <= 0xFFFF
