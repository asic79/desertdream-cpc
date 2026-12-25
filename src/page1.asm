; page1.asm - the cpcdev example cartridge, cart page 1: data read through
; the upper ROM window (selected at 0xC000 by port 0xDF, value 0x80 + 1).
; Colours are 12-bit Plus inks: lo byte = red << 4 | blue, hi = green.
        org   0xC000
tables:
        defb  0x08,0x00           ; ink 0 (overwritten by the raster split)
        defb  0xF0,0x0F           ; ink 1 yellow (red + green)
        defb  0x0F,0x0F           ; ink 2 cyan (green + blue)
        defb  0xFF,0x0F           ; ink 3 white
        defb  0x00,0x00           ; border black
        defb  0xFF,0x0F           ; sprite pen 1 white
        defb  0xF0,0x00           ; sprite pen 2 red
        defb  0x00,0x0F           ; sprite pen 3 green
        ds    tables + 32 - $, 0
        defb  0x08,0x00           ; +32: the top band's pen 0 (dark blue)
        defb  0x60,0x00           ; +34: the bottom band's pen 0 (dark red)
        defb  "PAGE1",0           ; +36: a signature for the boot test
