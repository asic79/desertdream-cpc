; main.asm - the cpcdev example cartridge, cart page 0 (runs at 0x0000).
; A CPC Plus / GX4000 cart that shows the basics working together:
;   - boot from the cartridge, the CRTC programmed, mode 1
;   - the ASIC unlocked, its register page mapped (RMR2)
;   - a palette read from cart page 1 through the upper ROM window
;   - a programmable raster interrupt (PRI) splitting the screen in two
;     colours (pen 0 rewritten at line 100 and at line 1)
;   - one hardware sprite, moved by the cursor keys or the joypad
; Build: ./build.sh (-> build/demo.cpr).  Check: ./check.sh.

        include "plus.inc"

; RAM (0x8000-0xBFFF is plain RAM whatever the configuration)
STACK   equ   0xBFF0
KEYS    equ   0xB000              ; 10 bytes: the key matrix (kbd.inc)
FRAME   equ   0xB010              ; set by the line-1 interrupt each frame
PHASE   equ   0xB011              ; which raster interrupt comes next
SPR_X   equ   0xB012              ; word: the sprite's X (mode-2 pixels)
SPR_Y   equ   0xB014              ; word: its Y (scan lines)
PALBUF  equ   0xB020              ; 42 bytes: page 1's tables, copied

LINE_A  equ   1                   ; raster interrupt lines
LINE_B  equ   100

        org   0x0000
        di
        ld    sp,STACK
        jp    start
        ds    0x38 - $, 0
        jp    isr                 ; IM 1: every interrupt comes here

start:  im    1
        call  crtc_init
        ld    bc,GA_PORT
        ld    a,GA_MODE1_LO
        out   (c),a
        call  asic_unlock
        ld    a,RMR2_P0_ASIC      ; this page stays at 0x0000, the ASIC
        call  rm_set              ; registers appear at 0x4000
        call  load_tables         ; page 1's palette, via the upper ROM
        call  clear_screen
        call  draw_bars
        call  set_palette
        call  sprite_init
        xor   a
        ld    (FRAME),a
        ld    (PHASE),a
        ld    a,LINE_A
        ld    (ASIC_PRI),a        ; the first raster interrupt
        ei

main:   ld    a,(FRAME)           ; wait for the next frame
        or    a
        jr    z,main
        xor   a
        ld    (FRAME),a
        call  kbd_read
        call  move_sprite
        jr    main

; ---- the raster interrupts: line 1 = the top colour, a frame tick, then
; line 100 = the bottom colour.  The ASIC raises PRI's line once a frame;
; writing the next line here re-arms it.  (On a GX4000 the interrupt comes
; at the START of the programmed line - an ink written now shows from the
; next line.)
isr:    push  af
        push  hl
        ld    a,(PHASE)
        xor   1
        ld    (PHASE),a
        jr    z,isr_b
        ld    hl,(PALBUF + 32)    ; the top band's pen 0
        ld    (ASIC_PAL),hl
        ld    a,1
        ld    (FRAME),a
        ld    a,LINE_B
        jr    isr_x
isr_b:  ld    hl,(PALBUF + 34)    ; the bottom band's pen 0
        ld    (ASIC_PAL),hl
        ld    a,LINE_A
isr_x:  ld    (ASIC_PRI),a
        pop   hl
        pop   af
        ei
        ret

; ---- cart page 1 at 0xC000 (upper ROM), its 42-byte table copied to RAM,
; then the upper ROM off again (the CPU reads screen RAM there).
load_tables:
        ld    bc,UROM_PORT
        ld    a,0x80 + 1          ; cart page 1
        out   (c),a
        ld    bc,GA_PORT
        ld    a,GA_MODE1_LOUP
        out   (c),a
        ld    hl,0xC000
        ld    de,PALBUF
        ld    bc,42
        ldir
        ld    bc,GA_PORT
        ld    a,GA_MODE1_LO
        out   (c),a
        ret

; ---- inks 0-3 and the border from the table; sprite pens 1-3
set_palette:
        ld    hl,PALBUF
        ld    de,ASIC_PAL
        ld    bc,8                ; inks 0-3
        ldir
        ld    hl,PALBUF + 8
        ld    de,ASIC_BORDER
        ld    bc,2
        ldir
        ld    hl,PALBUF + 10
        ld    de,ASIC_SPRPAL
        ld    bc,6                ; sprite pens 1-3
        ldir
        ret

clear_screen:
        ld    hl,0xC000
        ld    de,0xC001
        ld    bc,0x3FFF
        ld    (hl),0
        ldir
        ret

