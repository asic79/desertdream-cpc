; Disk 2's kernel: the raster interrupt at 0x38, the tune once a frame.  Its scenes run in mode 0 or 1, with an overscan screen.
; RAM: 0x4000-0xBFFF a screen of 2 banks (the scroller: bank 1 whole, of bank 2 the first 768 bytes of each 2 KB); the kernel's in bank
; 2's other 1280 bytes of each 2 KB but the first (the bars' rows: the first 2 KB of every bank): the tune's lists, a channel a gap
; (LSTRIDE), the variables, the stack, the SID voice's list.  The bars' colours: bank 2's first 768 bytes but the first, and 0xBB00.
; 0xC000-0xFFFF the scene's.  The lower ROM (the scene's page) is always on; the upper one is paged in to read (the tune, data).
        define MEXT                     ; (music.inc: m_ext, mstart)
; A scene sets (irqgo), where the interrupt goes, and ends there with `jp irqend`.  Not in it: the pad (the final cart has none).
D2LISTS equ 0x8B00
D2SID   equ 0xB300                      ; 38 bytes; then the bars' (bars.asm)
VARS    equ 0xA300                      ; to 0xA7FF
STACK   equ 0xB000                      ; down to 0xAB00
        define LISTS D2LISTS
        define LSTRIDE 0x800
        define SIDLIST D2SID
        define SIDV
        define SCENEROM
        define NOPAD
        define TSTUBON                  ; the tune in block 0 only, read from the others by a routine in the RAM (music.inc)
        ifdef PMAPINC
