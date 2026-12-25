; world.inc - the live 3D: the camera on its path, the pyramids into view
; space, back faces out, far to near, perspective -> the polygon list (PL):
; pattern, n, n x (x, y); 0xFF ends it.
; An object block (64 bytes, page aligned in pairs): 6 view vertices x 6 bytes
; (x, z, height below the eye), +36 visible faces, +38 depth, +40 the 6
; projected vertices x 4 bytes.  Vertices: 0-3 the base, 4 the apex, 5 the
; shadow's tip.
OB      equ 0x8A00
OBF     equ 36
OBZ     equ 38
OBP     equ 40
ZNEAR   equ 128                 ; 16 m
CK      equ 14                  ; a camera key: time, 65536 / length, x, z, h, yaw, horizon x 256
PK      equ 14                  ; a pyramid: x, z, half base, height, half base / height (1.15), shadow x, z

; (cam_s) between HL and DE -> HL.  HL + (DE - HL) * s / 65536
lerp:   push hl
        ex de,hl
        or a
        sbc hl,de               ; b - a
        ex de,hl
        ld a,d
        push af
        bit 7,d
        call nz,negde
        ld bc,(cam_s)
        call umul
        pop af
        or a
        call m,negde
        pop hl
        add hl,de
        ret

; HL = time in vertical blanks -> cam_x, z, h, yaw, hor
camera: ld ix,CAMKEYS
1:      ld e,(ix+CK)
        ld d,(ix+CK+1)
        or a
        push hl
        sbc hl,de
        pop hl
        jr c,2F
        ld de,CK
        add ix,de
        jr 1B
2:      ld e,(ix+0)
        ld d,(ix+1)
        or a
        sbc hl,de
        ex de,hl
        ld c,(ix+2)
        ld b,(ix+3)
        call umul
        ld (cam_u),hl           ; u, 0.16
        ld b,h
        ld c,l
        ex de,hl
        ld d,b
        ld e,c
        call umul
        push de                 ; u2
        ld bc,(cam_u)
        call umul               ; DE = u3
        pop hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,bc
        or a
        sbc hl,de
        or a
        sbc hl,de               ; 3 u2 - 2 u3, modulo 65536
        ld a,(cam_u+1)
        cp 0xF0
        jr c,3F
        bit 7,h
        jr nz,3F
        ld hl,0xFFFF
3:      ld (cam_s),hl
        ld de,cam_x
        ld b,5
4:      push bc
        push de
        ld l,(ix+4)
        ld h,(ix+5)
        ld e,(ix+4+CK)
        ld d,(ix+5+CK)
        call lerp
        pop de
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ex de,hl
        inc ix
        inc ix
        pop bc
        djnz 4B
        ld hl,(cam_yaw)
        push hl
        call sinbc
        ld (c_sin),bc
        pop hl
        call cosbc
        ld (c_cos),bc
        ld hl,(cam_hor)
        ld de,128
        add hl,de
        ld l,h
        ld h,0
        ld (hor),hl
        ret

; (r_x, r_z) turned by the yaw -> HL = x cos - z sin, DE = x sin + z cos
rotate: ld de,(r_x)
        ld bc,(c_cos)
        call smq15
        push de
        ld de,(r_z)
        ld bc,(c_sin)
        call smq15
        pop hl
        or a
        sbc hl,de
        push hl
        ld de,(r_x)
        ld bc,(c_sin)
        call smq15
        push de
        ld de,(r_z)
        ld bc,(c_cos)
        call smq15
        pop hl
        add hl,de
        ex de,hl
        pop hl
        ret

; IX = a pyramid, IY = its block
object: ld l,(ix+0)
        ld h,(ix+1)
        ld de,(cam_x)
        or a
        sbc hl,de
        ld (r_x),hl
        ld l,(ix+2)
        ld h,(ix+3)
        ld de,(cam_z)
        or a
        sbc hl,de
        ld (r_z),hl
; which faces look at the eye: a slope is seen from beyond its own plane
        ld de,(cam_h)
        ld c,(ix+8)
        ld b,(ix+9)
        call smq15
        ld l,(ix+4)
        ld h,(ix+5)
        or a
        sbc hl,de               ; T = s - h s / H
        ld (o_t),hl
        ld c,0
        ld hl,(r_x)             ; left: x > T
        call face
        ld hl,(r_z)             ; (bits: 3 left, 2 back, 1 right, 0 front)
        call negface            ; back: -z > T
        ld hl,(r_x)
        call negface            ; right
        ld hl,(r_z)
        call face               ; front
        ld (iy+OBF),c
        call rotate             ; the centre
        ld (o_cx),hl
        ld (o_cz),de
        ld (iy+OBZ),e
        ld (iy+OBZ+1),d
        ld e,(ix+4)
        ld d,(ix+5)
        push de
        ld bc,(c_cos)
        call smq15
        ld (o_sc),de
        pop de
        ld bc,(c_sin)
        call smq15
        ld hl,(o_sc)
        push hl
        add hl,de
        ld (o_p),hl             ; p = s cos + s sin
        pop hl
        or a
        sbc hl,de
        ld (o_m),hl             ; m = s cos - s sin
