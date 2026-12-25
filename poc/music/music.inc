; music.inc - the tune on the AY, sampled drums by the sound DMA.
; music: once a frame from the interrupt (ASIC page visible, upper ROM off;
; AF BC DE HL destroyed).  The CPU writes the AY's changed registers; a drum is
; a stream of volumes for one channel: a DMA list in RAM has one LOAD a scan
; line (15.6 kHz), all this code does is put the next frame's volumes into it.
; Two lists a channel, one playing, one being filled.  Data: pack.py.
        ifndef LISTS
LISTS   equ 0xA400
        endif
        ifndef LSTRIDE
LSTRIDE equ 0x500                       ; from one channel's lists to the next (disk 2: 0x800, a gap of its overscan screen each)
        endif

        ifdef SIDV
; A voice as the Atari ST's "SID voice", but by the sound DMA: a list of its own on the second DMA channel switches a channel's volume
; on and off, a pulse of any width, in steps of a scan line; the CPU only puts the widths in, once a frame, while the list goes round
; (so the wave does not start again).  Four waves, some a line longer: so the pitch is exact.  A frame that wants it has bit 5 in that channel's volume; the lines that are high are the stream's bit 14 (R11 is the buzz's); the period is the channel's own.
        ifdef SIDLIST
SIDL    equ SIDLIST                     ; 38 bytes: REPEAT, 4 x (LOAD, PAUSE, LOAD 0, PAUSE), LOOP, STOP
        else
SIDL    equ LISTS+2*LSTRIDE                ; ... instead of channel C's lists, that can have no samples then
        endif
SIDS    equ LISTS+0x280+626             ; by register, what the stream said last of R0 to R5; then
SIDW    equ SIDS+11                     ; the lines that are high
SIDRUN  equ SIDS+12                     ; 2: it plays
SIDC    equ SIDS+13                     ; the DMA's control as it was set this frame
        endif
music_init:
        ld hl,LISTS             ; a channel: 2 x (311 LOADs of its volume, STOP)
        ld e,8
1:      call mklist
        call mklist
        if LSTRIDE != 0x500
        ld bc,LSTRIDE-0x500
        add hl,bc
        endif
        inc e
        ld a,e
        cp 11
        jr nz,1B
        ld bc,0xF782
        out (c),c
        call seek
        ld e,13                 ; silence
1:      ld c,e
        xor a
        call psgw
        dec e
        jp p,1B
        ret
mklist: push hl
        ld bc,311
1:      ld (hl),0
        inc hl
        ld (hl),e
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,1B
        ld (hl),0x20
        inc hl
        ld (hl),0x40
        pop hl
        ld bc,0x280
        add hl,bc
        ret

; the tune of (musmode) from the section (sect) on.  Interrupts off.
seek:
        ifdef MUSWAS
        ld hl,-1
        ld (MUSWAS),hl
        ld (MUSWAS+2),hl
        endif
        ifdef SIDV
        xor a
        ld (SIDRUN),a
        ld hl,sidlist
        ld de,SIDL
        ld bc,38
        ldir
        endif
        xor a
        ld (d_left),a
        ld (d_hold),a
        ld h,a
        ld l,a
        ld (d_go),hl
        ld a,(musmode)
        or a
        ret z
        ld b,a
        ld hl,m_tab-3*(NSECT+1)
        ld de,3*(NSECT+1)
1:      add hl,de
        djnz 1B
        ld (m_loop),hl
        ld a,(sect)
        inc a
        ld e,a
        add a,a
        add a,e
        ld e,a
        add hl,de
place:  xor a                   ; (no reference's run)
        ld (m_cnt),a
        ld a,(hl)               ; HL -> page, address
        inc hl
        ld (m_page),a
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (m_ptr),de
        ret

        ifdef MUSWAS
psgn:   ld (hl),a
        endif
; C = register, A = value
        ifdef MEXT
; the drums' list filled last time, started at a fixed line (a scene's interrupt, with m_ext not 0: the credits, whose tune runs from
; the main loop, its line one frame in two 11 lines later; the lists, 311 lines, were cut short and paused in turn: the pad rasped and
; sounded out of tune from the logo's end, our report 2026-12-23).  HL, A
; d_go stays (the tune clears it in its next call); m_was: the list started last, not started again (a frame without the tune's
; call), 0 after a frame without one
mstart: ld hl,(d_go)
        ld a,h
        or a
        jr z,1F
        ld a,(m_was)
        cp l
        jr nz,2F
        ld a,(m_was+1)
        cp h
        ret z
2:      ld (m_was),hl
        ld (ASIC_DMA0),hl
        ld a,(ASIC_DCSR)
        and 7
        or 1
        ld (ASIC_DCSR),a
        ret
1:      ld (m_was),hl
        ret
        endif
psgw:   push bc
        ld b,0xF4
        out (c),c
        ld bc,0xF6C0
        out (c),c
        ld c,0
        out (c),c
        ld b,0xF4
        out (c),a
        ld bc,0xF680
        out (c),c
        ld c,0
        out (c),c
        pop bc
        ret

music:  ld c,0                  ; the lists filled last time start now
        ifdef MEXT
        ld a,(m_ext)            ; (or by the scene's interrupt, mstart: channel 0 as it runs)
        or a
        jr z,0F
        ld a,(ASIC_DCSR)
        and 1
        ld c,a
        jr 1F
0:
        endif
        ld hl,(d_go)
        ld a,h
        or a
        jr z,1F
        ld (ASIC_DMA0),hl
        inc c
1:      ld a,c
        ifdef SIDV
        ld hl,SIDRUN
        or (hl)
        inc hl
        ld (hl),a
        endif
        ifdef BARSDMA
        ld hl,b_dma2                    ; (the bars' channel 2 runs on)
        or (hl)
        endif
        ld (ASIC_DCSR),a
        ld hl,d_hold            ; which channel is the drums' this frame?
        ld a,(hl)
        or a
        jr z,2F
        dec (hl)
        ld a,(d_next)           ; 1, 2, 4
2:      ld (over),a
        ld a,(musmode)
        or a
        jr nz,mu1
        ifdef MUSWAS
        ld hl,-1
        ld (MUSWAS),hl
        ld (MUSWAS+2),hl
        endif
        ifdef SIDV
        ld (SIDRUN),a
        endif
        ld hl,0                 ; off: and no list starts again
        ld (d_go),hl
        ld (d_left),a
        ld (d_hold),a
        ld c,7
        ld a,0x3F
        call psgw
        inc c
        xor a
        call psgw
        inc c
        call psgw
        inc c
        jp psgw

mu1:    ifdef SCENEROM                  ; the upper ROM in, in the scene's mode (the credits' tune runs in their picture)
        ld a,(garom)
        and 3
        or GA_MODE1_LOUP & 0xFC
        ld b,0x7F
        out (c),a
        else
        ld bc,0x7F00+GA_MODE1_LOUP
        out (c),c
        endif
        ld hl,(m_ptr)
        ld a,(m_page)
mu2:    ld b,UROM_PORT/256
        out (c),a
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        bit 7,d
        jr z,mu3
        ld a,e
        cp 0xFD
        jr z,muref
        ld a,(m_page)           ; (its page: A was it)
        inc a                   ; the next page ...
        ld hl,0xC000
        inc e
        jr z,mu2b
        ld hl,(m_loop)          ; ... or the tune again
        call place
        ex de,hl
        ld a,(m_page)
mu2b:   ld (m_page),a
        jr mu2
muref:  ld a,(hl)               ; a reference (pack.py's lay_records): its page, address, count; on from it, back after the count
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push af
        ld a,b
        ld (m_cnt),a
        ld (m_ret),hl
        ld a,(m_page)
        ld (m_retp),a
        pop af
        ex de,hl
        jr mu2b
mu3:    ld c,0
mu4:    srl d
        rr e
        jr nc,mu6
        ld a,(hl)
        inc hl
        push hl                 ; R7-R10 wait in the shadow
        ld b,a
        ld a,c
        sub 7
        cp 4
        jr nc,mu5
        add a,sh7&255
        ld l,a
        ld h,sh7/256
        ld (hl),b
        jr mu5b
mu5:
        ifdef SIDV
        ld a,c
        cp 6
        jr nc,1F
        ld hl,SIDS
        add a,l
        ld l,a
        ld (hl),b
1:
        endif
        ld a,c
        cp 12
        ld a,b
        jr nz,1F
        inc c                   ; bit 12 is R13
        call psgw
        dec c
        jr mu5b
1:      call psgw
mu5b:   pop hl
mu6:    inc c
        ld a,c
        cp 13
        jr nz,mu4
        ifdef SIDV
        bit 1,e
        jr z,1F
        ld a,(hl)
        inc hl
        ld (SIDW),a
1:
        endif
        bit 0,e
        call nz,drumon
        ld (m_ptr),hl
        ld a,(m_cnt)            ; a reference's run: back after its last
        or a
        jr z,mu_run
        dec a
        ld (m_cnt),a
        jr nz,mu_run
        ld hl,(m_ret)
        ld (m_ptr),hl
        ld a,(m_retp)
        ld (m_page),a
mu_run:
        ld a,(over)             ; the mixer, less the sampled channel
        ld d,a
        ifdef SIDV
        call sidv
        endif
        ld a,(sh7)
        ld c,a
        ld a,d                  ; its tone and its noise off: bits n, n + 3
        add a,a
        add a,a
        add a,a
        or d
        or c
        ld c,7
        ifdef MUSWAS                    ; only what is not there yet: MUSWAS = 4 bytes of RAM
        ld hl,MUSWAS
        cp (hl)
        call nz,psgn
n_=0
        dup 3
        inc c
        inc hl
        bit n_,d
        jr z,1F
        ld (hl),0xFF                    ; (a sample leaves its own volume there)
        jr 2F
1:      ld a,(sh7+1+n_)
        cp (hl)
        call nz,psgn
2:
n_=n_+1
        edup
        else
        call psgw
        inc c
        ld a,(sh7+1)
        bit 0,d
        call z,psgw
        inc c
        ld a,(sh7+2)
        bit 1,d
        call z,psgw
        inc c
        ld a,(sh7+3)
        bit 2,d
        call z,psgw
        endif
        ld hl,m_buf             ; fill a list for the next frame
        ld a,(hl)
        xor 1
        ld (hl),a
        ld hl,0
        ld (d_go),hl
        ld hl,d_left
        ld a,(hl)
        or a
        jp z,3F
        dec (hl)
        ifndef TSTUBON
        ld a,(d_page)
        cp 0xC4
        jr nc,8F
        ld b,UROM_PORT/256
        out (c),a
        jr 9F
8:      ld bc,0x7F00+RMR2_P0            ; an extra bank (the interrupt's ASIC page out while it is read)
        out (c),c
        out (c),a
9:
        endif
        ld hl,(d_list)
        ld a,(m_buf)
        or a
        jr z,1F
        ld de,0x280
        add hl,de
1:      ld (d_go),hl
        ex de,hl
        ld hl,(d_src)
        ifdef BARSDMA                   ; the bars (poc/bars): the display copies the volumes, a line at a time
        ld a,(d_pk)                     ; (a packed part: never the display's, pack.py's raw)
        or a
        jr nz,2F
        ld a,(b_on)
        or a
        jr z,2F
        ld (b_src),hl
        ld (b_dst),de
        ld de,311
        add hl,de
        ld (d_src),hl
        ld a,(d_page)
        ld (b_page),a
        jp 3F
2:
        endif
        ld a,(d_pk)
        or a
        ifdef TSTUBON
        ld a,(d_page)
        jr nz,4F
        call tvol
        jr 5F
4:      call tvolp
5:
        else
        jr z,4F
        call dnib
        jr 5F
4:      ld bc,311                       ; a volume into each LOAD (a loop: no part of disk 1's tunes is raw, pack.py's raw)
        jp 7F
6:
        dup 16-311%16
        ldi
        inc de
        edup
7:
        dup 311%16
        ldi
        inc de
        edup
        jp pe,6B
5:      ld a,(d_page)                   ; (after an extra bank: the first 64 KB, the ASIC's page again)
        cp 0xC4
        jr c,5F
        ld bc,0x7FC0
        out (c),c
        ld c,RMR2_P0_ASIC
        out (c),c
5:
        endif
        ld (d_src),hl
3:      ifdef SCENEROM                  ; a scene may read the upper ROM, and in another mode
        ld a,(uppage)
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        ld b,0x7F
        out (c),a
        else
        ld bc,0x7F00+GA_MODE1_LO
        out (c),c
        endif
        ret

        ifdef SIDV
        assert SIDS/256 == (SIDS+13)/256
sidlist: defw 0x2FFF
        dup 4
        defw 0x0800,0x1001,0x0800,0x1001
        edup
        defw 0x4001,0x4020
; D = the channels that have a sample -> and the one whose volume is the list's
sidv:   ld bc,0x0108                    ; B = the channel's bit, C = its volume's register
        ld hl,sh7+1
.look:  bit 5,(hl)
        jr nz,.here
        inc hl
        inc c
        sla b
        bit 3,b
        jr z,.look
.no:    ld hl,SIDRUN
        jp .off
.here:  ld a,d
        and b
        jr nz,.no                       ; a sample has it
        ld a,d
        or b
        ld d,a
        ld a,(hl)
        and 15
        dup 4,k_
        ld (SIDL+2+8*k_),a
        edup
        ld a,c
        dup 4,k_
        ld (SIDL+3+8*k_),a
        ld (SIDL+7+8*k_),a
        edup
        push de
        sub 8
        add a,a
        add a,SIDS&255
        ld l,a
        ld h,SIDS/256
        ld a,(hl)                       ; the period: 4 of the AY's steps are a line; what is over goes into some of the four waves
        inc hl
        ld h,(hl)
        ld l,a
        and 3
        ld c,a
        srl h
        rr l
        srl h
        rr l
        ld a,(SIDW)
        dec a
        dup 4,k_
        ld (SIDL+4+8*k_),a
        edup
        ld e,a
        ld d,0
        or a
        sbc hl,de
        dec hl                          ; the low ones; LOAD 0 takes one, LOOP too
        dec hl
        ld a,h
        or 0x10                         ; PAUSE
        ld h,a
        ld d,a
        ld e,l
        inc de
        ld (SIDL+8),hl
        ld a,c
        cp 2
        jr c,1F
        ld (SIDL+16),de
        jr 2F
1:      ld (SIDL+16),hl
2:      cp 3
        jr c,1F
        ld (SIDL+24),de
        jr 2F
1:      ld (SIDL+24),hl
2:      or a
        jr nz,1F
        dec hl
1:      ld (SIDL+32),hl
        pop de
        ld hl,SIDRUN
        ld a,(hl)
        or a
        ret nz
        ld (hl),2
        ld bc,SIDL
        ld (ASIC_DMA0+4),bc
        xor a
        ld (ASIC_DMA0+6),a              ; every line
        inc hl
        ld a,(hl)
        or 2
        jr .set
.off:   ld a,(hl)
        or a
        ret z
        ld (hl),0
        inc hl
        ld a,(hl)
        and 0xFD
.set:   ld (hl),a
        ifdef BARSDMA
        ld hl,b_dma2                    ; (the bars' channel 2 runs on)
        or (hl)
        endif
        ld (ASIC_DCSR),a
        ret
        endif

drumon: ld c,(hl)               ; number
        inc hl
        ld a,(hl)               ; frames
        inc hl
        ld (d_left),a
        ld (d_hold),a
        ld a,(hl)               ; channel
        inc hl
        push hl
        ld hl,LISTS
        ld de,LSTRIDE
        ld b,1
1:      or a
        jr z,2F
        add hl,de
        sla b
        dec a
        jr 1B
2:      ld (d_list),hl
        ld a,b
        ld (d_next),a
        ld b,0
        ld hl,drum_at
        add hl,bc
        add hl,bc
        add hl,bc
        ld a,(hl)                       ; (0x40: packed, two volumes a byte)
        and 0x40
        ld (d_pk),a
        ld a,(hl)
        ifndef TSTUBON
        bit 7,a                         ; (0x80: in the extra RAM, 128 KB: bank 0xC4 + the low bits at 0x4000, pack.py's ram)
        jr z,8F
        and 3
        add a,0xC4
        ld (d_page),a
        jr 9F
8:
        endif
        and 0x3F
        add a,DRUMPG
        ld (d_page),a
        push hl                 ; the mode's own loudness of them
        ld a,(musmode)
        ld hl,drum_pg-1
        ld c,a
        ld b,0
        add hl,bc
        ld a,(d_page)
        add a,(hl)
        ld (d_page),a
        pop hl
9:      inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (d_src),de
        pop hl
        ret

        ifndef NOPAD                    ; (disk 2 has no pad)
; the pad, once a frame: pad_new collects what was pressed since it was read
        ifdef FINAL
pad:    ret                     ; (the final cart: the pad is not read, no section jumps (our choice, 2026-12-24); pad_new stays 0,
        else                    ; the tests write it)
pad:    ld bc,0xF40E
        out (c),c
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld bc,0xF792            ; port A input
        out (c),c
        ld bc,0xF649            ; row 9
        out (c),c
        ld b,0xF4
        in a,(c)
        ld bc,0xF600
        out (c),c
        ld bc,0xF782
        out (c),c
        cpl
        ld hl,pad_was
        ld c,(hl)
        ld (hl),a
        ld b,a
        ld a,c
        cpl
        and b                   ; down now, not before
        inc hl
        or (hl)
        ld (hl),a
        ret
        endif
        endif

; ---- a packed drum part (pack.py's nibbles): HL = a frame's 156 bytes, DE = a list, 311 volumes into its LOADs (2 bytes apart);
; HL, DE after them.  B: NIBHI's page, C, IX's low byte used.  About 3.4 ms (the raw copy 2.2)
        macro NIBS
        push ix
        ld b,NIBHI/256
        ld ixl,31
.lp:
        dup 5
        ld a,(hl)
        inc hl
        ld c,a
        and 15
        ld (de),a
        inc de
        inc de
        ld a,(bc)                       ; the high nibble
        ld (de),a
        inc de
        inc de
        edup
        dec ixl
        jr nz,.lp
        ld a,(hl)                       ; the frame's last: a low nibble alone
        inc hl
        ld (de),a
        inc de
        pop ix
        endm
        ifndef TSTUBON
dnib:   NIBS
        ret
        endif
; the high nibbles: page 0, mapped while the tune plays (and in each block of a cart of three)
        align 256
NIBHI:
        dup 256, k
        defb k >> 4
        edup

        ifdef TSTUBON
; ---- the tune in one block (TUNEBLK) of a cart of three (the PicoGX's): read from the RAM (TSTUB), interrupts off, page 0 at
; 0x0000 (a read of its 0x3FFF - n puts block n in); page 0's 0x3FFB says which block it is (the cart's layout writes it).
; tstub_s to tstub_e: copied to TSTUB by the start.
        ifdef DLATE                     ; (raw parts in the extra RAM too: the stub longer, into the stack's unused bottom)
TRBUF   equ TSTUB+0x160                 ; a record: at most 19 bytes
        else
TRBUF   equ TSTUB+0xE0                  ; a record: at most 19 bytes
        endif
tstub_s:
        disp TSTUB
; A = the page, HL = volumes, DE = a DMA list: 311 of them into its LOADs, 2 bytes apart (HL, DE after them)
        ifdef DLATE
tvol:   cp 0xC4                         ; (an extra bank: pack.py's late raw parts)
        jp nc,tvbraw
        call tin
        call tvcopy
        jr tout
tvcopy: ld bc,311
        jp tv_in
        else
tvol:   call tin
        ld bc,311
        jp tv_in
        endif
tv_lp:
        dup 16-311%16
        ldi
        inc de
        edup
tv_in:
        dup 311%16
        ldi
        inc de
        edup
        jp pe,tv_lp
        ifdef DLATE
        ret
        else
        jr tout
        endif
; A = the page, HL = packed volumes (a frame's), DE = a list: as tvol, unpacked
tvolp:  cp 0xC4                         ; (an extra bank, 128 KB: pack.py's ram)
        jr nc,tvbank
        call tin
        call tvnib
tout:   push hl                         ; this block again
        ld a,(thome)
        cpl
        ld l,a
        ld h,0x3F
        ld a,(hl)
        pop hl
        ret
tin:    push bc
        ld b,UROM_PORT/256
        out (c),a
        pop bc
        ld a,(0x3FFB)
        ld (thome),a
        ld a,(0x3FFF-TUNEBLK)
        ret
thome:  defb 0
mhomea: defw 0x3FFF                     ; d2blk's: the block to go back to (the read of its 0x3FFF - n)
irmr:   defb RMR2_P0_ASIC               ; the RMR2 the credits' interrupt leaves (crxit): tvbank's extra bank wants the ASIC's page out
tvnib:  NIBS
        ret
; A = the bank's RAM configuration: at 0x4000 meanwhile (the ASIC's page out); then the main program's (ramcfg) and the ASIC
        ifdef DLATE                     ; (A = the bank: raw volumes, tvcopy's; packed, tvnib's)
tvbraw: push hl
        ld hl,tvcopy
        jr tvbsel
tvbank: push hl
        ld hl,tvnib
tvbsel: ld (tvbcall+1),hl
        pop hl
        else
tvbank:
        endif
tvbank0: push af
        ld a,RMR2_P0                    ; (an interrupt meanwhile leaves the ASIC's page out: the credits' crxit, kernel.inc's irmr)
        ld (irmr),a
        pop af
        ld bc,0x7F00+RMR2_P0
        out (c),c
        out (c),a
tvbcall: call tvnib
        ld a,RMR2_P0_ASIC
        ld (irmr),a
        ld a,(ramcfg)
        or 0xC0
        ld bc,0x7F00+RMR2_P0_ASIC
        out (c),a
        out (c),c
        ret
        ifdef DLATE
        assert $ <= TRBUF && TRBUF+20 <= TSTUB+0x180
        else
        assert $ <= TRBUF && TRBUF+20 <= TSTUB+0x100
        endif
        ent
tstub_e:
; d2frame (poc/disk2/kernel.inc): the tune's block in for all of the tune (its records straight from the ROM; this code is in
; page 0, the same in the three blocks but its 0x3FFB), none to switch in it (the floor, the logo, the credits: a switch at each
; record was 30 us more there, and the floor's heaviest frames had 7 us to spare); the block as it was after
d2blk:  ld a,(0x3FFB)
        cp TUNEBLK
        jp z,music
        cpl
        ld (mhomea),a                   ; (0x3FFF less the block: a read there puts it in)
        ld a,(0x3FFF-TUNEBLK)
        call music
        ld hl,(mhomea)
        ld a,(hl)
        ret
        endif
