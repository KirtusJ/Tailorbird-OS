# The gate of Tailorbird OS: all code that runs with the rights of the processor and is not the kernel. x86-64, started by UEFI.
# It decides nothing. It starts the machine and its cores, lets programs run and catches them again, asks the kernel what comes next, and
# does the few things for it that need these rights. The kernel (kernel/, in Canary) lies inside of this file, at KMOD, as its checker took it.
# Humboldt's assembler makes the bytes: tools/as.hb. The names O_... and KLEN come from the module of the kernel.
.intel_syntax noprefix

# ---- Addresses
.set BASE,   0x200000000                # where a program finds its memory. Every program has its own there
.set CODE,   0x1c0010000                # its machine code
.set DM,     0xffff800000000000         # memory that programs and the kernel use, as the doors see it
.set HIGH,   0xffffffff80000000         # the gate, k and t
.set APIC,   0xffffffffc0000000
.set CORES,  64                         # at most
.set JUDGE,  127                        # the receiver
.set KPAGES, 1024                       # k: 4 MiB
.set TPAGES, 4096                       # t: 16 MiB
.set VECTORS, 96                        # 32 of the processor, then
.set TIMER,  32                         # the timer, devices from 33 to 63,
.set CALLED, 94                         # another core calls,
.set NOTHING_, 95                       # and one for nothing

# ---- k, in bytes. See kernel/layout.txt
.set K_TABLES, 25 * 8
.set K_PARCEL, 29 * 8
.set K_EXITS, 36 * 8
.set K_CORES, 45 * 8
.set K_MACHINE, 48 * 8
.set K_KEY, 352 * 8
.set K_BOOTS, 992 * 8
.set K_CPUS, 1024 * 8                   # 512 bytes for each core
.set K_PROCS, 8192 * 8                  # 1024 for each process
.set K_STALL, 27 * 8                    # in there: its stall
.set K_TERM, 54 * 8                     # and which one of those that had this number
.set K_SCRATCH, 77824 * 8
.set K_SAID, 79872 * 8
.set K_REGS, 131072 * 8                 # 4096 for each process
# Registers of a process, in the order in which they lie there
.set RAX_, 0
.set RBX_, 8
.set RCX_, 16
.set RDX_, 24
.set RSI_, 32
.set RDI_, 40
.set RBP_, 48
.set R8_, 56
.set R9_, 64
.set R10_, 72
.set R11_, 80
.set R12_, 88
.set R13_, 96
.set R14_, 104
.set R15_, 112
.set RIP_, 120
.set FLAGS_, 128
.set RSP_, 136
.set CR3_, 144
.set VEC_, 512

# ---- What a core finds behind gs: its record in k. The kernel uses the places it names in its layout, the gate those with C_ here
.set CUR, 0                             # who runs, or 0
.set C_NUMBER, 16
.set C_RSP, 24
.set C_STACK, 32
.set C_APIC, 40
.set C_VEC, 48                          # whose vectors are in the registers, or 0
.set C_STALL, 56                        # in which stall the last program worked | its term << 8
.set EVENT, 64
.set DEADLINE, 128
.set POKE, 136
.set FLUSH, 144
.set C_SHOOT, 160                       # 1: another core waits until this one has forgotten what it knows of the page tables
.set C_IDLE, 168
.set C_RECOVER, 176                     # 1: it reads what a program gave
.set C_WHAT, 184
.set C_REGS, 192                        # where the registers of who runs go
.set C_TICKET, 200

.set P, 1
.set W, 2

.macro big reg, value
    movabs \reg, \value
.endm

.text
# ---- The beginning of the file: a jump to where UEFI enters, and at 16 what the builder wants to know
top:
    jmp   _start
    .balign 16
    .quad DATABASE, DATAEND
    .balign 4096
KMOD:
    .zero KLEN
    .balign 64, 0xcc
.set K_event, KMOD + O_event
.set K_boot, KMOD + O_boot
.set K_begins, KMOD + O_begins
.set K_cores_in, KMOD + O_cores_in
.set K_zero_frame, KMOD + O_zero_frame
.set K_carry_bytes, KMOD + O_carry_bytes
.set K_bring_bytes, KMOD + O_bring_bytes
.set K_send_bytes, KMOD + O_send_bytes

# ---- UEFI: rcx is this program, rdx the table of the system. All calls until `ours` follow its convention.
_start:
    push  rbx
    push  rbp
    push  rsi
    push  rdi
    push  r12
    push  r13
    push  r14
    push  r15
    sub   rsp, 72
    mov   [rip + IMAGE], rcx
    mov   r15, rdx                      # system table
    mov   r14, [rdx + 96]               # boot services
    mov   rax, [rdx + 88]
    mov   [rip + RUNTIME], rax
    lea   rax, [rip + top]
    mov   [rip + WHERE], rax            # where this file lies
    # no watchdog
    xor   ecx, ecx
    xor   edx, edx
    xor   r8d, r8d
    xor   r9d, r9d
    call  [r14 + 256]
    # The picture
    lea   rcx, [rip + GOPID]
    xor   edx, edx
    lea   r8, [rsp + 40]
    call  [r14 + 320]                   # LocateProtocol
    test  rax, rax
    jnz   1f
    mov   r12, [rsp + 40]
    call  picture
    # How large is the screen in centimetres? It says so itself (EDID, bytes 21 and 22), and that decides how large letters are. 0: not known
    lea   rcx, [rip + EDIDID]
    xor   edx, edx
    lea   r8, [rsp + 40]
    call  [r14 + 320]
    test  rax, rax
    jnz   1f
    mov   rcx, [rsp + 40]
    cmp   dword ptr [rcx], 128
    jb    1f
    mov   rcx, [rcx + 8]
    test  rcx, rcx
    jz    1f
    movzx eax, word ptr [rcx + 21]
    mov   [rip + INFO + 8 * 8], rax
1:  # 32 bytes that nobody can guess, if the machine has them to give
    lea   rcx, [rip + RNGID]
    xor   edx, edx
    lea   r8, [rsp + 40]
    call  [r14 + 320]
    test  rax, rax
    jnz   1f
    mov   rcx, [rsp + 40]
    xor   edx, edx
    mov   r8d, 32
    lea   r9, [rip + SEED]
    call  [rcx + 8]                     # GetRNG
    test  rax, rax
    jnz   1f
    mov   qword ptr [rip + INFO + 8 * 12], 1
1:  # Which partition was this read from? Its 16 bytes that no other one has, and its first sector. Only there may a new system be written, and it is
    # never offered to be erased. (In a path of UEFI: kind 4, 1 is a partition)
    mov   rcx, [rip + IMAGE]
    lea   rdx, [rip + LOADEDID]
    lea   r8, [rsp + 40]
    call  [r14 + 152]                   # HandleProtocol
    test  rax, rax
    jnz   1f
    mov   rcx, [rsp + 40]
    mov   rcx, [rcx + 24]               # the device it came from
    lea   rdx, [rip + PATHID]
    lea   r8, [rsp + 40]
    call  [r14 + 152]
    test  rax, rax
    jnz   1f
    mov   rdx, [rsp + 40]
2:  mov   eax, [rdx]
    mov   ecx, eax
    shr   ecx, 16                       # how long this step is
    cmp   ecx, 4
    jb    1f
    and   eax, 0xffff
    cmp   eax, 0xff7f
    je    1f
    mov   r8d, eax                      # kind 3 says how it is connected: 5 USB, 18 SATA, 23 NVMe. The last one counts
    and   r8d, 0xff
    cmp   r8d, 3
    jne   4f
    shr   eax, 8
    mov   [rip + INFO + 8 * 9], rax
    jmp   3f
4:  cmp   eax, 0x0104
    jne   3f
    cmp   byte ptr [rdx + 41], 2        # the 16 bytes are the name of a partition only on a disk with a table of that kind (GPT)
    jne   3f
    mov   rax, [rdx + 24]
    mov   [rip + INFO + 8 * 13], rax
    mov   rax, [rdx + 32]
    mov   [rip + INFO + 8 * 14], rax
    mov   rax, [rdx + 8]
    mov   [rip + INFO + 8 * 15], rax
3:  add   rdx, rcx
    jmp   2b
1:  # The tables of ACPI
    mov   rcx, [r15 + 104]
    mov   rdx, [r15 + 112]
1:  test  rcx, rcx
    jz    2f
    mov   rax, [rdx]
    cmp   rax, [rip + ACPIID]
    jne   3f
    mov   rax, [rdx + 8]
    cmp   rax, [rip + ACPIID + 8]
    jne   3f
    mov   rax, [rdx + 16]
    mov   [rip + INFO + 8 * 4], rax
3:  add   rdx, 24
    dec   rcx
    jmp   1b
2:  # Four pages below 640 KiB, for the first steps of the other cores
    mov   ecx, 1                        # not above
    mov   edx, 2                        # data of this program
    mov   r8d, 4
    lea   r9, [rip + LOW]
    mov   qword ptr [r9], 0x9f000 - 1
    call  [r14 + 40]                    # AllocatePages
    test  rax, rax
    jz    1f
    mov   qword ptr [rip + LOW], 0      # then there is only one core
1:  # How fast is the clock of the processor? UEFI knows how long 50 ms are.
    rdtsc
    shl   rdx, 32
    or    rax, rdx
    mov   rbx, rax
    mov   ecx, 50000
    call  [r14 + 248]                   # Stall
    rdtsc
    shl   rdx, 32
    or    rax, rdx
    sub   rax, rbx
    mov   ecx, 20
    mul   rcx
    mov   [rip + INFO + 8 * 7], rax     # ticks in a second
    mov   rcx, rax
    # factor = 2^32 * 10^9 / ticks
    mov   rdx, 1000000000
    mov   rax, rdx
    shl   rax, 32
    shr   rdx, 32
    div   rcx
    mov   [rip + FACTOR], rax
    # The map of memory, and goodbye. The map can change until the very end, so this is tried again if it did.
    mov   ebx, 8
4:  lea   rcx, [rip + MAPSIZE]
    mov   qword ptr [rcx], OFFSET MAPEND - MAP
    lea   rdx, [rip + MAP]
    lea   r8, [rip + MAPKEY]
    lea   r9, [rip + MAPITEM]
    lea   rax, [rip + MAPVERSION]
    mov   [rsp + 32], rax
    call  [r14 + 56]                    # GetMemoryMap
    test  rax, rax
    jnz   dead
    mov   rcx, [rip + IMAGE]
    mov   rdx, [rip + MAPKEY]
    call  [r14 + 232]                   # ExitBootServices
    test  rax, rax
    jz    ours
    dec   ebx
    jnz   4b
dead:
    cli
    hlt
    jmp   dead

# Choose how the screen is set. r12: the graphics protocol. The present mode is right on most machines. A small one is
# replaced by the largest that has at most 1920 x 1200.
picture:
    push  rbx
    push  rbp
    push  rsi
    push  rdi
    sub   rsp, 56
    mov   rbp, [r12 + 24]               # mode
    mov   rax, [rbp + 8]
    cmp   dword ptr [rax + 4], 1024
    jb    1f
    cmp   dword ptr [rax + 12], 1
    jbe   8f
1:  xor   ebx, ebx                      # mode by mode
    xor   esi, esi                      # the most points so far
    or    edi, -1
2:  cmp   ebx, [rbp]
    jae   5f
    mov   rcx, r12
    mov   edx, ebx
    lea   r8, [rsp + 40]
    lea   r9, [rsp + 48]
    call  [r12]                         # QueryMode
    test  rax, rax
    jnz   4f
    mov   rcx, [rsp + 48]
    cmp   dword ptr [rcx + 12], 1
    ja    4f
    mov   eax, [rcx + 4]
    mov   edx, [rcx + 8]
    cmp   eax, 1920
    ja    4f
    cmp   edx, 1200
    ja    4f
    imul  eax, edx
    cmp   eax, esi
    jbe   4f
    mov   esi, eax
    mov   edi, ebx
4:  inc   ebx
    jmp   2b
5:  cmp   edi, -1
    je    8f
    mov   rcx, r12
    mov   edx, edi
    call  [r12 + 8]                     # SetMode
8:  mov   rbp, [r12 + 24]
    mov   rax, [rbp + 8]
    mov   rdx, [rbp + 24]
    mov   [rip + INFO], rdx             # where the picture lies
    mov   edx, [rax + 4]
    mov   ecx, [rax + 8]
    shl   rcx, 32
    or    rdx, rcx
    mov   [rip + INFO + 8], rdx         # width, height
    mov   edx, [rax + 32]
    mov   ecx, [rax + 12]
    shl   rcx, 32
    or    rdx, rcx
    mov   [rip + INFO + 16], rdx        # points in a line, 1 if blue comes first
    mov   rdx, [rbp + 32]
    mov   [rip + INFO + 24], rdx        # size
    add   rsp, 56
    pop   rdi
    pop   rsi
    pop   rbp
    pop   rbx
    ret

# ---- The machine is ours. The addresses are still the physical ones
ours:
    cli
    cld
    lea   rsp, [rip + STACKEND]
    call  serial
    mov   rax, cr4
    test  eax, 1 << 12
    lea   rsi, [rip + FIVE]
    jnz   panic
    # The region: the highest place in free memory below 64 GiB where the gate, k and t fit, from a multiple of 2 MiB on, and right below
    # it the parts this system came with (r11 bytes). UEFI likes to load them to where the kernel could not reach them
    mov   rax, [rip + WHERE]
    mov   r11, [rax + OFFSET DATAEND + 16]
    add   r11, 4095
    and   r11, -4096
    lea   rsi, [rip + MAP]
    mov   r8, rsi
    add   r8, [rip + MAPSIZE]
    xor   ebx, ebx                      # the best so far
1:  cmp   rsi, r8
    jae   3f
    cmp   dword ptr [rsi], 7
    jne   2f
    mov   rax, [rsi + 24]
    shl   rax, 12
    add   rax, [rsi + 8]                # where it ends
    big   rcx, 0x1000000000
    cmp   rax, rcx
    cmova rax, rcx
    sub   rax, REGIONS * 4096
    jb    2f
    and   rax, -0x200000
    mov   rcx, rax
    sub   rcx, r11
    jb    2f
    cmp   rcx, [rsi + 8]
    jb    2f
    cmp   rax, 0x1000000
    jb    2f
    cmp   rax, rbx
    cmova rbx, rax
2:  add   rsi, [rip + MAPITEM]
    jmp   1b
3:  test  rbx, rbx
    lea   rsi, [rip + SMALL]
    jz    panic
    mov   [rip + REGION], rbx
    # The stacks, k and the first page table are empty
    lea   rdi, [rbx + STACKS]
    mov   ecx, (CORES * 4 + KPAGES + 1) * 512
    xor   eax, eax
    rep   stosq
    # What the kernel has to know
    lea   rbp, [rbx + KAT]
    mov   eax, 1
    cpuid
    mov   [rip + FEATURES], ecx
    shr   ebx, 24
    mov   [rip + INFO + 8 * 10], rbx    # number of this core
    # On a large machine it has more than 8 bits, and stands with the registers of its interrupt controller
    mov   ecx, 0x1b
    rdmsr
    test  eax, 0x400
    jz    1f
    mov   ecx, 0x802
    rdmsr
    mov   [rip + INFO + 8 * 10], rax
