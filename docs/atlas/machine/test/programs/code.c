#include <stdio.h>
#include <stdlib.h>

int main(int count, char **words) {
  if (count < 2) return 1;
  fprintf(stderr, "leaving with code %s\n", words[1]);
  return atoi(words[1]);
}
