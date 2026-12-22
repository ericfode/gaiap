#include <stdio.h>

int main(int count, char **words) {
  for (int k = 0; k < count; k++) printf("%s%s", k ? " " : "", words[k]);
  puts("!");
}