1:  mov   rbx, [rip + REGION]
    xor   ecx, ecx
    mov   eax, 7
    cpuid
    mov   [rip + FEATURES7], ebx
    mov   [rip + FEATURES7C], ecx
    mov   [rip + FEATURES7D], edx
    # Processors of AMD say in another place that they can forget where jumps went
    mov   eax, 0x80000000
    cpuid
    cmp   eax, 0x80000008
    jb    1f
    mov   eax, 0x80000008
    cpuid
    test  ebx, 1 << 12
    jz    1f
    or    dword ptr [rip + FEATURES7D], 1 << 26
1:  # Numbers that nobody can guess: it is not enough that the processor says it has them. They have to come, and to differ
    mov   qword ptr [rip + INFO + 8 * 12], 0
    xor   edx, edx
    xor   esi, esi
    mov   ecx, 10000
    test  dword ptr [rip + FEATURES7], 1 << 18
    jz    3f
1:  rdseed rax
    jnc   2f
    cmp   rax, rdx
    je    2f
    mov   rdx, rax
    inc   esi
    cmp   esi, 4
    je    4f
2:  pause
    dec   ecx
    jnz   1b
    and   dword ptr [rip + FEATURES7], ~(1 << 18)
3:  test  dword ptr [rip + FEATURES], 1 << 30
    jz    5f
    xor   edx, edx
    xor   esi, esi
    mov   ecx, 10000
1:  rdrand rax
    jnc   2f
    cmp   rax, rdx
    je    2f
    mov   rdx, rax
    inc   esi
    cmp   esi, 4
    je    4f
2:  dec   ecx
    jnz   1b
    and   dword ptr [rip + FEATURES], ~(1 << 30)
    jmp   5f
4:  mov   qword ptr [rip + INFO + 8 * 12], 1
5:  mov   rbx, [rip + REGION]
    lea   rsi, [rip + MAP]
    lea   rdi, [rbp + K_SAID]
    mov   ecx, (MAPEND - MAP) / 8
    rep   movsq
    lea   rsi, [rip + INFO]
    lea   rdi, [rbp + K_MACHINE]
    mov   ecx, 16
    rep   movsq
    lea   rsi, [rip + EXITS]
    lea   rdi, [rbp + K_EXITS]
    mov   ecx, 8
    rep   movsq
    lea   rsi, [rip + SEED]
    lea   rdi, [rbp + K_KEY]
    mov   ecx, 4
    rep   movsq
    mov   ecx, 0x1b
    rdmsr
    mov   [rip + APICBASE], eax
    shl   rdx, 32
    or    rax, rdx
    and   rax, -4096
    mov   [rbp + K_BOOTS + 56], rax
    mov   rax, [rip + MAPSIZE]
    mov   [rbp + K_BOOTS], rax
    mov   rax, [rip + MAPITEM]
    mov   [rbp + K_BOOTS + 8], rax
    mov   rax, rbx
    shr   rax, 12
    mov   [rbp + K_BOOTS + 16], rax
    mov   qword ptr [rbp + K_BOOTS + 24], (DATABASE - top) / 4096
    mov   qword ptr [rbp + K_BOOTS + 32], STACKS / 4096
    mov   qword ptr [rbp + K_BOOTS + 40], CORES
    mov   qword ptr [rbp + K_BOOTS + 48], REGIONS
    lea   rax, [rbx + TAT]
    mov   [rbp + K_TABLES], rax
    mov   rsi, [rip + WHERE]
    add   rsi, OFFSET DATAEND
    mov   rcx, [rsi + 16]
    mov   [rbp + K_PARCEL + 8], rcx
    mov   rdi, rbx
    sub   rdi, r11
    mov   [rbp + K_PARCEL], rdi
    mov   rcx, r11
    shr   rcx, 3
    rep   movsq
    # Which cores are there?
    call  count_cores
    # The kernel makes order in all of this, and the page tables
    mov   qword ptr [rip + SEES], 0
    mov   [rip + KHERE], rbp
    call  doors
    mov   rdi, rbp
    lea   rsi, [rbx + TAT]
    lea   rdx, [rip + DOORS]
    call  K_boot
    lea   rsi, [rip + NOBOOT]
    test  eax, eax
    jnz   panic
    # The gate itself goes to where nobody else can reach it
    mov   rsi, [rip + WHERE]
    mov   rdi, rbx
    mov   ecx, (DATAEND - top) / 8
    rep   movsq
    # Pages that cannot run exist from now on. Then a first table in which both places are there, and up
    mov   ecx, 0xc0000080
    rdmsr
    or    eax, 0x801
    wrmsr
    mov   rdi, [rip + LOW]
    test  rdi, rdi
    lea   rsi, [rip + SMALL]
    jz    panic
    add   rdi, 4096
    mov   rdx, rdi
    mov   rsi, cr3
    and   rsi, -4096
    mov   ecx, 512
    rep   movsq
    lea   rsi, [rbx + TAT]
    mov   rax, [rsi + 256 * 8]
    mov   [rdx + 256 * 8], rax
    mov   rax, [rsi + 511 * 8]
    mov   [rdx + 511 * 8], rax
    mov   cr3, rdx
    lea   rax, [rip + upstairs]
    sub   rax, [rip + WHERE]
    big   rcx, HIGH
    add   rax, rcx
    jmp   rax

# The numbers of all cores, this one first, go to their records. rbp: k
count_cores:
    push  rbx
    mov   rax, [rip + INFO + 8 * 10]
    mov   [rbp + K_CPUS + C_APIC], rax
    mov   qword ptr [rbp + K_CORES], 1
    mov   rsi, [rip + INFO + 8 * 4]
    test  rsi, rsi
    jz    9f
    mov   ebx, 4                        # how long an entry is
    mov   edi, [rsi + 16]
    cmp   byte ptr [rsi + 15], 2
    jb    1f
    mov   rax, [rsi + 24]
    test  rax, rax
    jz    1f
    mov   rdi, rax
    mov   ebx, 8
1:  test  rdi, rdi
    jz    9f
    mov   ecx, [rdi + 4]
    add   rcx, rdi                      # its end
    add   rdi, 36
2:  lea   rax, [rdi + rbx]
    cmp   rax, rcx
    ja    9f
    mov   rsi, [rdi]
    cmp   ebx, 8
    je    3f
    mov   esi, esi
3:  cmp   dword ptr [rsi], 0x43495041   # APIC
    je    4f
    add   rdi, rbx
    jmp   2b
4:  mov   rdi, rsi
    mov   esi, [rdi + 4]
    mov   rdx, rbp
    mov   rcx, [rip + INFO + 8 * 10]
    call  K_cores_in
    mov   [rbp + K_CORES], rax
9:  pop   rbx
    ret

# What the kernel can ask for, as addresses
doors:
    lea   rdi, [rip + DOORS]
    lea   rsi, [rip + DOORAT]
    lea   rdx, [rip + top]
    mov   ecx, 10
1:  mov   eax, [rsi]
    add   rax, rdx
    mov   [rdi], rax
    add   rsi, 4
    add   rdi, 8
    dec   ecx
    jnz   1b
    ret

# ---- From here on the gate runs at the top of the addresses
upstairs:
    big   rsp, HIGH + STACKS + 4 * 4096
    big   rbp, HIGH + KAT
    mov   [rip + KHERE], rbp
    big   rax, DM
    mov   [rip + SEES], rax
    mov   rax, [rbp + K_TABLES]
    mov   [rip + COMMON], rax
    mov   cr3, rax
    call  doors
    call  traps
    xor   ecx, ecx
    call  core
    # The old interrupt controllers are silent
    lea   rsi, [rip + SILENT]
    mov   ecx, 10
1:  movzx edx, byte ptr [rsi]
    mov   al, [rsi + 1]
    out   dx, al
    add   rsi, 2
    dec   ecx
    jnz   1b
    # The timer: how many of its ticks are 10 ms?
    mov   ecx, 0x320
    mov   eax, 0x10000 + TIMER
    call  apic
    call  now
    mov   rbx, rax
    mov   ecx, 0x380
    or    eax, -1
    call  apic
6:  call  now
    sub   rax, rbx
    cmp   rax, 10000000
    jb    6b
    mov   rbx, rax
    mov   ecx, 0x390
    call  apicread
    not   eax
    shl   rax, 32
    xor   edx, edx
    div   rbx
    mov   [rip + TICKS], rax            # ticks in a nanosecond, times 2^32
    mov   ecx, 0x380
    xor   eax, eax
    call  apic
    mov   ecx, 0x320
    mov   eax, TIMER
    call  apic
    lea   rsi, [rip + HELLO]
    call  say
    mov   rdi, rbp
    big   rsi, HIGH + TAT
    lea   rdx, [rip + DOORS]
    call  K_begins
    lea   rsi, [rip + NOFIRST]
    test  eax, eax
    jnz   panic
    call  others
    xor   eax, eax
    jmp   tokernel

# ---- One core. ecx: its number
core:
    push  rbx
    push  rbp
    push  r12
    mov   r12d, ecx
    big   rbp, HIGH + KAT + K_CPUS
    mov   eax, ecx
    shl   eax, 9
    add   rbp, rax                      # its record
    mov   [rbp + C_NUMBER], rcx
    mov   eax, ecx
    shl   eax, 14
    big   rbx, HIGH + STACKS + 4 * 4096
    add   rbx, rax
    mov   [rbp + C_STACK], rbx
    # Segments. The processor insists on them, each core on its own
    mov   eax, r12d
    shl   eax, 7
    lea   rdi, [rip + TSSES]
    add   rdi, rax
    mov   [rdi + 4], rbx                # the stack for interrupts
    lea   rax, [rbx - 2 * 4096]
    mov   [rdi + 36], rax               # and one for what must not happen
    mov   word ptr [rdi + 102], 104     # no program can use a port
    mov   rax, rdi
    mov   ecx, r12d
    shl   ecx, 6
    lea   rdi, [rip + GDTS]
    add   rdi, rcx
    lea   rsi, [rip + GDT]
    push  rdi
    mov   ecx, 7
    rep   movsq
    pop   rdi
    mov   edx, eax
    shl   rdx, 16
    big   rcx, 0xffffff0000
    and   rdx, rcx
    mov   ecx, eax
    shr   ecx, 24
    shl   rcx, 56
    or    rdx, rcx
    big   rcx, 0x0000890000000067
    or    rdx, rcx
    mov   [rdi + 0x28], rdx
    shr   rax, 32
    mov   [rdi + 0x30], rax
    sub   rsp, 16
    mov   word ptr [rsp + 6], 55
    mov   [rsp + 8], rdi
    lgdt  [rsp + 6]
    add   rsp, 16
    lea   rax, [rip + 1f]
    push  8
    push  rax
    retfq
1:  mov   eax, 0x10
    mov   ds, eax
    mov   es, eax
    mov   ss, eax
    xor   eax, eax
    mov   fs, eax
    mov   gs, eax
    mov   eax, 0x28
    ltr   ax
    lidt  [rip + IDTR]
    # gs leads to the record of this core here, and nowhere in programs
    mov   ecx, 0xc0000101
    mov   rax, rbp
    mov   rdx, rbp
    shr   rdx, 32
    wrmsr
    inc   ecx
    xor   eax, eax
    xor   edx, edx
    wrmsr
    # Programs come in by syscall
    mov   ecx, 0xc0000080
    rdmsr
    or    eax, 0x801                    # syscall, and pages that cannot run
    wrmsr
    mov   ecx, 0xc0000081
    xor   eax, eax
    mov   edx, 0x00100008
    wrmsr
    mov   ecx, 0xc0000082
    lea   rax, [rip + entry]
    mov   rdx, rax
    shr   rdx, 32
    wrmsr
    mov   ecx, 0xc0000084
    mov   eax, 0x47700                  # no interrupts, no traps, forward, no access to the memory of programs
    xor   edx, edx
    wrmsr
    # Kinds of memory: number 4 is for pictures
    mov   ecx, 0x277
    mov   eax, 0x00070406
    mov   edx, 0x00070401
    wrmsr
    mov   rax, cr0
    and   eax, ~0x6000000c              # caches on, no emulation of the numeric unit
    or    eax, 0x10022                  # write protection counts for the gate and the kernel too
    mov   cr0, rax
    # What the processor offers to keep programs where they belong. No page is global, none is numbered, programs cannot count
    mov   rax, cr4
    and   eax, ~0x30180
    or    eax, 0x644                    # vectors, reports of broken hardware, no clock for programs but the one they can ask for
    test  dword ptr [rip + FEATURES7C], 1 << 2
    jz    1f
    or    eax, 1 << 11                  # they cannot ask where the tables are (UMIP)
1:  test  dword ptr [rip + FEATURES7], 1 << 7
    jz    1f
    or    eax, 1 << 20                  # code of programs never runs with the rights of the gate (SMEP)
1:  test  dword ptr [rip + FEATURES7], 1 << 20
    jz    1f
    or    eax, 1 << 21                  # and their memory is only read where that is said (SMAP)
    mov   byte ptr [rip + FENCED], 1
1:  test  dword ptr [rip + FEATURES], 1 << 26
    jz    1f
    or    eax, 1 << 18
1:  mov   cr4, rax
    fninit
    test  dword ptr [rip + FEATURES], 1 << 26
    jz    3f
    # Which vectors are kept: the old ones, those of 32 bytes, and those of 64 if there is room for them
    xor   ecx, ecx
    mov   eax, 13
    cpuid
    and   eax, 0xe7
    mov   r12d, eax
    xor   edx, edx
    xor   ecx, ecx
    xsetbv
    xor   ecx, ecx
    mov   eax, 13
    cpuid
    cmp   ebx, 4096 - VEC_
    jbe   2f
    and   r12d, 7
    mov   eax, r12d
    xor   edx, edx
    xor   ecx, ecx
    xsetbv
2:  mov   [rip + KEPT], r12d
3:  # Its interrupt controller
    mov   ecx, 0x1b
    rdmsr
    or    eax, 0x800
    wrmsr
    # Where it is among the registers of the processor on the first core, it has to be there on every other one too. That is the second step
    test  dword ptr [rip + APICBASE], 0x400
    jz    1f
    test  eax, 0x400
    jnz   1f
    or    eax, 0x400
    wrmsr
1:  mov   ecx, 0xf0
    mov   eax, 0x100 + NOTHING_
    call  apic
    mov   ecx, 0x80
    xor   eax, eax
    call  apic
    mov   ecx, 0x3e0
    mov   eax, 3                        # the timer counts every 16th
    call  apic
    mov   ecx, 0x320
    mov   eax, TIMER
    call  apic
    pop   r12
    pop   rbp
    pop   rbx
    ret