; the corners: 0 (-m, -p)  1 (p, -m)  2 (m, p)  3 (-p, m)
        push iy
        ld hl,(o_cx)
        ld de,(o_m)
        or a
        sbc hl,de
        call put
        ld hl,(o_cz)
        ld de,(o_p)
        or a
        sbc hl,de
        call put
        call putbase
        ld hl,(o_cx)
        ld de,(o_p)
        add hl,de
        call put
        ld hl,(o_cz)
        ld de,(o_m)
        or a
        sbc hl,de
        call put
        call putbase
        ld hl,(o_cx)
        ld de,(o_m)
        add hl,de
        call put
        ld hl,(o_cz)
        ld de,(o_p)
        add hl,de
        call put
        call putbase
        ld hl,(o_cx)
        ld de,(o_p)
        or a
        sbc hl,de
        call put
        ld hl,(o_cz)
        ld de,(o_m)
        add hl,de
        call put
        call putbase
        ld hl,(o_cx)            ; the apex
        call put
        ld hl,(o_cz)
        call put
        ld hl,(cam_h)
        ld e,(ix+6)
        ld d,(ix+7)
        or a
        sbc hl,de
        call put
        ld l,(ix+10)            ; the shadow's tip
        ld h,(ix+11)
        ld (r_x),hl
        ld l,(ix+12)
        ld h,(ix+13)
        ld (r_z),hl
        call rotate
        push de
        ld de,(o_cx)
        add hl,de
        call put
        pop hl
        ld de,(o_cz)
        add hl,de
        call put
        call putbase
        pop iy
; project the vertices before the near plane
        push iy
        pop hl
        push hl
        ld de,OBP
        add hl,de
        ex de,hl                ; DE = the projected vertex
        pop hl
        ld b,6
1:      push bc
        push hl
        push de
        call isnear
        call nc,project
        pop de
        jr c,2F
        call store
        jr 3F
2:      inc de
        inc de
        inc de
        inc de
3:      pop hl
        ld bc,6
        add hl,bc
        pop bc
        djnz 1B
        ret

negface:
        ex de,hl
        call negde
        ex de,hl
face:   ld de,(o_t)             ; C = C * 2 + (HL > T), signed
        ex de,hl
        or a
        sbc hl,de               ; T - value < 0 ?  (both within +-16384)
        ld a,h
        rlca
        rl c
        ret
put:    ld (iy+0),l
        ld (iy+1),h
        inc iy
        inc iy
        ret
putbase: ld hl,(cam_h)
        jr put
; HL = a view vertex -> carry set when its z is before the near plane
isnear: push hl
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld de,ZNEAR
        bit 7,h
        scf
        jr nz,1F
        or a
        sbc hl,de
1:      pop hl
        ret
; HL = a view vertex -> (v_x), (v_y); carry clear
project: ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (p_x),de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld (p_y),bc
        call recip
        ld de,(p_x)
        call persp
        ld hl,1280
        add hl,de
        ld (v_x),hl
        ld de,(p_y)
        call persp
        ld hl,4                 ; whole lines, rounded
        add hl,de
        dup 3
        sra h
        rr l
        edup
        ld de,(hor)
        add hl,de
        ld (v_y),hl
        or a
        ret
; (v_x), (v_y) -> (DE)+
store:  ld hl,v_x
        ldi
        ldi
        ldi
        ldi
        ret

; IY = the block, A = the pattern, HL = three vertex numbers: one polygon
; into the list, cut at the near plane.
emit:   ld (e_pat),a
        ld de,e_idx
        ldi
        ldi
        ldi
        ld a,(e_idx)
        ld (de),a               ; closed
        ld de,(plp)
        push de
        ld a,(e_pat)
        ld (de),a
        inc de
        inc de
        xor a
        ld (e_n),a
        ld hl,e_idx
        ld b,3
1:      push bc
        push hl
        push de
        ld a,(hl)
        ld (e_i),a
        inc hl
        ld c,(hl)
        call vertex
        ld (e_a),hl
        call isnear
        sbc a,a
        ld (e_fa),a
        ld a,c
        call vertex
        ld (e_b),hl
        call isnear
        sbc a,a
        ld (e_fb),a
        pop de
        ld a,(e_fa)
        or a
        jr nz,2F                ; a is in front: its projection is ready
        call projof
        ldi
        ldi
        ldi
        ldi
        ld hl,e_n
        inc (hl)
