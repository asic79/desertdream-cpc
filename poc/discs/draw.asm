; ---- the five discs, from how they are on the screen to how they are to be
; One whose lines the beam has gone past, and will not come to again while they change; or that are done before it comes.
dcdraw: ld a,0x1F
        ld (dcleft),a
1:      xor a
2:      ld (dck),a
        ld b,a
        ld a,(dcleft)
        or a
        ret z
        inc b
3:      rrca
        djnz 3B
        jr nc,4F                        ; that one is done
        call dcfree
        jr c,5F
4:      ld a,(dck)
        inc a
        cp 5
        jr nz,2B
        call dcurgent                   ; none now: wait, if there is time
        jr nc,1B
        ld a,(dcleft)                   ; no: the first of them
        ld b,-1
6:      inc b
        rrca
        jr nc,6B
        ld a,b
        ld (dck),a
5:      ld a,(dck)
        ld b,a
        inc b
        ld a,0x80
7:      rlca
        djnz 7B
        ld hl,dcleft
        xor (hl)
        ld (hl),a
        call dcnow
        push hl
        call dcone
        call dcnow
        pop de
        or a
        sbc hl,de
        push hl
        call dctimeof
        pop de
        ld a,(hl)                       ; the time it took: half this, half the ones before
        inc hl
        ld h,(hl)
        ld l,a
        add hl,de
        srl h
        rr l
        ex de,hl
        call dctimeof
        ld (hl),e
        inc hl
        ld (hl),d
        jr 1B
dctimeof: ld a,(dck)
        add a,a
        ld l,a
        ld h,0
        ld bc,dctime
        add hl,bc
        ret
; HL = the lines that have gone by, by the last interrupt
dcnow:  di
        ld hl,(dcfbase)
        ld a,(dcline)
        ei
        ld e,a
        ld d,0
        add hl,de
        ret
; carry: no more time to wait: what is left needs all there is until the next picture
dcurgent: ld hl,(dct)
        ld de,(dcstep)
        add hl,de
        ld de,(tick)
        or a
        sbc hl,de
        jr c,9F
        jr z,9F
        ld a,l
        ld hl,-312+250-DCSPARE
        ld de,312
1:      add hl,de
        dec a
        jr nz,1B
        ld a,(dcline)
        ld e,a
        ld d,0
        cp DCFRAME
        jr nz,3F
        ld e,62                         ; (just after the tick)
        add hl,de
        ld e,d
3:      or a
        sbc hl,de
        jr c,9F
        ld a,(dcleft)                   ; less what each takes
        ld c,a
        ld ix,dctime
        ld b,5
4:      srl c
        jr nc,5F
        ld e,(ix+0)
        ld d,(ix+1)
        or a
        sbc hl,de
        jr c,9F
5:      inc ix
        inc ix
        djnz 4B
        or a
        ret
9:      scf
        ret
; carry: the disc (dck) may be drawn now.  Its two edges are drawn one after the other: each has to stay behind the beam all the way, and
; not be reached by it when it comes round again; or before it
dcfree: call dcspan
        ld a,(dcrows)
        inc a
        jp z,dcyes                      ; nothing to draw
        call dctimeof
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld (dclong),bc
        srl b
        rr c                            ; BC: how long an edge takes
        ld a,(dcline)                   ; HL: the beam's line in the window: there, or up to 40 below
        ld l,a
        ld h,0
        ld de,-TOP
        cp DCFRAME
        jr nz,1F
        ld e,-TOP+24                    ; (the tune has been played since)
        add hl,de
        jr 2F
1:      add hl,de
        jr c,2F
        ld de,312
        add hl,de
2:      ld (dcbeam),hl
        ld a,(dcrows)
        add a,a
        ld (dcfrom),a
        add a,DCNEAR
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr c,3F
        ld hl,(dcbeam)                  ; behind it: the first edge too when it ends
        add hl,bc
        push hl
        ld a,(dcrows+1)
        add a,a
        ld (dcto),a
        add a,DCNEAR
        ld e,a
        jr nc,$+3
        inc d
        or a
        sbc hl,de
        pop hl
        jr c,dcno
        ld de,(dcfrom)                  ; the second before it comes again, at its beginning and its end
        ld d,0
        or a
        sbc hl,de
        ld de,312-40-DCNEAR
        sbc hl,de
        ret nc
        ld hl,(dcbeam)
        ld bc,(dclong)
        add hl,bc
        ld de,(dcto)
        ld d,0
        or a
        sbc hl,de
        jr c,dcyes
        ld de,312-40-DCNEAR
        sbc hl,de
        ret
