#include <inttypes.h>
#include <stdio.h>

typedef unsigned __int128 wide;

static uint64_t state = 88172645463325252u;

static uint64_t next(void) {
  state ^= state << 13;
  state ^= state >> 7;
  return state ^= state << 17;
}

static void show(const char *name, wide value) {
  printf("%-9s %016" PRIx64 "%016" PRIx64 "\n", name, (uint64_t)(value >> 64), (uint64_t)value);
}

int main(void) {
  wide products = 0, quotients = 0, rests = 0, halves = 0;
  for (int k = 0; k < 20000; k++) {
    uint64_t a = next(), b = next() >> next() % 60 | 1;
    wide whole = (wide)a << 64 | next();
    int64_t x = (int64_t)a, y = (int64_t)b;
    products += whole * b;
    quotients ^= whole / b;
    rests += whole % ((wide)b << 40 | a);
    halves += (wide)(x / y ^ x % y);
  }
  show("products", products);
  show("quotients", quotients);
  show("rests", rests);
  show("halves", halves);
}