TUNEBLK equ PBLK0                       ; (the cart's block of disk 2's block 0: poc/cart/pmap.py's pmap.inc)
        else
TUNEBLK equ 0                           ; (a cart of its own: the opening's)
        endif
TSTUB   equ 0xAB00                      ; (the stack's bottom 256 bytes: d2start does not clear them, nothing goes so deep)

        org 0x0000
        di
        ld sp,STACK
        ifdef D1HOP
        jp d2hop                        ; (the single cart's power-on: disk 1 first, welcome.asm)
        else
        jp d2start
        endif
        ds 0x38-$
        push af                         ; the raster interrupt
        push bc
        push de
        push hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        ld hl,(irqgo)
        jp (hl)
irqend: ld bc,0x7F00+RMR2_P0            ; the RAM at 0x4000 again
        out (c),c
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret

; once a frame, from the interrupt (the ASIC's page in): the clock, the tune (the clock first: the tune can take 100 lines)
d2frame: ld hl,(tick)
        inc hl
        ld (tick),hl
        ifdef TSTUBON
        jp d2blk                        ; the tune's block in for all of the tune (music.inc; before NIBHI page 0 has no room left)
        else
        jp music
        endif

; the start: mode 0, all black, no sprites, the RAM clear, the CRTC (CRTCTAB: the scene's), the tune; then d2scene
d2start:
        ld a,(0x3FFF-TUNEBLK)           ; disk 2's block 0 (the single cart starts in another; page 0 the same in both)
        ld bc,0x7FC0
        out (c),c
        ld bc,0x7F00+GA_MODE0_LO
        out (c),c
        call asic_unlock
        ld a,RMR2_P0_ASIC
        call rm_set
        ifdef SDIAG                     ; (a hardware test: a start that is not a power-on, with the starfield's marker in RAM,
        ld hl,(SDIAGM)                  ; shows the colour of the last step it reached, and stops)
        ld de,'D'+'S'*256
        or a
        sbc hl,de
        jr nz,9F
        ld hl,(SDIAGM+2)
        ld de,'R'+'T'*256
        or a
        sbc hl,de
        jr nz,9F
        xor a
        ld (ASIC_DCSR),a                ; the DMA off
        ld bc,0xF782                    ; the AY silent
        out (c),c
        ld hl,sdgay
        ld e,4
7:      ld b,0xF4
        ld a,(hl)
        out (c),a
        inc hl
        ld bc,0xF6C0
        out (c),c
        ld c,0
        out (c),c
        ld b,0xF4
        ld a,(hl)
        out (c),a
        inc hl
        ld bc,0xF680
        out (c),c
        ld c,0
        out (c),c
        dec e
        jr nz,7B
        ld a,(SDIAGM+4)                 ; the step's colour (1 to 8), on every pen and the border
        and 15
        ld e,a
        ld d,0
        ld hl,sdgcol
        add hl,de
        ld d,(hl)
        ld bc,0x7F00
8:      out (c),c
        out (c),d
        inc c
        ld a,c
        cp 17
        jr nz,8B
        di
        halt
sdgay:  defb 7,0x3F,8,0,9,0,10,0
sdgcol: defb 0x54,0x55,0x52,0x4A,0x4B,0x4C,0x4E,0x4D   ; black; blue, green, yellow, white, red, orange; magenta (GA colours)
        defb 0x53,0x54,0x54,0x54,0x54,0x54,0x54,0x54   ; cyan
9:      xor a
        ld (SDIAGM),a
        endif
        ld hl,ASIC_PAL
        ld b,34
1:      ld (hl),0
        inc hl
        djnz 1B
        ld hl,ASIC_SPR
        ld bc,0x8000
2:      ld (hl),c
        inc l
        djnz 2B
        ld hl,ASIC_SPRRAM               ; the sprites' pixels: a real machine starts them random
        ld de,ASIC_SPRRAM+1
        ld bc,0xFFF
        ld (hl),l
        ldir
        xor a
        ld (ASIC_DCSR),a
        ld (ASIC_SPLT),a
        ld (ASIC_SSCR),a
        ld a,RMR2_P0
        call rm_set
        ld hl,CRTCTAB
        ld e,0
3:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,3B
        ld hl,0x4000                    ; the RAM but the stack's
        ld de,0x4001
        ld bc,STACK-0x500-0x4001
        ld (hl),0
        ldir
        ld hl,STACK
        ld de,STACK+1
        ld bc,0xFFFF-STACK
        ld (hl),0
        ldir
        ld hl,tstub_s                   ; the tune's reader into the RAM
        ld de,TSTUB
        ld bc,tstub_e-tstub_s
        ldir
        ld a,GA_MODE0_LO
        ld (garom),a
        ld a,0x80
        ld (uppage),a
        ld a,1                          ; the SID's version
        ld (musmode),a
        call music_init
        ifdef OPJOIN
        jp ojoin                        ; (the single cart: the opening first, welcome.asm)
        else
        jp d2scene
        endif

        macro D2VARS                    ; the kernel's variables (in the scene's org VARS)
tick:   defw 0
irqgo:  defw 0
garom:  defb 0
uppage: defb 0
musmode: defb 0
mhome:  defb 0                          ; (the tune's block switch in the interrupt: the block to go back to, music.inc)
ramcfg: defb 0                          ; (the main program's RAM configuration, 0 or 0xC4 + an extra bank: the tune's reader restores it)
m_ptr:  defw 0
m_page: defb 0
m_loop: defw 0
sect:   defb 0
m_buf:  defb 0
sh7:    ds 4
over:   defb 0
d_go:   defw 0
d_src:  defw 0
d_page: defb 0
d_left: defb 0
d_list: defw 0
d_next: defb 0
d_hold: defb 0
d_pk:   defb 0                          ; the drum's part packed: 0x40 (music.inc's dnib)
m_cnt:  defb 0                          ; a reference's records left (music.inc's muref), where it goes back to
m_ret:  defw 0
m_retp: defb 0
m_was:  defw 0                          ; (mstart's: the list it started last)
m_ext:  defb 0                          ; not 0: the drums' lists started by the scene's interrupt at a fixed line (mstart: the credits)
        assert sh7/256 == (sh7+3)/256
        endm