; ---- three bars in pens 1, 2, 3 (mode 1: a byte = 4 pixels; all pen 1 =
; 0xF0, pen 2 = 0x0F, pen 3 = 0xFF), character rows 4, 12 and 20; a
; character row is 80 bytes, its 8 lines 0x800 apart
draw_bars:
        ld    hl,0xC000 + 4 * 80
        ld    a,0xF0
        call  bar
        ld    hl,0xC000 + 12 * 80
        ld    a,0x0F
        call  bar
        ld    hl,0xC000 + 20 * 80
        ld    a,0xFF
bar:    ld    c,8                 ; 8 lines
bar_l:  push  hl
        ld    b,80
bar_b:  ld    (hl),a
        inc   hl
        djnz  bar_b
        pop   hl
        ld    de,0x800
        add   hl,de
        dec   c
        jr    nz,bar_l
        ret

; ---- sprite 0: a 16 x 16 ring - pen 1 outline, pen 2 inside, pen 3 dot
sprite_init:
        ld    hl,ASIC_SPRRAM
        ld    c,0                 ; y
si_y:   ld    b,0                 ; x
si_x:   push  hl
        ld    a,b                 ; d2 = (x - 7.5)^2 + (y - 7.5)^2, doubled
        sub   8                   ; coordinates: dx = 2x - 15 (odd)
        add   a,a
        inc   a
        call  sq                  ; HL = dx^2
        push  hl
        ld    a,c
        sub   8
        add   a,a
        inc   a
        call  sq
        pop   de
        add   hl,de               ; 4 * distance^2
        ld    de,4 * 64           ; radius 8
        or    a
        sbc   hl,de
        ld    a,0
        jr    nc,si_put           ; outside: transparent
        add   hl,de
        ld    de,4 * 42           ; radius ~6.5: the outline's inner edge
        or    a
        sbc   hl,de
        ld    a,1
        jr    nc,si_put           ; the outline
        add   hl,de
        ld    de,4 * 4            ; the centre dot
        or    a
        sbc   hl,de
        ld    a,2
        jr    nc,si_put
        ld    a,3
si_put: pop   hl
        ld    (hl),a
        inc   hl
        inc   b
        ld    a,b
        cp    16
        jr    nz,si_x
        inc   c
        ld    a,c
        cp    16
        jr    nz,si_y
        ld    hl,300              ; the middle of the screen
        ld    (SPR_X),hl
        ld    hl,92
        ld    (SPR_Y),hl
        call  spr_pos
        ld    a,SPR_X4Y2          ; 64 mode-2 pixels x 32 lines: round
        ld    (ASIC_SPR + 4),a
        ret

sq:     bit   7,a                 ; A (signed, |A| < 16) -> HL = A * A;
        jr    z,sq_p              ; keeps BC
        neg
sq_p:   ld    e,a
        ld    d,0
        ld    hl,0
        or    a
        ret   z
        push  bc
        ld    b,a
sq_l:   add   hl,de
        djnz  sq_l
        pop   bc
        ret

; ---- the cursor keys or pad 1 move the sprite 2 pixels a frame
move_sprite:
        ld    a,(KEYS + 9)        ; pad 1: bit 0 up, 1 down, 2 left, 3 right
        ld    e,a
        ld    a,(KEYS + 0)        ; cursor up (bit 0) / down (bit 2)
        and   0x01
        or    e
        ld    e,a                 ; bit 0 = up
        ld    a,(KEYS + 0)
        and   0x04
        rrca                      ; cursor down -> bit 1
        or    e
        ld    e,a
        ld    a,(KEYS + 1)        ; cursor left (bit 0) -> bit 2
        and   0x01
        rlca
        rlca
        or    e
        ld    e,a
        ld    a,(KEYS + 0)        ; cursor right (bit 1) -> bit 3
        and   0x02
        rlca
        rlca
        or    e
        ld    e,a
        ld    hl,(SPR_Y)
        bit   0,e
        jr    z,ms_d
        dec   hl
        dec   hl
ms_d:   bit   1,e
        jr    z,ms_y
        inc   hl
        inc   hl
ms_y:   ld    (SPR_Y),hl
        ld    hl,(SPR_X)
        bit   2,e
        jr    z,ms_r
        dec   hl
        dec   hl
        dec   hl
        dec   hl
ms_r:   bit   3,e
        jr    z,ms_x
        inc   hl
        inc   hl
        inc   hl
        inc   hl
ms_x:   ld    (SPR_X),hl
spr_pos:
        ld    hl,(SPR_X)
        ld    (ASIC_SPR),hl
        ld    hl,(SPR_Y)
        ld    (ASIC_SPR + 2),hl
        ret

        include "kbd.inc"
        include "plus_lib.inc"

main_end:
        assert main_end <= 0x4000   ; one 16 KB cart page
