#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static unsigned sum(const unsigned char *data, size_t size) {
  unsigned total = 0;
  for (size_t k = 0; k < size; k++) total = total * 31 + data[k];
  return total;
}

static int summarize(const char *name) {
  struct stat facts;
  int file = open(name, O_RDONLY);
  if (file < 0 || fstat(file, &facts)) {
    fprintf(stderr, "%s: %s\n", name, strerror(errno));
    return 1;
  }
  size_t size = (size_t)facts.st_size;
  unsigned char *data = mmap(0, size, PROT_READ, MAP_PRIVATE, file, 0);
  printf("%s: %zu bytes, sum %08x\n", name, size, sum(data, size));
  munmap(data, size);
  close(file);
  return 0;
}

static void write_and_read(const char *name) {
  char word[16] = "";
  FILE *file = fopen(name, "w+");
  fprintf(file, "one two %d\n", 3);
  fseek(file, 4, SEEK_SET);
  int found = fscanf(file, "%15s", word);
  fclose(file);
  printf("found %d word \"%s\", removed %d\n", found, word, remove(name));
}

int main(int count, char **names) {
  int missing = 0;
  for (int k = 1; k < count; k++) missing += summarize(names[k]);
  write_and_read("/tmp/machine-note.txt");
  return missing;
}
