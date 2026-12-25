# The loops in which a model spends its time, for processors with AVX2 and FMA (Intel since 2013, AMD since 2015).
# make.sh turns this into bytes, and rows.txt gives each function its head. The checker of Canary follows these instructions one by one: it has to
# show that each stays inside the memory its head names, and that it ends. It does not know what is calculated. That is for the tests.
#
# Numbers of a model lie in blocks of 256 (the formats of GGML, which are public). A block of what flows through the model, X, has 292 bytes: how
# much 1 is worth (f32), 256 numbers from -127 to 127, and the sums of each 16 of them (i16).
# Each function `row…` multiplies one row of the model with such a vector: rdi the row, rsi X, rdx how many blocks. The answer is in xmm0.
.intel_syntax noprefix
.text

# Fractions of 16 bits, one in each lane of xmm7, become some of 32 (f32). xmm10 holds 2^112. There is an instruction for this, which Canary's
# list does not have
.macro wider
    vpslld xmm6, xmm7, 17
    vpsrld xmm6, xmm6, 4
    vpsrld xmm7, xmm7, 15
    vpslld xmm7, xmm7, 31
    vmulps xmm6, xmm6, xmm10
    vorps xmm7, xmm7, xmm6
.endm

# w = d·s·q - dmin·m, with q of 4 bits. 144 bytes: d and dmin (f16), 12 bytes with eight s and eight m of 6 bits, 128 bytes with two q each
row4k:
    vxorps ymm15, ymm15, ymm15          # the sum
    vxorps xmm14, xmm14, xmm14          # and what belongs to the m
    mov eax, 0x0f0f0f0f
    vmovd xmm13, eax
    vpbroadcastd ymm13, xmm13
    mov eax, 0x77800000
    vmovd xmm10, eax
    vbroadcastss xmm10, xmm10
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  imul r8, rcx, 144
    add r8, rdi
    imul r9, rcx, 292
    add r9, rsi
    vmovd xmm7, dword ptr [r8]
    vpmovzxwd xmm7, xmm7
    wider
    vbroadcastss xmm6, dword ptr [r9]
    vmulps xmm7, xmm7, xmm6
    # the s and m
    mov eax, [r8 + 4]
    mov r10d, [r8 + 12]
    mov r11d, eax
    and r11d, 0x3f3f3f3f
    vmovd xmm11, r11d
    shr eax, 2
    and eax, 0x30303030
    mov r11d, r10d
    and r11d, 0x0f0f0f0f
    or eax, r11d
    vpinsrd xmm11, xmm11, eax, 1
    mov eax, [r8 + 8]
    mov r11d, eax
    and r11d, 0x3f3f3f3f
    vmovd xmm5, r11d
    shr eax, 2
    and eax, 0x30303030
    shr r10d, 4
    and r10d, 0x0f0f0f0f
    or eax, r10d
    vpinsrd xmm5, xmm5, eax, 1
    vpmovzxbw xmm11, xmm11
    vpmovzxbw xmm5, xmm5
    vmovdqu xmm4, xmmword ptr [r9 + 260]
    vphaddw xmm4, xmm4, xmmword ptr [r9 + 276]
    vpmaddwd xmm4, xmm4, xmm5
    vcvtdq2ps xmm4, xmm4
    vshufps xmm5, xmm7, xmm7, 0x55
    vfmadd231ps xmm14, xmm4, xmm5
    vpxor ymm9, ymm9, ymm9
.macro four from, at
    vmovdqu ymm0, ymmword ptr [r8 + \from]
    vpsrlw ymm1, ymm0, 4
    vpand ymm0, ymm0, ymm13
    vpand ymm1, ymm1, ymm13
    vpmaddubsw ymm0, ymm0, ymmword ptr [r9 + \at]
    vpmaddubsw ymm1, ymm1, ymmword ptr [r9 + \at + 32]
    vpbroadcastw ymm2, xmm11
    vpsrldq xmm11, xmm11, 2
    vpbroadcastw ymm3, xmm11
    vpsrldq xmm11, xmm11, 2
    vpmaddwd ymm0, ymm0, ymm2
    vpmaddwd ymm1, ymm1, ymm3
    vpaddd ymm9, ymm9, ymm0
    vpaddd ymm9, ymm9, ymm1
.endm
    four 16, 4
    four 48, 68
    four 80, 132
    four 112, 196
    vcvtdq2ps ymm9, ymm9
    vbroadcastss ymm7, xmm7
    vfmadd231ps ymm15, ymm9, ymm7
    add rcx, 1
    cmp rcx, rdx
    jb 1b
.macro sum
    vextractf128 xmm0, ymm15, 1
    vaddps xmm0, xmm0, xmm15
    vsubps xmm0, xmm0, xmm14
    vhaddps xmm0, xmm0, xmm0
    vhaddps xmm0, xmm0, xmm0
    vzeroupper
    ret