3:      ld hl,(dcbeam)                  ; before it: the second one's beginning, its end
        ld de,40+DCNEAR
        add hl,de
        push hl
        add hl,bc
        ld de,(dcfrom)
        ld d,0
        or a
        sbc hl,de
        pop hl
        ret nc
        ld bc,(dclong)
        add hl,bc
        ld a,(dcrows+1)
        add a,a
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ret
dcno:   or a
        ret
dcyes:  scf
        ret
; (dcrows) = the rows of the disc (dck) that change, 0xFF: none; IX = how it is to be, IY = how it is
dcspan: ld a,(dck)
        ld c,a
        add a,a
        add a,a
        ld b,a
        add a,a
        ld e,a
        ld d,0
        ld ix,dcnew
        add ix,de
        ld a,b
        add a,c
        ld e,a
        ld iy,dcold
        add iy,de
        ld a,(ix+0)
        cp (iy+0)
        jr c,1F
        ld a,(iy+0)
1:      ld (dcrows),a
        ld a,(ix+1)
        cp (iy+1)
        jr nc,2F
        ld a,(iy+1)
2:      ld (dcrows+1),a
        ret
dcrows: defw 0
dclong: defw 0
dcbeam: defw 0
dcfrom: defw 0
dcto:   defw 0

; the disc (dck)
dcone:  call dcspan
        ld a,(dcrows)
        inc a
        ret z
        ld a,(ix+2)
        ld (dcx),a
        ld l,a
        ld h,DCCLIP/256
        ld a,(hl)
        ld (dcxc),a
        ld a,(dck)
        ld c,a
        ld b,0
        ld hl,dccodes
        add hl,bc
        ld a,(hl)
        ld (dccode),a
        ld a,c
        add a,a
        add a,DCARR/256
        ld (dcpage),a
        ld a,(ix+0)                     ; the rows that had nothing of it: both edges in its middle
        inc a
        jr z,3F
        ld a,(iy+0)
        inc a
        jr nz,1F
        ld c,(ix+0)                     ; it was not there at all
        ld a,(ix+1)
        inc a
        call dcempty
        jr 3F
1:      ld c,(ix+0)
        ld a,(ix+1)
        inc a
        cp (iy+0)
        jr c,2F
        ld a,(iy+0)
2:      call dcempty
        ld a,(iy+1)
        inc a
        cp (ix+0)
        jr nc,4F
        ld a,(ix+0)
4:      ld c,a
        ld a,(ix+1)
        inc a
        call dcempty
3:      ld a,(ix+0)
        inc a
        jr z,7F
        ld a,(ix+3)                     ; its widths' list: one for even lines, one for odd ones
        add a,a
        ld l,a
        ld a,(ix+4)
        and 1
        add a,l
        ld l,a
        ld h,DCPTL/256
        ld e,(hl)
        inc h
        ld d,(hl)
        push de
        ld l,(ix+4)                     ; how many rows of it are above the window?
        ld h,(ix+5)
        ld e,(ix+3)
        ld d,0
        or a
        sbc hl,de
        inc hl
        sra h
        rr l
        ex de,hl
        ld l,(ix+0)
        ld h,0
        or a
        sbc hl,de
        pop de
        add hl,de
        ld (dcwide),hl
7:      ld a,(ix+3)
        inc a
        srl a
        ld (dchalf),a
; the left edge: 0 all the way, before and now?  Never outside the window?
        ld a,(dcx)
        ld c,0
        cp 200
        jr nc,1F
        or a
        jr nz,2F
1:      inc c
2:      ld a,c
        and (iy+3)
        ld (iy+3),c
        jr nz,dcrite
        ld a,(dcpage)
        ld (dcarr),a
        ld a,(dcx)
        ld c,0
        cp DCWIDE+1
        jr nc,3F
        ld hl,dchalf
        cp (hl)
        jr nc,4F
3:      inc c
4:      inc a                           ; its x + 1 - (w + 1)
        call dcedge
dcrite: ld a,(dcx)                      ; the right one: all the way?
        ld c,0
        cp 200
        jr nc,1F
        cp DCWIDE
        jr c,1F
        inc c
