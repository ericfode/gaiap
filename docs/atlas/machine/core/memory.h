#pragma once
#include "host.h"

typedef uptr Entry;
enum { READ = 1, WRITE = 2, EXECUTE = 4, MAPPED = 8, CODE = 16 };
enum { PAGE = 4096, FAN = PAGE / sizeof(Entry), FANBITS = sizeof(Entry) == 4 ? 10 : 9, LEVELS = 4, LINES = 256, RANGES = 1 << 15 };
#define EDGE 0x7ffffffff000ull
#define SKY 0x7ffff7fff000ull
#define FLOOR 0x10000ull
#define STACK_SIZE (8ull << 20)
#define CEILING (SKY - (128ull << 20))

typedef struct {
  u64 page;
  uptr delta;
} Line;
_Static_assert(sizeof(Line) == 16, "a line is found by shifting the address");

typedef struct {
  u64 start, end;
} Range;

static Line reading[LINES], writing[LINES];
static Entry root[FAN] __attribute__((aligned(PAGE)));
static u8 *spare, *fresh, *fresh_end;
static Range taken[RANGES];
static u32 ranges;
static int stale;

static u8 *extend(u32 size);
static void forget_code(void);

COLD u8 *claim(u32 size) {
  size = (size + PAGE - 1) & ~(PAGE - 1);
  if ((uptr)(fresh_end - fresh) < size) {
    u8 *more = extend(MOST(size, 1u << 20));
    if (!more) finish(128 + SIGKILL, SIGKILL);
    if (more != fresh_end) fresh = more;
    fresh_end = more + MOST(size, 1u << 20);
  }
  u8 *at = fresh;
  fresh += size;
  return at;
}

static u8 *frame(void) {
  if (!spare) return claim(PAGE);
  u8 *at = spare;
  spare = *(u8 **)at;
  fill(at, 0, PAGE);
  return at;
}

static void release(u8 *at) {
  *(u8 **)at = spare;
  spare = at;
}

INLINE u8 *frame_of(Entry e) { return (u8 *)(e & ~(Entry)(PAGE - 1)); }

static Entry *walk(u64 at, int create) {
  Entry *node = root;
  for (int level = LEVELS - 1; level; level--) {
    Entry *slot = &node[(at >> (12 + level * FANBITS)) & (FAN - 1)];
    if (!*slot && !create) return 0;
    if (!*slot) *slot = (Entry)frame();
    node = (Entry *)*slot;
  }
  return &node[(at >> 12) & (FAN - 1)];
}

typedef void (*Visit)(Entry *e, uptr value);

static void each_page(u64 start, u64 end, int create, Visit visit, uptr value) {
  while (start < end) {
    Entry *e = walk(start, create);
    u64 stop = LEAST(end, (start | ((u64)FAN * PAGE - 1)) + 1);
    if (!e) start = stop;
    for (; start < stop; start += PAGE) visit(e++, value);
  }
}

INLINE Line *line(Line *set, u64 at) { return (Line *)((u8 *)set + ((u32)at >> 8 & (LINES - 1) * sizeof(Line))); }
INLINE int holds(Line *l, u64 at, int size) { return l->page == ((at + size - 1) & ~(u64)(PAGE - 1)); }
INLINE u8 *host(Line *l, u64 at) { return (u8 *)(l->delta + (uptr)at); }

static struct {
  u64 page;
  const u8 *bytes;
} open_page = { 1, 0 };

static void forget_pages(void) {
  for (int k = 0; k < LINES; k++) reading[k].page = writing[k].page = 1;
  open_page.page = 1;
}

static void remember(Line *set, u64 at, Entry e) {
  Line *l = line(set, at);
  l->page = at & ~(u64)(PAGE - 1);
  l->delta = (uptr)frame_of(e) - (uptr)l->page;
}

static int allows(Entry e, int want) {
  return want == READ ? e & (READ | WRITE | EXECUTE) : e & want;
}

COLD u8 *translate(u64 at, int want) {
  Entry *e = at < EDGE ? walk(at, 0) : 0;
  if (!e || !allows(*e, want)) return 0;
  if (want == WRITE && *e & CODE) forget_code();
  if (!frame_of(*e)) *e |= (Entry)frame();
  if (want != EXECUTE) remember(want == READ ? reading : writing, at, *e);
  return frame_of(*e) + (at & (PAGE - 1));
}

static u64 changes;

COLD u8 *resolve(Insn *i, u64 at, int want) {
  u64 before = changes;
  u8 *place = translate(at, want);
  if (!place && at >= EDGE) forbidden(i);
  if (!place) trap(i, SIGSEGV, walk(at, 0) && *walk(at, 0) & MAPPED ? 2 : 1, at);
  if (before != changes) restart(i);
  return place;
}

INLINE u32 within(u64 at, u64 size) { return (u32)LEAST(size, PAGE - (at & (PAGE - 1))); }

