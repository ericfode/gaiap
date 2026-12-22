#pragma once
#include "system.h"

enum { NOT_A_PROGRAM = 1, NOT_THIS_KIND = 2, NEEDS_HELP = 3, TOO_BROKEN = 4 };
enum { TEXTS = 1024 };
#define HOME 0x555555554000ull

typedef struct {
  u8 mark[16];
  u16 type, machine;
  u32 version;
  u64 entry, parts_at, sections_at;
  u32 flags;
  u16 size, part_size, part_count, section_size, section_count, names;
} Header;

typedef struct {
  u32 type, flags;
  u64 offset, at, physical, held, size, align;
} Part;

typedef struct {
  const char *text;
  u32 length;
} Text;

static Text words[TEXTS], settings[TEXTS];
static u32 word_count, setting_count;
static struct {
  u64 base, entry, parts, end;
  u32 count, size;
} image_facts;

static int check_header(const Header *h, u64 size) {
  if (size < sizeof *h || !same_text((const char *)h->mark, "\177ELF", 4)) return NOT_A_PROGRAM;
  if (h->mark[4] != 2 || h->mark[5] != 1 || h->machine != 62) return NOT_THIS_KIND;
  if (h->type != 2 && h->type != 3) return NOT_THIS_KIND;
  if (h->part_size != sizeof(Part) || h->parts_at + (u64)h->part_count * sizeof(Part) > size) return TOO_BROKEN;
  return 0;
}

static int flags_of(const Part *p) { return (p->flags & 4 ? READ : 0) | (p->flags & 2 ? WRITE : 0) | (p->flags & 1 ? EXECUTE : 0); }

static int load_part(const u8 *file, u64 size, const Part *p, u64 base) {
  u64 at = base + p->at, start = at & ~(u64)(PAGE - 1), end = whole_pages(at + p->size);
  if (p->held > p->size || p->offset + p->held > size || p->offset + p->held < p->offset || end > SKY || end < at || start < FLOOR) return TOO_BROKEN;
  if (p->size > MOST_AT_ONCE) return TOO_BROKEN;
  if (end > start) map(start, end, flags_of(p));
  fill_pages(at, file + p->offset, p->held);
  image_facts.end = MOST(image_facts.end, end);
  return 0;
}

static int load_program(const u8 *file, u64 size) {
  const Header *h = (const Header *)file;
  int problem = check_header(h, size);
  if (problem) return problem;
  const Part *parts = (const Part *)(file + h->parts_at);
  u64 base = h->type == 3 ? HOME : 0;
  for (int k = 0; k < h->part_count; k++) if (parts[k].type == 3) return NEEDS_HELP;
  for (int k = 0; k < h->part_count && !problem; k++) {
    if (parts[k].type == 1) problem = load_part(file, size, &parts[k], base);
    if (parts[k].type == 1 && parts[k].offset <= h->parts_at && h->parts_at < parts[k].offset + parts[k].held) image_facts.parts = base + parts[k].at + h->parts_at - parts[k].offset;
  }
  image_facts.base = base;
  image_facts.entry = base + h->entry;
  image_facts.count = h->part_count;
  image_facts.size = h->part_size;
  return problem;
}

static u64 push_text(u64 at, const char *text, u32 length) {
  at -= length + 1;
  copy_out(at, text, length);
  return at;
}

static u64 push_words(u64 at, const u64 *list, u32 count) {
  at -= count * 8;
  copy_out(at, list, count * 8);
  return at;
}

static u64 push_texts(u64 at, const Text *list, u32 count, u64 *places) {
  for (u32 k = count; k--;) places[k] = at = push_text(at, list[k].text, list[k].length);
  places[count] = 0;
  return at;
}

static void build_stack(const Node *program) {
  static u64 word_places[TEXTS + 1], setting_places[TEXTS + 1];
  u8 seed[16];
  scatter(seed, 16);
  map(SKY - STACK_SIZE, SKY, READ | WRITE);
  u64 path = push_text(push_text(SKY - 8, program->name, program->length) + 1, "/", 1), at = path;
  at = push_texts(at, settings, setting_count, setting_places);
  at = push_texts(at, words, word_count, word_places);
  u64 platform = at = push_text(at, "x86_64", 6), random = at = (at & ~15ull) - 16;
  copy_out(random, seed, 16);
  u64 facts[] = {
    16, 0x0f8bfbff, 6, PAGE, 17, 100, 3, image_facts.parts, 4, image_facts.size, 5, image_facts.count, 7, 0, 8, 0, 9, image_facts.entry,
    11, 0, 12, 0, 13, 0, 14, 0, 23, 0, 25, random, 26, 2, 31, path, 15, platform, 51, 2048, 0, 0,
  };
  u64 total = COUNT(facts) + setting_count + 1 + word_count + 1 + 1, count = word_count;
  if (total & 1) at -= 8;
  at = push_words(at, facts, COUNT(facts));
  at = push_words(at, setting_places, setting_count + 1);
  at = push_words(at, word_places, word_count + 1);
  cpu.r[RSP] = push_words(at, &count, 1);
}

static Node *add_program(const char *name, u32 length, const u8 *file, u64 size) {
  static char path[PATH] = "bin/";
  u32 from = length ? parent_length(name, length) : 0;
  if (from || (length && name[0] == '/')) from++;
  copy(path + 4, name + from, length - from);
  Node *program = add_node(path, 4 + length - from, ORDINARY), *self = add_node("proc/self/exe", 13, ORDINARY);
  program->data = (u8 *)file;
  program->size = size;
  self->data = (u8 *)program->name;
  self->size = program->length;
  return program;
}
