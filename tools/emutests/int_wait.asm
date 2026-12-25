; How long does an interrupt wait for the instruction it comes into?
; 25 bands of 8 lines, each with a red bar whose left end is where the handler's write lands, in characters (us); the ruler has a tick each
; character and a wide one each 10.  A HALT puts the CPU in step, then k NOPs, then a stream of one instruction until the next raster interrupt
; 3 lines on: with k going up by 1 the bar goes left by steps of 1 us, back by the instruction's length.
;   bands 0-2   NOP           k 0-2     (1 us: the bars stand still)
;   bands 3-10  EX (SP),HL    k 0-7     (6 us, the last 2 T-states without the bus)
;   bands 11-14 INC HL        k 0-3     (2 us, the same)
;   bands 15-20 ADD HL,DE     k 0-5     (3 us, the last 7 T-states without the bus)
;   bands 21-24 PUSH HL       k 0-3     (4 us, ends with a write)
PAL     equ 0x6400
PRI     equ 0x6800
STK     equ 0xB000
band    equ 0xA000
        org 0x0000
        di
        ld sp,STK
        im 1
        jp start
        ds 0x38-$,0
        jp (ix)
start:  ld hl,crtc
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
        ld bc,0x7F89
        out (c),c
        ld de,0xC000                    ; the ruler on every line
        ld a,8
2:      push af
        push de
        ld a,25*2
3:      ld hl,ruler
        ld bc,40
        ldir
        dec a
        jr nz,3B
        pop de
        ld hl,0x0800
        add hl,de
        ex de,hl
        pop af
        dec a
        jr nz,2B
        ld hl,knock
        ld bc,0xBC00
        ld e,17
4:      ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,4B
        ld bc,0x7FB8                    ; the ASIC at 0x4000, for good
        out (c),c
        xor a
        ld (0x6801),a
        ld (0x6804),a
        ld (0x6C0F),a
        ld hl,0x000F
        ld (PAL),hl
        ld hl,0x0888
        ld (PAL+2),hl
        ld hl,0
        ld (PAL+32),hl
        xor a
        ld (band),a
next:   ld ix,sync
        ld a,(band)
        add a,a
        add a,a
        add a,a
        add a,2
        ld (PRI),a
        ei
5:      halt
        jr 5B
; in step: where this band's stream is entered
sync:   ld sp,STK
        ld a,(band)                     ; (PRI does not read back: asic_read.asm)
        add a,a
        add a,a
        add a,a
        add a,5
        ld (PRI),a
        ld ix,meas
        ld a,(band)
        ld l,a
        ld h,0
        add hl,hl
        ld de,entries
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,0
        ei
        jp (hl)
meas:   ld sp,STK
        ld hl,0x00F0
        ld de,0x000F
        ld b,3                          ; lines
        ld a,13                         ; to the place on the screen
6:      dec a
        jr nz,6B
7:      ld (PAL),hl                     ; the loop: 64 us
        ld a,8
8:      dec a
        jr nz,8B
        nop
        ld (PAL),de
        ld a,3
9:      dec a
        jr nz,9B
        nop
        nop
        djnz 7B
        ld a,(band)
        inc a
        cp 25
        jr c,10F
        xor a
10:     ld (band),a
        jr next

entries: defw snop, snop-1, snop-2
        defw sex, sex-1, sex-2, sex-3, sex-4, sex-5, sex-6, sex-7
        defw sinc, sinc-1, sinc-2, sinc-3
        defw sadd, sadd-1, sadd-2, sadd-3, sadd-4, sadd-5
        defw spush, spush-1, spush-2, spush-3
        ds 8,0
snop:   ds 250,0
        ds 8,0
sex:    dup 48
        ex (sp),hl
        edup
        ds 8,0
sinc:   dup 125
        inc hl
        edup
        ds 8,0
sadd:   dup 84
        add hl,de
        edup
        ds 8,0
spush:  dup 64
        push hl
        edup
        jr $
ruler:  defb 0xF0,0x00
        dup 9
        defb 0x80,0x00
        edup
        defb 0xF0,0x00
        dup 9
        defb 0x80,0x00
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
