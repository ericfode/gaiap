#pragma once
#include "special.h"

enum { EPERM = 1, ENOENT = 2, ESRCH = 3, EINTR = 4, EBADF = 9, ECHILD = 10, EAGAIN = 11, ENOMEM = 12, EACCES = 13, EFAULT = 14, EEXIST = 17, ENOTDIR = 20, EISDIR = 21, EINVAL = 22, EMFILE = 24, ENOTTY = 25, ENOSPC = 28, ESPIPE = 29, ERANGE = 34, ENAMETOOLONG = 36, ENOSYS = 38, ENOTEMPTY = 39, EAFNOSUPPORT = 97, ETIMEDOUT = 110 };
enum { ORDINARY, FOLDER, INPUT, OUTPUT, ERRORS, NOWHERE, ZEROS, NOISE };
enum { O_WRITE = 1, O_BOTH = 2, O_CREATE = 0x40, O_ONLY_NEW = 0x80, O_EMPTY = 0x200, O_APPEND = 0x400, O_FOLDER = 0x10000 };
enum { NODES = 4096, HANDLES = 1024, PATH = 4096, HERE = -100 };

typedef struct {
  char *name;
  u32 length, kind, gone;
  u8 *data;
  u64 size, room, at;
} Node;

typedef struct {
  Node *node;
  u64 at;
  u32 flags, users;
} Handle;

static Node nodes[NODES];
static u32 node_count;
static Handle handles[HANDLES];
static u16 numbers[HANDLES];
static u8 closing[HANDLES];
static u8 *crumbs, *crumbs_end;
static char folder[PATH];
static u32 folder_length;

static u8 *claim_small(u32 size) {
  size = (size + 15) & ~15u;
  if ((uptr)(crumbs_end - crumbs) < size) {
    crumbs = claim(size);
    crumbs_end = crumbs + ((size + PAGE - 1) & ~(PAGE - 1));
  }
  u8 *at = crumbs;
  crumbs += size;
  return at;
}

static int same_text(const char *a, const char *b, u32 length) {
  while (length && *a == *b) a++, b++, length--;
  return !length;
}

static Node *find(const char *name, u32 length) {
  for (u32 k = 0; k < node_count; k++)
    if (!nodes[k].gone && nodes[k].length == length && same_text(nodes[k].name, name, length)) return &nodes[k];
  return 0;
}

static u32 parent_length(const char *name, u32 length) {
  while (length && name[length - 1] != '/') length--;
  return length ? length - 1 : 0;
}

static Node *add_node(const char *name, u32 length, u32 kind) {
  Node *old = find(name, length);
  if (old) return old;
  if (node_count == NODES) return 0;
  if (length) add_node(name, parent_length(name, length), FOLDER);
  Node *n = &nodes[node_count++];
  *n = (Node){ .name = (char *)claim_small(length + 1), .length = length, .kind = kind };
  copy(n->name, name, length);
  return n;
}

static u32 append_part(char *out, u32 length, const char *part, u32 size) {
  if (!size || (size == 1 && part[0] == '.')) return length;
  if (size == 2 && part[0] == '.' && part[1] == '.') return parent_length(out, length);
  if (length + size + 2 > PATH) return length;
  if (length) out[length++] = '/';
  copy(out + length, part, size);
  return length + size;
}

static u32 tidy(char *out, u32 length, const char *path, u32 size) {
  if (size && path[0] == '/') length = 0;
  for (u32 at = 0; at < size;) {
    u32 end = at;
    while (end < size && path[end] != '/') end++;
    length = append_part(out, length, path + at, end - at);
    at = end + 1;
  }
  return length;
}

static i64 text_in(char *out, u64 at) {
  for (u32 k = 0; k < PATH; k++) {
    if (!copy_in(out + k, at + k, 1)) return -EFAULT;
    if (!out[k]) return k;
  }
  return -ENAMETOOLONG;
}

static Handle *handle_of(u64 number) {
  return number < HANDLES && numbers[number] ? &handles[numbers[number] - 1] : 0;
}

static i64 path_in(char *out, int base, u64 at) {
  static char raw[PATH];
  i64 size = text_in(raw, at);
  if (size < 0) return size;
  if (!size) return -ENOENT;
  Handle *h = base == HERE ? 0 : handle_of((u32)base);
  if (raw[0] != '/' && base != HERE && !h) return -EBADF;
  const char *from = h ? h->node->name : folder;
  u32 length = h ? h->node->length : folder_length;
  copy(out, from, length);
  return tidy(out, length, raw, (u32)size);
}

static int ends_in_number(const char *name, u32 length, const char *start, u32 size) {
  if (length <= size || !same_text(name, start, size)) return -1;
  int value = 0;
  for (u32 k = size; k < length; k++) {
    if (name[k] < '0' || name[k] > '9') return -1;
    value = value * 10 + name[k] - '0';
  }
  return value;
}

