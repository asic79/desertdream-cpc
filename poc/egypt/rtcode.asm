; Single cart: the typed texts' two whole pieces (flight.py's RAM0, RAM1) in the RAM under the lower ROM (0x0000), packed in
; pages egypt.asm's ramtx says (ramtext.py); unpacked a step at a time while the flight waits: RAM0's from the flight's start, RAM1's
; from RTSWAP on.  This code runs in the RAM from RAMCODE: the flight's setup copies it there (flight.asm, SETORG), and the
; interrupt's head into the RAM at 0 (the lower ROM on: page 0's).  While the lower ROM is out, LOWOFF is 4: the interrupt (kernel.inc's
; LOWRAM) puts it in for itself and out again after.  Build: tools/build_part1.sh
        include "plus.inc"
        include "shared.inc"
        include "rtsym.inc"                     ; (egypt.sym's ramtx, frame)
        include "textat.inc"
LOWOFF  equ 0x8FDE
RAMCODE equ 0xB400
RTBUD   equ 320                         ; a step: bytes out (about 2 ms)
        org RAMCODE
        jp rtidle                       ; RT_IDLE: a step, if there is one to make (flying 2: egypt.asm checks)
        jp rtneed                       ; RT_NEED: A = the piece: all of it in the RAM now (BC kept)
        jp farram                       ; RT_RUN: the piece's code at BC
rtidle: ld hl,(tick)
        ld de,RTSWAP
        or a
        sbc hl,de
        ld a,0
        jr c,1F
        inc a
1:      ld hl,rt_want
        cp (hl)
        call nz,rtstart
        ld a,(rt_done)
        or a
        ret nz
        call rtstep
        ret nz
        ld a,1
        ld (rt_done),a
        ret
; A = the piece: from its start (ramtx in page 0, the lower ROM)
rtstart: ld (rt_want),a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,ramtx
        add hl,de
        ld a,(hl)
        ld (rt_pg),a
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld de,0
        call zsinit
        xor a
        ld (rt_done),a
        ret
; (a pad's jump, or too few steps)
rtneed: push bc
        ld hl,rt_want
        cp (hl)
        call nz,rtstart
1:      ld a,(rt_done)
        or a
        jr nz,2F
        call rtstep
        jr nz,1B
        ld a,1
        ld (rt_done),a
2:      pop bc
        ret
; a step -> NZ: more to come.  The lower ROM out, the upper in with the stream's page; as they were after
rtstep: di
        ld a,(uppage)
        ld (rt_up),a
        ld a,(garom)
        ld (rt_ga),a
        and 0xF7                        ; (the upper ROM in: garom, as the interrupt puts it back)
        ld (garom),a
        or 4                            ; and the lower ROM out
        ld b,0x7F
        out (c),a
        ld a,4
        ld (LOWOFF),a
        ld a,(rt_pg)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        ld bc,RTBUD
        call zstep
        di
        push af
        xor a
        ld (LOWOFF),a
        ld a,(rt_ga)                    ; (its bit 3 as it was; the mode the interrupt's)
        ld l,a
        ld a,(garom)
        xor l
        and 0xF7
        xor l
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,(rt_up)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        pop af
        ei
        ret
; the piece's code at BC (letters.asm's), the lower ROM out meanwhile
farram: ld a,4
        ld (LOWOFF),a
        ld a,(garom)
        or 4
        push bc
        ld b,0x7F
        out (c),a
        pop hl
        call 1F
        xor a
        ld (LOWOFF),a
        ld a,(garom)
        ld b,0x7F
        out (c),a
        ret
1:      jp (hl)
ZSV:    ds 12
        include "unzxs.inc"
rt_want: defb 0xFF                      ; the piece in the RAM, or being unpacked (0xFF: none)
rt_done: defb 0                         ; 1: all of it
rt_pg:  defb 0
rt_up:  defb 0
rt_ga:  defb 0
rtend:
        assert $ <= 0xBD00              ; (the interrupt's stack below 0xBF00)
