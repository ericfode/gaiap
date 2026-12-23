#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MEGABYTE = 1 << 20, STEP = 1 << 16 };

static size_t count_marks(const unsigned char *room, size_t size) {
  size_t marks = 0;
  for (size_t k = 0; k < size; k += STEP) marks += room[k];
  return marks;
}

int main(void) {
  size_t size = 256 * (size_t)MEGABYTE;
  unsigned char *room = malloc(size);
  if (!room) return 1;
  for (size_t k = 0; k < size; k += STEP) room[k] = 1;
  room = realloc(room, 2 * size);
  if (!room) return 2;
  printf("%zu marks survive in %zu MB\n", count_marks(room, size), 2 * size / MEGABYTE);
  memset(room, 7, 16 * MEGABYTE);
  printf("%d and %d\n", room[16 * MEGABYTE - 1], room[16 * MEGABYTE]);
  free(room);
}
