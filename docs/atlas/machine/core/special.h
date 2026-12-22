#pragma once
#include "vector.h"
#include "x87.h"

typedef struct {
  u32 leaf, part, a, b, c, d;
} Leaf;

enum { ANY = ~0u };
static const Leaf leaves[] = {
  { 0, ANY, 13, 0x756e6547, 0x6c65746e, 0x49656e69 },
  { 1, ANY, 0x000306c3, 0x00010800, 0x7cd83203, 0x0f8bfbff },
  { 2, ANY, 0x00feff01, 0x000000f0, 0, 0 },
  { 4, 0, 0x00000121, 0x01c0003f, 63, 0 },
  { 4, 1, 0x00000122, 0x01c0003f, 63, 0 },
  { 4, 2, 0x00000143, 0x01c0003f, 511, 0 },
  { 4, 3, 0x00000163, 0x03c0003f, 8191, 0 },
  { 7, 0, 0, 0x000c0329, 0, 0 },
  { 13, 0, 7, 832, 832, 0 },
  { 13, 2, 256, 576, 0, 0 },
  { 0x80000000, ANY, 0x80000008, 0x756e6547, 0x6c65746e, 0x49656e69 },
  { 0x80000001, ANY, 0, 0, 0x00000121, 0x28100800 },
  { 0x80000002, ANY, 0x69616c50, 0x6e69206e, 0x70726574, 0x65746572 },
  { 0x80000003, ANY, 0x00000072, 0, 0, 0 },
  { 0x80000006, ANY, 0, 0, 0x01006040, 0 },
  { 0x80000007, ANY, 0, 0, 0, 0x00000100 },
  { 0x80000008, ANY, 0x00003030, 0, 0, 0 },
};

HANDLER(identify) {
  Leaf found = { 0 };
  u32 leaf = (u32)cpu.r[RAX], part = (u32)cpu.r[RCX];
  for (u32 k = 0; k < COUNT(leaves); k++) if (leaves[k].leaf == leaf && (leaves[k].part == ANY || leaves[k].part == part)) found = leaves[k];
  cpu.r[RAX] = found.a;
  cpu.r[RBX] = found.b;
  cpu.r[RCX] = found.c;
  cpu.r[RDX] = found.d;
  NEXT;
}

HANDLER(read_features) {
  if ((u32)cpu.r[RCX]) forbidden(i);
  cpu.r[RAX] = 7;
  cpu.r[RDX] = 0;
  NEXT;
}

enum { CALENDAR, STEADY };
static u64 skipped;
static u64 now(u32 kind) { return (u64)(host_clock(kind) * 1e6) + skipped; }

HANDLER(read_counter) {
  u64 ticks = now(STEADY);
  cpu.r[RAX] = (u32)ticks;
  cpu.r[RDX] = ticks >> 32;
  if (i->kind) cpu.r[RCX] = 0;
  NEXT;
}

HANDLER(draw) {
  u64 value;
  scatter(&value, sizeof value);
  put(i->src, value, i->size);
  keep_given(CF);
  NEXT;
}

HANDLER(read_segment) { put(i->src, cpu.r[FS + i->kind], i->size); NEXT; }
HANDLER(write_segment) { cpu.r[FS + i->kind] = get(i->src, i->size); NEXT; }
HANDLER(read_selector) { u64 value = i->kind == 1 ? 0x33 : i->kind == 2 ? 0x2b : 0; if (i->mode & MEMORY) store_slowly(i, address(i), value, 2); else put(i->src, value, i->size); NEXT; }
HANDLER(zero_general) { cpu.r[i->dst] = 0; NEXT; }

enum { IMAGE = 832, LEGACY_IMAGE = 512 };

static u8 occupied(void) {
  u8 bits = 0;
  for (int k = 0; k < 8; k++) bits |= !fpu.empty[k] << k;
  return bits;
}

static void pack_state(u8 *image) {
  poke(image, fpu.control, 2);
  poke(image + 2, fpu_status(), 2);
  poke(image + 4, occupied(), 1);
  poke(image + 24, cpu.mxcsr, 4);
  poke(image + 28, 0xffff, 4);
  for (int k = 0; k < 8; k++) copy(image + 32 + k * 16, &fpu.at[slot(k)], 10);
  for (int k = 0; k < 16; k++) copy(image + 160 + k * 16, &cpu.v[k].h[0], 16);
}

static void pack_upper(u8 *image) {
  poke(image + 512, 7, 8);
  for (int k = 0; k < 16; k++) copy(image + 576 + k * 16, &cpu.v[k].h[1], 16);
}

static void unpack_fpu(const u8 *image) {
  fpu.control = (u16)((peek(image, 2) & 0x1f3f) | 0x40);
  set_fpu_status((u16)peek(image + 2, 2));
  for (int k = 0; k < 8; k++) fpu.empty[k] = !(image[4] >> k & 1);
  for (int k = 0; k < 8; k++) copy(&fpu.at[slot(k)], image + 32 + k * 16, 10);
}

static void unpack_lower(const u8 *image) {
  for (int k = 0; k < 16; k++) copy(&cpu.v[k].h[0], image + 160 + k * 16, 16);
}

static void unpack_upper(const u8 *image) {
  for (int k = 0; k < 16; k++) copy(&cpu.v[k].h[1], image + 576 + k * 16, 16);
}

HANDLER(save_state) {
  u8 image[IMAGE] = { 0 };
  u64 at = address(i), wanted = cpu.r[RAX] & 7;
  if (at & (i->kind ? 63 : 15)) forbidden(i);
  if (i->kind) load_bytes(i, at, image, IMAGE);
  pack_state(image);
  if (i->kind && wanted & 4) pack_upper(image);
  if (i->kind) poke(image + 512, wanted, 8);
  store_bytes(i, at, image, i->kind ? IMAGE : 416);
  NEXT;
}

HANDLER(load_state) {
  u8 image[IMAGE] = { 0 };
  u64 at = address(i), wanted = i->kind ? cpu.r[RAX] & 7 : 3;
  if (at & (i->kind ? 63 : 15)) forbidden(i);
  load_bytes(i, at, image, i->kind ? IMAGE : LEGACY_IMAGE);
  u64 held = i->kind ? peek(image + 512, 8) : 3;
  if (peek(image + 24, 4) >> 16) forbidden(i);
  if (wanted & 6) cpu.mxcsr = (u32)peek(image + 24, 4);
  if (wanted & 1) held & 1 ? unpack_fpu(image) : reset_fpu();
  if (wanted & 2 && !(held & 2)) fill(image + 160, 0, 256);
  if (wanted & 4 && !(held & 4)) fill(image + 576, 0, 256);
  if (wanted & 2) unpack_lower(image);
  if (wanted & 4) unpack_upper(image);
  NEXT;
}

HANDLER(empty_fpu) {
  fill(fpu.empty, 1, 8);
  fpu.top = 0;
  NEXT;
}
