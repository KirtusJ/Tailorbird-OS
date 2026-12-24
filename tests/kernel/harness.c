// The kernel as ordinary functions on Linux. The doors, which the gate would be behind, lead to a pretended memory and to counters.
// usage: see model.py, which builds this together with the object file of the kernel
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include "kernel.h"
enum { K = 1 << 19, T = 1 << 21, SCRATCH = 77824 };
uint64_t *k, *t; uint8_t *m; uint64_t mbytes;
uint64_t shots[4096], nshots, said_n, left_how = ~0ull, outside, chance_state = 88172645463325252ull, ports[65536], tells;
char said_text[1 << 20];
static uint64_t CANARY d_zero(uint64_t f) { uint64_t r = zero_frame((uint64_t *)m, mbytes / 8, f); outside += !r; return r; }
static uint64_t CANARY d_bring(uint64_t from, uint64_t at, uint64_t n) { uint64_t r = bring_bytes(m, mbytes, (uint8_t *)(k + SCRATCH), from, at, n); outside += !r; return r; }
static uint64_t CANARY d_send(uint64_t to, uint64_t at, uint64_t n) { uint64_t r = send_bytes(m, mbytes, (uint8_t *)(k + SCRATCH), to, at, n); outside += !r; return r; }
static uint64_t CANARY d_carry(uint64_t from, uint64_t to, uint64_t n) { uint64_t r = carry_bytes(m, mbytes, from, to, n); outside += !r; return r; }
static uint64_t CANARY d_shoot(uint64_t core) { shots[nshots++ & 4095] = core; return 0; }
static uint64_t CANARY d_chance(void) { uint64_t x = chance_state; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return chance_state = x; }
static uint64_t CANARY d_say(uint64_t at, uint64_t n) { for (uint64_t i = 0; i < n && i < 4096; i++) if (said_n < sizeof said_text) said_text[said_n++] = ((char *)(k + SCRATCH))[at + i]; return 0; }
static uint64_t CANARY d_ask(uint64_t port, uint64_t size) { return ports[port & 65535] + size; }
static uint64_t CANARY d_tell(uint64_t port, uint64_t size, uint64_t x) { ports[port & 65535] = x; tells++; return 0; }
static uint64_t CANARY d_leave(uint64_t how) { left_how = how; return 0; }
void *const doors[] = { d_zero, d_bring, d_send, d_carry, d_shoot, d_chance, d_say, d_ask, d_tell, d_leave };
static void *fenced(uint64_t n) { void *p = mmap(0, n + 8192, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0); mprotect((char *)p + 4096, n, PROT_READ | PROT_WRITE); return (char *)p + 4096; }
void end_test(void) { if (k) { munmap(k, K * 8); munmap(t, T * 8); munmap(m, mbytes); } said_n = outside = tells = 0; memset(ports, 0, sizeof ports); }
void begin_test(uint64_t bytes) { k = fenced(K * 8); t = fenced(T * 8); m = fenced(bytes); mbytes = bytes; }
uint64_t do_boot(void) { return boot(k, t, doors); }
uint64_t do_begins(void) { return begins(k, t, doors); }
uint64_t do_event(uint64_t core, uint64_t what, uint64_t now) { nshots = 0; return event(k, t, doors, core, what, now); }
// The physical address and the bits of place a in the memory whose first table is `top`, as a processor would find it. 0: nothing is there.
// Written from the manual, not from the kernel
uint64_t look(uint64_t top, uint64_t a) {
  uint64_t base = k[25], at = top;
  for (int s = 39; s >= 12; s -= 9) {
    if (at < base || at >= base + T * 8) return 2;                     // a table outside of the tables
    uint64_t e = t[(at - base) / 8 + (a >> s & 511)];
    if (!(e & 1)) return 0;
    if (s == 12) return e;
    if (e & 0x80) return s == 21 ? (e & ~0x1fe000ull) | (a & 0x1ff000) : 2;
    at = e & 0xffffffffff000ull;
  }
  return 2;
}
// All pages below 2^47 of one table, as pairs: place, entry. How many
uint64_t pages(uint64_t top, uint64_t *out, uint64_t max) {
  uint64_t base = k[25], n = 0;
  uint64_t *a = t + (top - base) / 8;
  for (uint64_t i = 0; i < 256; i++) if (a[i] & 1) { uint64_t *b = t + ((a[i] & 0xffffffffff000ull) - base) / 8;
    for (uint64_t j = 0; j < 512; j++) if (j != 14 && b[j] & 1) {   // 14: what all share, looked at by the model
      uint64_t *c = t + ((b[j] & 0xffffffffff000ull) - base) / 8;
      for (uint64_t l = 0; l < 512; l++) if (c[l] & 1) { uint64_t *d = t + ((c[l] & 0xffffffffff000ull) - base) / 8;
        for (uint64_t o = 0; o < 512; o++) if (d[o] & 1) { if (n < max) { out[2 * n] = i << 39 | j << 30 | l << 21 | o << 12; out[2 * n + 1] = d[o]; } n++; } } } }
  return n;
}
// Which tables lead from here, counted. used: one byte for each of 4096
void tables(uint64_t top, uint8_t *used) {
  uint64_t base = k[25], x = (top - base) >> 12; used[x]++;
  uint64_t *a = t + x * 512;
  for (uint64_t i = 0; i < 256; i++) if (a[i] & 1) { x = ((a[i] & 0xffffffffff000ull) - base) >> 12; used[x]++; uint64_t *b = t + x * 512;
    for (uint64_t j = 0; j < 512; j++) if (j != 14 && b[j] & 1) {   // 14: what all share, looked at by the model
      x = ((b[j] & 0xffffffffff000ull) - base) >> 12; used[x]++; uint64_t *c = t + x * 512;
      for (uint64_t l = 0; l < 512; l++) if (c[l] & 1) { x = ((c[l] & 0xffffffffff000ull) - base) >> 12; used[x]++; } } }
}