# Where interrupts and mistakes go
traps:
    lea   rdi, [rip + IDT]
    lea   rsi, [rip + VECTOR0]
    xor   ecx, ecx
2:  mov   rax, rsi
    mov   [rdi], ax
    mov   word ptr [rdi + 2], 8
    mov   edx, 0x8e00
    cmp   ecx, 2
    je    3f
    cmp   ecx, 8
    je    3f
    cmp   ecx, 18
    jne   4f
3:  mov   edx, 0x8e01                   # these three have a stack of their own
4:  mov   [rdi + 4], dx
    shr   rax, 16
    mov   [rdi + 6], ax
    shr   rax, 16
    mov   [rdi + 8], eax
    mov   dword ptr [rdi + 12], 0
    add   rdi, 16
    add   rsi, 16
    inc   ecx
    cmp   ecx, VECTORS
    jb    2b
    lea   rcx, [rip + IDT]
    mov   [rip + IDTR + 2], rcx
    ret

# ---- The other cores. rbp: k
others:
    push  rbx
    push  r12
    push  r13
    mov   r13d, 1                       # how many there are
    mov   r12d, [rbp + K_CORES]
    cmp   r12d, 1
    jbe   9f
    mov   rdi, [rip + LOW]
    big   rax, DM
    add   rdi, rax
    # Their first steps: from the beginnings of the processor to here
    push  rdi
    lea   rsi, [rip + FIRSTSTEPS]
    mov   ecx, FIRSTEND - FIRSTSTEPS
    rep   movsb
    pop   rdi
    mov   eax, [rip + LOW]
    add   [rdi + STEP1 - FIRSTSTEPS], eax
    add   [rdi + STEP2 - FIRSTSTEPS], eax
    add   [rdi + STEP3 - FIRSTSTEPS], eax
    add   [rdi + STEP4 - FIRSTSTEPS], eax
    # and their first page tables: the lowest 2 MiB as they are, and the gate
    lea   rdx, [rdi + 4096]
    push  rdi
    mov   rdi, rdx
    xor   eax, eax
    mov   ecx, 3 * 512
    rep   stosq
    pop   rdi
    mov   rcx, [rip + LOW]
    lea   rax, [rcx + 2 * 4096 + P + W]
    mov   [rdx], rax
    add   rax, 4096
    mov   [rdx + 4096], rax
    mov   qword ptr [rdx + 2 * 4096], P + W + 0x80
    big   rsi, HIGH + TAT
    mov   rax, [rsi + 511 * 8]
    mov   [rdx + 511 * 8], rax
    # All of them begin anew
    mov   ebx, 1
1:  mov   ecx, 0x4500
    call  signal
    inc   ebx
    cmp   ebx, r12d
    jb    1b
    mov   eax, 10000000
    call  pause_
    # and one after the other comes here
    mov   ebx, 1
2:  mov   [rip + COMING], ebx
    mov   byte ptr [rip + HASCOME], 0
    mov   ecx, [rip + LOW]
    shr   ecx, 12
    or    ecx, 0x4600
    push  rcx
    call  signal
    mov   eax, 1000000
    call  waited
    pop   rcx
    cmp   byte ptr [rip + HASCOME], 0
    jne   3f
    call  signal
    mov   eax, 200000000
    call  waited
    cmp   byte ptr [rip + HASCOME], 0
    je    4f
3:  inc   r13d
    mov   byte ptr [rip + GOON], 1
5:  pause
    cmp   byte ptr [rip + GOON], 0
    jne   5b
4:  inc   ebx
    cmp   ebx, r12d
    jb    2b
    mov   [rip + STARTED], r12d
9:  mov   [rbp + K_CORES], r13
    pop   r13
    pop   r12
    pop   rbx
    ret
# So many nanoseconds
pause_:
    push  rbx
    mov   ebx, eax
    call  now
    add   rbx, rax
1:  pause
    call  now
    cmp   rax, rbx
    jb    1b
    pop   rbx
    ret
# The same, or until the core has come
waited:
    push  rbx
    mov   ebx, eax
    call  now
    add   rbx, rax
1:  pause
    cmp   byte ptr [rip + HASCOME], 0
    jne   2f
    call  now
    cmp   rax, rbx
    jb    1b
2:  pop   rbx
    ret
# Signal ecx for core ebx
signal:
    push  rdx
    push  rax
    mov   eax, ebx
    shl   eax, 9
    big   rdx, HIGH + KAT + K_CPUS + C_APIC
    mov   edx, [rdx + rax]
    test  dword ptr [rip + APICBASE], 0x400
    jnz   2f
    push  rcx
    shl   edx, 24
    mov   eax, edx
    mov   ecx, 0x310
    call  apic
    pop   rax
    push  rax
    mov   ecx, 0x300
    call  apic
    # it is taken within a few steps. If the controller never says so, one does not wait for it: who needs an answer has a limit of its own
    mov   edx, 1000000
1:  pause
    mov   ecx, 0x300
    call  apicread
    test  eax, 1 << 12
    jz    3f
    dec   edx
    jnz   1b
3:  pop   rcx
    pop   rax
    pop   rdx
    ret
2:  mov   eax, ecx
    push  rcx
    mov   ecx, 0x830
    wrmsr
    pop   rcx
    pop   rax
    pop   rdx
    ret

# The first steps of another core, copied to one of the low pages. It begins with 16 bits, goes to 32 and then to 64.
.balign 16
FIRSTSTEPS:
    .byte 0xfa                          # cli
    .byte 0x8c, 0xc8, 0x8e, 0xd8        # mov ax, cs / mov ds, ax
    .byte 0x66, 0x0f, 0x01, 0x16        # lgdt
    .word FIRSTGDTR - FIRSTSTEPS
    .byte 0x0f, 0x20, 0xc0              # mov eax, cr0
    .byte 0x66, 0x83, 0xc8, 0x01        # or eax, 1
    .byte 0x0f, 0x22, 0xc0              # mov cr0, eax
    .byte 0x66, 0xea                    # jmp far, to 32 bits
STEP1:
    .long FIRST32 - FIRSTSTEPS
    .word 8
FIRST32:
    .byte 0x66, 0xb8, 0x10, 0x00        # mov ax, 16
    .byte 0x8e, 0xd8, 0x8e, 0xc0, 0x8e, 0xd0
    .byte 0x0f, 0x20, 0xe0              # mov eax, cr4
    .byte 0x83, 0xc8, 0x20              # or eax, 32: large pages tables
    .byte 0x0f, 0x22, 0xe0              # mov cr4, eax
    .byte 0xb8                          # mov eax, the first page table
STEP2:
    .long 4096
    .byte 0x0f, 0x22, 0xd8              # mov cr3, eax
    .byte 0xb9, 0x80, 0x00, 0x00, 0xc0  # mov ecx, 0xc0000080
    .byte 0x0f, 0x32                    # rdmsr
    .byte 0x0d, 0x00, 0x09, 0x00, 0x00  # or eax, 0x900: 64 bits, and pages that cannot run
    .byte 0x0f, 0x30                    # wrmsr
    .byte 0x0f, 0x20, 0xc0              # mov eax, cr0
    .byte 0x25, 0xff, 0xff, 0xff, 0x9f  # and eax, ~0x60000000: caches on
    .byte 0x0d, 0x00, 0x00, 0x01, 0x80  # or eax, 0x80010000
    .byte 0x0f, 0x22, 0xc0              # mov cr0, eax
    .byte 0xea                          # jmp far, to 64 bits
STEP3:
    .long FIRST64 - FIRSTSTEPS
    .word 24
FIRST64:
    big   rax, HIGH + anothercore - top
    jmp   rax
    .balign 8
FIRSTGDT:
    .quad 0, 0x00cf9a000000ffff, 0x00cf92000000ffff, 0x00af9a000000ffff
FIRSTGDTR:
    .word 31
STEP4:
    .long FIRSTGDT - FIRSTSTEPS
FIRSTEND:
anothercore:
    mov   rax, [rip + COMMON]
    mov   cr3, rax
    mov   ecx, [rip + COMING]
    mov   eax, ecx
    shl   eax, 14
    big   rsp, HIGH + STACKS + 4 * 4096
    add   rsp, rax
    call  core
    mov   byte ptr [rip + HASCOME], 1
1:  pause
    cmp   byte ptr [rip + GOON], 0
    je    1b
    mov   byte ptr [rip + GOON], 0
    xor   eax, eax
    jmp   tokernel

# ---- The clock, the timer, the serial line
# Nanoseconds since the start: rax
now:
    push  rdx
    rdtsc
    shl   rdx, 32
    or    rax, rdx
    mul   qword ptr [rip + FACTOR]
    shrd  rax, rdx, 32
    pop   rdx
    ret
# Register ecx of the local interrupt controller = eax. Large machines have it among the registers of the processor.
apic:
    test  dword ptr [rip + APICBASE], 0x400
    jnz   1f
    push  rdx
    big   rdx, APIC
    mov   [rdx + rcx], eax
    pop   rdx
    ret
1:  push  rdx
    xor   edx, edx
    shr   ecx, 4
    add   ecx, 0x800
    wrmsr
    pop   rdx
    ret
apicread:
    push  rdx
    test  dword ptr [rip + APICBASE], 0x400
    jnz   1f
    big   rdx, APIC
    mov   eax, [rdx + rcx]
    pop   rdx
    ret
1:  shr   ecx, 4
    add   ecx, 0x800
    rdmsr
    mov   eax, eax
    pop   rdx
    ret
serial:
    lea   rsi, [rip + SERIAL]
    mov   ecx, 7
1:  movzx edx, byte ptr [rsi]
    add   edx, 0x3f8
    mov   al, [rsi + 1]
    out   dx, al
    add   rsi, 2
    dec   ecx
    jnz   1b
    ret
# A text that ends with 0
say:
    lodsb
    test  al, al
    jz    1f
    call  letter
    jmp   say
1:  ret
letter:
    push  rcx
    push  rdx
    push  rax
    mov   ecx, 100000
1:  mov   edx, 0x3fd
    in    al, dx
    test  al, 0x20
    jnz   2f
    dec   ecx
    jnz   1b
2:  pop   rax
    mov   edx, 0x3f8
    out   dx, al
    pop   rdx
    pop   rcx
    ret
hex:
    push  rcx
    push  rbx
    mov   rbx, rax
    mov   ecx, 16
1:  rol   rbx, 4
    mov   eax, ebx
    and   eax, 15
    cmp   eax, 10
    jb    2f
    add   eax, 39
2:  add   eax, 48
    call  letter
    dec   ecx
    jnz   1b
    mov   al, 32
    call  letter
    pop   rbx
    pop   rcx
    ret
# ---- The last message
# The end: rsi says why, eax what the kernel said. What the stack holds follows on the serial line. A person reads it on the screen.
panic:
    cli
    # a fault on the way out of here must not begin all this again
    cmp   qword ptr [rip + PANICKED], 0
    jne   5f
    mov   qword ptr [rip + PANICKED], 1
    # nobody gets into the kernel any more: this number is never called up
    mov   edx, 1
    lock xadd [rip + NEXTTICKET], edx
    mov   edx, eax
    mov   [rip + NUMBERS + 8], rdx
    mov   rdx, cr2
    mov   [rip + NUMBERS + 16], rdx
    mov   rdx, [rsp + 32]               # if the gate made the fault: which one, more about it, and where
    mov   [rip + NUMBERS + 24], rdx
    mov   rdx, [rsp + 40]
    mov   [rip + NUMBERS + 32], rdx
    mov   rdx, [rsp + 48]
    mov   [rip + NUMBERS + 40], rdx
    # which text: 1 five steps, 2 no memory, 3 the kernel could not begin, 4 a fault, 5 no answer
    mov   ebx, 5
    lea   rdx, [rip + NOANSWER]
    cmp   rsi, rdx
    je    1f
    mov   ebx, 3
    lea   rdx, [rip + NOBOOT]
    cmp   rsi, rdx
    je    1f
    mov   ebx, 2
    lea   rdx, [rip + SMALL]
    cmp   rsi, rdx
    je    1f
    mov   ebx, 1
    lea   rdx, [rip + FIVE]
    cmp   rsi, rdx
    je    1f
    mov   ebx, 4
1:  mov   [rip + NUMBERS], rbx
    push  rax
    push  rsi
    lea   rsi, [rip + OOPS]
    call  say
    pop   rsi
    call  say
    pop   rax
    call  hex
    mov   rax, cr2
    call  hex
    xor   ebp, ebp
2:  mov   rax, [rsp + rbp * 8]
    call  hex
    inc   ebp
    cmp   ebp, 24
    jb    2b
    mov   al, 10
    call  letter
    # Another core may still be drawing, so it is written more than once
    call  reach
    mov   r15d, 12
4:  call  stopped
    mov   ecx, 100000000
3:  pause
    dec   ecx
    jnz   3b
    dec   r15d
    jnz   4b
5:  hlt
    jmp   5b

# The picture can be written after this. While the machine starts, UEFI's tables still show it. Later nobody but the part for the screen has it,
# so there are new tables: the gate where it is, and 2 GiB from the one on in which the picture begins, in pages of 2 MiB that are not kept in a cache
reach:
    lea   rax, [rip + reach]
    test  rax, rax
    jns   9f
    mov   r12, [rip + INFO]
    test  r12, r12
    jz    9f
    lea   rdi, [rip + PLAINTABLES]
    mov   r9, rdi
    mov   ecx, 4 * 512
    xor   eax, eax
    rep   stosq
    lea   r8, [rip + top]
    neg   r8
    add   r8, [rip + REGION]            # from here to physical ones
    big   rsi, HIGH + TAT
    mov   rax, [rsi + 256 * 8]
    mov   [r9 + 256 * 8], rax
    mov   rax, [rsi + 511 * 8]
    mov   [r9 + 511 * 8], rax
    lea   rax, [r9 + r8 + 4096 + P + W]
    mov   rcx, r12
    shr   rcx, 39
    and   ecx, 255
    mov   [r9 + rcx * 8], rax
    mov   rcx, r12
    shr   rcx, 30
    and   ecx, 511
    lea   rax, [r9 + r8 + 2 * 4096 + P + W]
    mov   [r9 + rcx * 8 + 4096], rax
    cmp   ecx, 511
    je    1f
    add   rax, 4096
    mov   [r9 + rcx * 8 + 4096 + 8], rax
1:  mov   rax, r12
    shr   rax, 30
    shl   rax, 30
    or    rax, P + W + 0x80 + 0x18
    lea   rdx, [r9 + 2 * 4096]
    mov   ecx, 1024
2:  mov   [rdx], rax
    add   rax, 0x200000
    add   rdx, 8
    dec   ecx
    jnz   2b
    lea   rax, [r9 + r8]
    mov   cr3, rax
9:  ret

# A dark card in the middle, and the words. What was on the screen stays around it: somebody may want to copy down what was not saved
stopped:
    mov   r12, [rip + INFO]
    test  r12, r12
    jz    9f
    mov   r13d, [rip + INFO + 16]       # points in a line
    # on a fine screen every point is 2 x 2 or more
    mov   eax, [rip + INFO + 8]
    xor   edx, edx
    mov   ecx, 1250
    div   ecx
    cmp   eax, 1
    jae   1f
    mov   eax, 1
