#include <stdio.h>

int main(void) {
  puts("about to write to address zero");
  fflush(stdout);
  *(volatile int *)0 = 1;
  puts("never printed");
}
