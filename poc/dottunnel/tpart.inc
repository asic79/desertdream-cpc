; The dot tunnel's part in welcome.xpr (poc/dottunnel, README.md): block 2's page TPPAGE (welcome.asm: tun22.bin, org 0xC000),
; the upper ROM.  From tentry (b0.inc: the balls' main loop, past its last picture, at tick TTAKE).  tgen.py makes the data.
;
; RAM (bank 2's gaps; their images xor 0x8000 in bank 0 are screen B's): LTLO, LTHI the line tables (B's high bytes at LTHI ^ 0x8000),
; TBUF row 23's lines, TSCR the scratch line, 0xBB00 IM 2's table, TRAM the code; TV the variables, TLIST the picture's rings.
; Each screen's wipe list: three pieces in bank 0's gaps (tgen.py's TOPS), each ring's place in them from tgen.py.
TV      equ 0x8600
tn      equ TV                          ; the picture being drawn (1 to TNP)
tnready equ TV+2                        ; the pictures ready + 1 (the interrupt shows min(due, tnready - 1))
tshown  equ TV+4                        ; the picture shown + 1
tsp     equ TV+6                        ; the stack while a ring runs
tlp     equ TV+8                        ; the list's next ring
tscr    equ TV+15                       ; the screen (0 A, 1 B)
tdrmr2  equ TV+16                       ; RMR2 after an interrupt
tpend   equ TV+18                       ; each screen's pieces' ends (SP after the last push): A's 3 words, B's 3
tcur    equ TV+0x20                     ; (tprep) the wipe list's SP,
tbot    equ TV+0x22                     ; its piece's bottom,
tendp   equ TV+0x24                     ; where its end goes (TREC),
ttopp   equ TV+0x26                     ; the next piece's top (tptops2)
tcnt    equ TV+0x28                     ; rings left
TRAW    equ 0xB3A0                      ; the record (to TBUF)
        assert TRAW+TRAWMAX <= TBUF
TREC    equ 0x8640-6                    ; the picture's record (tgen.py): its pieces' ends, then TLIST, 8 bytes a ring
TLIST   equ TREC+6
        assert TREC >= tpend+12 && TREC+TRMAX <= 0x87F8
TIVT    equ 0xBB00
RMR2_LO0 equ 0xA0                       ; + page: the lower ROM at 0x0000
RMR2_LO4 equ 0xA8                       ; + page: at 0x4000
TDATA   equ 0xC000

tdata:  incbin "tdata.bin"
        assert $ == TDATA+TD_END

tptops: defw 0x1000,0x1800,0x2000       ; A's pieces' tops (bank 0: 0x0B00-0x0FFF, 0x1300-, 0x1B00-; tgen.py's TOPS)
        defw 0x2800,0x3000,0x4000       ; B's (0x2300-, 0x2B00-, 0x3B00-)

; ---- from tentry: the upper ROM this page, the interrupts off
tinit:  ld a,0x80+TPPAGE
        ld (uppage),a
        ld a,GA_MODE1_LOUP
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LOUP      ; mode 1 (the balls' colours all black by now)
        out (c),c
        ld hl,tram
        ld de,TRAM
        ld bc,tram_e-tram
        ldir
        ld hl,tptops                    ; no wipe lists yet
        ld de,tpend
        ld bc,12
        ldir
        ld hl,0
        ld (tnready),hl
        ld (tshown),hl
        inc hl
        ld (tn),hl
        ld a,RMR2_P0
        ld (tdrmr2),a
        ld hl,tstub
        ld (TIVT),hl
        ld (TIVT+2),hl
        ld (TIVT+4),hl
        ld (TIVT+6),hl
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),c
        xor a
        ld (ASIC_IVR),a
        ld bc,0x7F00+RMR2_P0
        out (c),c
        ld a,TIVT/256
        ld i,a
        ld hl,tframe
        ld (irqgo),hl
        im 2
        ei
        ld hl,0x4000                    ; the screens cleared: A (bank 1, bank 2's first 768 bytes of each 2 KB), B (bank 3, bank 0's)
        ld bc,0x4000
        call tclr
        ld hl,0xC000
        ld bc,0x4000
        call tclr
        ld hl,0x8000
        call tclr8
        ld hl,0x0000
        call tclr8
        ld hl,TDATA+TD_LTLO             ; the tables (bank 0's after the screens)
        ld de,LTLO
        ld bc,TLTN
        ldir
        ld hl,TDATA+TD_LTHI
        ld de,LTHI
        ld bc,TLTN
        ldir
        ld hl,LTHI
        ld de,LTHI^0x8000
        ld bc,TLTN
1:      ld a,(hl)
        xor 0x80
        ld (de),a
        inc hl
        inc de
        dec bc
        ld a,b
        or c
        jr nz,1B
        ld hl,TBUF                      ; the buffers and scratch lines: A's, B's
        ld bc,8*88+88
        call tclrs
        ld hl,TBUF^0x8000
        ld bc,8*88+88
        call tclrs
        jp tmain

; HL = the first, 768 bytes in each of 8 2 KB
tclr8:  ld b,8
1:      push bc
        push hl
        ld bc,768
        call tclr
        pop hl
        ld de,0x800
        add hl,de
        pop bc
        djnz 1B
        ret
; HL = the first, BC = how many (a multiple of 256): zeros by PUSHes, 256 bytes with the interrupts off at a time
tclr:   add hl,bc
        ld a,b
        ld de,0
1:      di
        ld (tsp),sp
        ld sp,hl
        dup 128
        push de
        edup
        ld sp,(tsp)
        ei
        dec h
        dec a
        jp nz,1B
        ret
; HL, BC: zeros (RAM that reads back)
tclrs:  ld (hl),0
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,tclrs
        ret

; ---- the RAM code
tram:
        disp TRAM
; a ring's code ends at TRET: a moment with the interrupts on, then the next ring from TLIST (BC: IX and IY
; from the line tables; A: RMR2, its page; its wipe list's SP; its code), with them off
TDONE:  ld sp,(tsp)                     ; (tgen.py: TRAM) the list's end: back to tmain
        ei
        ret
TRET:   ld sp,(tsp)                     ; (tgen.py: TRAM + 6)
        ei
        nop
        di
        ld sp,(tlp)
        pop bc
        ld ix,LTLO
        add ix,bc
tiy:    ld iy,LTHI                      ; (tdraw: screen B's LTHI ^ 0x8000)
        add iy,bc
        pop af
        pop de
        pop hl
        ld (tlp),sp
        ld b,0x7F
        out (c),a
        ex de,hl
        ld sp,hl
        ex de,hl
        ld d,0
        jp (hl)
        assert TDONE == TRAM && TRET == TRAM+6     ; (tgen.py's TEND_ADDR, TRET)

; A = k: HL = tptops2 + 6 s + 2 k
tpadr:  add a,a
        ld e,a
        ld a,(tscr)
        or a
        ld a,e
        jr z,1F
        add a,6
1:      ld e,a
        ld d,0
        ld hl,tptops2
        add hl,de
        ret
tptops2: defw 0x1000,0x1800,0x2000,0x2800,0x3000,0x4000

; ---- the frame's interrupt (IM 2): through the kernel's (0x38), the lower ROM's page 0 at 0x0000 first; the mapping back after
tstub:  push bc
        ld bc,0x7F00+RMR2_P0
        out (c),c
        pop bc
        push hl
        ld hl,tfrest
        ex (sp),hl
        jp 0x0038
tfrest: push af
        push bc
        ld b,0x7F
        ld a,(tdrmr2)
        out (c),a
        ld a,(garom)
        out (c),a
        pop bc
        pop af
        ret
; from the kernel (the ASIC's page at 0x4000): frame t + 1's colours and screen (its tick's: tgen.py's), then the tune
tframe: ld hl,(tick)
        inc hl
        ld de,TTAKE
        or a
        sbc hl,de
        ld de,TTEND-TTAKE
        or a
        sbc hl,de
        add hl,de
        jr c,1F
        ld hl,TTEND-TTAKE-1
1:      ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ld a,0x80+TPPAGE
        ld b,UROM_PORT/256
        out (c),a
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,TDATA+TD_TICK
        add hl,de
        ld de,ASIC_PAL+2
        ld bc,6
        ldir
        ld e,(hl)                       ; the picture due
        inc hl
        ld d,(hl)
        ld a,d
        or e
        jr z,9F
        ld hl,(tnready)
        ld a,h
        or l
        jr z,9F
        dec hl
        or a                            ; HL = min(due, ready)
        sbc hl,de
        add hl,de
        jr c,2F
        ex de,hl
2:      ld a,h
        or l
        jr z,9F
        push hl
        inc hl
        ld (tshown),hl
        pop hl
        bit 0,l
        ld hl,SMAA
        jr z,3F
        ld hl,SMAB
3:      ld bc,0xBC0C
        out (c),c
        inc b
        out (c),h
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
9:      call d2frame
        jp irqend

; ---- the main loop: picture n into screen n & 1 once n - 1 is shown: its rings (tprep), the old picture there wiped (terase),
; the rings drawn (tdraw), row 23 out (tflush)
        ifdef CREATURE                  ; all done: the golden creature (poc/creature) from tick CTAKE, the screen black by then
tmend:  ld hl,(tick)
        ld de,CTAKE
        or a
        sbc hl,de
        jr c,tmain
        ld bc,0x7F00+RMR2_P0
        out (c),c
        jp centry
        endif
tmain:  ld hl,(tn)
        ld de,TNP+1
        or a
        sbc hl,de
        ifdef CREATURE
        jr nc,tmend
        else
        jr nc,tmain                     ; (all done: the screen black from the colours)
        endif
        add hl,de
        ld a,l
        and 1
        ld (tscr),a
        ld de,2
        or a
        sbc hl,de
        jr c,2F
        add hl,de
1:      ld de,(tshown)                  ; (n >= 2) wait until tshown >= n
        or a
        sbc hl,de
        add hl,de
        jr z,2F
        jr nc,1B
2:      call tprep
        call terase
        call tdraw
        call tflush
tmdone: ld hl,(tn)
        inc hl
        ld (tnready),hl
        ld (tn),hl
        jr tmain

; picture tn's record (tgen.py: the count, the far ring, each ring's centre line + TB0) into TRAW, then TREC of it: the wipe list
; pieces' ends, then TLIST, each ring as TRET takes it (BC: the line, A: RMR2, its wipe list's SP, its code), then the end (TDONE);
; a ring's pushes go on in the piece, or the next piece if they would go below it (as tgen.py places them)
tprep:  ld a,GA_MODE1_LOUP
        ld (garom),a
        ld a,0x80+TPPAGE
        ld (uppage),a
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        ld b,UROM_PORT/256
        out (c),a
        ld hl,(tn)
        dec hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,TDATA+TD_PTR
        add hl,de
        ld a,(hl)                       ; the record's page, address
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        di
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld de,TRAW
        ld bc,TRAWMAX
        ldir
        ld a,0x80+TPPAGE
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ei
        ld a,(tscr)                     ; this screen's: the pieces' tops (the ends while empty), RMR2, the code's place
        or a
        ld hl,tptops2
        ld bc,RMR2_LO0*256+0x00
        jr z,1F
        ld hl,tptops2+6
        ld bc,RMR2_LO4*256+0x40
1:      ld a,b
        ld (trb+1),a
        ld a,c
        ld (tco+1),a
        ld de,TREC
        ld (tendp),de
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (tcur),bc
        ld (ttopp),hl
        dec hl
        dec hl
        push bc
        ld bc,6
        ldir
        pop bc
        ld hl,-1280
        add hl,bc
        ld (tbot),hl
        ld a,(TRAW)
        ld (tcnt),a
        ld hl,(TRAW+1)                  ; the far ring's entry: TD_DIR + 4 slots
        add hl,hl
        ld bc,TDATA+TD_DIR
        add hl,bc
        push hl
        pop ix
        ld iy,TRAW+3
        ld de,TLIST
2:      ld a,(iy+0)                     ; BC: the line + TB0
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld (de),a                       ; F
        inc de
        ld a,(ix+0)                     ; A: RMR2
trb:    add a,0
        ld (de),a
        inc de
        ld hl,(tcur)                    ; the wipe list's SP: here, or the next piece's top
        ld c,(ix+3)
        ld b,0
        or a
        sbc hl,bc
        push hl
        ld bc,(tbot)
        or a
        sbc hl,bc
        pop hl
        jr nc,3F
        ld hl,(tendp)                   ; (the piece's end kept)
        ld bc,(tcur)
        ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        ld (tendp),hl
        ld hl,(ttopp)
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (ttopp),hl
        ld (tcur),bc
        ld hl,-1280
        add hl,bc
        ld (tbot),hl
        ld h,b
        ld l,c
        ld c,(ix+3)
        ld b,0
        or a
        sbc hl,bc
3:      ld bc,(tcur)
        ld a,c
        ld (de),a
        inc de
        ld a,b
        ld (de),a
        inc de
        ld (tcur),hl
        ld a,(ix+1)                     ; the code
        ld (de),a
        inc de
        ld a,(ix+2)
tco:    add a,0
        ld (de),a
        inc de
        ld bc,-24                       ; the next ring: 6 slots nearer (tgen.py's rdir)
        add ix,bc
        inc iy
        ld hl,tcnt
        dec (hl)
        jp nz,2B
        ld hl,tdone8                    ; the end
        ld bc,8
        ldir
        ld hl,(tendp)
        ld bc,(tcur)
        ld (hl),c
        inc hl
        ld (hl),b
        ret
tdone8: defw 0
        defb 0,RMR2_P0
        defw 0x0B00,TDONE

; the rings, far first (TRET, from TLIST): the lower ROM their page (at 0x0000 for A, 0x4000 for B: the screen under it reads as
; RAM), the upper ROM off; each ring's pushes into its place in its screen's wipe list
tdraw:  ld a,GA_MODE1_LO
        ld (garom),a
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        ld a,RMR2_P0
        ld (tdrmr2),a
        ld hl,TLIST
        ld (tlp),hl
        ld a,(tscr)
        or a
        ld hl,LTHI
        jr z,1F
        ld hl,LTHI^0x8000
1:      ld (tiy+2),hl
        ld (tsp),sp
        jp TRET

; the screen's old picture: each piece's pushes [end, top) zeroed, 32 at a time with the interrupts off (bank 0 then RAM: the
; lower ROM at 0x4000); then the new picture's ends (TREC) kept for the next time
terase: ld a,RMR2_LO4
        ld (tdrmr2),a
        ld bc,0x7F00+RMR2_LO4
        out (c),c
        xor a
1:      push af
        call tpadr                      ; HL -> the piece's top
        ld e,(hl)
        inc hl
        ld d,(hl)
        push de
        ld bc,tpend-tptops2
        add hl,bc
        ld b,(hl)                       ; its end
        dec hl
        ld l,(hl)
        ld h,b
        pop de
        call terun
        pop af
        inc a
        cp 3
        jr c,1B
        xor a
        call tpadr
        ld de,tpend-tptops2
        add hl,de
        ex de,hl
        ld hl,TREC
        ld bc,6
        ldir
        ret

; HL = the first entry, DE = the top: (pop bc / ld (bc),a) for each
terun:  ex de,hl
        or a
        sbc hl,de                       ; the bytes
        srl h
        rr l                            ; the entries
        ex de,hl                        ; HL the first, DE how many
2:      ld a,d
        or a
        jr nz,3F
        ld a,e
        cp 32
        jr c,4F
3:      di
        ld (tsp),sp
        ld sp,hl
        xor a
        dup 32
        pop bc
        ld (bc),a
        edup
        ld hl,0
        add hl,sp
        ld sp,(tsp)
        ei
        ex de,hl
        ld bc,-32
        add hl,bc
        ex de,hl
        jr 2B
4:      or a                            ; the last E (< 32)
        ret z
        ld b,a
        di
        ld (tsp),sp
        ld sp,hl
        xor a
5:      pop hl
        ld (hl),a
        djnz 5B
        ld sp,(tsp)
        ei
        ret

; row 23 (lines 184 to 191) from the buffer: columns 4 to 23 into the first bank, 24 to 83 into the next (the lower ROM at 0x4000)
tflush: ld a,RMR2_LO4
        ld (tdrmr2),a
        ld bc,0x7F00+RMR2_LO4
        out (c),c
        ld a,(tscr)
        rrca                            ; 0 or 0x80
        ld ixh,a
        ld hl,TBUF+4
        or a
        jr z,1F
        ld hl,(TBUF^0x8000)+4
1:      ld ixl,0
2:      ld a,ixl                        ; line 184 + n: 0x4000 + 0x800 n + 2024 + 4 (the first bank), 0x8000 + 0x800 n (the next)
        add a,a
        add a,a
        add a,a
        add a,(0x4000+2028)>>8
        xor ixh
        ld d,a
        ld e,(0x4000+2028)&255
        dup 20
        ldi
        edup
        ld a,ixl
        add a,a
        add a,a
        add a,a
        add a,0x80
        xor ixh
        ld d,a
        ld e,0
        dup 60
        ldi
        edup
        ld de,88-80
        add hl,de
        inc ixl
        ld a,ixl
        cp 8
        jp nz,2B
        ret
        ent
tram_e:
        assert TRAM+tram_e-tram <= 0xC000