1:  mov   r14d, eax
    # the card: 712 x 330
    mov   eax, [rip + INFO + 8]
    imul  ecx, r14d, 712
    sub   eax, ecx
    jns   1f
    xor   eax, eax
1:  shr   eax, 1
    mov   ebx, eax                      # left
    mov   eax, [rip + INFO + 12]
    imul  ecx, r14d, 330
    sub   eax, ecx
    jns   1f
    xor   eax, eax
1:  shr   eax, 1
    mov   ebp, eax                      # top
    mov   r8d, 712
    mov   r9d, 330
    mov   edx, 0x15232b
    call  area
    mov   r9d, 5
    mov   edx, 0xb5532f                 # rust
    call  area
    # the words
    push  rbx
    push  rbp
    imul  eax, r14d, 36
    add   ebx, eax
    imul  eax, r14d, 32
    add   ebp, eax
    lea   rsi, [rip + LASTWORDS]
    mov   r8d, 640
    mov   r9d, 222
    mov   r10d, 160
    call  words
    # two lines of three numbers
    imul  eax, r14d, 226
    add   ebp, eax
    lea   rdi, [rip + NUMBERS]
    mov   r11d, 6
2:  mov   rax, [rdi]
    push  rbx
    mov   ecx, 16
3:  rol   rax, 4
    mov   edx, eax
    and   edx, 15
    lea   edx, [rdx + rdx * 2]
    lea   rsi, [rip + DIGITS]
    add   rsi, rdx
    mov   r8d, 12
    mov   r9d, 22
    mov   r10d, 48
    push  rax
    call  words
    pop   rax
    imul  edx, r14d, 12
    add   ebx, edx
    dec   ecx
    jnz   3b
    pop   rbx
    imul  edx, r14d, 216
    add   ebx, edx
    add   rdi, 8
    dec   r11d
    cmp   r11d, 3
    jne   4f
    imul  edx, r14d, 648
    sub   ebx, edx
    imul  edx, r14d, 26
    add   ebp, edx
4:  test  r11d, r11d
    jnz   2b
    pop   rbp
    pop   rbx
9:  ret
# Colour edx (red first) as this screen wants it
order:
    cmp   dword ptr [rip + INFO + 20], 1
    je    1f
    bswap edx
    shr   edx, 8
1:  ret
# r8 x r9 large points from ebx, ebp on in colour edx
area:
    push  r9
    call  order
    imul  r9d, r14d
    mov   r10d, ebp
1:  mov   eax, r10d
    imul  rax, r13
    add   rax, rbx
    lea   rdi, [r12 + rax * 4]
    mov   ecx, r8d
    imul  ecx, r14d
    mov   eax, edx
    rep   stosd
    inc   r10d
    dec   r9d
    jnz   1b
    pop   r9
    ret
# r8 x r9 large points at ebx, ebp. rsi: 2 bits each, r10 bytes in a line
words:
    push  rcx
    push  rdi
    push  r11
    push  rbp
1:  xor   ecx, ecx
2:  mov   eax, ecx
    shr   eax, 2
    movzx edx, byte ptr [rsi + rax]
    mov   eax, ecx
    and   eax, 3
    add   eax, eax
    push  rcx
    mov   ecx, eax
    shr   edx, cl
    pop   rcx
    and   edx, 3
    jz    5f
    # from the card's colour to that of the words, in three steps
    imul  edx, edx, 0x4c4641
    add   edx, 0x15232b
    call  order
    # r14 x r14 points
    push  rcx
    mov   r11d, r14d
    imul  ecx, r14d
    add   ecx, ebx
    mov   eax, ebp
    imul  rax, r13
    add   rax, rcx
    lea   rdi, [r12 + rax * 4]
3:  xor   eax, eax
4:  mov   [rdi + rax * 4], edx
    inc   eax
    cmp   eax, r14d
    jb    4b
    lea   rdi, [rdi + r13 * 4]
    dec   r11d
    jnz   3b
    pop   rcx
5:  inc   ecx
    cmp   ecx, r8d
    jb    2b
    add   rsi, r10
    add   ebp, r14d
    dec   r9d
    jnz   1b
    pop   rbp
    pop   r11
    pop   rdi
    pop   rcx
    ret
# ---- end of the last message

# ---- One core at a time is in the kernel. They come in the order in which they asked. Whoever waits still answers those who want it to
# forget page tables, since the one inside may be waiting for just that
lock_:
    mov   eax, 1
    lock xadd [rip + NEXTTICKET], eax
    mov   gs:[C_TICKET], eax
1:  cmp   eax, [rip + SERVED]
    je    2f
    call  forget
    pause
    mov   eax, gs:[C_TICKET]
    jmp   1b
2:  ret
unlock:
    inc   dword ptr [rip + SERVED]
    ret
# This core forgets what it knows of the page tables, if somebody waits for that
forget:
    cmp   qword ptr gs:[C_SHOOT], 0
    je    1f
    push  rax
    mov   rax, cr3
    mov   cr3, rax
    pop   rax
    mov   qword ptr gs:[C_SHOOT], 0
1:  ret

# ---- Into the kernel. eax says what happened, and EVENT of this core has more
tokernel:
    mov   gs:[C_WHAT], rax
    # The vectors of the program that ran are kept, unless it only asked for something and may well go on in a moment
    mov   rbx, gs:[C_VEC]
    cmp   eax, 2
    jne   1f
    cmp   ebx, JUDGE
    jne   2f
1:  call  keepvectors
2:  call  lock_
    call  now
    mov   r9, rax
    big   rdi, HIGH + KAT
    big   rsi, HIGH + TAT
    lea   rdx, [rip + DOORS]
    mov   rcx, gs:[C_NUMBER]
    mov   r8, gs:[C_WHAT]
    call  K_event
    mov   ebx, eax                      # who runs now
    # Somebody else? Then the vectors of the one before are kept, before another core can let it run
    cmp   rbx, gs:[C_VEC]
    je    1f
    call  keepvectors
1:  # The page tables change while nobody else is in the kernel: afterwards the old ones may be gone
    mov   rax, [rip + COMMON]
    test  ebx, ebx
    jz    2f
    mov   ecx, ebx
    shl   ecx, 12
    big   rdi, HIGH + KAT + K_REGS
    add   rdi, rcx
    mov   gs:[C_REGS], rdi
    mov   rax, [rdi + CR3_]
2:  mov   rcx, cr3
    cmp   rax, rcx
    jne   3f
    cmp   qword ptr gs:[FLUSH], 0
    je    4f
3:  mov   cr3, rax
4:  xor   eax, eax
    mov   gs:[FLUSH], rax
    mov   r14, gs:[POKE]
    mov   gs:[POKE], rax
    mov   r15, gs:[DEADLINE]
    # in which stall does it work?
    mov   ecx, ebx
    shl   ecx, 10
    big   rdi, HIGH + KAT + K_PROCS + K_STALL
    mov   r12, [rdi + rcx + K_TERM - K_STALL]
    shl   r12, 8
    or    r12, [rdi + rcx]
    call  unlock
    # Cores that have nothing to do hear that there is something now
    test  r14, r14
    jz    6f
    push  rbx
5:  bsf   rbx, r14
    btr   r14, rbx
    mov   ecx, 0x4000 + CALLED
    call  signal
    test  r14, r14
    jnz   5b
    pop   rbx
6:  # When to come back at the latest
    xor   eax, eax
    big   rcx, 0x7fffffffffffffff
    cmp   r15, rcx
    jae   9f
    test  r15, r15
    jz    9f
    call  now
    sub   r15, rax
    mov   eax, 1
    jbe   9f
    mov   rax, r15
    mul   qword ptr [rip + TICKS]
    shrd  rax, rdx, 32
    shr   rdx, 32
    mov   ecx, 0xffffffff
    jnz   7f
    cmp   rax, rcx
    jbe   8f
7:  mov   eax, ecx
8:  cmp   eax, 1
    adc   eax, 0
9:  mov   ecx, 0x380
    call  apic
    test  ebx, ebx
    jz    nobody
    # A program of another stall: nothing it could learn from the guesses of the processor about the one before
    cmp   r12, gs:[C_STALL]
    je    1f
    mov   gs:[C_STALL], r12
    call  forget_guesses
1:  cmp   rbx, gs:[C_VEC]
    je    2f
    mov   gs:[C_VEC], rbx
    mov   rdi, gs:[C_REGS]
    mov   eax, [rip + KEPT]
    xor   edx, edx
    test  eax, eax
    jz    3f
    xrstor64 [rdi + VEC_]
    jmp   2f
3:  fxrstor64 [rdi + VEC_]
2:  # And it runs. Interrupts are on there
    mov   rdi, gs:[C_REGS]
    push  0x1b
    push  qword ptr [rdi + RSP_]
    mov   rax, [rdi + FLAGS_]
    and   eax, 0xcd5
    or    eax, 0x202
    push  rax
    push  0x23
    push  qword ptr [rdi + RIP_]
    mov   rax, [rdi + RAX_]
    mov   rbx, [rdi + RBX_]
    mov   rcx, [rdi + RCX_]
    mov   rdx, [rdi + RDX_]
    mov   rsi, [rdi + RSI_]
    mov   rbp, [rdi + RBP_]
    mov   r8,  [rdi + R8_]
    mov   r9,  [rdi + R9_]
    mov   r10, [rdi + R10_]
    mov   r11, [rdi + R11_]
    mov   r12, [rdi + R12_]
    mov   r13, [rdi + R13_]
    mov   r14, [rdi + R14_]
    mov   r15, [rdi + R15_]
    mov   rdi, [rdi + RDI_]
    swapgs
    iretq
# Nobody: this core sleeps until something happens
nobody:
    mov   qword ptr gs:[C_IDLE], 1
1:  sti                                 # takes effect behind the next instruction
    hlt
    cli
    jmp   1b
# The vectors in the registers go to the record of the program they belong to
keepvectors:
    mov   rcx, gs:[C_VEC]
    test  ecx, ecx
    jz    2f
    mov   qword ptr gs:[C_VEC], 0
    shl   ecx, 12
    big   rdi, HIGH + KAT + K_REGS
    add   rdi, rcx
    mov   eax, [rip + KEPT]
    xor   edx, edx
    test  eax, eax
    jz    1f
    xsave64 [rdi + VEC_]
2:  ret
1:  fxsave64 [rdi + VEC_]
    ret
forget_guesses:
    test  dword ptr [rip + FEATURES7D], 1 << 26
    jz    1f
    mov   ecx, 0x49                     # where jumps went (IBPB)
    mov   eax, 1
    xor   edx, edx
    wrmsr
1:  test  dword ptr [rip + FEATURES7D], 1 << 10
    jz    2f
    push  0x10
    .byte 0x0f, 0x00, 0x2c, 0x24        # verw [rsp]: what lies in its buffers
    pop   rax
2:  ret

# ---- Back from a program
# It asks for something, stops, or has ended. rcx is behind the instruction that it used.
entry:
    swapgs
    mov   gs:[C_RSP], rsp
    mov   rsp, gs:[C_STACK]
    push  rdi
    mov   rdi, gs:[C_REGS]
    pop   [rdi + RDI_]
    mov   [rdi + RAX_], rax
    mov   [rdi + RBX_], rbx
    mov   [rdi + RIP_], rcx
    and   qword ptr [rdi + RCX_], 0
    mov   [rdi + RDX_], rdx
    mov   [rdi + RSI_], rsi
    mov   [rdi + RBP_], rbp
    mov   [rdi + R8_], r8
    mov   [rdi + R9_], r9
    mov   [rdi + R10_], r10
    mov   [rdi + R11_], r11
    mov   [rdi + R12_], r12
    mov   [rdi + R13_], r13
    mov   [rdi + R14_], r14
    mov   [rdi + R15_], r15
    mov   rsi, gs:[C_RSP]
    mov   [rdi + RSP_], rsi
    mov   qword ptr [rdi + FLAGS_], 0x202
    big   rsi, BASE + CODE
    sub   rcx, rsi
    cmp   rcx, 16
    jae   4f
    # The end: at 0 it stopped, at 8 its first function returned.
    mov   gs:[EVENT], rax
    mov   gs:[EVENT + 8], rdx
    mov   eax, 4
    cmp   ecx, 8
    jb    tokernel
    mov   eax, 3
    jmp   tokernel
    # A power: edx is its number. Its values lie in the next frame.
4:  mov   edx, edx
    mov   gs:[EVENT], rdx
    mov   gs:[EVENT + 48], r13
    big   rsi, BASE + 88
    mov   ebx, ebx
    add   rsi, rbx
    mov   qword ptr gs:[C_RECOVER], 1
    cmp   byte ptr [rip + FENCED], 0
    je    5f
    stac
5:  mov   eax, [rsi + 128]
    mov   r8, [rsi]
    mov   r9, [rsi + 8]
    mov   r10, [rsi + 16]
    mov   r11, [rsi + 24]
    cmp   byte ptr [rip + FENCED], 0
    je    6f
    clac
6:  mov   qword ptr gs:[C_RECOVER], 0
    mov   gs:[EVENT + 8], rax
    mov   gs:[EVENT + 16], r8
    mov   gs:[EVENT + 24], r9
    mov   gs:[EVENT + 32], r10
    mov   gs:[EVENT + 40], r11
    mov   eax, 2
    jmp   tokernel

# Interrupts and mistakes. On the stack: number, code, and what the processor put there.
common:
    cmp   qword ptr [rsp], 2
    je    broken
    cmp   qword ptr [rsp], 8
    je    broken
    cmp   qword ptr [rsp], 18
    je    broken
    cld
    cmp   byte ptr [rip + FENCED], 0
    je    1f
    clac
1:  test  byte ptr [rsp + 24], 3
    jz    inside
    swapgs
    push  rdi
    mov   rdi, gs:[C_REGS]
    pop   [rdi + RDI_]
    mov   [rdi + RAX_], rax
    mov   [rdi + RBX_], rbx
    mov   [rdi + RCX_], rcx
    mov   [rdi + RDX_], rdx
    mov   [rdi + RSI_], rsi
    mov   [rdi + RBP_], rbp
    mov   [rdi + R8_], r8
    mov   [rdi + R9_], r9
    mov   [rdi + R10_], r10
    mov   [rdi + R11_], r11
    mov   [rdi + R12_], r12
    mov   [rdi + R13_], r13
    mov   [rdi + R14_], r14
    mov   [rdi + R15_], r15
    pop   rbx                           # number
    pop   rbp                           # code
    pop   [rdi + RIP_]
    pop   rax
    pop   [rdi + FLAGS_]
    pop   [rdi + RSP_]
    pop   rax
    mov   rcx, [rdi + RIP_]
    cmp   ebx, 32
    jae   arrived
