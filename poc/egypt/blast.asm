; The blast behind the black pyramid (blast.py), in page 0 of the desert's block: a still picture in
; the standard screen, 320 x 200 in mode 0, the pyramid's edges 16 hardware sprites.  The frame keeps its
; shape (an overscan made the OSSC lose its sync, HW-123).
; All is white while it is made ready; then every colour goes its way by itself, at both ends.
BLR12   equ 0x30                        ; the screen at 0xC000

; E = 1: make it ready, 0: (by the way back) the window again
blasts: ld a,e
        or a
        jp z,blastoff
        xor a
        ld (flying),a
        ld (fresh),a
        ld hl,0x0FFF
        ld (inks),hl
        ld (inks+2),hl
        ld (inks+4),hl
        ld (inks+6),hl
        ld (border),hl
        ld hl,(b_to)                    ; one of the two lists: pen 0 all the way; the other one for the colours
        push hl
        ld de,whole
        ex de,hl
        ld bc,wholeend-whole
        ldir
        ld a,1
        ld (bl_on),a                    ; (no more of `fades`)
        pop hl
        di
        ld (bandp),hl
        ei
        ld a,l
        xor LISTLEN
        ld l,a
        ld (bl_cols),hl
        call nomelon
        call blframes
        ld a,15
        call blfade
        ld hl,blast1                    ; the sprites' pixels, through the screen (all white: not seen)
        ld de,0xC000
        push de
        call unzxp
        pop hl
        call melasic
        ld de,0x4000
1:      ld a,(hl)                       ; (a sprite's pixel is the low four bits)
        inc hl
        ld (de),a
        inc e
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc de
        bit 4,d
        jr z,1B
        ld hl,blsprs
        ld de,ASIC_SPR
        ld a,16
2:      ld bc,4
        ldir
        ex de,hl
        ld (hl),SPR_X2Y1
        ld c,4
        add hl,bc
        ex de,hl
        dec a
        jr nz,2B
        call melpage0
        ld hl,blast0                    ; the picture
        ld de,0xC000
        call unzxp
        ld a,0x88                       ; mode 0
        ld hl,BLR12
        ld de,blflat
        ld c,38                         ; (a frame as all are: the shape stays)
        ld b,8
        jr blshape
; the standard screen: 40 x 25, two empty buffers
blastoff: ld a,(bl_on)
        or a
        ret z
        call melasic
        call meloff
        call melpage0
        ld hl,0x4000
        call empty
        ld hl,0xC000
        call empty
        ld a,GA_MODE1_LO
        ld l,0x30
        ld de,blflat
        ld c,38
        ld b,12
        call blshape
        xor a
        ld (bl_on),a
        ret
; A = mode, L = R12, C = R4 for one frame, B = the milliseconds from that frame's interrupt on until DE's go
; to the CRTC: between the next frame's begin and its sync
blshape: ld (newga),a
        push hl                         ; the mode now: the screen's address stays, so there is no flip to take it
        ld hl,garom                     ; (the interrupt gives it to the gate array)
        xor (hl)
        and 3
        xor (hl)
        ld (hl),a
        pop hl
        ld a,l
        ld (newr12),a
        ld hl,bl_r4
        ld (hl),c
1:      ld a,(hl)
        or a
        jr nz,1B
2:      ld c,0                          ; 256 x 4 us
3:      dec c
        jr nz,3B
        djnz 2B
        ex de,hl
        ld e,5
4:      ld a,(hl)
        inc hl
        ld bc,0xBC00
        out (c),a
        ld a,(hl)
        inc hl
        inc b
        out (c),a
        dec e
        jr nz,4B
        ret
blflat: defb 7,30, 4,38, 6,25, 1,40, 2,46
whole:  defb WINTOP-2
        defw 0x0FFF
        defb 200
        defw 0x0FFF
        defb 0
wholeend:
; on into the next block: the standard screen, empty, all black still
goending: call blastoff
        ld a,1                          ; (no more of `fades`)
        ld (bl_on),a
        call nomelon
        call blframes
        ld a,(sect)
        ld hl,0x3FFD
        jp goblock
; the next frame's interrupt is over
blframes: ld hl,vtime
        ld a,(hl)
1:      cp (hl)
        jr z,1B
        ret

; ---- from the main loop: the colours of the next frame, if they change
blast:  ld hl,(tick)
        inc hl
        ld de,BLASTOUT
        or a
        sbc hl,de
        jr c,1F
        ld de,BLSTEP2
        call blsteps_                   ; darker and darker
        inc a
        cp 16
        jr c,4F
        ld a,15
4:      neg
        jr 3F
1:      ld de,BLASTOUT-BLASTIN+BLSTEP   ; out of the white
        add hl,de
        ld a,15
        jr nc,3F                        ; (not yet)
        call blsteps
        ld b,a
        ld a,15
        sub b
        jr nc,3F
        xor a
3:      ld hl,bl_lv
        cp (hl)
        ret z
; A = at least so white, 1 to 15; -1 to -15: so much darker -> the colours, for the interrupt
blfade: ld (bl_lv),a
        ld c,a
        ld de,(bl_cols)
        ld hl,blinks
        ld b,BLPENS+15
1:      push bc
        ld a,(hl)                       ; red
        inc hl
        call blone
        rlca
        rlca
        rlca
        rlca
        ld b,a
        ld a,(hl)                       ; green
        inc hl
        call blone
        inc de
        ld (de),a
        dec de
        ld a,(hl)                       ; blue
        inc hl
        call blone
        or b
        ld (de),a
        inc de
        inc de
        pop bc
        djnz 1B
        ld a,1
        ld (bl_new),a
        ld hl,bl_new                    ; (not to be written to before they are used)
2:      cp (hl)
        jr z,2B
        ret
blone:  bit 7,c
        jr nz,1F
        cp c
        ret nc
        ld a,c
        ret
1:      add a,c
        ret c
        xor a
        ret
; A = HL / BLSTEP, 16 at most
blsteps: ld de,BLSTEP
blsteps_: xor a
1:      or a
        sbc hl,de
        ret c
        inc a
        cp 16
        jr c,1B
        ret

; ---- in the frame's interrupt: new colours, and the one odd frame's length
blframe: ld hl,bl_r4
        ld a,(hl)
        or a
        jr z,1F
        ld (hl),0
        ld bc,0xBC04
        out (c),c
        inc b
        out (c),a
1:      ld hl,bl_new
        ld a,(hl)
        or a
        ret z
        ld (hl),0
        ld hl,(bl_cols)
        push hl
        ld de,ASIC_PAL
        ld bc,2*BLPENS
        ldir
        ld de,ASIC_SPRPAL
        ld bc,30
        ldir
        pop hl
        ld de,inks                      ; (the kernel's, from the next frame on)
        push hl
        ld bc,8
        ldir
        pop hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (border),de
        ld (ASIC_BORDER),de
        ld hl,(bandp)
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        ret
