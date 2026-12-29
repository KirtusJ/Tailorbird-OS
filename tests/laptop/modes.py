#!/usr/bin/env python3
"""Exercise the actual picture routine with simulated GOP and CPU responses.

Run python3 tests/laptop/modes.py on Linux x86-64 with GCC. The test only
assembles picture, substitutes both CPUID responses and provides in-memory
UEFI callbacks. Run display.py separately to exercise the shipping assembler
and actual virtual firmware.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PROLOGUE = """
.intel_syntax noprefix
.text
.global choose
choose:
    push r12
    mov r12, rdi
    call picture
    pop r12
    ret
"""
CPU = """
    cmp eax, 1
    jne .Lvendor
    mov ecx, [rip + hypervisor]
    jmp .Ldone
.Lvendor:
    cmp eax, 0x40000000
    jne .Lbad
    mov ebx, [rip + vendor]
    mov ecx, [rip + vendor + 4]
    mov edx, [rip + vendor + 8]
    jmp .Ldone
.Lbad:
    ud2
.Ldone:
"""
FIXTURE = r"""
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>

typedef uint32_t u32;
typedef uint64_t u64;
typedef struct { u32 version, width, height, format, masks[4], pitch; } Info;
typedef struct { u32 count, current; Info *info; u64 size, base, bytes; } Mode;
typedef struct { void *query, *set, *blit; Mode *mode; } Screen;
extern void choose(Screen *);
u64 INFO[4];
u32 hypervisor;
char vendor[12];
static unsigned requests, attempts, fail, refuse, unavailable;
static Mode next;
static Info options[] = {
    {.width=800, .height=600, .pitch=800},
    {.width=1366, .height=768, .pitch=1366},
    {.width=1360, .height=768, .pitch=1360},
    {.width=1920, .height=1080, .pitch=1920},
    {.width=1360, .height=768, .pitch=1359},
    {.width=1359, .height=768, .pitch=1360},
    {.width=1280, .height=800, .pitch=1280},
    {.width=1280, .height=720, .pitch=1344, .format=1},
    {.width=1360, .height=768, .pitch=1408, .format=3},
    {.width=2560, .height=1440, .pitch=2560}
};
static u64 __attribute__((ms_abi)) query(Screen *s, u32 i, u64 *size, Info **out) {
    assert(i < s->mode->count);
    requests++;
    if (unavailable || i == fail) return 1;
    *size = sizeof(Info);
    *out = &options[i];
    return 0;
}
static u64 __attribute__((ms_abi)) set(Screen *s, u32 i) {
    attempts++;
    assert(i < s->mode->count);
    if (refuse) return 1;
    next = *s->mode;
    next.base += 0x100000;
    next.bytes += 0x10000;
    s->mode = &next;
    s->mode->current = i;
    s->mode->info = &options[i];
    return 0;
}
static unsigned cases;
static void check(Info start, int index) {
    Mode mode = {sizeof(options)/sizeof(Info), 0, &start, sizeof(Info), 0x12340000, 0x567800};
    Screen screen = {query, set, 0, &mode};
    requests = attempts = 0;
    memset(INFO, 0, sizeof(INFO));
    choose(&screen);
    assert(requests == (index < 0 && !unavailable ? 0 : mode.count));
    assert(attempts == (index >= 0));
    Info *expected = index < 0 || refuse ? &start : &options[index];
    assert(screen.mode->info == expected);
    assert(INFO[0] == screen.mode->base && INFO[3] == screen.mode->bytes);
    assert(INFO[1] == ((u64)expected->height << 32 | expected->width));
    assert(INFO[2] == ((u64)expected->format << 32 | expected->pitch));
    cases++;
}
int main(void) {
    fail = UINT32_MAX;
    memcpy(vendor, "TCGTCGTCGTCG", 12);
    check(options[1], -1); /* no hypervisor */
    hypervisor = 0x80000000U;
    for (int i = 0; i < 12; i++) {
        vendor[i] ^= 1;
        check(options[1], -1);
        vendor[i] ^= 1;
    }
    check(options[2], -1);
    check(options[9], -1);
    Info panel = options[1];
    panel.pitch = 1408;
    check(panel, -1);
    panel.pitch = 1366;
    panel.height = 800;
    check(panel, -1);
    check(options[0], 3); /* existing small-mode fallback */
    check(options[1], 2);
    fail = 2; /* skip the best aligned candidate */
    check(options[1], 7);
    fail = UINT32_MAX;
    refuse = 1;
    check(options[1], 2); /* firmware refused the request, hand back actual mode */
    refuse = 0;
    unavailable = 1;
    check(options[1], -1); /* no valid mode was returned */
    printf("PASS %u simulated GOP and CPU cases\n", cases);
}
"""


def main():
    gate = (ROOT / 'gate/gate.s').read_text()
    routine = gate[gate.index('\npicture:'):gate.index('\n# ---- The machine is ours')]
    if routine.count('    cpuid') != 2:
        raise RuntimeError('Update CPU fixture for the current picture routine')
    for suffix in ('first', 'second'):
        routine = routine.replace('    cpuid', CPU.replace('.L', '.L' + suffix), 1)
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / 'picture.s').write_text(PROLOGUE + routine + '\n.section .note.GNU-stack,"",@progbits\n')
        (path / 'fixture.c').write_text(FIXTURE)
        subprocess.run(['gcc', '-O2', '-Wall', '-Werror', 'fixture.c', 'picture.s', '-o', 'modes'],
                       cwd=path, check=True)
        subprocess.run([str(path / 'modes')], cwd=path, check=True)


if __name__ == '__main__':
    main()