# A mistake of a program: rbx which, rbp the code, rcx where
mistake:
    mov   rax, cr2
    mov   gs:[EVENT], rbx
    mov   gs:[EVENT + 8], rax
    mov   gs:[EVENT + 16], rbp
    mov   gs:[EVENT + 24], rcx
    mov   eax, 5
    jmp   tokernel
# Interrupt ebx has arrived
arrived:
    cmp   ebx, NOTHING_
    je    1f
    mov   ecx, 0xb0
    xor   eax, eax
    call  apic
    cmp   ebx, CALLED
    jne   2f
    call  forget
    jmp   1f
2:  cmp   ebx, TIMER
    je    1f
    mov   gs:[EVENT], rbx
    mov   eax, 6
    jmp   tokernel
1:  mov   eax, 1
    jmp   tokernel
# It happened in the gate itself: while it sleeps, while it reads what a program gave, or because it is wrong.
inside:
    cmp   qword ptr [rsp], 32
    jb    1f
    cmp   qword ptr gs:[C_IDLE], 0
    je    broken
    mov   rbx, [rsp]
    mov   qword ptr gs:[C_IDLE], 0
    mov   rsp, gs:[C_STACK]
    jmp   arrived
1:  cmp   qword ptr [rsp], 14
    jne   broken
    cmp   qword ptr gs:[C_RECOVER], 0
    je    broken
    mov   qword ptr gs:[C_RECOVER], 0
    mov   ebx, 14
    mov   rbp, [rsp + 8]
    mov   rsp, gs:[C_STACK]
    mov   rdi, gs:[C_REGS]
    mov   rcx, [rdi + RIP_]
    jmp   mistake
broken:
    push  rax
    push  rbx
    push  rcx
    push  rdx
    lea   rsi, [rip + GATEFAULT]
    jmp   panic

# ---- The doors. The kernel calls them with the values in rdi, rsi, rdx, and takes the answer from rax. What copies is Canary again,
# and gets all memory below the region of the gate, and nothing else
zero:
    mov   rdx, rdi
    mov   rdi, [rip + SEES]
    mov   rsi, [rip + REGION]
    shr   rsi, 3
    jmp   K_zero_frame
bring:
    mov   r8, rsi
    mov   r9, rdx
    mov   rcx, rdi
    call  sees
    jmp   K_bring_bytes
send:
    mov   r8, rsi
    mov   r9, rdx
    mov   rcx, rdi
    call  sees
    jmp   K_send_bytes
sees:
    mov   rdi, [rip + SEES]
    mov   rsi, [rip + REGION]
    mov   rdx, [rip + KHERE]
    add   rdx, K_SCRATCH
    ret
carry:
    mov   r8, rdx
    mov   rcx, rsi
    mov   rdx, rdi
    mov   rdi, [rip + SEES]
    mov   rsi, [rip + REGION]
    jmp   K_carry_bytes
# Core rdi forgets what it knows of the page tables, and comes to the kernel when it can. This one: it leaves those of the program it ran
shoot:
    cmp   rdi, gs:[C_NUMBER]
    jne   1f
    mov   rax, [rip + COMMON]
    mov   cr3, rax
    ret
1:  cmp   rdi, CORES
    jae   9f
    push  rbx
    push  r12
    mov   ebx, edi
    mov   eax, edi
    shl   eax, 9
    big   r12, HIGH + KAT + K_CPUS + C_SHOOT
    add   r12, rax
    mov   qword ptr [r12], 1
    mfence
    mov   ecx, 0x4000 + CALLED
    call  signal
    call  now
    mov   rbx, rax
2:  pause
    cmp   qword ptr [r12], 0
    je    3f
    call  now
    sub   rax, rbx
    big   rcx, 20000000000              # so long, since under an emulator a core can stand still while the computer below is busy
    cmp   rax, rcx
    jb    2b
    lea   rsi, [rip + NOANSWER]
    jmp   panic
3:  pop   r12
    pop   rbx
9:  xor   eax, eax
    ret
# A number that nobody can guess, as far as the processor has one
chance:
    rdtsc
    shl   rdx, 32
    or    rax, rdx
    mov   ecx, 200
    test  dword ptr [rip + FEATURES7], 1 << 18
    jz    2f
1:  rdseed rdx
    jc    3f
    pause
    dec   ecx
    jnz   1b
2:  test  dword ptr [rip + FEATURES], 1 << 30
    jz    4f
    mov   ecx, 100
5:  rdrand rdx
    jc    3f
    dec   ecx
    jnz   5b
    jmp   4f
3:  xor   rax, rdx
4:  ret
# rsi letters from place rdi of the scratch, for the serial line
sayit:
    mov   ecx, esi
    mov   rsi, [rip + KHERE]
    add   rsi, K_SCRATCH
    add   rsi, rdi
1:  test  ecx, ecx
    jz    2f
    lodsb
    call  letter
    dec   ecx
    jmp   1b
2:  xor   eax, eax
    ret
# rsi bytes from port rdi
ask:
    mov   edx, edi
    xor   eax, eax
    cmp   esi, 2
    je    1f
    ja    2f
    in    al, dx
    ret
1:  in    ax, dx
    ret
2:  in    eax, dx
    ret
tell:
    mov   rax, rdx
    mov   edx, edi
    cmp   esi, 2
    je    1f
    ja    2f
    out   dx, al
    ret
1:  out   dx, ax
    ret
2:  out   dx, eax
    ret
# Start the machine again (0), or switch it off (2). UEFI does it, and wants to see memory as it was
leave:
    mov   r12, rdi
    # the others stop
    mov   ebx, 0
1:  cmp   rbx, gs:[C_NUMBER]
    je    2f
    mov   ecx, 0x4500
    call  signal
2:  inc   ebx
    cmp   ebx, [rip + STARTED]
    jb    1b
    # The first 4 GiB as they are, with pages of 2 MiB
    lea   rdi, [rip + PLAINTABLES]
    lea   rbx, [rip + top]
    mov   r8, [rip + REGION]
    lea   rax, [rdi + 4096 + P + W]
    sub   rax, rbx
    add   rax, r8
    mov   [rdi], rax
    big   rsi, HIGH + TAT
    mov   rax, [rsi + 256 * 8]
    mov   [rdi + 256 * 8], rax
    mov   rax, [rsi + 511 * 8]
    mov   [rdi + 511 * 8], rax
    lea   rdx, [rdi + 4096]
    lea   rax, [rdi + 2 * 4096 + P + W]
    sub   rax, rbx
    add   rax, r8
    mov   ecx, 4
3:  mov   [rdx], rax
    add   rax, 4096
    add   rdx, 8
    dec   ecx
    jnz   3b
    lea   rdx, [rdi + 2 * 4096]
    mov   eax, P + W + 0x80
    mov   ecx, 2048
4:  mov   [rdx], rax
    add   rax, 0x200000
    add   rdx, 8
    dec   ecx
    jnz   4b
    mov   rax, rdi
    sub   rax, rbx
    add   rax, r8
    mov   cr3, rax
    mov   rax, cr0
    and   eax, ~0x10000
    mov   cr0, rax
    mov   ecx, r12d
    xor   edx, edx
    xor   r8d, r8d
    xor   r9d, r9d
    mov   rax, [rip + RUNTIME]
    sub   rsp, 40
    and   rsp, -16
    call  [rax + 104]
    mov   al, 6                         # if it does not: the reset register of the chipset, then the keyboard's
    mov   edx, 0xcf9
    out   dx, al
    mov   al, 0xfe
    out   0x64, al
    jmp   dead

# ---- The first 64 bytes of a program's code. At 0 it stops, at 8 it ends, at 16 it asks for a power.
.balign 8
EXITS:
    syscall
    ud2
    .balign 8, 0xcc
    syscall
    ud2
    .balign 8, 0xcc
    # host(5, NAME, ...) is a function in Canary that all programs share, and no business of the kernel: hall/hall.s
    cmp   edx, 5
    jne   1f
    cmp   byte ptr [r15 + rbx + 216], 2 # the kind of the first value: see `power` in the gate of Humboldt
    jne   1f
    .byte 0xe9                          # jmp, from where this lies in a program (0x1c0010000) to HALLS (0x180000000)
    .long -0x40010000 - (1f - EXITS)
1:  movq  xmm5, r11                     # syscall uses r11 and rcx
    syscall
    movq  r11, xmm5
    pxor  xmm5, xmm5
    xor   ecx, ecx
    ret
    .balign 64, 0xcc

.balign 16
VECTOR0:
.set n, 0
.rept VECTORS
    .balign 16
    .if n == 8 || (n >= 10 && n <= 14) || n == 17 || n == 21 || n == 29 || n == 30
    .else
    push  0
    .endif
    push  n
    jmp   common
    .set n, n + 1
.endr

.balign 4
DOORAT: .long zero - top, bring - top, send - top, carry - top, shoot - top, chance - top, sayit - top, ask - top, tell - top, leave - top
GOPID:
    .long 0x9042a9de
    .word 0x23dc, 0x4a38
    .byte 0x96, 0xfb, 0x7a, 0xde, 0xd0, 0x80, 0x51, 0x6a
RNGID:
    .long 0x3152bca5
    .word 0xeade, 0x433d
    .byte 0x86, 0x2e, 0xc0, 0x1c, 0xdc, 0x29, 0x1f, 0x44
EDIDID:                                 # what the screen says about itself
    .long 0xbd8c1056
    .word 0x9f36, 0x44ec
    .byte 0x92, 0xa8, 0xa6, 0x33, 0x7f, 0x81, 0x79, 0x86
LOADEDID:
    .long 0x5b1b31a1
    .word 0x9562, 0x11d2
    .byte 0x8e, 0x3f, 0x00, 0xa0, 0xc9, 0x69, 0x72, 0x3b
PATHID:
    .long 0x09576e91
    .word 0x6d3f, 0x11d2
    .byte 0x8e, 0x39, 0x00, 0xa0, 0xc9, 0x69, 0x72, 0x3b
ACPIID:
    .long 0x8868e871
    .word 0xe4f1, 0x11d3
    .byte 0xbc, 0x22, 0x00, 0x80, 0xc7, 0x3c, 0x88, 0x81
SERIAL: .byte 1, 0, 3, 0x80, 0, 1, 1, 0, 3, 3, 2, 0xc7, 4, 3
SILENT: .byte 0x20, 0x11, 0xa0, 0x11, 0x21, 0x50, 0xa1, 0x58, 0x21, 4, 0xa1, 2, 0x21, 1, 0xa1, 1, 0x21, 0xff, 0xa1, 0xff
HELLO:  .asciz "The gate is open.\r\n"
OOPS:   .asciz "\r\nTailorbird OS has to stop. "
FIVE:   .asciz "This computer was started with page tables of five steps, which the gate does not know.\r\n"
SMALL:  .asciz "There is not enough memory in one piece.\r\n"
NOBOOT: .asciz "The kernel could not begin: 1 no memory, 2 none for devices, 3 no tables, 4 the parts are damaged.\r\n"
NOFIRST: .asciz "The first program could not be started.\r\n"
NOANSWER: .asciz "Another core does not answer.\r\n"
GATEFAULT: .asciz "The gate or the kernel made a fault.\r\n"

# ---- Data
.data
.balign 4096
DATABASE:
GDT:
    .quad 0, 0x00af9a000000ffff, 0x00cf92000000ffff, 0x00cff2000000ffff, 0x00affa000000ffff, 0, 0
IDTR:
    .word VECTORS * 16 - 1
    .quad 0
.balign 64
NEXTTICKET: .long 0
    .balign 64
SERVED: .long 0
    .balign 64
DOORS:  .fill 16, 8, 0
IMAGE:  .quad 0
RUNTIME: .quad 0
WHERE:  .quad 0
LOW:    .quad 0
REGION: .quad 0                         # where the region of the gate begins. All memory for others lies below
KHERE:  .quad 0                         # where the gate finds k
SEES:   .quad 0                         # and address 0
COMMON: .quad 0                         # the page tables for when no program runs
MAPSIZE: .quad 0
MAPKEY: .quad 0
MAPITEM: .quad 0
MAPVERSION: .quad 0
FACTOR: .quad 0
TICKS:  .quad 0
SEED:   .fill 4, 8, 0
APICBASE: .long 0
FEATURES: .long 0
FEATURES7: .long 0
FEATURES7C: .long 0
FEATURES7D: .long 0
KEPT:   .long 0                         # which vectors xsave keeps
COMING: .long 0
STARTED: .long 1
FENCED: .byte 0                         # 1: the memory of programs has to be opened before it is read
HASCOME: .byte 0
GOON:   .byte 0
    .balign 8