static Node *node_at(const char *name, u32 length) {
  int number = ends_in_number(name, length, "proc/self/fd/", 13);
  if (number < 0) number = ends_in_number(name, length, "dev/fd/", 7);
  Handle *h = number < 0 ? 0 : handle_of((u32)number);
  return h ? h->node : find(name, length);
}

static i64 free_number(u32 from) {
  for (u32 k = from; k < HANDLES; k++) if (!numbers[k]) return k;
  return -EMFILE;
}

static i64 open_node(Node *node, u32 flags) {
  i64 number = free_number(0);
  if (number < 0) return number;
  u32 k = 0;
  while (handles[k].users) k++;
  handles[k] = (Handle){ node, 0, flags & ~(u32)(O_CREATE | O_ONLY_NEW | O_EMPTY), 1 };
  numbers[number] = (u16)(k + 1);
  closing[number] = flags >> 19 & 1;
  return number;
}

static int make_room(Node *n, u64 size) {
  if (size <= n->room) return 1;
  if (size >> 31) return 0;
  u64 room = MOST(size, n->room * 2);
  u8 *data = claim((u32)room);
  if (n->size) copy(data, n->data, n->size);
  n->data = data;
  n->room = (room + PAGE - 1) & ~(u64)(PAGE - 1);
  return 1;
}

static Node *memory_list;

static void add_text(Node *n, const char *text, u32 length) {
  if (!make_room(n, n->size + length)) return;
  copy(n->data + n->size, text, length);
  n->size += length;
}

static void add_run(Node *n, u64 start, u64 end, Entry allowed) {
  static const char digits[] = "0123456789abcdef";
  char text[] = "000000000000-000000000000 ---p 00000000 00:00 0\n";
  for (int k = 0; k < 12; k++) {
    text[11 - k] = digits[start >> k * 4 & 15];
    text[24 - k] = digits[end >> k * 4 & 15];
  }
  if (allowed & READ) text[26] = 'r';
  if (allowed & WRITE) text[27] = 'w';
  if (allowed & EXECUTE) text[28] = 'x';
  add_text(n, text, sizeof text - 1);
}

static Entry allowed_at(u64 at) {
  const Entry *e = walk(at, 0);
  return e ? *e & (READ | WRITE | EXECUTE) : 0;
}

static void list_memory(Node *n) {
  n->size = 0;
  for (u32 k = 0; k < ranges; k++) {
    u64 start = taken[k].start;
    for (u64 next = start + PAGE; next <= taken[k].end; next += PAGE) {
      if (next < taken[k].end && allowed_at(next) == allowed_at(start)) continue;
      add_run(n, start, next, allowed_at(start));
      start = next;
    }
  }
}

static i64 open_path(int base, u64 at, u32 flags) {
  static char name[PATH];
  i64 length = path_in(name, base, at);
  if (length < 0) return length;
  Node *node = node_at(name, (u32)length);
  int writes = flags & 3;
  if (node && flags & O_CREATE && flags & O_ONLY_NEW) return -EEXIST;
  if (!node && !(flags & O_CREATE)) return -ENOENT;
  if (!node && !find(name, parent_length(name, (u32)length))) return -ENOENT;
  if (!node) node = add_node(name, (u32)length, ORDINARY);
  if (!node) return -ENOSPC;
  if (node->kind == FOLDER && writes) return -EISDIR;
  if (node->kind != FOLDER && flags & O_FOLDER) return -ENOTDIR;
  if (node->kind == ORDINARY && writes && flags & O_EMPTY) node->size = 0;
  if (node == memory_list) list_memory(node);
  return open_node(node, flags);
}

static i64 close_number(u64 number) {
  Handle *h = handle_of(number);
  if (!h) return -EBADF;
  h->users--;
  numbers[number] = 0;
  return 0;
}

static i64 share_number(u64 number, i64 to, int close_later) {
  Handle *h = handle_of(number);
  if (!h) return -EBADF;
  if (to < 0) return to;
  if (to >= HANDLES) return -EBADF;
  h->users++;
  if (numbers[to]) close_number(to);
  numbers[to] = numbers[number];
  closing[to] = close_later;
  return to;
}

static i64 read_noise(u64 at, u64 size, int random) {
  u8 part[256];
  for (u64 k = 0; k < size; k += sizeof part) {
    fill(part, 0, sizeof part);
    if (random) scatter(part, sizeof part);
    if (!copy_out(at + k, part, LEAST(size - k, sizeof part))) return -EFAULT;
  }
  return size;
}

static i64 read_node(Node *n, u64 *place, u64 at, u64 size) {
  if (n->kind == FOLDER) return -EISDIR;
  if (n->kind == ZEROS || n->kind == NOISE) return read_noise(at, size, n->kind == NOISE);
  if (n->kind != ORDINARY && n->kind != INPUT) return 0;
  size = *place < n->size ? LEAST(size, n->size - *place) : 0;
  if (!copy_out(at, n->data + *place, size)) return -EFAULT;
  *place += size;
  return size;
}

