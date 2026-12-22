#pragma once
#include "vector.h"

enum { P0, P66, PF3, PF2 };
enum { ALL = 0, HALVED = 0x82, QUARTERED = 0x84, EIGHTHS = 0x88, DOUBLED = 0x81 };
enum {
  BYTE = 1, PLAIN = 2, SHORT = 4, LONG = 8, SINGLE = 16, MODERN = 32, CLASSIC = 64, AWAY = 128, NEAR = 256,
  FREE = 512, STRICT = 1024, W0 = 2048, W1 = 4096, SWAP = 8192, TWIN = 16384, GENERAL = 32768, MASKED = 65536,
};

typedef struct {
  u8 prefix, map, code, width, kind, step;
  u32 rules;
  Run run;
  const void *with;
} Row;

#define LOADS(prefix, code, rules) \
  { prefix, 1, code, ALL, 0, 0, PLAIN | AWAY | TWIN | rules, load16, load32 }, { prefix, 1, code, ALL, 0, 0, PLAIN | NEAR, move_vector, 0 }
#define STORES(prefix, code, rules) \
  { prefix, 1, code, ALL, 0, 0, PLAIN | AWAY | TWIN | rules, store16, store32 }, { prefix, 1, code, ALL, 0, 0, PLAIN | NEAR | SWAP, move_vector, 0 }