# 0 picture, 1 width and height, 2 points in a line and order of colours, 3 its size, 4 ACPI, 7 ticks in a second, 10 number of the first core,
# 12: 1 if there is chance in this machine
INFO:   .fill 16, 8, 0
# What `stopped` shows: 2 bits for each point, the lowest first. 640 x 222 points of text, then the 16 digits, 12 x 22 points each, side by side
.balign 8
LASTWORDS:
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 126, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 128, 31, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 253, 255, 255, 191, 0, 0, 0, 0, 255, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 192, 63, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 253, 255, 255, 191, 0, 0, 0, 64, 255, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 208, 63, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 248, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 253, 255, 255, 191, 0, 0, 0, 0, 255, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 192, 63, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 248, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 0, 0, 0, 0, 126, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 128, 31, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 248, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 248, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 47, 0, 0, 252, 2, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 253, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 160, 191, 1, 0, 191, 0, 191, 0, 144, 191, 2, 0, 191, 228, 193, 47, 249, 6, 192, 47, 192, 47, 121, 0, 249, 198, 47, 0, 0, 252, 146, 111, 0, 0, 250, 27
    .byte 0, 64, 254, 27, 0, 0, 64, 254, 27, 208, 255, 127, 0, 249, 43, 0, 240, 75, 190, 1, 192, 47, 249, 6, 0, 144, 191, 2, 0, 228, 27, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 253, 255, 31, 0, 191, 0, 191, 0, 248, 255, 31, 0, 191, 254, 193, 111, 255, 47, 192, 47, 192, 175, 127, 192, 255, 223, 47, 0, 0, 252, 246, 255, 1, 208, 255, 255
    .byte 1, 208, 255, 191, 0, 0, 208, 255, 191, 208, 255, 127, 128, 255, 255, 1, 240, 219, 255, 11, 192, 111, 255, 47, 0, 248, 255, 31, 0, 255, 127, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 255, 255, 47, 0, 191, 0, 191, 0, 254, 255, 127, 0, 191, 255, 193, 239, 255, 191, 192, 47, 192, 239, 127, 224, 255, 255, 47, 0, 0, 252, 254, 255, 3, 240, 255, 255
    .byte 2, 244, 255, 255, 1, 0, 244, 255, 255, 209, 255, 127, 224, 255, 255, 7, 240, 251, 255, 47, 192, 239, 255, 191, 0, 254, 255, 127, 128, 255, 255, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 109, 208, 127, 0, 191, 0, 191, 0, 255, 65, 255, 0, 255, 6, 192, 191, 128, 255, 192, 47, 192, 191, 1, 244, 31, 228, 47, 0, 0, 252, 27, 249, 7, 208, 6, 253
    .byte 7, 248, 7, 121, 0, 0, 248, 7, 121, 0, 252, 1, 240, 31, 244, 15, 240, 47, 224, 63, 192, 191, 128, 255, 64, 255, 65, 191, 208, 127, 144, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 4, 64, 127, 0, 191, 0, 191, 128, 127, 0, 253, 1, 191, 0, 192, 47, 0, 254, 193, 47, 192, 47, 0, 244, 7, 192, 47, 0, 0, 252, 3, 244, 11, 64, 0, 244
    .byte 7, 248, 3, 0, 0, 0, 248, 3, 0, 0, 252, 1, 248, 7, 208, 31, 240, 11, 128, 127, 192, 47, 0, 254, 129, 127, 0, 254, 209, 31, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 0, 64, 127, 0, 191, 0, 191, 128, 63, 0, 252, 2, 191, 0, 192, 47, 0, 253, 193, 47, 192, 47, 0, 248, 3, 192, 47, 0, 0, 252, 2, 240, 11, 0, 0, 244
    .byte 7, 248, 175, 5, 0, 0, 248, 175, 5, 0, 252, 1, 248, 3, 192, 47, 240, 11, 64, 127, 192, 47, 0, 253, 129, 63, 0, 253, 225, 15, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 228, 255, 127, 0, 191, 0, 191, 192, 63, 0, 252, 2, 191, 0, 192, 47, 0, 253, 194, 47, 192, 47, 0, 248, 3, 192, 47, 0, 0, 252, 2, 240, 11, 64, 254, 255
    .byte 7, 240, 255, 127, 0, 0, 240, 255, 127, 0, 252, 1, 252, 3, 192, 47, 240, 11, 64, 191, 192, 47, 0, 253, 194, 255, 255, 255, 226, 15, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 254, 255, 127, 0, 191, 0, 191, 192, 63, 0, 252, 2, 191, 0, 192, 47, 0, 253, 194, 47, 192, 47, 0, 248, 3, 192, 47, 0, 0, 252, 2, 240, 11, 224, 255, 255
    .byte 7, 144, 255, 255, 1, 0, 144, 255, 255, 1, 252, 1, 252, 3, 192, 47, 240, 11, 64, 191, 192, 47, 0, 253, 194, 255, 255, 255, 226, 15, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 128, 127, 64, 127, 0, 191, 0, 191, 128, 63, 0, 252, 2, 191, 0, 192, 47, 0, 253, 193, 47, 192, 47, 0, 248, 3, 192, 47, 0, 0, 252, 2, 240, 11, 248, 7, 244
    .byte 7, 0, 164, 254, 2, 0, 0, 164, 254, 2, 252, 1, 248, 3, 192, 47, 240, 11, 64, 127, 192, 47, 0, 253, 129, 63, 0, 0, 224, 15, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 192, 47, 64, 127, 0, 191, 0, 191, 128, 63, 0, 253, 1, 191, 0, 192, 47, 0, 254, 193, 47, 192, 47, 0, 244, 7, 192, 47, 0, 0, 252, 2, 240, 11, 252, 2, 244
    .byte 7, 0, 0, 248, 3, 0, 0, 0, 248, 3, 252, 1, 248, 3, 208, 31, 240, 11, 128, 127, 192, 47, 0, 254, 129, 63, 0, 16, 208, 31, 0, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 192, 127, 144, 127, 0, 191, 0, 191, 0, 255, 65, 255, 0, 191, 0, 192, 191, 128, 255, 192, 47, 192, 47, 0, 240, 31, 228, 47, 0, 0, 252, 2, 240, 11, 252, 7, 249
    .byte 7, 244, 6, 253, 2, 0, 244, 6, 253, 2, 252, 1, 240, 31, 244, 15, 240, 47, 224, 63, 192, 191, 128, 255, 0, 255, 1, 61, 192, 127, 144, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 128, 255, 191, 254, 2, 191, 0, 254, 11, 254, 255, 127, 0, 191, 0, 192, 239, 255, 127, 192, 47, 192, 47, 0, 224, 255, 255, 47, 0, 0, 252, 2, 240, 11, 248, 255, 235
    .byte 47, 252, 255, 255, 1, 0, 252, 255, 255, 1, 252, 127, 224, 255, 255, 7, 240, 251, 255, 31, 192, 239, 255, 127, 0, 254, 255, 191, 128, 255, 255, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 64, 255, 63, 253, 2, 191, 0, 253, 11, 248, 255, 31, 0, 191, 0, 192, 111, 255, 47, 192, 47, 192, 47, 0, 192, 255, 223, 47, 0, 0, 252, 2, 240, 11, 244, 255, 211
    .byte 47, 244, 255, 127, 0, 0, 244, 255, 127, 0, 248, 127, 128, 255, 255, 1, 240, 219, 255, 11, 192, 111, 255, 47, 0, 248, 255, 47, 0, 255, 127, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 224, 15, 0, 248, 11, 248, 2, 191, 0, 228, 11, 144, 191, 2, 0, 191, 0, 192, 47, 249, 6, 192, 47, 192, 47, 0, 0, 250, 198, 47, 0, 0, 252, 2, 240, 11, 128, 191, 128
    .byte 47, 64, 254, 27, 0, 0, 64, 254, 27, 0, 208, 127, 0, 249, 43, 0, 240, 75, 190, 1, 192, 47, 249, 6, 0, 144, 255, 6, 0, 232, 27, 191, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240, 11, 0, 0, 192, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 254, 255, 79, 3, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 208, 7, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0
    .byte 0, 0, 0, 0, 244, 1, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 31, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0
    .byte 0, 0, 112, 0, 0, 6, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0
    .byte 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 208, 128, 1, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 1, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0
    .byte 0, 0, 112, 0, 0, 6, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0
    .byte 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 208, 128, 1, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 1, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 0, 0, 0, 112, 0, 0
    .byte 0, 0, 112, 0, 0, 7, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0
    .byte 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 208, 192, 1, 0, 0, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 112, 0, 0, 0, 61
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 1, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 231, 7, 64, 190, 0, 0, 13, 157, 31, 208, 249, 1, 144, 47, 208, 121, 116, 126, 248, 2, 144, 111, 0, 254, 66, 255, 2, 208, 249, 2, 224, 47, 208, 121, 253, 11, 0
    .byte 249, 6, 253, 7, 208, 191, 208, 249, 1, 228, 11, 0, 128, 191, 224, 0, 28, 254, 66, 255, 66, 190, 0, 157, 31, 190, 0, 0, 157, 31, 190, 0, 248, 11, 144, 175, 3, 228, 11, 0
    .byte 128, 191, 0, 64, 255, 129, 191, 128, 3, 40, 208, 244, 47, 0, 224, 47, 64, 231, 7, 144, 175, 3, 0, 249, 6, 248, 11, 208, 249, 1, 157, 31, 0, 249, 6, 253, 11, 0, 249, 7
    .byte 144, 111, 0, 0, 249, 6, 116, 126, 0, 0, 254, 2, 248, 11, 244, 31, 228, 11, 52, 56, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 11, 29, 208, 130, 7, 0, 13, 45, 116, 208, 66, 7, 180, 224, 209, 2, 180, 224, 6, 10, 116, 208, 129, 66, 7, 28, 0, 208, 66, 11, 104, 180, 208, 2, 112, 0, 64
    .byte 7, 29, 112, 0, 0, 7, 208, 66, 7, 45, 120, 0, 160, 208, 193, 1, 141, 66, 7, 28, 208, 130, 7, 45, 184, 129, 2, 0, 45, 184, 129, 2, 26, 45, 180, 208, 3, 45, 120, 0
    .byte 160, 209, 2, 0, 28, 160, 209, 130, 3, 40, 208, 192, 1, 0, 104, 180, 64, 11, 29, 180, 208, 3, 64, 7, 30, 26, 45, 208, 66, 7, 45, 116, 64, 7, 29, 112, 0, 64, 7, 14
    .byte 116, 208, 1, 64, 7, 29, 180, 208, 1, 128, 66, 7, 26, 45, 192, 1, 45, 120, 52, 112, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 160, 0, 10, 0, 13, 13, 160, 208, 0, 10, 40, 128, 210, 0, 52, 192, 2, 13, 40, 128, 195, 1, 0, 28, 0, 208, 0, 29, 0, 224, 208, 0, 112, 0, 128
    .byte 2, 56, 112, 0, 0, 7, 208, 0, 10, 10, 160, 0, 112, 0, 128, 2, 202, 1, 0, 28, 160, 0, 10, 13, 176, 64, 3, 0, 13, 176, 64, 3, 0, 56, 40, 128, 3, 10, 160, 0
    .byte 0, 128, 3, 0, 28, 0, 128, 131, 3, 40, 208, 192, 1, 0, 0, 224, 64, 3, 40, 40, 128, 3, 128, 2, 4, 0, 56, 208, 0, 10, 13, 160, 128, 2, 56, 112, 0, 128, 3, 29
    .byte 40, 128, 3, 128, 2, 56, 52, 128, 2, 192, 1, 0, 0, 56, 192, 1, 10, 160, 52, 160, 128, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 112, 0, 14, 0, 13, 13, 160, 208, 0, 10, 28, 128, 211, 0, 52, 128, 2, 29, 28, 64, 131, 7, 0, 28, 0, 208, 0, 28, 0, 208, 208, 0, 112, 0, 192
    .byte 1, 52, 112, 0, 0, 7, 208, 0, 10, 7, 224, 0, 224, 1, 64, 3, 135, 7, 0, 28, 112, 0, 14, 13, 160, 64, 7, 0, 13, 160, 64, 7, 0, 52, 28, 128, 3, 7, 224, 0
    .byte 0, 64, 3, 0, 28, 0, 64, 131, 3, 40, 208, 192, 1, 0, 0, 208, 64, 3, 40, 28, 128, 3, 192, 1, 0, 0, 52, 208, 0, 10, 13, 160, 192, 1, 52, 112, 0, 128, 3, 29
    .byte 28, 64, 3, 192, 1, 52, 52, 128, 2, 128, 7, 0, 0, 52, 192, 1, 7, 224, 52, 208, 192, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 240, 255, 15, 0, 13, 13, 160, 208, 0, 10, 252, 255, 211, 0, 52, 128, 2, 29, 28, 64, 7, 254, 2, 28, 0, 208, 0, 44, 224, 255, 208, 0, 112, 0, 192
    .byte 1, 116, 112, 0, 0, 7, 208, 0, 10, 255, 255, 0, 128, 191, 0, 71, 3, 254, 2, 28, 240, 255, 15, 13, 160, 64, 7, 0, 13, 160, 64, 7, 248, 63, 28, 128, 3, 255, 255, 0
    .byte 128, 255, 3, 0, 28, 128, 255, 131, 3, 40, 208, 192, 1, 0, 224, 255, 64, 3, 40, 28, 128, 3, 192, 1, 0, 248, 63, 208, 0, 10, 13, 160, 192, 1, 116, 112, 0, 64, 7, 10
    .byte 28, 64, 7, 192, 1, 116, 52, 128, 2, 0, 254, 2, 248, 63, 192, 1, 255, 255, 52, 192, 209, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 112, 0, 0, 0, 13, 13, 160, 208, 0, 10, 28, 0, 208, 0, 52, 128, 2, 29, 28, 64, 3, 64, 11, 28, 0, 208, 0, 28, 44, 208, 208, 0, 112, 0, 192
    .byte 1, 52, 112, 0, 0, 7, 208, 0, 10, 7, 0, 0, 0, 208, 2, 138, 2, 64, 11, 28, 112, 0, 0, 13, 160, 64, 7, 0, 13, 160, 64, 7, 11, 52, 28, 128, 3, 7, 0, 0
    .byte 176, 64, 3, 0, 28, 176, 64, 131, 3, 40, 208, 192, 1, 0, 44, 208, 64, 3, 40, 28, 128, 3, 192, 1, 0, 11, 52, 208, 0, 10, 13, 160, 192, 1, 52, 112, 0, 0, 253, 2
    .byte 28, 64, 3, 192, 1, 52, 52, 128, 2, 0, 64, 11, 11, 52, 192, 1, 7, 0, 52, 128, 162, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 160, 0, 1, 0, 13, 13, 160, 208, 0, 10, 40, 64, 208, 0, 52, 128, 2, 29, 40, 128, 67, 0, 10, 28, 0, 208, 0, 29, 28, 208, 208, 0, 112, 0, 128
    .byte 2, 56, 112, 0, 0, 7, 208, 0, 10, 10, 16, 0, 16, 128, 2, 205, 65, 0, 10, 28, 160, 0, 1, 13, 160, 64, 7, 0, 13, 160, 64, 7, 7, 52, 40, 128, 3, 10, 16, 0
    .byte 112, 64, 3, 0, 28, 112, 64, 67, 3, 40, 208, 192, 1, 0, 28, 208, 64, 3, 40, 40, 128, 3, 128, 2, 4, 7, 52, 208, 0, 10, 13, 160, 128, 2, 56, 112, 0, 64, 2, 0
    .byte 40, 128, 3, 128, 2, 56, 52, 128, 2, 64, 0, 10, 7, 52, 192, 1, 10, 16, 52, 64, 115, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 208, 65, 7, 0, 13, 13, 160, 208, 0, 10, 116, 208, 209, 0, 52, 128, 2, 29, 116, 208, 193, 66, 7, 28, 0, 208, 66, 11, 44, 228, 208, 0, 112, 0, 64
    .byte 7, 29, 112, 0, 0, 7, 208, 0, 10, 29, 116, 0, 176, 208, 1, 236, 192, 66, 7, 28, 208, 65, 7, 13, 160, 64, 7, 0, 13, 160, 64, 7, 11, 57, 180, 208, 3, 29, 116, 0
    .byte 176, 144, 3, 0, 28, 176, 144, 3, 11, 45, 208, 192, 1, 0, 44, 228, 64, 3, 40, 180, 208, 3, 64, 7, 29, 11, 57, 208, 0, 10, 13, 160, 64, 7, 29, 112, 0, 128, 2, 0
    .byte 116, 208, 1, 64, 7, 29, 52, 128, 2, 192, 66, 7, 11, 57, 192, 1, 29, 116, 52, 0, 59, 208, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 3, 40, 64, 190, 1, 0, 13, 13, 160, 208, 0, 10, 144, 111, 208, 0, 52, 128, 2, 29, 128, 111, 64, 254, 1, 248, 1, 208, 249, 2, 228, 139, 211, 0, 224, 7, 0
    .byte 248, 6, 112, 0, 0, 126, 208, 0, 10, 228, 27, 0, 144, 127, 0, 184, 64, 254, 1, 248, 65, 190, 1, 13, 160, 64, 7, 0, 13, 160, 64, 7, 249, 226, 144, 159, 3, 228, 27, 0
    .byte 144, 47, 14, 0, 28, 144, 47, 14, 249, 41, 192, 135, 31, 0, 228, 139, 67, 3, 40, 144, 159, 3, 0, 249, 6, 249, 226, 208, 0, 10, 13, 160, 0, 248, 6, 224, 7, 0, 255, 27
    .byte 128, 111, 0, 0, 248, 6, 52, 128, 2, 64, 254, 1, 249, 226, 192, 1, 228, 27, 240, 1, 46, 208, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 128, 1, 52
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 1, 112
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 192, 2, 56
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 254, 27
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 14, 192, 3, 176, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 56, 0, 208, 0, 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 29, 208, 7, 116, 52, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 56, 0, 208, 0, 0, 0, 64, 3, 0, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 44, 144, 6, 52, 52, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 56, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 40, 160, 10, 40, 52, 0, 0, 0, 0, 112, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 128, 3, 0, 0, 0, 0, 0, 0, 28, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 56, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 56, 112, 13, 44, 116, 126, 0, 254, 2, 253, 11, 224, 0, 28, 228, 27, 224, 0, 10, 0, 116, 126, 0, 254, 2, 144, 175, 3, 64, 231, 7, 64, 190, 65, 255, 2, 128, 191, 0, 254
    .byte 66, 3, 112, 144, 47, 0, 249, 58, 0, 208, 128, 191, 0, 64, 3, 228, 27, 128, 191, 208, 191, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 52, 52, 28, 28, 180, 208, 129, 70, 11, 112, 0, 192, 1, 13, 29, 116, 224, 0, 10, 0, 180, 208, 129, 70, 11, 180, 208, 3, 64, 11, 29, 208, 65, 7, 28, 0, 160, 208, 129, 70
    .byte 11, 7, 52, 180, 224, 65, 11, 61, 0, 208, 160, 208, 1, 64, 3, 29, 116, 160, 208, 1, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 112, 36, 28, 13, 52, 128, 2, 0, 14, 112, 0, 128, 2, 10, 10, 224, 224, 0, 10, 0, 52, 128, 2, 0, 14, 40, 128, 3, 64, 3, 40, 160, 0, 14, 28, 0, 112, 0, 0, 0
    .byte 14, 10, 40, 40, 128, 130, 2, 56, 0, 208, 112, 0, 0, 64, 3, 10, 224, 112, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 176, 40, 40, 10, 52, 128, 2, 0, 13, 112, 0, 64, 3, 7, 7, 208, 224, 0, 10, 0, 52, 128, 2, 0, 13, 28, 128, 3, 64, 3, 40, 112, 0, 13, 28, 0, 224, 1, 0, 0
    .byte 13, 13, 28, 28, 128, 195, 1, 56, 0, 208, 224, 1, 0, 64, 3, 7, 208, 224, 1, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 160, 28, 52, 10, 52, 128, 2, 254, 15, 112, 0, 0, 71, 3, 7, 208, 225, 0, 10, 0, 52, 128, 2, 254, 15, 28, 128, 3, 64, 3, 40, 112, 0, 29, 28, 0, 128, 191, 0, 254
    .byte 15, 28, 14, 252, 255, 195, 1, 56, 0, 208, 128, 191, 0, 64, 3, 7, 208, 129, 191, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 208, 13, 112, 7, 52, 128, 194, 2, 13, 112, 0, 0, 138, 2, 7, 208, 224, 0, 10, 0, 52, 128, 194, 2, 13, 28, 128, 3, 64, 3, 40, 112, 0, 13, 28, 0, 0, 208, 194, 2
    .byte 13, 40, 11, 28, 0, 192, 1, 56, 0, 208, 0, 208, 2, 64, 3, 7, 208, 0, 208, 2, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 208, 10, 176, 3, 52, 128, 194, 1, 13, 112, 0, 0, 205, 1, 10, 224, 208, 0, 10, 0, 52, 128, 194, 1, 13, 40, 128, 3, 64, 3, 40, 160, 0, 14, 28, 0, 16, 128, 194, 1
    .byte 13, 116, 3, 40, 64, 128, 2, 56, 0, 208, 16, 128, 2, 64, 3, 10, 224, 16, 128, 2, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 192, 7, 224, 2, 52, 128, 194, 66, 14, 112, 0, 0, 236, 0, 29, 116, 192, 66, 11, 0, 52, 128, 194, 66, 14, 180, 208, 3, 64, 3, 40, 208, 65, 7, 28, 0, 176, 208, 193, 66
    .byte 14, 240, 2, 116, 208, 65, 11, 61, 0, 208, 176, 208, 1, 64, 3, 29, 116, 176, 208, 1, 7, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 128, 7, 208, 2, 52, 128, 66, 190, 56, 224, 7, 0, 184, 0, 224, 27, 64, 126, 10, 0, 52, 128, 66, 190, 56, 144, 159, 3, 64, 3, 40, 0, 190, 1, 248, 1, 144, 127, 64, 190
    .byte 56, 224, 1, 144, 111, 0, 249, 57, 0, 208, 144, 127, 0, 0, 31, 224, 27, 144, 127, 0, 126, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 0, 0, 0, 13, 0, 128, 3, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 208, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 125, 208, 7, 0, 128, 255, 255, 211, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 0, 0, 0, 13, 0, 128, 3, 0, 6, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 128, 1, 24
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 52, 208, 0, 0, 6, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0
    .byte 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 7, 112, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 24, 0, 208, 0
    .byte 6, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 0, 0, 0, 13, 0, 128, 3, 0, 6, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 128, 1, 24
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 0, 208, 0, 0, 6, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 112, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 24, 0, 0, 0
    .byte 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 0, 0, 0, 13, 0, 128, 3, 0, 7, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 192, 1, 28
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 0, 208, 0, 0, 7, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 112, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 112, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 112, 0, 0, 0, 0, 0, 28, 0, 0, 0
    .byte 7, 0, 0, 0, 0, 0, 61, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 64, 190, 1, 13, 144, 175, 3, 208, 191, 208, 249, 1, 228, 11, 0, 208, 249, 2, 228, 27, 52, 192, 2, 13, 228, 11, 208, 121, 0, 116, 190, 128, 3, 40, 244, 111, 255
    .byte 66, 190, 1, 157, 31, 0, 128, 3, 40, 116, 126, 208, 191, 52, 208, 0, 208, 191, 116, 126, 0, 249, 2, 0, 64, 190, 1, 249, 6, 116, 126, 248, 2, 157, 47, 128, 3, 40, 253, 11
    .byte 249, 2, 116, 30, 0, 13, 248, 11, 0, 144, 111, 208, 127, 253, 7, 0, 0, 128, 3, 208, 249, 1, 228, 11, 208, 249, 1, 0, 224, 47, 253, 11, 254, 2, 116, 94, 255, 2, 208, 208
    .byte 191, 0, 224, 47, 0, 249, 7, 248, 11, 208, 64, 231, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 208, 65, 7, 13, 180, 208, 3, 0, 7, 208, 66, 7, 45, 120, 0, 208, 66, 11, 29, 116, 112, 208, 3, 13, 45, 120, 208, 2, 0, 180, 208, 130, 3, 40, 192, 1, 28
    .byte 208, 65, 7, 45, 116, 0, 128, 3, 40, 180, 208, 1, 7, 52, 208, 0, 0, 7, 180, 208, 65, 11, 30, 0, 208, 129, 71, 7, 29, 180, 224, 6, 10, 45, 180, 128, 3, 40, 112, 64
    .byte 11, 30, 180, 0, 0, 13, 10, 29, 0, 116, 208, 1, 7, 112, 0, 0, 0, 128, 3, 208, 66, 7, 45, 120, 208, 66, 7, 0, 40, 116, 112, 128, 70, 11, 180, 0, 28, 0, 208, 0
    .byte 7, 0, 104, 180, 64, 7, 14, 26, 45, 208, 64, 11, 29, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 244, 255, 63, 160, 0, 14, 13, 40, 128, 3, 0, 7, 208, 0, 10, 10, 160, 0, 208, 0, 29, 10, 224, 160, 144, 7, 10, 10, 160, 208, 0, 0, 52, 64, 135, 3, 40, 192, 1, 28
    .byte 160, 0, 14, 13, 160, 0, 128, 3, 40, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 130, 2, 40, 0, 160, 0, 129, 2, 56, 52, 192, 2, 13, 13, 208, 129, 3, 40, 112, 128
    .byte 2, 40, 52, 0, 0, 13, 7, 0, 0, 40, 128, 3, 7, 112, 0, 0, 0, 128, 3, 208, 0, 10, 10, 160, 208, 0, 10, 0, 28, 0, 112, 0, 0, 14, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 0, 224, 128, 3, 29, 0, 56, 208, 64, 3, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 112, 0, 13, 13, 28, 128, 3, 0, 7, 208, 0, 10, 7, 224, 0, 208, 0, 28, 7, 208, 208, 96, 10, 7, 7, 224, 208, 0, 0, 52, 0, 135, 3, 40, 192, 1, 28
    .byte 112, 0, 13, 13, 160, 0, 128, 3, 40, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 194, 1, 56, 0, 112, 0, 192, 1, 52, 52, 128, 2, 29, 13, 192, 129, 3, 40, 112, 192
    .byte 1, 56, 52, 0, 0, 13, 30, 0, 0, 28, 64, 3, 7, 112, 0, 0, 0, 128, 3, 208, 0, 10, 7, 224, 208, 0, 10, 0, 120, 0, 112, 0, 0, 13, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 0, 208, 128, 3, 29, 0, 52, 208, 64, 3, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 112, 0, 29, 13, 28, 128, 3, 0, 7, 208, 0, 10, 255, 255, 0, 208, 0, 44, 7, 208, 209, 48, 77, 3, 255, 255, 208, 0, 0, 52, 0, 139, 3, 40, 192, 1, 28
    .byte 112, 0, 29, 13, 160, 0, 128, 3, 40, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 194, 255, 63, 0, 112, 0, 192, 1, 116, 52, 128, 2, 29, 13, 192, 130, 3, 40, 112, 192
    .byte 255, 63, 52, 0, 0, 13, 248, 11, 0, 28, 64, 7, 7, 112, 0, 0, 0, 128, 3, 208, 0, 10, 255, 255, 208, 0, 10, 0, 224, 47, 112, 0, 254, 15, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 224, 255, 64, 7, 10, 248, 63, 208, 64, 3, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 112, 0, 13, 13, 28, 128, 3, 0, 7, 208, 0, 10, 7, 0, 0, 208, 0, 28, 7, 208, 192, 53, 92, 2, 7, 0, 208, 0, 0, 52, 0, 135, 3, 40, 192, 1, 28
    .byte 112, 0, 13, 13, 160, 0, 128, 3, 40, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 194, 1, 0, 0, 112, 0, 192, 1, 52, 52, 128, 2, 29, 13, 192, 129, 3, 40, 112, 192
    .byte 1, 0, 52, 0, 0, 13, 0, 45, 0, 28, 64, 3, 7, 112, 0, 0, 0, 128, 3, 208, 0, 10, 7, 0, 208, 0, 10, 0, 0, 180, 112, 192, 2, 13, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 44, 208, 0, 253, 2, 11, 52, 208, 64, 3, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 160, 0, 14, 13, 40, 128, 3, 0, 7, 208, 0, 10, 10, 16, 0, 208, 0, 29, 10, 224, 128, 42, 168, 1, 10, 16, 208, 0, 0, 52, 64, 71, 3, 40, 192, 1, 28
    .byte 160, 0, 14, 13, 160, 0, 64, 3, 40, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 130, 2, 4, 0, 160, 0, 129, 2, 56, 52, 128, 2, 29, 13, 208, 65, 3, 40, 112, 128
    .byte 2, 4, 52, 0, 0, 13, 1, 40, 0, 40, 128, 3, 7, 112, 0, 0, 0, 128, 3, 208, 0, 10, 10, 16, 208, 0, 10, 0, 4, 160, 112, 192, 1, 13, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 28, 208, 64, 2, 0, 7, 52, 208, 64, 3, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 208, 65, 7, 13, 180, 208, 3, 0, 7, 208, 0, 10, 29, 116, 0, 208, 66, 11, 29, 116, 64, 31, 244, 1, 29, 116, 208, 0, 0, 180, 208, 2, 11, 45, 192, 1, 28
    .byte 208, 65, 7, 13, 160, 0, 0, 11, 45, 52, 128, 2, 7, 52, 208, 0, 0, 7, 52, 128, 66, 7, 29, 0, 208, 65, 71, 7, 29, 52, 128, 2, 29, 45, 180, 0, 11, 45, 112, 64
    .byte 7, 29, 52, 0, 0, 13, 11, 29, 0, 116, 208, 1, 7, 112, 64, 7, 0, 128, 3, 208, 0, 10, 29, 116, 208, 0, 10, 0, 44, 116, 112, 192, 66, 14, 52, 0, 28, 0, 208, 0
    .byte 7, 0, 44, 228, 128, 2, 0, 11, 57, 208, 64, 3, 40, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 116, 0, 52, 0, 190, 1, 124, 144, 159, 3, 0, 126, 208, 0, 10, 228, 27, 0, 208, 249, 2, 224, 27, 0, 15, 240, 0, 228, 27, 208, 0, 0, 116, 190, 0, 249, 41, 128, 31, 248
    .byte 1, 190, 1, 13, 160, 0, 0, 249, 41, 52, 128, 2, 126, 52, 192, 7, 0, 126, 52, 128, 2, 249, 6, 0, 64, 190, 1, 248, 6, 52, 128, 2, 29, 157, 47, 0, 249, 41, 224, 7
    .byte 249, 6, 52, 0, 0, 13, 249, 7, 0, 128, 111, 0, 7, 112, 64, 7, 0, 128, 3, 208, 0, 10, 228, 27, 208, 0, 10, 0, 228, 31, 224, 71, 190, 56, 52, 0, 248, 1, 208, 0
    .byte 126, 0, 228, 139, 3, 255, 27, 249, 226, 208, 64, 3, 40, 116, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 128, 1, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 208, 1, 112, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 192, 2, 56, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 64, 254, 27, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 254, 255, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 244, 1, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 128, 255, 255, 211, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 6, 52, 0, 64, 3, 0, 0, 0, 0, 96, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 0, 0, 28, 0, 128, 1, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 6, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 6, 52, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 96, 0, 0, 0, 0, 0, 0, 0, 28, 0, 128, 1, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 6, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 0, 0, 7, 52, 0, 0, 0, 0, 0, 0, 0, 112, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 112, 0, 0, 0, 0, 0, 0, 0, 28, 0, 192, 1, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 128, 3, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 64, 3, 0, 0, 0, 0, 7, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 64, 190, 1, 0, 157, 7, 249, 2, 116, 190, 0, 249, 6, 116, 94, 255, 2, 208, 191, 116, 126, 64, 3, 248, 11, 0, 0, 253, 11, 248, 11, 52, 208, 1, 249, 2, 0, 224
    .byte 47, 0, 64, 231, 11, 116, 126, 0, 249, 6, 253, 11, 228, 27, 0, 64, 190, 65, 255, 1, 244, 47, 157, 31, 64, 190, 0, 0, 224, 47, 144, 111, 208, 121, 144, 47, 0, 249, 2, 116
    .byte 126, 0, 0, 0, 128, 3, 208, 249, 1, 228, 11, 128, 191, 0, 249, 2, 0, 116, 126, 128, 3, 40, 208, 249, 225, 11, 116, 190, 0, 228, 11, 208, 121, 248, 11, 0, 224, 47, 128, 191
    .byte 128, 3, 112, 0, 13, 176, 64, 67, 231, 7, 224, 47, 208, 191, 0, 116, 126, 0, 254, 2, 116, 190, 64, 231, 11, 64, 190, 0, 157, 31, 64, 190, 0, 228, 235, 208, 2, 0, 0, 0
    .byte 0, 14, 208, 65, 7, 0, 45, 64, 11, 30, 180, 208, 66, 7, 29, 180, 0, 28, 0, 0, 7, 180, 208, 65, 3, 10, 29, 0, 0, 112, 0, 26, 45, 52, 116, 64, 11, 30, 0, 104
    .byte 180, 0, 64, 11, 45, 180, 208, 65, 7, 29, 112, 0, 29, 116, 0, 208, 65, 7, 28, 0, 192, 1, 45, 116, 208, 130, 7, 0, 40, 116, 116, 224, 209, 2, 180, 224, 65, 11, 30, 180
    .byte 208, 1, 0, 0, 128, 3, 208, 66, 7, 45, 120, 160, 208, 65, 11, 30, 0, 180, 208, 129, 3, 40, 208, 130, 27, 40, 180, 208, 2, 45, 120, 208, 2, 10, 29, 0, 40, 116, 160, 209
    .byte 2, 7, 52, 0, 28, 244, 64, 67, 11, 29, 104, 180, 0, 7, 0, 180, 208, 129, 70, 11, 180, 208, 66, 11, 45, 208, 130, 7, 45, 116, 208, 130, 7, 45, 244, 208, 2, 0, 0, 0
    .byte 0, 14, 160, 0, 14, 0, 13, 128, 2, 40, 52, 64, 135, 2, 56, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 7, 0, 0, 0, 112, 0, 0, 56, 52, 29, 128, 2, 40, 0, 0
    .byte 224, 0, 64, 3, 116, 52, 128, 130, 2, 56, 112, 0, 10, 224, 0, 160, 0, 14, 28, 0, 192, 1, 13, 160, 160, 0, 10, 0, 28, 0, 40, 64, 208, 0, 40, 128, 130, 2, 40, 52
    .byte 128, 2, 0, 0, 128, 3, 208, 0, 10, 10, 160, 112, 0, 128, 2, 40, 0, 52, 128, 130, 3, 40, 208, 0, 11, 52, 52, 64, 7, 10, 160, 208, 0, 7, 0, 0, 28, 0, 0, 128
    .byte 3, 10, 40, 0, 40, 228, 129, 66, 3, 40, 0, 224, 0, 7, 0, 52, 128, 2, 0, 14, 52, 64, 71, 3, 116, 160, 0, 10, 13, 160, 160, 0, 10, 10, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 112, 0, 13, 0, 13, 192, 1, 56, 52, 0, 199, 1, 52, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 30, 0, 0, 0, 112, 0, 0, 52, 116, 11, 192, 1, 56, 0, 0
    .byte 208, 0, 64, 3, 112, 52, 128, 194, 1, 52, 112, 0, 7, 208, 0, 112, 0, 13, 28, 0, 192, 1, 13, 160, 112, 0, 14, 0, 120, 0, 28, 0, 208, 0, 28, 128, 195, 1, 56, 52
    .byte 128, 2, 0, 0, 128, 3, 208, 0, 10, 7, 224, 224, 1, 192, 1, 56, 0, 52, 128, 130, 3, 40, 208, 0, 10, 116, 52, 0, 7, 7, 224, 208, 0, 30, 0, 0, 120, 0, 0, 64
    .byte 3, 13, 28, 0, 52, 152, 194, 65, 3, 40, 0, 208, 0, 7, 0, 52, 128, 2, 0, 13, 52, 0, 71, 3, 112, 112, 0, 14, 13, 160, 112, 0, 14, 7, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 112, 0, 29, 0, 13, 192, 255, 63, 52, 0, 203, 1, 116, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 248, 11, 0, 0, 112, 0, 248, 63, 244, 14, 192, 255, 63, 0, 224
    .byte 255, 0, 64, 3, 176, 52, 128, 194, 1, 116, 112, 0, 7, 208, 1, 112, 0, 29, 28, 0, 192, 1, 13, 160, 240, 255, 15, 0, 224, 47, 28, 0, 208, 0, 252, 255, 195, 255, 63, 52
    .byte 128, 2, 0, 0, 128, 3, 208, 0, 10, 255, 255, 128, 191, 192, 255, 63, 0, 52, 128, 130, 3, 40, 208, 0, 10, 116, 52, 0, 11, 255, 255, 208, 0, 248, 11, 0, 224, 47, 128, 255
    .byte 3, 28, 13, 0, 52, 76, 211, 64, 3, 40, 224, 255, 0, 7, 0, 52, 128, 2, 254, 15, 52, 0, 75, 3, 176, 240, 255, 15, 13, 160, 240, 255, 15, 7, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 112, 0, 13, 0, 13, 192, 1, 0, 52, 0, 199, 1, 52, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 0, 45, 0, 0, 112, 0, 11, 52, 116, 44, 192, 1, 0, 0, 44
    .byte 208, 0, 64, 3, 112, 52, 128, 194, 1, 52, 112, 0, 7, 208, 0, 112, 0, 13, 28, 0, 192, 1, 13, 160, 112, 0, 0, 0, 0, 180, 28, 0, 208, 0, 28, 0, 192, 1, 0, 52
    .byte 128, 2, 0, 0, 128, 3, 208, 0, 10, 7, 0, 0, 208, 194, 1, 0, 0, 52, 128, 130, 3, 40, 208, 0, 10, 116, 52, 0, 7, 7, 0, 208, 0, 0, 45, 0, 0, 180, 176, 64
    .byte 3, 40, 10, 0, 112, 13, 151, 64, 3, 40, 44, 208, 0, 7, 0, 52, 128, 194, 2, 13, 52, 0, 71, 3, 112, 112, 0, 0, 13, 160, 112, 0, 0, 7, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 160, 0, 14, 0, 13, 128, 2, 4, 52, 64, 135, 2, 56, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 1, 40, 0, 0, 112, 0, 7, 52, 52, 116, 128, 2, 4, 0, 28
    .byte 208, 0, 64, 3, 116, 52, 128, 130, 2, 56, 112, 0, 10, 224, 0, 160, 0, 14, 28, 0, 192, 1, 13, 160, 160, 0, 1, 0, 4, 160, 40, 64, 208, 0, 40, 64, 128, 2, 4, 52
    .byte 128, 2, 0, 0, 128, 3, 208, 0, 10, 10, 16, 16, 128, 130, 2, 4, 0, 52, 128, 66, 3, 40, 208, 0, 10, 116, 52, 64, 7, 10, 16, 208, 0, 1, 40, 0, 4, 160, 112, 64
    .byte 3, 52, 7, 0, 160, 10, 106, 64, 3, 40, 28, 208, 0, 7, 0, 52, 128, 194, 1, 13, 52, 64, 71, 3, 116, 160, 0, 1, 13, 160, 160, 0, 1, 10, 224, 0, 0, 0, 0, 0
    .byte 0, 14, 208, 65, 7, 0, 13, 64, 7, 29, 180, 208, 66, 7, 29, 52, 0, 28, 0, 0, 7, 52, 128, 66, 3, 11, 29, 29, 0, 112, 0, 11, 57, 52, 224, 65, 7, 29, 0, 44
    .byte 228, 0, 64, 11, 45, 52, 128, 66, 7, 29, 112, 0, 29, 116, 0, 208, 65, 7, 28, 0, 192, 1, 13, 160, 208, 65, 7, 0, 44, 116, 116, 208, 209, 0, 116, 208, 65, 7, 29, 52
    .byte 128, 66, 7, 0, 128, 3, 208, 0, 10, 29, 116, 176, 208, 65, 7, 29, 0, 52, 128, 2, 11, 45, 208, 0, 10, 116, 180, 208, 2, 29, 116, 208, 0, 11, 29, 0, 44, 116, 176, 144
    .byte 3, 176, 3, 0, 208, 7, 125, 64, 3, 40, 44, 228, 0, 7, 0, 52, 128, 194, 66, 14, 180, 208, 66, 11, 45, 208, 65, 7, 13, 160, 208, 65, 7, 45, 244, 208, 2, 0, 0, 0
    .byte 0, 14, 0, 190, 1, 0, 13, 0, 249, 6, 116, 190, 0, 248, 6, 52, 0, 248, 1, 0, 126, 52, 128, 66, 3, 249, 7, 45, 0, 224, 7, 249, 226, 52, 192, 2, 249, 6, 0, 228
    .byte 139, 3, 64, 231, 11, 52, 128, 2, 248, 6, 224, 7, 224, 27, 0, 0, 190, 1, 28, 0, 128, 31, 13, 160, 64, 190, 1, 0, 228, 31, 144, 111, 208, 0, 144, 111, 0, 249, 6, 52
    .byte 128, 66, 7, 0, 128, 3, 208, 0, 10, 228, 27, 144, 127, 0, 249, 6, 0, 52, 128, 2, 249, 41, 208, 0, 10, 116, 116, 190, 0, 228, 27, 208, 0, 249, 7, 0, 228, 31, 144, 47
    .byte 14, 224, 2, 0, 192, 3, 60, 64, 3, 40, 228, 139, 3, 126, 0, 52, 128, 66, 190, 56, 116, 190, 64, 231, 11, 64, 190, 1, 13, 160, 64, 190, 1, 228, 231, 208, 2, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 208, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 208, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 160, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 52, 0, 64, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
