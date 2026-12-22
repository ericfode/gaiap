#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *at;
static struct {
  long objects, lists, texts, numbers, words, deepest;
  double sum;
} seen;

static void fail(const char *wanted) {
  fprintf(stderr, "expected %s before \"%.12s\"\n", wanted, at);
  exit(1);
}

static int next_is(char letter) {
  while (isspace((unsigned char)*at)) at++;
  return *at == letter ? at++, 1 : 0;
}

static void text(void) {
  if (!next_is('"')) fail("a text");
  for (; *at != '"'; at++) {
    if (*at == '\\') at++;
    if (!*at) fail("the end of a text");
  }
  at++;
  seen.texts++;
}

static int word(const char *name) {
  size_t size = strlen(name);
  if (strncmp(at, name, size)) return 0;
  at += size;
  return ++seen.words;
}

static void number(void) {
  char *end;
  seen.sum += strtod(at, &end);
  if (end == at) fail("a value");
  at = end;
  seen.numbers++;
}

static void value(long depth);

static void list(long depth) {
  seen.lists++;
  if (next_is(']')) return;
  do value(depth + 1);
  while (next_is(','));
  if (!next_is(']')) fail("a comma or the end of a list");
}

static void object(long depth) {
  seen.objects++;
  if (next_is('}')) return;
  do {
    text();
    if (!next_is(':')) fail("a colon");
    value(depth + 1);
  } while (next_is(','));
  if (!next_is('}')) fail("a comma or the end of an object");
}

static void value(long depth) {
  if (depth > seen.deepest) seen.deepest = depth;
  if (next_is('{')) return object(depth);
  if (next_is('[')) return list(depth);
  if (*at == '"') return text();
  if (!word("true") && !word("false") && !word("null")) number();
}

static char *read_all(void) {
  size_t room = 1 << 12, size = 0, got;
  char *data = malloc(room);
  while ((got = fread(data + size, 1, room - size - 1, stdin))) {
    size += got;
    if (room - size < 2) data = realloc(data, room *= 2);
  }
  data[size] = 0;
  return data;
}

int main(void) {
  at = read_all();
  value(1);
  next_is(0);
  printf("%ld objects, %ld lists, %ld texts, %ld numbers, %ld words, %ld deep, sum %.17g\n",
    seen.objects, seen.lists, seen.texts, seen.numbers, seen.words, seen.deepest, seen.sum);
}
