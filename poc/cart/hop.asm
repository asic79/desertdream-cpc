; hop.asm - a cart's page 0 that only starts the kernel at lower page J (-DJ=n): the single cart's block 0 has
; disk 2's kernel at page 0 and disk 1's elsewhere; this is the test carts' stand-in (poc/cart: the map's tests).
        include "plus.inc"
        org 0x0000
        di
        ld sp,0xBFFE
        call asic_unlock
        ld hl,go
        ld de,0xBF00
        ld bc,goend-go
        ldir
        jp 0xBF00
go:     ld bc,0x7F00+0xA0+J
        out (c),c
        jp 0
goend:
        include "plus_lib.inc"
        assert $ <= 0x3FF0
        ds 0x4000-$
