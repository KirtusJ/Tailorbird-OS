# The border between programs in Humboldt and functions in Canary. It lies in the memory of every program, at HALLS, and works without the
# kernel. A program gets here when it asks for host(5, NAME, a, b, c) with a name instead of a number: gate/gate.s, EXITS.
#
# The checker of Canary has shown that each function stays inside the memory it is given and that it ends. This here keeps what the checker
# took as given: numbers fit their kind, bytes are whole elements at a multiple of their size, there are as many as it is told, and what is
# changed lies in no other value. After `guest` in the gate of Humboldt (src/gate.s), where the list of functions is described, too.
#
# When it comes: r15 the memory, rbx a frame in it. At r15 + rbx + 88 lie the values (places and lengths), 128 bytes further their kinds. r14 the
# steps left, r13 where in the program.
# A program must find everything but rax, rcx, rdx and the vectors as it was.
.intel_syntax noprefix
.set CODE, 0x1c0010000
.set STACK, 0x1e0000000
.set SHEETS, 0x80000000
.set BELOW, 0x14000                     # a function can have 64 KiB of the stack. This much has to be there
.text
.globl top
top:
guest:
    push  rbx
    push  rdi
    push  rsi
    push  r8
    push  r9
    push  r10
    push  r11
    push  r12
    push  r13
    push  rbp
    lea   rbp, [r15 + rbx + 88]
    movabs rax, STACK + BELOW
    add   rax, r15
    cmp   rsp, rax
    jb    deep
    xor   r12d, r12d                    # how many bytes it is handed
    lea   rbx, [rip + LIST]
    xor   edi, edi
    call  bytes
    mov   r8, rsi
    mov   edx, ecx
1:  movzx ecx, byte ptr [rbx + 8]
    test  ecx, ecx
    jz    unknown
    cmp   ecx, edx
    jne   2f
    lea   rdi, [rbx + 9]
    mov   rsi, r8
    repe  cmpsb
    je    3f
2:  add   rbx, 80
    jmp   1b
3:  sub   rsp, 48                       # the six registers it will get
    mov   r9, rsp
    mov   edi, 1
value:
    movzx r8d, byte ptr [rbx + rdi + 3]
    movzx eax, byte ptr [rbp + rdi + 128]
    mov   edx, r8d
    and   edx, 15
    cmp   edx, 1
    ja    memory
    cmp   eax, edx                      # nothing where nothing belongs, and a number where one does
    jne   unlike
    test  eax, eax
    jz    ready
    mov   eax, r8d
    shr   eax, 4
    and   eax, 3
    mov   edx, 8
    mov   ecx, eax
    shl   edx, cl
    mov   ecx, 64
    sub   ecx, edx
    mov   rax, [rbp + rdi*8]
    mov   rdx, rax
    shl   rdx, cl
    test  r8d, 64
    jnz   1f
    shr   rdx, cl
    jmp   2f
1:  sar   rdx, cl
2:  cmp   rdx, rax                      # it needs more bits than the function looks at
    jne   beyond
    mov   [r9], rax
    add   r9, 8
    jmp   next
memory:
    cmp   eax, 2
    jne   unlike
    call  bytes
    mov   r10d, ecx
    add   r12, r10
    test  r8d, 1
    jz    1f
    mov   eax, SHEETS                   # inputs and parts of the program do not change. Sheets and objects lie above
    cmp   [rbp + rdi*8], eax
    jb    fixed
1:  mov   ecx, r8d
    shr   ecx, 4
    mov   eax, 1
    shl   eax, cl
    dec   eax
    mov   edx, esi
    or    edx, r10d
    test  edx, eax                      # whole elements, at a multiple of their size
    jnz   beyond
    mov   [r9], rsi
    add   r9, 8
    mov   eax, r10d
    shr   eax, cl
    test  r8d, 4
    jz    2f
    movzx edx, word ptr [rbx + rdi*2 + 70]
    cmp   eax, edx                      # it always wants the same number
    jb    beyond
    jmp   3f
2:  mov   [r9], rax
    add   r9, 8
3:
    # What is changed does not lie in another value
    mov   edx, edi
2:  dec   edx
    jz    next
    movzx eax, byte ptr [rbx + rdx + 3]
    test  al, 2
    jz    2b
    or    eax, r8d
    test  al, 1
    jz    2b
    mov   eax, [rbp + rdx*8]
    mov   ecx, [rbp + rdx*8 + 4]
    add   rcx, rax
    mov   r11d, [rbp + rdi*8]
    cmp   rcx, r11
    jbe   2b
    add   r11, r10
    cmp   rax, r11
    jae   2b
    jmp   beyond
next:
    inc   edi
    cmp   edi, 3
    jbe   value
ready:
    # One step, and one for 16 bytes it was handed
    shr   r12, 4
    inc   r12
    sub   r14, r12
    jb    spent
    mov   r10d, [rbx]
    lea   rax, [rip + LIST]
    add   r10, rax
    pop   rdi
    pop   rsi
    pop   rdx
    pop   rcx
    pop   r8
    pop   r9
    mov   r12, rsp
    and   rsp, -16
    call  r10
    mov   rsp, r12
    .irp  n, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
    pxor  xmm\n, xmm\n
    .endr
    movzx ecx, byte ptr [rbx + 7]       # 0 nothing, or 128 + how many bits do not count + 64 for a sign
    xor   edx, edx
    test  ecx, ecx
    jz    3f
    mov   edx, 1
    shl   rax, cl
    test  cl, 64
    jz    1f
    sar   rax, cl
    jmp   2f
1:  shr   rax, cl
    jmp   2f
3:  xor   eax, eax
2:  xor   ecx, ecx
    pop   rbp
    pop   r13
    pop   r12
    pop   r11
    pop   r10
    pop   r9
    pop   r8
    pop   rsi
    pop   rdi
    pop   rbx
    ret
# Value edi: where it is, and how long
bytes:
    mov   esi, [rbp + rdi*8]
    mov   ecx, [rbp + rdi*8 + 4]
    add   rsi, r15
    ret
# The program ends, for the reasons the language knows
unlike:
    mov   eax, 32
    jmp   halt
beyond:
    mov   eax, 33
    jmp   halt
unknown:
    mov   eax, 39
    jmp   halt
fixed:
    mov   eax, 41
    jmp   halt
deep:
    mov   eax, 38
    jmp   halt
spent:
    mov   eax, 36
halt:
    or    eax, r13d
    movabs rcx, CODE
    add   rcx, r15
    jmp   rcx
.balign 64
LIST:
