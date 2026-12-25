; The desert's background: colours by lines, all of them pen 0's, worked out live from where the horizon
; is and how high the eye.  The part brings: two lists LISTLEN apart (b_to: the one not in use; bandp:
; the interrupt's), (colours): egypt.py's table, (horizon), (spread), (edge): what is around the
; window, (white): how pale all is.
; ---- the list of colours for the interrupt, into the one it does not use: the sky's at their
; distance above the horizon, the ground's at theirs x the eye's height below it
allbands: ld hl,(b_to)
        ld (hl),WINTOP-2                ; the top's colour: from the window's first line on
        inc hl
        ld de,BLUE
        call colour
        ld ixl,WINTOP-2                 ; the last line
        ld iy,(colours)
        ld b,NSKY
1:      ld a,(horizon)
        add a,(iy+0)
        call band
        djnz 1B
        ld b,NGROUND
2:      push bc
        ld a,(spread)                   ; x (iy) / 256
        ld e,(iy+0)
        push hl
        ld h,0
        ld l,h
        ld d,h
        ld b,8
3:      add hl,hl
        rla
        jr nc,4F
        add hl,de
4:      djnz 3B
        ld a,l                          ; rounded
        rla
        ld a,h
        adc a,b
        ld c,160                        ; below the window?
        jr c,6F
        ld h,a
        ld a,(iy+0)                     ; (the last one's is twice as far)
        add a,2
        ld a,h
        jr nc,5F
        add a,a
        jr c,6F
5:      cp c
        jr nc,6F
        ld hl,horizon
        add a,(hl)
        jr c,6F
        ld c,a
6:      ld a,c
        pop hl
        call band
        pop bc
        djnz 2B
        ld (hl),WINTOP-2+160            ; the window's end
        inc hl
        ld de,(edge)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),200
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),0
        ret
; the list made last: from the next frame on
useband: ld hl,(b_to)
        di
        ld (bandp),hl
        ei
        ld a,l
        xor LISTLEN
        ld l,a
        ld (b_to),hl
        ret
; A = a window's line, (IY+1) = the colour from there on; two lines at least after the last one
; (the interrupt takes longer than a line)
band:   cp 158
        jr nc,2F
        add a,WINTOP-2
        ld c,ixl
        inc c
        inc c
        cp c
        jr nc,1F
        ld a,c
        cp WINTOP-2+158
        jr nc,2F
1:      ld ixl,a
        ld (hl),a
        inc hl
        ld e,(iy+1)
        ld d,(iy+2)
        call colour
2:      inc iy
        inc iy
        inc iy
        ret
; DE = a colour, D = blue, E = red << 4 | green -> the ASIC's way, as white as (white) says -> (HL)+
colour: push bc
        ld a,(white)
        ld c,a
        ld a,e                          ; red
        rrca
        rrca
        rrca
        rrca
        call paler
        rlca
        rlca
        rlca
        rlca
        ld b,a
        ld a,d                          ; blue
        call paler
        or b
        ld (hl),a
        inc hl
        ld a,e                          ; green
        call paler
        ld (hl),a
        inc hl
        pop bc
        ret
paler:  and 15
        bit 7,c
        jr nz,1F
        cp c
        ret nc
        ld a,c
        ret
1:      add a,c
        sub 0x80
        cp 15
        ret c
        ld a,15
        ret