DIGITS:
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 224, 31
    .byte 0, 190, 1, 0, 125, 0, 64, 190, 1, 64, 190, 1, 0, 224, 2, 192, 255, 11, 0, 180, 0, 240, 255, 15, 64, 190, 1, 64, 190, 1, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0
    .byte 0, 10, 0, 0, 0, 0, 40, 0, 192, 130, 7, 128, 119, 0, 208, 129, 3, 208, 129, 7, 0, 180, 2, 192, 1, 0, 0, 29, 0, 112, 0, 14, 208, 65, 7, 208, 65, 7, 0, 0
    .byte 0, 208, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 40, 0, 224, 0, 10, 224, 113, 0, 160, 0, 7, 64, 0, 11, 0, 168, 2, 192, 0, 0, 64, 7, 0, 112, 0, 11
    .byte 160, 0, 10, 160, 0, 10, 0, 0, 0, 208, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 40, 0, 160, 0, 13, 96, 112, 0, 0, 0, 11, 0, 0, 7, 0, 141, 2, 192
    .byte 0, 0, 128, 2, 0, 0, 64, 3, 160, 0, 10, 176, 0, 13, 64, 190, 0, 208, 249, 1, 0, 254, 1, 64, 111, 10, 0, 190, 1, 224, 255, 31, 112, 0, 13, 0, 112, 0, 0, 0
    .byte 7, 0, 128, 2, 0, 135, 2, 208, 0, 0, 208, 0, 0, 0, 192, 2, 192, 65, 7, 160, 0, 14, 208, 129, 2, 208, 66, 7, 128, 70, 7, 208, 66, 11, 192, 66, 3, 0, 40, 0
    .byte 112, 56, 29, 0, 112, 0, 0, 64, 3, 0, 190, 0, 128, 131, 2, 208, 189, 1, 160, 254, 1, 0, 208, 1, 64, 255, 1, 208, 65, 14, 0, 64, 3, 208, 0, 14, 208, 0, 1, 160
    .byte 0, 11, 208, 0, 10, 0, 40, 0, 112, 56, 29, 0, 112, 0, 0, 208, 1, 0, 128, 3, 192, 129, 2, 208, 65, 7, 224, 65, 11, 0, 160, 0, 208, 65, 7, 64, 126, 10, 0, 64
    .byte 3, 208, 0, 13, 208, 0, 0, 176, 0, 10, 160, 0, 13, 0, 40, 0, 112, 0, 13, 0, 112, 0, 0, 116, 0, 0, 0, 11, 160, 128, 2, 0, 0, 14, 176, 0, 14, 0, 116, 0
    .byte 176, 0, 13, 0, 64, 7, 128, 255, 3, 208, 0, 13, 224, 0, 0, 112, 0, 10, 240, 255, 15, 0, 40, 0, 160, 0, 13, 0, 112, 0, 0, 29, 0, 0, 0, 10, 52, 128, 2, 0
    .byte 0, 13, 160, 0, 13, 0, 56, 0, 112, 0, 29, 0, 128, 3, 224, 65, 3, 208, 0, 13, 208, 0, 0, 176, 0, 10, 160, 0, 0, 0, 40, 0, 224, 0, 10, 0, 112, 0, 128, 7
    .byte 0, 16, 0, 11, 244, 255, 47, 64, 0, 14, 160, 0, 14, 0, 44, 0, 176, 0, 13, 0, 208, 1, 160, 64, 3, 208, 0, 14, 208, 0, 1, 160, 0, 11, 144, 0, 0, 0, 40, 0
    .byte 192, 66, 7, 0, 112, 0, 224, 1, 0, 176, 129, 3, 0, 128, 2, 208, 65, 7, 192, 65, 7, 0, 13, 0, 208, 65, 11, 0, 180, 0, 224, 80, 3, 208, 66, 7, 128, 70, 11, 208
    .byte 66, 11, 192, 66, 6, 0, 40, 0, 0, 190, 1, 224, 255, 31, 224, 255, 15, 128, 191, 0, 0, 128, 2, 64, 190, 1, 0, 190, 1, 0, 11, 0, 64, 190, 1, 0, 29, 0, 128, 47
    .byte 30, 208, 249, 1, 0, 254, 1, 64, 111, 10, 0, 254, 2, 224, 255, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
PANICKED: .quad 0
WHYNOW: .quad 0
NUMBERS: .fill 6, 8, 0
.balign 8
.balign 16
IDT:    .fill VECTORS * 16, 1, 0
GDTS:   .fill CORES * 64, 1, 0
TSSES:  .fill CORES * 128, 1, 0
MAP:    .fill 0xc000, 1, 0
MAPEND:
    .fill 0x4000, 1, 0
STACKEND:
    .quad 0
.balign 4096
PLAINTABLES: .fill 6 * 4096, 1, 0
DATAEND:
.set STACKS, DATAEND - top                  # 4 pages for each core, the first of which is not there
.set KAT, STACKS + CORES * 4 * 4096
.set TAT, KAT + KPAGES * 4096
.set REGIONS, (TAT + TPAGES * 4096) / 4096
