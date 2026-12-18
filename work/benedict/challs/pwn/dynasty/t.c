#include <stdio.h>
int main() {
    char b[128];
    int r = scanf("%s", b);
    printf("r=%d ", r);
    for (int i = 0; i < 24; i++) printf("%02x", (unsigned char)b[i]);
    puts("");
    return 0;
}