static void check(Insn *i, u64 at, u32 size, int want) {
  while (size) {
    u32 part = within(at, size);
    resolve(i, at, want);
    at += part, size -= part;
  }
}

static void load_bytes(Insn *i, u64 at, void *to, u32 size) {
  for (u8 *out = to; size;) {
    u32 part = within(at, size);
    copy(out, resolve(i, at, READ), part);
    at += part, out += part, size -= part;
  }
}

static void store_bytes(Insn *i, u64 at, const void *from, u32 size) {
  check(i, at, size, WRITE);
  for (const u8 *in = from; size;) {
    u32 part = within(at, size);
    copy(resolve(i, at, WRITE), in, part);
    at += part, in += part, size -= part;
  }
}

COLD u64 load_slowly(Insn *i, u64 at, int size) {
  u64 value = 0;
  load_bytes(i, at, &value, size);
  return value;
}

COLD void store_slowly(Insn *i, u64 at, u64 value, int size) { store_bytes(i, at, &value, size); }

INLINE u64 load(Insn *i, u64 at, int size) {
  Line *l = line(reading, at);
  return LIKELY(holds(l, at, size)) ? peek(host(l, at), size) : load_slowly(i, at, size);
}

INLINE void store(Insn *i, u64 at, u64 value, int size) {
  Line *l = line(writing, at);
  if (LIKELY(holds(l, at, size))) poke(host(l, at), value, size);
  else store_slowly(i, at, value, size);
}

static int copy_in(void *to, u64 at, u64 size) {
  for (u8 *out = to; size;) {
    u32 part = within(at, size);
    u8 *from = translate(at, READ);
    if (!from) return 0;
    copy(out, from, part);
    at += part, out += part, size -= part;
  }
  return 1;
}

static int copy_out(u64 at, const void *from, u64 size) {
  for (const u8 *in = from; size;) {
    u32 part = within(at, size);
    u8 *to = translate(at, WRITE);
    if (!to) return 0;
    copy(to, in, part);
    at += part, in += part, size -= part;
  }
  return 1;
}

static void insert_range(u32 at, u64 start, u64 end) {
  if (start >= end || ranges == RANGES) return;
  shift_bytes(&taken[at + 1], &taken[at], (ranges - at) * sizeof *taken);
  taken[at] = (Range){ start, end };
  ranges++;
}

static void remove_range(u32 at) {
  ranges--;
  shift_bytes(&taken[at], &taken[at + 1], (ranges - at) * sizeof *taken);
}

static void give(u64 start, u64 end) {
  for (u32 k = 0; k < ranges && taken[k].start < end;) {
    Range r = taken[k];
    if (r.end <= start) {
      k++;
      continue;
    }
    remove_range(k);
    insert_range(k, MOST(end, r.start), r.end);
    insert_range(k, r.start, LEAST(start, r.end));
    k += r.start < start;
    if (r.end > end) return;
  }
}

static void take(u64 start, u64 end) {
  u32 k = 0;
  while (k < ranges && taken[k].end < start) k++;
  while (k < ranges && taken[k].start <= end) {
    start = LEAST(start, taken[k].start);
    end = MOST(end, taken[k].end);
    remove_range(k);
  }
  insert_range(k, start, end);
}

static int is_free(u64 start, u64 end) {
  for (u32 k = 0; k < ranges; k++) if (taken[k].start < end && start < taken[k].end) return 0;
  return 1;
}

static u64 hole(u64 size) {
  u64 top = CEILING;
  for (u32 k = ranges; k--;) {
    if (taken[k].start >= top) continue;
    if (taken[k].end + size <= top) return top - size;
    top = taken[k].start;
  }
  return top >= size + FLOOR ? top - size : 0;
}

static void drop(Entry *e) {
  if (*e & CODE) stale = 1;
  if (frame_of(*e)) release(frame_of(*e));
}

static void set_page(Entry *e, uptr flags) {
  drop(e);
  *e = flags;
}

static void guard_page(Entry *e, uptr flags) {
  if (*e & CODE) stale = 1;
  if (*e & MAPPED) *e = (*e & ~(Entry)(READ | WRITE | EXECUTE)) | flags;
}

static void wipe_page(Entry *e, uptr value) {
  (void)value;
  drop(e);
  *e &= PAGE - 1;
}

static void freshen(void) {
  forget_pages();
  if (stale) forget_code();
  stale = 0;
}

static void map(u64 start, u64 end, int flags) {
  each_page(start, end, 1, set_page, MAPPED | flags);
  take(start, end);
  freshen();
}

static void unmap(u64 start, u64 end) {
  each_page(start, end, 0, set_page, 0);
  give(start, end);
  freshen();
}

static void move_pages(u64 from, u64 to, u64 size) {
  for (u64 at = 0; at < size; at += PAGE) {
    Entry *old = walk(from + at, 0), *now = walk(to + at, 1);
    if (*old & CODE) stale = 1;
    *now = *old;
    *old = 0;
  }
  give(from, from + size);
  take(to, to + size);
  freshen();
}