static i64 write_out(u32 stream, u64 at, u64 size) {
  for (u64 done = 0; done < size;) {
    u32 part = within(at + done, size - done);
    const u8 *from = translate(at + done, READ);
    if (!from) return done ? (i64)done : -EFAULT;
    emit(stream, from, part);
    done += part;
  }
  return size;
}

static i64 write_node(Node *n, u64 *place, u64 at, u64 size) {
  if (n->kind == OUTPUT || n->kind == ERRORS) return write_out(n->kind == OUTPUT ? 1 : 2, at, size);
  if (n->kind == FOLDER || n->kind == INPUT) return -EBADF;
  if (n->kind != ORDINARY) return size;
  if (!make_room(n, *place + size)) return -ENOSPC;
  if (*place > n->size) fill(n->data + n->size, 0, *place - n->size);
  if (!copy_in(n->data + *place, at, size)) return -EFAULT;
  *place += size;
  n->size = MOST(n->size, *place);
  return size;
}

static u64 *place_of(Handle *h) { return h->node->kind == INPUT ? &h->node->at : &h->at; }

static i64 read_handle(Handle *h, u64 at, u64 size) {
  if (!h || (h->flags & 3) == O_WRITE) return -EBADF;
  return read_node(h->node, place_of(h), at, size);
}

static i64 write_handle(Handle *h, u64 at, u64 size) {
  if (!h || !(h->flags & 3)) return -EBADF;
  if (h->flags & O_APPEND) h->at = h->node->size;
  return write_node(h->node, place_of(h), at, size);
}

static i64 seek_handle(Handle *h, i64 by, u64 from) {
  if (!h) return -EBADF;
  if (h->node->kind >= INPUT && h->node->kind <= ERRORS) return -ESPIPE;
  if (from > 2) return -EINVAL;
  i64 to = by + (from == 1 ? (i64)h->at : from == 2 ? (i64)h->node->size : 0);
  if (to < 0) return -EINVAL;
  return h->at = to;
}

static u32 mode_of(const Node *n) {
  static const u32 modes[8] = { 0100755, 040755, 010600, 010600, 010600, 020666, 020666, 020666 };
  return modes[n->kind];
}

static i64 describe(const Node *n, u64 at) {
  u64 out[18] = { 1, (u64)(n - nodes) + 1, 1, mode_of(n), 0, 0, n->kind == INPUT ? 0 : n->size, 4096, (n->size + 511) / 512 };
  return copy_out(at, out, sizeof out) ? 0 : -EFAULT;
}

static i64 describe_more(const Node *n, u64 at) {
  u8 out[256] = { 0 };
  poke(out, 0x7ff, 4);
  poke(out + 4, 4096, 4);
  poke(out + 16, 1, 4);
  poke(out + 28, mode_of(n), 2);
  poke(out + 32, (u64)(n - nodes) + 1, 8);
  poke(out + 40, n->kind == INPUT ? 0 : n->size, 8);
  poke(out + 48, (n->size + 511) / 512, 8);
  poke(out + 140, 1, 4);
  return copy_out(at, out, sizeof out) ? 0 : -EFAULT;
}

static int is_child(const Node *of, const Node *n) {
  return !n->gone && n->length && n != of && parent_length(n->name, n->length) == of->length && same_text(n->name, of->name, of->length);
}

static i64 list_folder(Handle *h, u64 at, u64 size) {
  if (!h) return -EBADF;
  if (h->node->kind != FOLDER) return -ENOTDIR;
  u64 done = 0;
  for (; h->at < node_count + 2; h->at++) {
    const Node *n = h->at < 2 ? h->node : &nodes[h->at - 2];
    if (h->at >= 2 && !is_child(h->node, n)) continue;
    u32 skip = h->at < 2 || !h->node->length ? 0 : h->node->length + 1;
    u32 length = h->at < 2 ? (u32)h->at + 1 : n->length - skip, room = (19 + length + 1 + 7) & ~7u;
    u8 entry[19 + 512] = { 0 };
    if (length > 255) continue;
    if (done + room > size) return done ? (i64)done : -EINVAL;
    poke(entry, (u64)(n - nodes) + 1, 8);
    poke(entry + 8, h->at + 1, 8);
    poke(entry + 16, room, 2);
    entry[18] = (u8)(mode_of(n) >> 12);
    copy(entry + 19, h->at < 2 ? ".." : n->name + skip, length);
    if (!copy_out(at + done, entry, room)) return -EFAULT;
    done += room;
  }
  return done;
}

static void add_devices(void) {
  add_node("", 0, FOLDER);
  add_node("tmp", 3, FOLDER);
  add_node("dev/null", 8, NOWHERE);
  add_node("dev/zero", 8, ZEROS);
  add_node("dev/random", 10, NOISE);
  add_node("dev/urandom", 11, NOISE);
  memory_list = add_node("proc/self/maps", 14, ORDINARY);
  open_node(add_node("dev/stdin", 9, INPUT), 0);
  open_node(add_node("dev/stdout", 10, OUTPUT), O_WRITE);
  open_node(add_node("dev/stderr", 10, ERRORS), O_WRITE);
}