.endm
2:  sum

# The same with q of 5 bits. 176 bytes: 32 bytes with the highest bits stand before the 128
row5k:
    vxorps ymm15, ymm15, ymm15
    vxorps xmm14, xmm14, xmm14
    mov eax, 0x0f0f0f0f
    vmovd xmm13, eax
    vpbroadcastd ymm13, xmm13
    mov eax, 0x10101010
    vmovd xmm12, eax
    vpbroadcastd ymm12, xmm12
    mov eax, 0x77800000
    vmovd xmm10, eax
    vbroadcastss xmm10, xmm10
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  imul r8, rcx, 176
    add r8, rdi
    imul r9, rcx, 292
    add r9, rsi
    vmovd xmm7, dword ptr [r8]
    vpmovzxwd xmm7, xmm7
    wider
    vbroadcastss xmm6, dword ptr [r9]
    vmulps xmm7, xmm7, xmm6
    mov eax, [r8 + 4]
    mov r10d, [r8 + 12]
    mov r11d, eax
    and r11d, 0x3f3f3f3f
    vmovd xmm11, r11d
    shr eax, 2
    and eax, 0x30303030
    mov r11d, r10d
    and r11d, 0x0f0f0f0f
    or eax, r11d
    vpinsrd xmm11, xmm11, eax, 1
    mov eax, [r8 + 8]
    mov r11d, eax
    and r11d, 0x3f3f3f3f
    vmovd xmm5, r11d
    shr eax, 2
    and eax, 0x30303030
    shr r10d, 4
    and r10d, 0x0f0f0f0f
    or eax, r10d
    vpinsrd xmm5, xmm5, eax, 1
    vpmovzxbw xmm11, xmm11
    vpmovzxbw xmm5, xmm5
    vmovdqu xmm4, xmmword ptr [r9 + 260]
    vphaddw xmm4, xmm4, xmmword ptr [r9 + 276]
    vpmaddwd xmm4, xmm4, xmm5
    vcvtdq2ps xmm4, xmm4
    vshufps xmm5, xmm7, xmm7, 0x55
    vfmadd231ps xmm14, xmm4, xmm5
    vpxor ymm9, ymm9, ymm9
    vmovdqu ymm8, ymmword ptr [r8 + 16]
.macro five from, at, up, shift, up2, shift2
    vmovdqu ymm0, ymmword ptr [r8 + \from]
    vpsrlw ymm1, ymm0, 4
    vpand ymm0, ymm0, ymm13
    vpand ymm1, ymm1, ymm13
    \up ymm2, ymm8, \shift
    \up2 ymm3, ymm8, \shift2
    vpand ymm2, ymm2, ymm12
    vpand ymm3, ymm3, ymm12
    vpor ymm0, ymm0, ymm2
    vpor ymm1, ymm1, ymm3
    vpmaddubsw ymm0, ymm0, ymmword ptr [r9 + \at]
    vpmaddubsw ymm1, ymm1, ymmword ptr [r9 + \at + 32]
    vpbroadcastw ymm2, xmm11
    vpsrldq xmm11, xmm11, 2
    vpbroadcastw ymm3, xmm11
    vpsrldq xmm11, xmm11, 2
    vpmaddwd ymm0, ymm0, ymm2
    vpmaddwd ymm1, ymm1, ymm3
    vpaddd ymm9, ymm9, ymm0
    vpaddd ymm9, ymm9, ymm1
.endm
    five 48, 4, vpsllw, 4, vpsllw, 3
    five 80, 68, vpsllw, 2, vpsllw, 1
    five 112, 132, vpsrlw, 0, vpsrlw, 1
    five 144, 196, vpsrlw, 2, vpsrlw, 3
    vcvtdq2ps ymm9, ymm9
    vbroadcastss ymm7, xmm7
    vfmadd231ps ymm15, ymm9, ymm7
    add rcx, 1
    cmp rcx, rdx
    jb 1b
2:  sum

# w = d·s·(q - 32), with q of 6 bits and an s for each 16. 210 bytes: 128 with the lowest four bits, 64 with the others, 16 s (i8), d (f16)
row6k:
    vxorps ymm15, ymm15, ymm15
    vxorps xmm14, xmm14, xmm14
    mov eax, 0x0f0f0f0f
    vmovd xmm13, eax
    vpbroadcastd ymm13, xmm13
    mov eax, 0x30303030
    vmovd xmm12, eax
    vpbroadcastd ymm12, xmm12
    mov eax, 0x77800000
    vmovd xmm10, eax
    vbroadcastss xmm10, xmm10
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  imul r8, rcx, 210
    add r8, rdi
    imul r9, rcx, 292
    add r9, rsi
    movzx eax, word ptr [r8 + 208]
    vmovd xmm7, eax
    wider
    vbroadcastss xmm6, dword ptr [r9]
    vmulss xmm7, xmm7, xmm6
    # 32 times the sums
    vpmovsxbw ymm9, xmmword ptr [r8 + 192]
    vpmaddwd ymm9, ymm9, ymmword ptr [r9 + 260]
    vpslld ymm9, ymm9, 5
    vpxor ymm5, ymm5, ymm5
    vpsubd ymm9, ymm5, ymm9
