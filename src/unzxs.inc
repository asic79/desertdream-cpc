; unzxs.inc - tools/zxpack.py's format (as unzxp.inc), unpacked a part at a time: a fill in the background of a scene.
; The state in RAM: ZSV, 12 bytes (the includer's).  ROM-safe code.
;   zsinit: HL = the packed stream, DE = the destination.
;   zstep:  BC = at most so many bytes out this call (> 0) -> Z: the stream is done (now or before).  Destroys AF BC DE HL; keeps IX.
; Between calls the caller may page anything in, as long as the stream and the destination are back at the same addresses.
zs_src  equ ZSV                         ; the stream's next byte
zs_dst  equ ZSV+2                       ; the output's
zs_off  equ ZSV+4                       ; the last offset, negated
zs_len  equ ZSV+6                       ; the block's bytes left to copy
zs_bud  equ ZSV+8                       ; this call's bytes left
zs_bit  equ ZSV+10                      ; the bit buffer (a sentinel bit)
zs_st   equ ZSV+11                      ; 0: a literal's length next; 1: a literal being copied; 2: a match; 3: done

zsinit: ld (zs_src),hl
        ld (zs_dst),de
        ld hl,0
        ld (zs_off),hl
        ld (zs_len),hl
        xor a
        ld (zs_st),a
        ld a,0x80
        ld (zs_bit),a
        ret

zstep:  ld a,(zs_st)
        cp 3
        ret z
        ld (zs_bud),bc
        push ix
        ld ix,(zs_off)
        ld hl,(zs_src)
        ld de,(zs_dst)
        or a
        jr nz,zs_cp
        ld a,(zs_bit)
zs_lit: call zs_gam                     ; BC = a literal's length
        ld (zs_len),bc
        ld (zs_bit),a
        ld a,1
        jr zs_cpa
zs_rep: call zs_gam                     ; BC = a match's length (the last offset)
zs_m:   ld (zs_len),bc
        ld (zs_bit),a
        ld a,2
zs_cpa: ld (zs_st),a
zs_cp:  push hl                         ; copy min(left, this call's)
        ld hl,(zs_len)
        ld a,h
        or l
        jr z,zs_nx0
        ld bc,(zs_bud)
        or a
        sbc hl,bc
        jr nc,1F
        add hl,bc                       ; all that is left: BC = it, the call's less so many
        ld b,h
        ld c,l
        ld hl,(zs_bud)
        or a
        sbc hl,bc
        ld (zs_bud),hl
        ld hl,0
        jr 2F
1:      push hl                         ; the call's all: BC, the block's left less it
        ld hl,0
        ld (zs_bud),hl
        pop hl
2:      ld (zs_len),hl
        pop hl
        ld a,(zs_st)
        dec a
        jr nz,3F
        ldir                            ; a literal
        jr 4F
3:      push hl                         ; a match: from DE + IX
        push ix
        pop hl
        add hl,de
        ldir
        pop hl
4:      ld bc,(zs_bud)
        ld a,b
        or c
        jr z,zs_save
zs_nx:  ld a,(zs_st)                    ; the block done: what next
        dec a
        ld a,(zs_bit)
        jr nz,5F
        call zs_b                       ; after a literal: 1 a new offset, 0 the last
        jr nc,zs_rep
        jr zs_new
5:      call zs_b                       ; after a match: 0 a literal, 1 a new offset
        jr nc,zs_lit
zs_new: call zs_gam                     ; BC = msb + 1 (256: the end)
        dec b
        jr z,zs_end
        dec c
        ld b,a
        ld a,c
        cpl
        ld ixh,a
        ld a,(hl)
        inc hl
        cpl
        ld ixl,a
        ld a,b
        call zs_gam                     ; BC = the length - 1
        inc bc
        jp zs_m
zs_nx0: pop hl
        jr zs_nx
zs_end: ld a,3
        ld (zs_st),a
zs_save: ld (zs_src),hl
        ld (zs_dst),de
        ld (zs_off),ix
        pop ix
        ld a,(zs_st)
        cp 3
        ret
zs_b:   add a,a                         ; -> carry: the next bit
        ret nz
        ld a,(hl)
        inc hl
        rla
        ret
zs_gam: ld bc,1                         ; -> BC: an interlaced Elias gamma number
1:      call zs_b
        ret c
        call zs_b
        rl c
        rl b
        jr 1B
