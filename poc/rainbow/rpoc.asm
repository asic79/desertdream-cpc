; The rainbow cube alone (poc/rainbow, README.md): a cart that shows port.py's pictures m = 0 to RM1 - 1, one every RPER frames,
; round and round, by rcube.inc; nothing else on the screen (every ink black).  Built by tools/build_rainbow.sh;
; tools/test_rainbow.py checks it in the emulators.  Page 0: this code; page 1: the tables (rgen.py), the upper ROM.
        include "plus.inc"
        include "rtab.inc"

        ifndef RPER                     ; frames a picture (tests: more, so it is never late)
        define RPER RPERM
        endif
STACK   equ 0xB000
RIVT    equ 0xBB00                      ; IM 2's table (I = 0xBB; every slot rint, the raster interrupt the only source)
RRAM    equ 0x8000
rdb0    equ RRAM+0x5F0                  ; (measures: the ticks at rcomp's start, end, rwrite's end; the latest end - rnewt)
rdb1    equ RRAM+0x5F2
rdb2    equ RRAM+0x5F4
RLOG    equ 0x9000                      ; (RDBG: 4 bytes a picture)

        output "page0.bin"
        org 0x0000
        di
        ld sp,STACK
        jp boot
        ds 0x38-$,0
        ei                              ; (IM 1 is never on)
        ret

        include "plus_lib.inc"
        macro RBTICK                    ; rbot: HL = the next frame's tick
        ld hl,(rtick)
        inc hl
        endm
        macro RBEND                     ; rbot's end: rqtop next
        ld a,RTLINE
        ld (ASIC_PRI),a
        endm
        include "rcube.inc"

boot:   ld bc,0x7F00+GA_MODE1_LOUP      ; mode 1, both ROMs
        out (c),c
        ld bc,0x7F10                    ; the border black
        out (c),c
        ld bc,0x7F54
        out (c),c
        call asic_unlock
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld bc,UROM_PORT+0x81            ; the tables: cart page 1 at 0xC000
        out (c),c
        ld hl,crtcb                     ; the starfield's frame: 44 words across, 256 lines from line 0
        ld e,0
1:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,1B
        ld hl,ASIC_PAL                  ; every ink and sprite pen black
        ld b,64
2:      ld (hl),0
        inc hl
        djnz 2B
        ifdef RDBG                      ; (a test: ink 0 grey, to see the screen's edges)
        ld hl,0x0555
        ld (ASIC_PAL),hl
        endif
        ld hl,ASIC_SPRRAM               ; the sprites clear
        ld de,ASIC_SPRRAM+1
        ld bc,0x0FFF
        ld (hl),0
        ldir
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
        ld hl,RRAM                      ; the cube's RAM clear
        ld de,RRAM+1
        ld bc,0x5FF
        ld (hl),0
        ldir
        ld a,0xC3                       ; the raster: rbot first
        ld (rjump),a
        ld hl,rbot
        ld (rjump+1),hl
        ld hl,RAMPC
        ld (rc1),hl
        ld (rc2),hl
        ld (rc3),hl
        ld hl,RTP0-3
        ld (rtick),hl
        ld hl,RTP0
        ld (rtgt),hl
        ld hl,RM0
        ld (rm),hl
        ld hl,rint
        ld (RIVT+0),hl
        ld (RIVT+2),hl
        ld (RIVT+4),hl
        ld (RIVT+6),hl
        xor a
        ld (ASIC_IVR),a
        ld a,RBLINE
        ld (ASIC_PRI),a
        ld a,RIVT>>8
        ld i,a
        im 2
        ei
; ---- the pictures
main:   ld hl,(rtick)
        ld (rdb0),hl
        call rcomp
        ld hl,(rtick)
        ld (rdb1),hl
1:      ld hl,(rtick)                   ; the last picture's colours taken (rtick >= rnewt)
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
        ld hl,(rtgt)
        ld (rnewt),hl
        ei
        dec hl                          ; the frame before its
2:      ld de,(rtick)
        push hl
        or a
        sbc hl,de
        pop hl
        jr z,3F
        jp p,2B
3:      ld hl,(rtick)
        ld (rdb2),hl
        call rwrite
        ifdef RDBG                      ; (a test: for each picture, at RLOG + 4 (m - RM0): rcomp's ticks; rwrite's start and
        ld hl,(rm)                      ; end, each the tick - rnewt + 128)
        ld de,-RM0
        add hl,de
        add hl,hl
        add hl,hl
        ld de,RLOG
        add hl,de
        ex de,hl
        ld hl,(rdb1)
        ld bc,(rdb0)
        or a
        sbc hl,bc
        ld a,l
        ld (de),a
        inc de
        ld a,(rdb2)
        ld hl,rnewt
        sub (hl)
        add a,128
        ld (de),a
        inc de
        ld a,(rtick)
        sub (hl)
        add a,128
        ld (de),a
        endif
        ld hl,(rtgt)
        ld de,RPER
        add hl,de
        ld (rtgt),hl
        ld hl,(rm)                      ; the next picture: its angles
        inc hl
        ld (rm),hl
        ld de,-RM1
        add hl,de
        ld a,h
        or l
        jr nz,4F
        ld hl,RM0                       ; (round again)
        ld (rm),hl
        ld hl,0
        ld (rang),hl
        ld (rang+2),hl
        ld (rang+4),hl
        jp main
4:      ld hl,(rang)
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
        jp main

crtcb:  defb 63,44,48,0x8E,38,0,32,34,0,7,0,0,0x30,0
        ds 0x4000-$,0
