/* Runs in the machine with the simulated radios of Linux (mac80211_hwsim): takes every frame they send out of the kernel, gives it to the judge outside
   over a virtio port, and puts the judge's frames into the radios that listen on their channel. As wmediumd does it, without its code. For tests only */
#include <errno.h>
#include <fcntl.h>
#include <linux/genetlink.h>
#include <linux/netlink.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
static int nl, port, family; static u32 seq = 1;
static char m[70000]; static int mn;
static void begin(int type, int cmd, int flags) { memset(m, 0, NLMSG_HDRLEN + 4); struct nlmsghdr *h = (void *)m; h->nlmsg_type = type; h->nlmsg_flags = NLM_F_REQUEST | flags; h->nlmsg_seq = seq++; m[16] = cmd; m[17] = 1; mn = 20; }
static void attr(int t, const void *d, int n) { struct nlattr *a = (void *)(m + mn); a->nla_len = 4 + n; a->nla_type = t; memcpy(m + mn + 4, d, n); mn += (4 + n + 3) & ~3; }
static void go(void) { ((struct nlmsghdr *)m)->nlmsg_len = mn; struct sockaddr_nl to = {.nl_family = AF_NETLINK}; if (sendto(nl, m, mn, 0, (void *)&to, sizeof to) < 0) perror("netlink"); }
static struct { u8 a[6]; u16 f; } radio[16], guest[16]; static int radios, guests;
static void all(const void *d, size_t n) { for (size_t i = 0; i < n;) { ssize_t r = write(port, (const char *)d + i, n - i); if (r > 0) i += r; else if (errno == EAGAIN) usleep(200); else { perror("port"); exit(1); } } }
int main(void) {
    static u8 b[200000]; static u8 in[400000]; size_t have = 0; struct sockaddr_nl me = {.nl_family = AF_NETLINK}; int big = 4 << 20;
    nl = socket(AF_NETLINK, SOCK_RAW, NETLINK_GENERIC); bind(nl, (void *)&me, sizeof me); setsockopt(nl, SOL_SOCKET, SO_RCVBUFFORCE, &big, sizeof big);
    port = open("/dev/vport0p1", O_RDWR | O_NONBLOCK); if (port < 0) { perror("/dev/vport0p1"); return 1; }
    begin(GENL_ID_CTRL, CTRL_CMD_GETFAMILY, 0); attr(CTRL_ATTR_FAMILY_NAME, "MAC80211_HWSIM", 15); go();
    ssize_t n = recv(nl, b, sizeof b, 0);
    for (int at = 20; at + 4 <= n;) { struct nlattr *a = (void *)(b + at); if (a->nla_len < 4) break; if (a->nla_type == CTRL_ATTR_FAMILY_ID) family = *(u16 *)(b + at + 4); at += (a->nla_len + 3) & ~3; }
    if (!family) { puts("relay: no simulated radio"); return 1; }
    begin(family, 1, 0); go(); puts("relay: ready"); fflush(stdout);
    for (;;) {
        struct pollfd p[2] = {{nl, POLLIN, 0}, {port, POLLIN, 0}}; poll(p, 2, 1000);
        while ((n = recv(nl, b, sizeof b, MSG_DONTWAIT)) > 0) {
            for (size_t o = 0; o + 20 <= (size_t)n;) {
                struct nlmsghdr *h = (void *)(b + o); size_t e = o + h->nlmsg_len; if (h->nlmsg_len < 20) break;
                if (h->nlmsg_type == family && b[o + 16] == 2) {
                    u8 *who = 0, *f = 0, *rates = 0, *cookie = 0; u32 flags = 0, freq = 0; int fn = 0, rn = 0;
                    for (size_t at = o + 20; at + 4 <= e;) {
                        struct nlattr *a = (void *)(b + at); u8 *d = b + at + 4; int l = a->nla_len - 4; if (a->nla_len < 4) break;
                        switch (a->nla_type & 0x3fff) { case 2: who = d; break; case 3: f = d; fn = l; break; case 4: flags = *(u32 *)d; break; case 7: rates = d; rn = l; break; case 8: cookie = d; break; case 19: freq = *(u32 *)d; }
                        at += (a->nla_len + 3) & ~3;
                    }
                    if (who && f && rates && cookie && fn >= 10) {
                        int i; for (i = 0; i < radios && memcmp(radio[i].a, who, 6); i++); if (i == radios && radios < 16) memcpy(radio[radios++].a, who, 6); radio[i].f = freq;
                        u8 o_[17]; u32 l = 13 + fn; memcpy(o_, &l, 4); o_[4] = 1; memcpy(o_ + 5, who, 6); o_[11] = freq; o_[12] = freq >> 8; memcpy(o_ + 13, &flags, 4); all(o_, 17); all(f, fn);
                        /* who is there confirms it. To everybody nothing is confirmed */
                        int there = f[4] & 1; for (i = 0; i < guests; i++) if (!memcmp(guest[i].a, f + 4, 6) && guest[i].f == freq) there = 1;
                        begin(family, 3, 0); attr(2, who, 6); u32 st = flags | (there && !(f[4] & 1) ? 4 : 0); attr(4, &st, 4); u32 sig = (u32)-40; attr(6, &sig, 4); if (rn >= 2) rates[1] = 1; if (rn >= 4) rates[2] = 0xff; attr(7, rates, rn); attr(8, cookie, 8); go();
                    }
                }
                o += (h->nlmsg_len + 3) & ~3;
            }
        }
        while ((n = read(port, in + have, sizeof in - have)) > 0) have += n;
        size_t at = 0; u32 l;
        while (at + 4 <= have && (memcpy(&l, in + at, 4), at + 4 + l <= have)) {
            u8 *d = in + at + 4;
            if (d[0] == 1) { u16 freq = d[1] | d[2] << 8; u32 sig = (u32)(int8_t)d[3], rate = 0, fr = freq;
                for (int i = 0; i < radios; i++) if (radio[i].f == freq) { begin(family, 2, 0); attr(1, radio[i].a, 6); attr(3, d + 4, l - 4); attr(5, &rate, 4); attr(6, &sig, 4); attr(19, &fr, 4); go(); } }
            if (d[0] == 2) { guests = 0; for (u32 i = 1; i + 8 <= l && guests < 16; i += 8) { memcpy(guest[guests].a, d + i, 6); guest[guests++].f = d[i + 6] | d[i + 7] << 8; } }
            at += 4 + l;
        }
        if (at) { memmove(in, in + at, have - at); have -= at; }
        if (n == 0) usleep(2000);
    }
}