#define LANE(prefix, map, code, name, rules) { prefix, map, code, ALL, 0, 0, rules, lanes, name }
#define PART(prefix, map, code, name, width, rules) { prefix, map, code, width, 0, 0, SINGLE | rules, lanes, name }
#define FLOATS(code, name) \
  LANE(P0, 1, code, name##_ps, 0), LANE(P66, 1, code, name##_pd, 0), PART(PF3, 1, code, name##_ss, 4, 0), PART(PF2, 1, code, name##_sd, 8, 0)
#define INTS(code, name) LANE(P66, 1, code, name, 0)
#define COUNTED(code, name) { P66, 1, code, 16, 0, 0, 0, lanes_count, name }
#define MORE(code, name) LANE(P66, 2, code, name, 0)
#define WIDER(code, from, to, width, flag) { P66, 2, code, width, from | flag, to, PLAIN, whole, widen_lanes }
#define SPREAD(code, width, rules) { P66, 2, code, width, 0, 0, PLAIN | MODERN | W0 | rules, whole, spread }
#define MASKING_ROW(code, run, lane, rules) { P66, 2, code, ALL, lane, 0, MODERN | AWAY | rules, run, 0 }

static const Row rows[] = {
  LOADS(P0, 0x10, FREE), LOADS(P66, 0x10, FREE), STORES(P0, 0x11, FREE), STORES(P66, 0x11, FREE),
  LOADS(P0, 0x28, STRICT), LOADS(P66, 0x28, STRICT), STORES(P0, 0x29, STRICT), STORES(P66, 0x29, STRICT),
  LOADS(P66, 0x6f, STRICT), LOADS(PF3, 0x6f, FREE), STORES(P66, 0x7f, STRICT), STORES(PF3, 0x7f, FREE),
  { P0, 1, 0x2b, ALL, 0, 0, PLAIN | AWAY | TWIN | STRICT, store16, store32 },
  { P66, 1, 0x2b, ALL, 0, 0, PLAIN | AWAY | TWIN | STRICT, store16, store32 },
  { P66, 1, 0xe7, ALL, 0, 0, PLAIN | AWAY | TWIN | STRICT, store16, store32 },
  { PF2, 1, 0xf0, ALL, 0, 0, PLAIN | AWAY | TWIN | FREE, load16, load32 },
  { P66, 2, 0x2a, ALL, 0, 0, PLAIN | AWAY | TWIN | STRICT, load16, load32 },
  { PF3, 1, 0x10, 4, 0, 0, PLAIN | AWAY | SINGLE, load4_low, 0 },
  { PF3, 1, 0x10, 4, 0, 0, NEAR | SINGLE, merge_single, 0 },
  { PF2, 1, 0x10, 8, 0, 0, PLAIN | AWAY | SINGLE, load8_low, 0 },
  { PF2, 1, 0x10, 8, 0, 0, NEAR | SINGLE, merge_double, 0 },
  { PF3, 1, 0x11, 4, 0, 0, PLAIN | AWAY | SINGLE, store4_low, 0 },
  { PF3, 1, 0x11, 4, 0, 0, NEAR | SINGLE | SWAP, merge_single, 0 },
  { PF2, 1, 0x11, 8, 0, 0, PLAIN | AWAY | SINGLE, store8_low, 0 },
  { PF2, 1, 0x11, 8, 0, 0, NEAR | SINGLE | SWAP, merge_double, 0 },
  { P0, 1, 0x12, 8, 0, 0, AWAY | SHORT, lanes, low_from_memory },
  { P66, 1, 0x12, 8, 0, 0, AWAY | SHORT, lanes, low_from_memory },
  LANE(P0, 1, 0x12, movhlps, NEAR | SHORT), LANE(PF3, 1, 0x12, movsldup, PLAIN),
  { PF2, 1, 0x12, DOUBLED, 0, 0, PLAIN, lanes, movddup },
  { P0, 1, 0x13, 8, 0, 0, PLAIN | AWAY | SHORT, store8_low, 0 },
  { P66, 1, 0x13, 8, 0, 0, PLAIN | AWAY | SHORT, store8_low, 0 },
  LANE(P0, 1, 0x14, punpckldq, 0), LANE(P66, 1, 0x14, punpcklqdq, 0), LANE(P0, 1, 0x15, punpckhdq, 0), LANE(P66, 1, 0x15, punpckhqdq, 0),
  { P0, 1, 0x16, 8, 0, 0, AWAY | SHORT, lanes, movlhps },
  { P66, 1, 0x16, 8, 0, 0, AWAY | SHORT, lanes, movlhps },
  LANE(P0, 1, 0x16, movlhps, NEAR | SHORT), LANE(PF3, 1, 0x16, movshdup, PLAIN),
  { P0, 1, 0x17, 8, 0, 0, PLAIN | AWAY | SHORT, store8_high, 0 },
  { P66, 1, 0x17, 8, 0, 0, PLAIN | AWAY | SHORT, store8_high, 0 },
  { PF3, 1, 0x2a, 4, 0, 0, GENERAL | SINGLE, convert_int, 0 },
  { PF2, 1, 0x2a, 8, 0, 0, GENERAL | SINGLE, convert_int, 0 },
  { PF3, 1, 0x2c, 4, 1, 0, GENERAL | SINGLE | PLAIN, convert_float, 0 },
  { PF2, 1, 0x2c, 8, 1, 0, GENERAL | SINGLE | PLAIN, convert_float, 0 },
  { PF3, 1, 0x2d, 4, 0, 0, GENERAL | SINGLE | PLAIN, convert_float, 0 },
  { PF2, 1, 0x2d, 8, 0, 0, GENERAL | SINGLE | PLAIN, convert_float, 0 },
  { P0, 1, 0x2e, 4, 0, 0, SINGLE | PLAIN, compare_scalar, 0 },
  { P66, 1, 0x2e, 8, 0, 0, SINGLE | PLAIN, compare_scalar, 0 },
  { P0, 1, 0x2f, 4, 0, 0, SINGLE | PLAIN, compare_scalar, 0 },
  { P66, 1, 0x2f, 8, 0, 0, SINGLE | PLAIN, compare_scalar, 0 },
  { P0, 1, 0x50, ALL, 0, 0, NEAR | PLAIN, signs_d, 0 },
  { P66, 1, 0x50, ALL, 0, 0, NEAR | PLAIN, signs_q, 0 },
  LANE(P0, 1, 0x51, sqrt_ps, PLAIN), LANE(P66, 1, 0x51, sqrt_pd, PLAIN), PART(PF3, 1, 0x51, sqrt_ss, 4, 0), PART(PF2, 1, 0x51, sqrt_sd, 8, 0),
  LANE(P0, 1, 0x52, rsqrt_ps, PLAIN), PART(PF3, 1, 0x52, rsqrt_ss, 4, 0), LANE(P0, 1, 0x53, rcp_ps, PLAIN), PART(PF3, 1, 0x53, rcp_ss, 4, 0),
  LANE(P0, 1, 0x54, pand, 0), LANE(P66, 1, 0x54, pand, 0), LANE(P0, 1, 0x55, pandn, 0), LANE(P66, 1, 0x55, pandn, 0),
  LANE(P0, 1, 0x56, por, 0), LANE(P66, 1, 0x56, por, 0), LANE(P0, 1, 0x57, pxor, 0), LANE(P66, 1, 0x57, pxor, 0),
  FLOATS(0x58, plus), FLOATS(0x59, times), FLOATS(0x5c, minus), FLOATS(0x5d, least), FLOATS(0x5e, over), FLOATS(0x5f, most),
  { P0, 1, 0x5a, HALVED, 0, 0, PLAIN, whole, widen_floats },
  { P66, 1, 0x5a, ALL, 0, 0, PLAIN, whole, narrow_floats },
  PART(PF3, 1, 0x5a, cvtss2sd, 4, 0), PART(PF2, 1, 0x5a, cvtsd2ss, 8, 0),
  LANE(P0, 1, 0x5b, cvtdq2ps, PLAIN), LANE(P66, 1, 0x5b, cvtps2dq, PLAIN), LANE(PF3, 1, 0x5b, cvttps2dq, PLAIN),
  INTS(0x60, punpcklbw), INTS(0x61, punpcklwd), INTS(0x62, punpckldq), INTS(0x63, packsswb), INTS(0x64, pcmpgtb), INTS(0x65, pcmpgtw), INTS(0x66, pcmpgtd),
  INTS(0x67, packuswb), INTS(0x68, punpckhbw), INTS(0x69, punpckhwd), INTS(0x6a, punpckhdq), INTS(0x6b, packssdw), INTS(0x6c, punpcklqdq), INTS(0x6d, punpckhqdq),
  { P66, 1, 0x6e, 0, 0, 0, GENERAL | PLAIN | SHORT, from_general, 0 },
  { P66, 1, 0x7e, 0, 0, 0, GENERAL | PLAIN | SHORT, to_general, 0 },
  { PF3, 1, 0x7e, 8, 0, 0, PLAIN | SHORT, lanes, just_low },
  LANE(P66, 1, 0x70, pshufd, BYTE | PLAIN), LANE(PF3, 1, 0x70, pshufhw, BYTE | PLAIN), LANE(PF2, 1, 0x70, pshuflw, BYTE | PLAIN),
  INTS(0x74, pcmpeqb), INTS(0x75, pcmpeqw), INTS(0x76, pcmpeqd),
  LANE(P66, 1, 0x7c, hadd_pd, 0), LANE(PF2, 1, 0x7c, hadd_ps, 0), LANE(P66, 1, 0x7d, hsub_pd, 0), LANE(PF2, 1, 0x7d, hsub_ps, 0),
  LANE(P0, 1, 0xc2, cmp_ps, BYTE), LANE(P66, 1, 0xc2, cmp_pd, BYTE), PART(PF3, 1, 0xc2, cmp_ss, 4, BYTE), PART(PF2, 1, 0xc2, cmp_sd, 8, BYTE),
  { P66, 1, 0xc4, 2, 0, 0, BYTE | SHORT, insert_lane, 0 },
  { P66, 1, 0xc5, 2, 0, 0, BYTE | SHORT | NEAR | PLAIN, extract_word, 0 },
  LANE(P0, 1, 0xc6, shufps, BYTE), { P66, 1, 0xc6, ALL, 0, 2, BYTE, lanes, shufpd },
  LANE(P66, 1, 0xd0, addsub_pd, 0), LANE(PF2, 1, 0xd0, addsub_ps, 0),
  COUNTED(0xd1, psrlw), COUNTED(0xd2, psrld), COUNTED(0xd3, psrlq), COUNTED(0xe1, psraw), COUNTED(0xe2, psrad), COUNTED(0xf1, psllw), COUNTED(0xf2, pslld), COUNTED(0xf3, psllq),
  INTS(0xd4, paddq), INTS(0xd5, pmullw), INTS(0xd8, psubusb), INTS(0xd9, psubusw), INTS(0xda, pminub), INTS(0xdb, pand), INTS(0xdc, paddusb), INTS(0xdd, paddusw),
  INTS(0xde, pmaxub), INTS(0xdf, pandn), INTS(0xe0, pavgb), INTS(0xe3, pavgw), INTS(0xe4, pmulhuw), INTS(0xe5, pmulhw), INTS(0xe8, psubsb), INTS(0xe9, psubsw),
  INTS(0xea, pminsw), INTS(0xeb, por), INTS(0xec, paddsb), INTS(0xed, paddsw), INTS(0xee, pmaxsw), INTS(0xef, pxor), INTS(0xf4, pmuludq), INTS(0xf5, pmaddwd),
  INTS(0xf6, psadbw), INTS(0xf8, psubb), INTS(0xf9, psubw), INTS(0xfa, psubd), INTS(0xfb, psubq), INTS(0xfc, paddb), INTS(0xfd, paddw), INTS(0xfe, paddd),
  { P66, 1, 0xd6, 8, 0, 0, PLAIN | AWAY | SHORT, store8_low, 0 },
  { P66, 1, 0xd6, 8, 0, 0, PLAIN | NEAR | SHORT | SWAP, lanes, just_low },
  { P66, 1, 0xd7, ALL, 0, 0, NEAR | PLAIN, signs_b, 0 },
  { PF3, 1, 0xe6, HALVED, 0, 0, PLAIN, whole, widen_ints },
  { P66, 1, 0xe6, ALL, 1, 0, PLAIN, whole, narrow_ints },
  { PF2, 1, 0xe6, ALL, 0, 0, PLAIN, whole, narrow_ints },
  { P66, 1, 0xf7, ALL, 0, 0, NEAR | PLAIN | SHORT, masked_bytes, 0 },

  MORE(0x00, pshufb), MORE(0x01, phaddw), MORE(0x02, phaddd), MORE(0x03, phaddsw), MORE(0x04, pmaddubsw), MORE(0x05, phsubw), MORE(0x06, phsubd), MORE(0x07, phsubsw),
  MORE(0x08, psignb), MORE(0x09, psignw), MORE(0x0a, psignd), MORE(0x0b, pmulhrsw),
  LANE(P66, 2, 0x0c, permute_f, MODERN | W0), LANE(P66, 2, 0x0d, permute_d, MODERN | W0),
  { P66, 2, 0x0e, ALL, 4, 0, MODERN | W0 | PLAIN, test_vector, 0 },
  { P66, 2, 0x0f, ALL, 8, 0, MODERN | W0 | PLAIN, test_vector, 0 },
  { P66, 2, 0x17, ALL, 0, 0, PLAIN, test_vector, 0 },
  { P66, 2, 0x10, ALL, 1, 0, CLASSIC, blend_by_mask, 0 },
  { P66, 2, 0x14, ALL, 4, 0, CLASSIC, blend_by_mask, 0 },
  { P66, 2, 0x15, ALL, 8, 0, CLASSIC, blend_by_mask, 0 },
  { P66, 2, 0x13, HALVED, 0, 0, MODERN | W0 | PLAIN, whole, halves_to_floats },
  { P66, 2, 0x16, ALL, 0, 0, MODERN | W0 | LONG, whole, permute_words },
  { P66, 2, 0x36, ALL, 0, 0, MODERN | W0 | LONG, whole, permute_words },
  SPREAD(0x18, 4, 0), SPREAD(0x19, 8, LONG), SPREAD(0x1a, 16, LONG | AWAY), SPREAD(0x58, 4, 0), SPREAD(0x59, 8, 0), SPREAD(0x5a, 16, LONG | AWAY), SPREAD(0x78, 1, 0), SPREAD(0x79, 2, 0),
  LANE(P66, 2, 0x1c, pabsb, PLAIN), LANE(P66, 2, 0x1d, pabsw, PLAIN), LANE(P66, 2, 0x1e, pabsd, PLAIN),
  WIDER(0x20, 1, 2, HALVED, 128), WIDER(0x21, 1, 4, QUARTERED, 128), WIDER(0x22, 1, 8, EIGHTHS, 128), WIDER(0x23, 2, 4, HALVED, 128), WIDER(0x24, 2, 8, QUARTERED, 128), WIDER(0x25, 4, 8, HALVED, 128),
  WIDER(0x30, 1, 2, HALVED, 0), WIDER(0x31, 1, 4, QUARTERED, 0), WIDER(0x32, 1, 8, EIGHTHS, 0), WIDER(0x33, 2, 4, HALVED, 0), WIDER(0x34, 2, 8, QUARTERED, 0), WIDER(0x35, 4, 8, HALVED, 0),
  MORE(0x28, pmuldq), MORE(0x29, pcmpeqq), MORE(0x2b, packusdw), MORE(0x37, pcmpgtq), MORE(0x38, pminsb), MORE(0x39, pminsd), MORE(0x3a, pminuw), MORE(0x3b, pminud),
  MORE(0x3c, pmaxsb), MORE(0x3d, pmaxsd), MORE(0x3e, pmaxuw), MORE(0x3f, pmaxud), MORE(0x40, pmulld), LANE(P66, 2, 0x41, phminposuw, PLAIN | SHORT),
  MASKING_ROW(0x2c, masked_load, 4, W0), MASKING_ROW(0x2d, masked_load, 8, W0), MASKING_ROW(0x2e, masked_store, 4, W0), MASKING_ROW(0x2f, masked_store, 8, W0),
  MASKING_ROW(0x8c, masked_load, 4, W0), MASKING_ROW(0x8c, masked_load, 8, W1), MASKING_ROW(0x8e, masked_store, 4, W0), MASKING_ROW(0x8e, masked_store, 8, W1),
  LANE(P66, 2, 0x45, srlvd, MODERN | W0), LANE(P66, 2, 0x45, srlvq, MODERN | W1), LANE(P66, 2, 0x46, sravd, MODERN | W0), LANE(P66, 2, 0x47, sllvd, MODERN | W0), LANE(P66, 2, 0x47, sllvq, MODERN | W1),

  { P66, 3, 0x00, ALL, 0, 0, MODERN | W1 | LONG | PLAIN | BYTE, whole, permute_quads },
  { P66, 3, 0x01, ALL, 0, 0, MODERN | W1 | LONG | PLAIN | BYTE, whole, permute_quads },
  { P66, 3, 0x02, ALL, 0, 4, MODERN | W0 | BYTE, lanes, blendd },
  { P66, 3, 0x0c, ALL, 0, 4, BYTE, lanes, blendd },
  { P66, 3, 0x0d, ALL, 0, 2, BYTE, lanes, blendq },
  LANE(P66, 3, 0x0e, pblendw, BYTE), LANE(P66, 3, 0x0f, palignr, BYTE), LANE(P66, 3, 0x04, pshufd, MODERN | W0 | PLAIN | BYTE),
  { P66, 3, 0x05, ALL, 0, 2, MODERN | W0 | PLAIN | BYTE, lanes, permute_di },
  { P66, 3, 0x06, ALL, 0, 0, MODERN | W0 | LONG | BYTE, whole, permute_halves },
  { P66, 3, 0x46, ALL, 0, 0, MODERN | W0 | LONG | BYTE, whole, permute_halves },
  LANE(P66, 3, 0x08, round_ps, PLAIN | BYTE), LANE(P66, 3, 0x09, round_pd, PLAIN | BYTE), PART(P66, 3, 0x0a, round_ss, 4, BYTE), PART(P66, 3, 0x0b, round_sd, 8, BYTE),
  { P66, 3, 0x14, 1, 0, 0, PLAIN | SHORT | BYTE, extract_lane, 0 },
  { P66, 3, 0x15, 2, 0, 0, PLAIN | SHORT | BYTE, extract_lane, 0 },
  { P66, 3, 0x16, 4, 0, 0, PLAIN | SHORT | BYTE | W0, extract_lane, 0 },
  { P66, 3, 0x16, 8, 0, 0, PLAIN | SHORT | BYTE | W1, extract_lane, 0 },
  { P66, 3, 0x17, 4, 0, 0, PLAIN | SHORT | BYTE, extract_lane, 0 },
  { P66, 3, 0x20, 1, 0, 0, SHORT | BYTE, insert_lane, 0 },
  { P66, 3, 0x22, 4, 0, 0, SHORT | BYTE | W0, insert_lane, 0 },
  { P66, 3, 0x22, 8, 0, 0, SHORT | BYTE | W1, insert_lane, 0 },
  { P66, 3, 0x21, 4, 0, 0, SHORT | BYTE | AWAY, lanes, insertps_low },
  LANE(P66, 3, 0x21, insertps, SHORT | BYTE | NEAR),
  { P66, 3, 0x18, 16, 0, 0, MODERN | W0 | LONG | BYTE, whole, insert_half },
  { P66, 3, 0x38, 16, 0, 0, MODERN | W0 | LONG | BYTE, whole, insert_half },
  { P66, 3, 0x19, 16, 0, 0, MODERN | W0 | LONG | BYTE | PLAIN, extract_half, 0 },
  { P66, 3, 0x39, 16, 0, 0, MODERN | W0 | LONG | BYTE | PLAIN, extract_half, 0 },
  { P66, 3, 0x1d, HALVED, 0, 0, MODERN | W0 | BYTE | PLAIN, floats_to_halves, 0 },
  LANE(P66, 3, 0x40, dpps, BYTE), LANE(P66, 3, 0x41, dppd, BYTE | SHORT), { P66, 3, 0x42, ALL, 0, 3, BYTE, lanes, mpsadbw }, LANE(P66, 3, 0x44, pclmulqdq, BYTE | SHORT),
  { P66, 3, 0x4a, ALL, 4, 0, MODERN | W0 | BYTE | MASKED, blend_by_mask, 0 },
  { P66, 3, 0x4b, ALL, 8, 0, MODERN | W0 | BYTE | MASKED, blend_by_mask, 0 },
  { P66, 3, 0x4c, ALL, 1, 0, MODERN | W0 | BYTE | MASKED, blend_by_mask, 0 },
  { P66, 3, 0x60, 16, 2, 0, PLAIN | SHORT | BYTE | FREE | GENERAL, text_index, 0 },
  { P66, 3, 0x61, 16, 3, 0, PLAIN | SHORT | BYTE | FREE | GENERAL, text_index, 0 },
  { P66, 3, 0x62, 16, 0, 0, PLAIN | SHORT | BYTE | FREE | GENERAL, text_index, 0 },
  { P66, 3, 0x63, 16, 1, 0, PLAIN | SHORT | BYTE | FREE | GENERAL, text_index, 0 },
};

static u16 first_row[4][4][256], later_row[COUNT(rows)];

static void index_rows(void) {
  for (u32 k = COUNT(rows); k--;) {
    u16 *head = &first_row[rows[k].prefix][rows[k].map][rows[k].code];
    later_row[k] = *head;
    *head = (u16)(k + 1);
  }
}
