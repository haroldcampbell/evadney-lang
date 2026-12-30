#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int32_t payload = 42;

int32_t *acquire(void) { return &payload; }
int32_t read_owned(int32_t *handle) { return *handle; }
void release(int32_t **handle) { *handle = NULL; }

int32_t wait_for_test(void) {
    const char *root = getenv("EV_M90_ROOT");
    char path[4096];
    if (!root || snprintf(path, sizeof(path), "%s/entered", root) >= sizeof(path))
        return -1;
    FILE *marker = fopen(path, "w");
    if (!marker) return -1;
    fprintf(marker, "%ld\n", (long)getpid());
    fclose(marker);
    sleep(3);
    if (snprintf(path, sizeof(path), "%s/native-late", root) < sizeof(path)) {
        marker = fopen(path, "w");
        if (marker) fclose(marker);
    }
    return 42;
}