.macro six at, s
    vpmaddubsw ymm0, ymm0, ymmword ptr [r9 + \at]
    movsx eax, byte ptr [r8 + \s]
    vmovd xmm2, eax
    vpbroadcastw xmm2, xmm2
    movsx eax, byte ptr [r8 + \s + 1]
    vmovd xmm3, eax
    vpbroadcastw xmm3, xmm3
    vinserti128 ymm2, ymm2, xmm3, 1
    vpmaddwd ymm0, ymm0, ymm2
    vpaddd ymm9, ymm9, ymm0
.endm
.macro half l, h, at, s
    vmovdqu ymm8, ymmword ptr [r8 + \h]
    vmovdqu ymm5, ymmword ptr [r8 + \l]
    vmovdqu ymm6, ymmword ptr [r8 + \l + 32]
    vpand ymm0, ymm5, ymm13
    vpsllw ymm1, ymm8, 4
    vpand ymm1, ymm1, ymm12
    vpor ymm0, ymm0, ymm1
    six \at, \s
    vpand ymm0, ymm6, ymm13
    vpsllw ymm1, ymm8, 2
    vpand ymm1, ymm1, ymm12
    vpor ymm0, ymm0, ymm1
    six \at + 32, \s + 2
    vpsrlw ymm0, ymm5, 4
    vpand ymm0, ymm0, ymm13
    vpand ymm1, ymm8, ymm12
    vpor ymm0, ymm0, ymm1
    six \at + 64, \s + 4
    vpsrlw ymm0, ymm6, 4
    vpand ymm0, ymm0, ymm13
    vpsrlw ymm1, ymm8, 2
    vpand ymm1, ymm1, ymm12
    vpor ymm0, ymm0, ymm1
    six \at + 96, \s + 6
.endm
    half 0, 128, 4, 192
    half 64, 160, 132, 200
    vcvtdq2ps ymm9, ymm9
    vbroadcastss ymm7, xmm7
    vfmadd231ps ymm15, ymm9, ymm7
    add rcx, 1
    cmp rcx, rdx
    jb 1b
2:  sum

# w = d·q, with q of 8 bits and a d (f16) for each 32: 8 times 34 bytes
row80:
    vxorps ymm15, ymm15, ymm15
    vxorps xmm14, xmm14, xmm14
    mov eax, 0x00010001
    vmovd xmm12, eax
    vpbroadcastd ymm12, xmm12
    mov eax, 0x77800000
    vmovd xmm10, eax
    vbroadcastss xmm10, xmm10
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  imul r8, rcx, 272
    add r8, rdi
    imul r9, rcx, 292
    add r9, rsi
    vxorps ymm9, ymm9, ymm9
.macro eight w, at
    movzx eax, word ptr [r8 + \w]
    vmovd xmm7, eax
    wider
    vbroadcastss ymm7, xmm7
    vmovdqu ymm0, ymmword ptr [r8 + \w + 2]
    vmovdqu ymm1, ymmword ptr [r9 + \at]
    vpsignb ymm1, ymm1, ymm0
    vpabsb ymm0, ymm0
    vpmaddubsw ymm0, ymm0, ymm1
    vpmaddwd ymm0, ymm0, ymm12
    vcvtdq2ps ymm0, ymm0
    vfmadd231ps ymm9, ymm0, ymm7
.endm
    eight 0, 4
    eight 34, 36
    eight 68, 68
    eight 102, 100
    eight 136, 132
    eight 170, 164
    eight 204, 196
    eight 238, 228
    vbroadcastss ymm7, dword ptr [r9]
    vfmadd231ps ymm15, ymm9, ymm7
    add rcx, 1
    cmp rcx, rdx
    jb 1b
2:  sum

# 256 fractions (f32) at rdi become a block X at rsi. The largest becomes 127
blockx:
    mov eax, 0x7fffffff
    vmovd xmm15, eax
    vpbroadcastd ymm15, xmm15
    vxorps ymm0, ymm0, ymm0
    xor ecx, ecx
