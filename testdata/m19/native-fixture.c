#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static int32_t payload = 42;
static int32_t allocations;
static int32_t releases;
static int32_t uses;

__attribute__((constructor))
static void record_load(void) {
    const char *path = getenv("EV_FFI_LOAD_MARKER");
    if (path) {
        FILE *marker = fopen(path, "w");
        if (marker) {
            fputs("loaded\n", marker);
            fclose(marker);
        }
    }
}

int32_t signed_identity(int32_t input) { return input; }
uint32_t unsigned_max(void) { return UINT32_MAX; }
uint32_t unsigned_identity(uint32_t input) { return input; }
int8_t byte_negate(int8_t input) { return (int8_t)-input; }
uint8_t byte_not(uint8_t input) { return (uint8_t)~input; }
int16_t short_sum(int16_t left, int16_t right) { return (int16_t)(left + right); }
uint64_t size_half(uint64_t input) { return input / 2; }
uint64_t size_not(uint64_t input) { return ~input; }
int64_t mixed(int8_t a, uint16_t b, int32_t c, uint32_t d, int64_t e) { return a + b + c + (int64_t)d + e; }
/* M74: out-parameters. */
int32_t divide(int32_t left, int32_t right, int32_t *quotient, int32_t *rest) {
    if (right == 0) {
        *rest = -1;
        return -1;
    }
    *quotient = left / right;
    *rest = left % right;
    return 0;
}
void narrow_out(int8_t *a, uint8_t *b, int16_t *c, uint16_t *d) { *a = (int8_t)-*a; *b = (uint8_t)~*b; *c = (int16_t)(*c - 1); *d = (uint16_t)~*d; }
void wide_out(uint32_t *a, int64_t *b, uint64_t *c) { *a = ~*a; *b = -*b; *c = ~*c; }
int32_t release_count(void) { return releases; }
int32_t use_count(void) { return uses; }

int32_t *acquire(void) {
    if (allocations != releases) {
        return NULL;
    }
    ++allocations;
    return &payload;
}

int32_t *acquire_null(void) { return NULL; }

int32_t read_owned(const int32_t *value) {
    ++uses;
    return *value;
}

void release(int32_t **value) {
    if (*value == &payload) {
        ++releases;
        *value = NULL;
    }
}