1:      ld a,c
        and (iy+4)
        ld (iy+4),c
        jr nz,dcthen
        ld a,(dcpage)
        inc a
        ld (dcarr),a
        ld c,3
        ld a,(dcx)
        cp 200
        jr nc,2F
        ld hl,dchalf
        add a,(hl)
        cp DCWIDE+1
        jr nc,2F
        dec c
2:      ld a,(dcx)
        call dcedge
dcthen: ld a,(ix+0)
        ld (iy+0),a
        ld a,(ix+1)
        ld (iy+1),a
        ret
dcx:    defb 0
dcxc:   defb 0
dccode: defb 0
dcpage: defb 0
dcarr:  defb 0
dchalf: defb 0
dcwide: defw 0
dccodes: defb 0xC0,0x0C,0x30,0x03,0xFF  ; pens 1, 2, 4, 8, 15 in both pixels of a byte
; the rows from C on, before A
dcempty: sub c
        ret c
        ret z
        ld b,a
        ld a,(dcpage)
        ld h,a
        ld l,c
        ld a,(dcxc)
1:      ld (hl),a
        inc h
        ld (hl),a
        dec h
        inc l
        djnz 1B
        ret

; an edge, in up to three pieces: rows with nothing of it any more, its own, again nothing.
; A = what its widths are added to; C = which of the four loops (dcvar)
dcedge: ld (dcadd),a
        ld a,c
        add a,a
        add a,a
        ld (dcstage),a
        ld a,(dccode)
        exx
        ld c,a
        exx
        ld a,(ix+0)
        inc a
        jr nz,1F
        ld a,(dcrows)                   ; nothing at all any more
        ld c,a
        ld a,(dcrows+1)
        inc a
        jr dcnone
1:      ld a,(dcrows)
        ld c,a
        ld a,(ix+0)
        call dcnone
        ld a,(ix+1)
        inc a
        ld c,a
        ld a,(dcrows+1)
        inc a
        call dcnone
        ld a,(dcstage)                  ; where its first row's piece of code is, and the one after its last, that becomes a `ret`
        ld e,a
        ld d,0
        ld hl,dcvar
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)                       ; (the size of one)
        push bc
        push de
        ld a,(ix+0)
        call muluu
        pop de
        pop bc
        push bc
        add hl,bc
        ld (dcgo+1),hl
        ld a,(ix+1)
        inc a
        call muluu
        pop bc
        add hl,bc
        ld a,(hl)
        ld (hl),0xC9
        push hl
        push af
        ld de,(dcwide)
        ld b,DCCLIP/256
        ld l,(ix+0)
        ld a,(dcarr)
        ld h,a
        push ix
        push iy
        ld a,(dcadd)
        ld ixl,a
dcgo:   call 0
        pop iy
        pop ix
        pop af
        pop hl
        ld (hl),a
        ret
dcadd:  defb 0
; the rows from C on, before A: nothing of it
dcnone: sub c
        ret c
        ret z
        ld b,a
        ld l,c
        ld a,(dcarr)
        ld h,a
        push iy
1:      ld a,(dcxc)
        cp (hl)
        jr z,2F
        ld c,(hl)
        ld (hl),a
        ld iyl,c
        ld a,l
        exx
        add a,a
        ld l,a
        ld h,DCLINE/256
        ld e,(hl)
        inc l
        ld h,(hl)
        ld l,e
        ld a,(dcxc)
        call dcchx
2:      inc l
        djnz 1B
        pop iy
        ret

; a row of an edge, as it is a hundred times in the RAM: 4 kinds.  DE: the widths, HL: the edge's array, IXL: its x, B: DCCLIP
        macro DCROW left,clip
        ld a,(de)
        inc de
        if left
        cpl
        endif
        add a,ixl
        if clip
        ld c,a
        ld a,(bc)
        endif
        cp (hl)
        jr z,.same
        ld c,(hl)
        ld (hl),a
        ld iyl,c
        exx
        ld hl,0
        call dcch
.same:  inc l
        endm
dct0:   DCROW 1,0
dct1:   DCROW 1,1
dct2:   DCROW 0,0
dct3:   DCROW 0,1
dct4:
DCSIZE  equ dct4-dct0
dcvar:  defw DCGEN, dct1-dct0, DCGEN+ROWS*(dct1-dct0)+1, dct2-dct1
        defw DCGEN+ROWS*(dct2-dct0)+2, dct3-dct2, DCGEN+ROWS*(dct3-dct0)+3, dct4-dct3
        assert DCGEN+ROWS*DCSIZE+4 <= 0x10000