2:      ld a,(e_fa)
        ld hl,e_fb
        xor (hl)
        jr z,3F
        push de
        call cut
        pop de
        call store
        ld hl,e_n
        inc (hl)
3:      pop hl
        inc hl
        pop bc
        djnz 1B
        pop hl
        ld a,(e_n)
        cp 3
        ret c                   ; nothing left of it
        inc hl
        ld (hl),a
        ld (plp),de
        ret
; A = a vertex number -> HL (its view vertex)
vertex: push iy
        pop hl
        ld e,a
        add a,a
        add a,e
        add a,a
        add a,l
        ld l,a
        ret
; the projection of vertex (e_i) -> HL
projof: push iy
        pop hl
        ld a,(e_i)
        add a,a
        add a,a
        add a,OBP
        add a,l
        ld l,a
        ret
; the point where e_a - e_b meets the near plane -> v_x, v_y
cut:    ld hl,(e_a)
        ld de,c_a
        ld bc,6
        ldir
        ld hl,(e_b)
        ld de,c_b
        ld bc,6
        ldir
        ld hl,ZNEAR
        ld de,(c_a+2)
        or a
        sbc hl,de               ; n = near - za
        push hl
        ld hl,(c_b+2)
        or a
        sbc hl,de               ; d = zb - za, the same sign
        ex de,hl
        bit 7,d
        call nz,negde
        ld b,d
        ld c,e
        pop de
        bit 7,d
        call nz,negde
        ex de,hl                ; HL / BC -> 0.16
        ld a,16
1:      add hl,hl
        jr c,2F
        sbc hl,bc               ; (carry is clear)
        jr nc,3F
        add hl,bc
        or a
        jr 4F
2:      or a
        sbc hl,bc
3:      scf
4:      rl e
        rl d
        dec a
        jr nz,1B
        ld (cam_s),de
        ld hl,(c_a)
        ld de,(c_b)
        call lerp
        ld (c_a),hl
        ld hl,(c_a+4)
        ld de,(c_b+4)
        call lerp
        ld (c_a+4),hl
        ld hl,ZNEAR
        ld (c_a+2),hl
        ld hl,c_a
        jp project

; the whole scene at time HL -> PL
world:  call camera
        ld ix,PYRAMIDS
        ld iy,OB
        ld b,NPYR
1:      push bc
        call object
        ld de,PK
        add ix,de
        ld de,64
        add iy,de
        pop bc
        djnz 1B
        ld hl,PL
        ld (plp),hl
        ld iy,OB                ; the shadows lie flat: first
        ld b,NPYR
2:      push bc
        ld a,PATSHADOW
        ld hl,shadowv
        call emit
        ld de,64
        add iy,de
        pop bc
        djnz 2B
        ld b,NPYR               ; the pyramids, the farthest left each time
3:      push bc
        call farthest
        push hl
        pop iy
        ld a,(iy+OBF)
        ld b,4
        ld hl,facev
4:      push bc
        push hl
        rrca
        push af
        jr nc,5F
        ld a,(hl)               ; the pattern
        inc hl
        call emit
5:      pop af
        pop hl
        ld de,4
        add hl,de
        pop bc
        djnz 4B
        pop bc
        djnz 3B
        ld hl,(plp)
        ld (hl),0xFF
        ret
; -> HL = the block with the greatest depth, marked as taken
farthest: ld ix,OB
        ld de,0x8000
        ld c,0xFF
        ld b,0
1:      ld l,(ix+OBZ)
        ld h,(ix+OBZ+1)
        push de
        ld a,h
        xor 0x80
        ld h,a
        ld a,d
        xor 0x80
        ld d,a
        or a
        sbc hl,de               ; unsigned compare of the biased depths
        pop de
        jr c,2F
        jr z,2F
        ld e,(ix+OBZ)
        ld d,(ix+OBZ+1)
        ld c,b
2:      push bc
        ld bc,64
        add ix,bc
        pop bc
        inc b
        ld a,b
        cp NPYR
        jr nz,1B
        ld a,c
        ld hl,OB
        ld de,64
1:      or a
        jr z,2F
        add hl,de
        dec a
        jr 1B
2:      push hl
        ld de,OBZ
        add hl,de
        ld (hl),0
        inc hl
        ld (hl),0x80
        pop hl
        ret
shadowv: defb 1,5,2
facev:  defb PATFRONT,0,1,4, PATRIGHT,1,2,4, PATBACK,2,3,4, PATLEFT,3,0,4
