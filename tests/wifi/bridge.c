/* Carries what a program in Humboldt says to the judge, and the answer back. bridge SOCKET <said >answered. For tests only */
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <stdint.h>
static char b[1 << 20];
int main(int c, char **v) {
    struct sockaddr_un a = {.sun_family = AF_UNIX}; int s = socket(AF_UNIX, SOCK_STREAM, 0); size_t n = 0; ssize_t r; uint32_t l;
    strncpy(a.sun_path, v[1], sizeof a.sun_path - 1);
    if (connect(s, (void *)&a, sizeof a)) return 1;
    while (n < sizeof b && (r = read(0, b + n, sizeof b - n)) > 0) n += r;
    l = n; if (write(s, &l, 4) != 4) return 1;
    for (size_t i = 0; i < n; i += r) if ((r = write(s, b + i, n - i)) <= 0) return 1;
    for (n = 0; n < 4; n += r) if ((r = read(s, (char *)&l + n, 4 - n)) <= 0) return 1;
    for (n = 0; n < l; n += r) if ((r = read(s, b + n, l - n)) <= 0) return 1;
    for (size_t i = 0; i < l; i += r) if ((r = write(1, b + i, l - i)) <= 0) return 1;
    return 0;
}