; the code and the lines' addresses
dcgen:  ld hl,0x4000+36-DCWIDE/4                    ; each line's first byte: the window is in the middle of the 72
        ld de,DCLINE
        ld b,ROWS
1:      ld a,l
        ld (de),a
        inc e
        ld a,h
        ld (de),a
        inc e
        call dcnextrow
        djnz 1B
        ld de,DCGEN
        ld hl,dct0
        ld a,dct1-dct0
        call 2F
        ld hl,dct1
        ld a,dct2-dct1
        call 2F
        ld hl,dct2
        ld a,dct3-dct2
        call 2F
        ld hl,dct3
        ld a,dct4-dct3
2:      ld (dcgs+1),hl
        ld (dcgn+1),a
        ld hl,0x4000+36-DCWIDE/4
        ld b,ROWS
3:      push bc
        push hl
dcgs:   ld hl,0
dcgn:   ld bc,0
        ldir
        pop hl
        push de
        ex de,hl
        ld bc,-6
        add hl,bc
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        inc hl
        ld a,e
        cp 257-DCWIDE/2                          ; does the line go over a page's end?
        ld bc,dcch
        jr c,4F
        ld bc,dcchx
4:      ld (hl),c
        inc hl
        ld (hl),b
        ex de,hl
        call dcnextrow
        pop de
        pop bc
        djnz 3B
        ld a,0xC9
        ld (de),a
        inc de
        ret
dcnextrow: ld a,h
        add a,0x10
        ld h,a
        ret p
        push bc
        ld bc,72-0x4000
        add hl,bc
        pop bc
        ret

; the pixels between A and IYL of the two lines at HL change by the code C.  Comes with the other registers, goes back to the first ones.
; Four ways: does it begin, does it end with half a byte?
        macro DCNEXT over,all
        if over
        inc hl
        if all
        inc de
        endif
        else
        inc l
        if all
        inc e
        endif
        endif
        endm
        macro DCCOL over                ; a byte in both lines, 9 us
        ld a,(hl)
        xor c
        ld (hl),a
        ld (de),a
        DCNEXT over,1
        endm
        macro DCPART over,hd,tl     ; from the byte B on, to the byte A
        sub b
        if hd
        dec a
        endif
        ld e,a
        ld a,l
        add a,b
        ld l,a
        if over
        jr nc,.in
        inc h
.in:
        endif
        if hd
        ld a,c
        and 0x55
        xor (hl)
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        DCNEXT over,0
        endif
        ld a,e
        if hd+tl
        or a
        jr z,.tail
        endif
        cp 4
        jr nc,.long
.short: ld a,(hl)
        xor c
        ld (hl),a
        set 3,h
        ld (hl),a
        DCNEXT over,0
        dec e
        jr z,.down
        ld a,(hl)
        xor c
        ld (hl),a
        res 3,h
        ld (hl),a
        DCNEXT over,0
        dec e
        jr nz,.short
.tail:  if tl
        ld a,c
        and 0xAA
        xor (hl)
        ld (hl),a
        set 3,h
        ld (hl),a
        endif
        exx
        ret
.down:  if tl
        ld a,c
        and 0xAA
        xor (hl)
        ld (hl),a
        res 3,h
        ld (hl),a
        endif
        exx
        ret
.long:  ld b,a
        ld d,h
        set 3,d
        ld e,l
        srl b
        jr nc,.two
        DCCOL over
.two:   srl b
        jr nc,.four
        DCCOL over
        DCCOL over
.four:  DCCOL over
        DCCOL over
        DCCOL over
        DCCOL over
        djnz .four
        if tl
        jr .tail
        else
        exx
        ret
        endif
        endm
        macro DCCH over
        ld b,iyl
        cp b
        jr nc,.up
        ld d,a
        ld a,b
        ld b,d
.up:    srl a
        jp c,.half
        srl b
        jp c,.head
        DCPART over,0,0
.head:  DCPART over,1,0
.half:  srl b
        jp c,.both
        DCPART over,0,1
.both:  DCPART over,1,1
        endm
dcch:   DCCH 0
dcchx:  DCCH 1