1:  vandps ymm1, ymm15, ymmword ptr [rdi + rcx * 4]
    vmaxps ymm0, ymm0, ymm1
    add rcx, 8
    cmp rcx, 256
    jb 1b
    vextractf128 xmm1, ymm0, 1
    vmaxps xmm0, xmm0, xmm1
    vmovhlps xmm1, xmm0, xmm0
    vmaxps xmm0, xmm0, xmm1
    vshufps xmm1, xmm0, xmm0, 1
    vmaxss xmm0, xmm0, xmm1             # the largest
    vxorps xmm3, xmm3, xmm3
    mov eax, 0x42fe0000                 # 127
    vmovd xmm2, eax
    vdivss xmm4, xmm0, xmm2             # what 1 is worth
    vdivss xmm2, xmm2, xmm0
    vcmpss xmm1, xmm3, xmm0, 1          # all are 0: then times 0
    vandps xmm2, xmm2, xmm1
    vbroadcastss ymm2, xmm2
    vmovss dword ptr [rsi], xmm4
    mov eax, 0x00010001
    vmovd xmm14, eax
    vpbroadcastd ymm14, xmm14
    vpcmpeqd ymm13, ymm13, ymm13
    vpabsb ymm13, ymm13                 # 1 in each byte
    xor ecx, ecx
2:  vmulps ymm0, ymm2, ymmword ptr [rdi + rcx * 4]
    vmulps ymm1, ymm2, ymmword ptr [rdi + rcx * 4 + 32]
    vcvtps2dq ymm0, ymm0
    vcvtps2dq ymm1, ymm1
    vpackssdw ymm0, ymm0, ymm1
    vpermq ymm0, ymm0, 0xd8
    vextracti128 xmm1, ymm0, 1
    vpacksswb xmm0, xmm0, xmm1
    vmovdqu xmmword ptr [rsi + rcx + 4], xmm0
    vpmaddubsw xmm0, xmm13, xmm0
    vpmaddwd xmm0, xmm0, xmm14
    vphaddd xmm0, xmm0, xmm0
    vphaddd xmm0, xmm0, xmm0
    vmovd eax, xmm0
    mov r8, rcx
    shr r8, 3
    mov word ptr [rsi + r8 + 260], ax
    add rcx, 16
    cmp rcx, 256
    jb 2b
    vzeroupper
    ret

# rdi and rsi, both rdx times 8 fractions: the sum of their products
dots:
    vxorps ymm15, ymm15, ymm15
    vxorps xmm14, xmm14, xmm14
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  mov rax, rcx
    shl rax, 5
    vmovups ymm0, ymmword ptr [rdi + rax]
    vfmadd231ps ymm15, ymm0, ymmword ptr [rsi + rax]
    add rcx, 1
    cmp rcx, rdx
    jb 1b
2:  sum

# rdi += xmm0 · rsi, rdx times 8 fractions
adds:
    vbroadcastss ymm1, xmm0
    xor ecx, ecx
    test rdx, rdx
    je 2f
1:  mov rax, rcx
    shl rax, 5
    vmovups ymm0, ymmword ptr [rdi + rax]
    vfmadd231ps ymm0, ymm1, ymmword ptr [rsi + rax]
    vmovups ymmword ptr [rdi + rax], ymm0
    add rcx, 1
    cmp rcx, rdx
    jb 1b
2:  vzeroupper
    ret

# One row of the memory of the linear attention: rdi 128 fractions M, rsi 256: k and q. xmm0: how much of the old stays, xmm1: v, xmm2: beta.
# M = M · xmm0, d = (v - M·k) · beta, M += d · k. The answer is M · q
recall:
    vbroadcastss ymm3, xmm0
    vxorps ymm15, ymm15, ymm15
    xor ecx, ecx
1:  vmulps ymm0, ymm3, ymmword ptr [rdi + rcx]
    vmovups ymmword ptr [rdi + rcx], ymm0
    vfmadd231ps ymm15, ymm0, ymmword ptr [rsi + rcx]
    add rcx, 32
    cmp rcx, 512
    jb 1b
    vextractf128 xmm0, ymm15, 1
    vaddps xmm0, xmm0, xmm15
    vhaddps xmm0, xmm0, xmm0
    vhaddps xmm0, xmm0, xmm0
    vsubss xmm0, xmm1, xmm0
    vmulss xmm0, xmm0, xmm2
    vbroadcastss ymm3, xmm0
    vxorps ymm15, ymm15, ymm15
    vxorps xmm14, xmm14, xmm14
    xor ecx, ecx
2:  vmovups ymm0, ymmword ptr [rdi + rcx]
    vfmadd231ps ymm0, ymm3, ymmword ptr [rsi + rcx]
    vmovups ymmword ptr [rdi + rcx], ymm0
    vfmadd231ps ymm15, ymm0, ymmword ptr [rsi + rcx + 512]
    add rcx, 32
    cmp rcx, 512
    jb 2b
    sum
end:
