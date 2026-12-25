; XPR block-switch test cart (2026-12-12): a 1.5 MB cartridge is
; three 512 KB blocks; a read of page 0's 0x3FFF / 0x3FFE / 0x3FFD puts block
; 0 / 1 / 2 in the slot (PicoGX Programming.md; 0x3FFC is reserved).
; The kernel (page 0) is identical in the three blocks but for IDBYTE; pages
; 1 and 31 of each block hold their own id byte.  The blocks are visited
; 0 1 2 0 2 1 0, first with the switching read done from RAM, then from the
; kernel itself in ROM (the next fetch comes from the new block's copy).
; Result at 0x8000: 2 x 7 x 3 ids (page 0, page 1, page 31), then at 0x80FF
; the verdict.  Border and screen: GREEN = every id right, BLUE = the block
; never changed (no XPR support), RED = anything else.
; Build: tools/build_xprtest.sh  (-> build/xpr_switch_test.xpr)
        ifndef BLOCK
        define BLOCK 0
        endif
RES     equ 0x8000
VERDICT equ 0x80FF
RAMCODE equ 0x9000
        org 0x0000
        di
        ld sp,0xA000
        ld bc,0x7FC0
        out (c),c
        ld hl,crtc
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld hl,0xC000            ; the screen: pen 0 everywhere
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0
        ldir
        ld hl,visit             ; the routine's RAM copy
        ld de,RAMCODE
        ld bc,visit_e-visit
        ldir
        ld ix,RES
        ld hl,order
        ld b,7
l1:     push bc
        push hl
        ld l,(hl)
        ld h,0x3F
        call RAMCODE            ; the read done from RAM
        pop hl
        inc hl
        pop bc
        djnz l1
        ld hl,order
        ld b,7
l2:     push bc
        push hl
        ld l,(hl)
        ld h,0x3F
        call visit              ; the read done from ROM
        pop hl
        inc hl
        pop bc
        djnz l2
; compare
        ld hl,RES
        ld de,expect
        ld b,42
        ld c,0                  ; bit 0 = wrong, bit 1 = an id other than 0
cmp:    ld a,(de)
        cp (hl)
        jr z,c1
        set 0,c
c1:     ld a,(hl)
        or a
        jr z,c2
        set 1,c
c2:     inc hl
        inc de
        djnz cmp
        ld a,c
        ld hl,0x5601            ; bright green on GA; verdict 1 = pass
        ld h,0x52
        cp 2
        jr z,show
        ld hl,0x5502            ; blue, 2 = never switched
        cp 1
        jr z,show
        ld hl,0x4C03            ; red, 3 = wrong
show:   ld a,l
        ld (VERDICT),a
        ld bc,0x7F00
        out (c),c               ; pen 0
        out (c),h
        ld a,0x10               ; border
        out (c),a
        out (c),h
halt_:  jr halt_
; HL = the switch address; stores three ids at IX.  Position independent.
visit:  ld a,(hl)               ; the switch
        ld a,(IDBYTE)
        ld (ix+0),a
        ld bc,0x7F81            ; mode 1, both ROMs on
        out (c),c
        ld bc,0xDF81            ; page 1 at 0xC000
        out (c),c
        ld a,(0xC000)
        ld (ix+1),a
        ld bc,0xDF9F            ; page 31
        out (c),c
        ld a,(0xFFFF)
        ld (ix+2),a
        ld bc,0x7F89            ; upper ROM off
        out (c),c
        ld bc,3
        add ix,bc
        ret
visit_e:
order:  defb 0xFF,0xFE,0xFD,0xFF,0xFD,0xFE,0xFF
expect:
        dup 2
        defb 0,0,0, 1,1,1, 2,2,2, 0,0,0, 2,2,2, 1,1,1, 0,0,0
        edup
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
        assert $ < 0x3F00
        ds 0x3F00-$
IDBYTE: defb BLOCK
        ds 0x3FFC-$
        defb 0,0,0,0            ; the switch addresses: never fetch here
