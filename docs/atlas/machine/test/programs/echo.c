#include <stdio.h>
#include <string.h>

int main(void) {
  char line[256];
  size_t lines = 0, bytes = 0;
  while (fgets(line, sizeof line, stdin)) {
    lines++;
    bytes += strlen(line);
    fputs(line, stdout);
  }
  printf("%zu lines, %zu bytes\n", lines, bytes);
}
