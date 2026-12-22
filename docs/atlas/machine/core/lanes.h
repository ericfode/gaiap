#pragma once
#include "float.h"

typedef void (*Lanes)(Half *to, const Half *a, const Half *b, int imm);

#define LANES(name) static void name(Half *to, const Half *a, const Half *b, int imm)
#define EACH(name, field, count, value) LANES(name) { for (int k = 0; k < count; k++) to->field[k] = value; }
#define JOIN(name, field, count, op) \
  LANES(name) { \
    for (int k = 0; k < count; k++) { \
      const Half *s = k < count / 2 ? a : b; \
      int n = k * 2 % count; \
      to->field[k] = op(s->field[n], s->field[n + 1]); \
    } \
  }

static i32 clamp(i32 value, i32 low, i32 high) { return value < low ? low : value > high ? high : value; }
static i32 fit_b(i32 value) { return clamp(value, -128, 127); }
static i32 fit_w(i32 value) { return clamp(value, -32768, 32767); }
static i32 fit_ub(i32 value) { return clamp(value, 0, 255); }
static i32 fit_uw(i32 value) { return clamp(value, 0, 65535); }
static u32 plain_sum(u32 a, u32 b) { return a + b; }
static u32 plain_rest(u32 a, u32 b) { return a - b; }
static i32 fit_sum(i32 a, i32 b) { return fit_w(a + b); }
static i32 fit_rest(i32 a, i32 b) { return fit_w(a - b); }

EACH(paddb, b, 16, a->b[k] + b->b[k])
EACH(paddw, w, 8, a->w[k] + b->w[k])
EACH(paddd, d, 4, a->d[k] + b->d[k])
EACH(paddq, q, 2, a->q[k] + b->q[k])
EACH(psubb, b, 16, a->b[k] - b->b[k])
EACH(psubw, w, 8, a->w[k] - b->w[k])
EACH(psubd, d, 4, a->d[k] - b->d[k])
EACH(psubq, q, 2, a->q[k] - b->q[k])
EACH(paddsb, B, 16, fit_b(a->B[k] + b->B[k]))
EACH(paddsw, W, 8, fit_w(a->W[k] + b->W[k]))
EACH(paddusb, b, 16, fit_ub(a->b[k] + b->b[k]))
EACH(paddusw, w, 8, fit_uw(a->w[k] + b->w[k]))
EACH(psubsb, B, 16, fit_b(a->B[k] - b->B[k]))
EACH(psubsw, W, 8, fit_w(a->W[k] - b->W[k]))
EACH(psubusb, b, 16, fit_ub(a->b[k] - b->b[k]))
EACH(psubusw, w, 8, fit_uw(a->w[k] - b->w[k]))
EACH(pavgb, b, 16, (a->b[k] + b->b[k] + 1) >> 1)
EACH(pavgw, w, 8, (a->w[k] + b->w[k] + 1) >> 1)
EACH(pminub, b, 16, LEAST(a->b[k], b->b[k]))
EACH(pminuw, w, 8, LEAST(a->w[k], b->w[k]))
EACH(pminud, d, 4, LEAST(a->d[k], b->d[k]))
EACH(pminsb, B, 16, LEAST(a->B[k], b->B[k]))
EACH(pminsw, W, 8, LEAST(a->W[k], b->W[k]))
EACH(pminsd, D, 4, LEAST(a->D[k], b->D[k]))
EACH(pmaxub, b, 16, MOST(a->b[k], b->b[k]))
EACH(pmaxuw, w, 8, MOST(a->w[k], b->w[k]))
EACH(pmaxud, d, 4, MOST(a->d[k], b->d[k]))
EACH(pmaxsb, B, 16, MOST(a->B[k], b->B[k]))
EACH(pmaxsw, W, 8, MOST(a->W[k], b->W[k]))
EACH(pmaxsd, D, 4, MOST(a->D[k], b->D[k]))
EACH(pcmpeqb, B, 16, -(a->b[k] == b->b[k]))
EACH(pcmpeqw, W, 8, -(a->w[k] == b->w[k]))
EACH(pcmpeqd, D, 4, -(a->d[k] == b->d[k]))
EACH(pcmpeqq, Q, 2, -(i64)(a->q[k] == b->q[k]))
EACH(pcmpgtb, B, 16, -(a->B[k] > b->B[k]))
EACH(pcmpgtw, W, 8, -(a->W[k] > b->W[k]))
EACH(pcmpgtd, D, 4, -(a->D[k] > b->D[k]))
EACH(pcmpgtq, Q, 2, -(i64)(a->Q[k] > b->Q[k]))
EACH(pmullw, w, 8, (u32)a->w[k] * b->w[k])
EACH(pmulld, d, 4, a->d[k] * b->d[k])
EACH(pmulhw, w, 8, (i32)a->W[k] * b->W[k] >> 16)
EACH(pmulhuw, w, 8, (u32)a->w[k] * b->w[k] >> 16)
EACH(pmulhrsw, w, 8, (((i32)a->W[k] * b->W[k] >> 14) + 1) >> 1)
EACH(pmuludq, q, 2, (u64)a->d[k * 2] * b->d[k * 2])
EACH(pmuldq, Q, 2, (i64)a->D[k * 2] * b->D[k * 2])
EACH(pmaddwd, d, 4, (u32)(a->W[k * 2] * b->W[k * 2]) + (u32)(a->W[k * 2 + 1] * b->W[k * 2 + 1]))
EACH(pmaddubsw, W, 8, fit_w(a->b[k * 2] * b->B[k * 2] + a->b[k * 2 + 1] * b->B[k * 2 + 1]))
EACH(pand, q, 2, a->q[k] & b->q[k])
EACH(pandn, q, 2, ~a->q[k] & b->q[k])
EACH(por, q, 2, a->q[k] | b->q[k])
EACH(pxor, q, 2, a->q[k] ^ b->q[k])
EACH(pabsb, b, 16, b->B[k] < 0 ? -b->B[k] : b->B[k])
EACH(pabsw, w, 8, b->W[k] < 0 ? -b->W[k] : b->W[k])
EACH(pabsd, d, 4, b->D[k] < 0 ? -b->d[k] : b->d[k])
EACH(psignb, b, 16, b->B[k] < 0 ? -a->b[k] : b->b[k] ? a->b[k] : 0)
EACH(psignw, w, 8, b->W[k] < 0 ? -a->w[k] : b->w[k] ? a->w[k] : 0)
EACH(psignd, d, 4, b->D[k] < 0 ? -a->d[k] : b->d[k] ? a->d[k] : 0)
JOIN(phaddw, w, 8, plain_sum)
JOIN(phaddd, d, 4, plain_sum)
JOIN(phaddsw, W, 8, fit_sum)
JOIN(phsubw, w, 8, plain_rest)
JOIN(phsubd, d, 4, plain_rest)
JOIN(phsubsw, W, 8, fit_rest)

EACH(punpcklbw, b, 16, (k & 1 ? b : a)->b[k / 2])
EACH(punpcklwd, w, 8, (k & 1 ? b : a)->w[k / 2])
EACH(punpckldq, d, 4, (k & 1 ? b : a)->d[k / 2])
EACH(punpcklqdq, q, 2, (k & 1 ? b : a)->q[0])
EACH(punpckhbw, b, 16, (k & 1 ? b : a)->b[k / 2 + 8])
EACH(punpckhwd, w, 8, (k & 1 ? b : a)->w[k / 2 + 4])
EACH(punpckhdq, d, 4, (k & 1 ? b : a)->d[k / 2 + 2])
EACH(punpckhqdq, q, 2, (k & 1 ? b : a)->q[1])
EACH(packsswb, B, 16, fit_b((k < 8 ? a : b)->W[k & 7]))
EACH(packssdw, W, 8, fit_w((k < 4 ? a : b)->D[k & 3]))
EACH(packuswb, b, 16, fit_ub((k < 8 ? a : b)->W[k & 7]))
EACH(packusdw, w, 8, fit_uw((k < 4 ? a : b)->D[k & 3]))
EACH(pshufb, b, 16, b->b[k] & 128 ? 0 : a->b[b->b[k] & 15])
EACH(pshufd, d, 4, b->d[imm >> k * 2 & 3])
EACH(pshuflw, w, 8, b->w[k < 4 ? imm >> k * 2 & 3 : k])
EACH(pshufhw, w, 8, b->w[k < 4 ? k : 4 + (imm >> (k - 4) * 2 & 3)])
EACH(shufps, d, 4, (k < 2 ? a : b)->d[imm >> k * 2 & 3])
EACH(shufpd, q, 2, (k ? b : a)->q[imm >> k & 1])
EACH(palignr, b, 16, k + imm < 16 ? b->b[k + imm] : k + imm < 32 ? a->b[k + imm - 16] : 0)
EACH(pslldq, b, 16, k >= imm ? b->b[k - imm] : 0)
EACH(psrldq, b, 16, k + imm < 16 ? b->b[k + imm] : 0)
EACH(pblendw, w, 8, (imm >> k & 1 ? b : a)->w[k])
EACH(blendd, d, 4, (imm >> k & 1 ? b : a)->d[k])
EACH(blendq, q, 2, (imm >> k & 1 ? b : a)->q[k])
EACH(permute_f, d, 4, a->d[b->d[k] & 3])
EACH(permute_d, q, 2, a->q[b->q[k] >> 1 & 1])
EACH(permute_di, q, 2, b->q[imm >> k & 1])
EACH(movsldup, d, 4, b->d[k & 2])
EACH(movshdup, d, 4, b->d[k | 1])
EACH(movddup, q, 2, b->q[0])
EACH(movhlps, q, 2, k ? a->q[1] : b->q[1])
EACH(movlhps, q, 2, k ? b->q[0] : a->q[0])
EACH(low_from_memory, q, 2, k ? a->q[1] : b->q[0])
EACH(just_low, q, 2, k ? 0 : b->q[0])

EACH(psllw, w, 8, b->q[0] > 15 ? 0 : a->w[k] << b->q[0])
EACH(pslld, d, 4, b->q[0] > 31 ? 0 : a->d[k] << b->q[0])
EACH(psllq, q, 2, b->q[0] > 63 ? 0 : a->q[k] << b->q[0])
EACH(psrlw, w, 8, b->q[0] > 15 ? 0 : a->w[k] >> b->q[0])
EACH(psrld, d, 4, b->q[0] > 31 ? 0 : a->d[k] >> b->q[0])
EACH(psrlq, q, 2, b->q[0] > 63 ? 0 : a->q[k] >> b->q[0])
EACH(psraw, W, 8, a->W[k] >> LEAST(b->q[0], 15))
EACH(psrad, D, 4, a->D[k] >> LEAST(b->q[0], 31))
EACH(sllvd, d, 4, b->d[k] > 31 ? 0 : a->d[k] << b->d[k])
EACH(sllvq, q, 2, b->q[k] > 63 ? 0 : a->q[k] << b->q[k])
EACH(srlvd, d, 4, b->d[k] > 31 ? 0 : a->d[k] >> b->d[k])
EACH(srlvq, q, 2, b->q[k] > 63 ? 0 : a->q[k] >> b->q[k])
EACH(sravd, D, 4, a->D[k] >> LEAST(b->d[k], 31))

#define ARITHMETIC(name) \
  EACH(name##_ps, d, 4, name##_f(a->d[k], b->d[k])) \
  EACH(name##_pd, q, 2, name##_d(a->q[k], b->q[k])) \
  LANES(name##_ss) { *to = *a; to->d[0] = name##_f(a->d[0], b->d[0]); } \
  LANES(name##_sd) { *to = *a; to->q[0] = name##_d(a->q[0], b->q[0]); }
ARITHMETIC(plus)
ARITHMETIC(minus)
ARITHMETIC(times)
ARITHMETIC(over)
ARITHMETIC(least)
ARITHMETIC(most)

EACH(sqrt_ps, d, 4, root_f(b->d[k]))
EACH(sqrt_pd, q, 2, root_d(b->q[k]))
LANES(sqrt_ss) { *to = *a; to->d[0] = root_f(b->d[0]); }
LANES(sqrt_sd) { *to = *a; to->q[0] = root_d(b->q[0]); }
#define ONE_F 0x3f800000u
EACH(rcp_ps, d, 4, over_f(ONE_F, b->d[k]))
EACH(rsqrt_ps, d, 4, over_f(ONE_F, root_f(b->d[k])))
LANES(rcp_ss) { *to = *a; to->d[0] = over_f(ONE_F, b->d[0]); }
LANES(rsqrt_ss) { *to = *a; to->d[0] = over_f(ONE_F, root_f(b->d[0])); }
EACH(cmp_ps, D, 4, -!!compare_f(a->d[k], b->d[k], imm))
EACH(cmp_pd, Q, 2, -(i64)!!compare_d(a->q[k], b->q[k], imm))
LANES(cmp_ss) { *to = *a; to->D[0] = -!!compare_f(a->d[0], b->d[0], imm); }
LANES(cmp_sd) { *to = *a; to->Q[0] = -(i64)!!compare_d(a->q[0], b->q[0], imm); }
EACH(round_ps, d, 4, round_f(b->d[k], imm))
EACH(round_pd, q, 2, round_d(b->q[k], imm))
LANES(round_ss) { *to = *a; to->d[0] = round_f(b->d[0], imm); }
LANES(round_sd) { *to = *a; to->q[0] = round_d(b->q[0], imm); }
JOIN(hadd_ps, d, 4, plus_f)
JOIN(hadd_pd, q, 2, plus_d)
JOIN(hsub_ps, d, 4, minus_f)
JOIN(hsub_pd, q, 2, minus_d)
EACH(addsub_ps, d, 4, k & 1 ? plus_f(a->d[k], b->d[k]) : minus_f(a->d[k], b->d[k]))
EACH(addsub_pd, q, 2, k & 1 ? plus_d(a->q[k], b->q[k]) : minus_d(a->q[k], b->q[k]))
EACH(cvtdq2ps, f, 4, (float)b->D[k])
EACH(cvtps2dq, d, 4, (u32)to_int(b->f[k], rounding(), 4))
EACH(cvttps2dq, d, 4, (u32)to_int(b->f[k], ZERO, 4))
LANES(cvtss2sd) { *to = *a; to->q[0] = grow_float(b->d[0]); }
LANES(cvtsd2ss) { *to = *a; to->d[0] = shrink_double(b->q[0]); }

LANES(psadbw) {
  for (int k = 0; k < 2; k++) {
    u32 sum = 0;
    for (int n = k * 8; n < k * 8 + 8; n++) sum += a->b[n] > b->b[n] ? a->b[n] - b->b[n] : b->b[n] - a->b[n];
    to->q[k] = sum;
  }
}

LANES(mpsadbw) {
  int from = (imm >> 2 & 1) * 4, with = (imm & 3) * 4;
  for (int k = 0; k < 8; k++) {
    u32 sum = 0;
    for (int n = 0; n < 4; n++) {
      int d = a->b[from + k + n] - b->b[with + n];
      sum += d < 0 ? -d : d;
    }
    to->w[k] = sum;
  }
}

LANES(phminposuw) {
  int best = 0;
  for (int k = 1; k < 8; k++) if (b->w[k] < b->w[best]) best = k;
  *to = (Half){ .w = { b->w[best], best } };
}

LANES(dpps) {
  u32 part[4];
  for (int k = 0; k < 4; k++) part[k] = imm >> (4 + k) & 1 ? times_f(a->d[k], b->d[k]) : 0;
  u32 sum = plus_f(plus_f(part[0], part[1]), plus_f(part[2], part[3]));
  for (int k = 0; k < 4; k++) to->d[k] = imm >> k & 1 ? sum : 0;
}

LANES(dppd) {
  u64 low = imm & 16 ? times_d(a->q[0], b->q[0]) : 0, high = imm & 32 ? times_d(a->q[1], b->q[1]) : 0;
  u64 sum = plus_d(low, high);
  for (int k = 0; k < 2; k++) to->q[k] = imm >> k & 1 ? sum : 0;
}

LANES(insertps) {
  *to = *a;
  to->d[imm >> 4 & 3] = b->d[imm >> 6];
  for (int k = 0; k < 4; k++) if (imm >> k & 1) to->d[k] = 0;
}

LANES(insertps_low) { insertps(to, a, b, imm & 63); }

LANES(pclmulqdq) {
  u64 x = a->q[imm & 1], y = b->q[imm >> 4 & 1], low = 0, high = 0;
  for (int k = 0; k < 64; k++) {
    if (!(y >> k & 1)) continue;
    low ^= x << k;
    high ^= k ? x >> (64 - k) : 0;
  }
  *to = (Half){ .q = { low, high } };
}

static int text_length(const Half *text, i64 given, int imm) {
  int most = imm & 1 ? 8 : 16, n = 0;
  if (imm & 256) return (int)LEAST(given < 0 ? -(u64)given : (u64)given, (u64)most);
  while (n < most && (imm & 1 ? text->w[n] : text->b[n])) n++;
  return n;
}

static i32 letter(const Half *text, int n, int imm) {
  switch (imm & 3) {
    case 0: return text->b[n];
    case 1: return text->w[n];
    case 2: return text->B[n];
    default: return text->W[n];
  }
}

static int text_match(const Half *a, const Half *b, int na, int nb, int at, int imm) {
  int most = imm & 1 ? 8 : 16;
  switch (imm >> 2 & 3) {
    case 0:
      for (int k = 0; k < na; k++) if (at < nb && letter(a, k, imm) == letter(b, at, imm)) return 1;
      return 0;
    case 1:
      for (int k = 0; k + 1 < na; k += 2) if (at < nb && letter(a, k, imm) <= letter(b, at, imm) && letter(b, at, imm) <= letter(a, k + 1, imm)) return 1;
      return 0;
    case 2:
      return at < na && at < nb ? letter(a, at, imm) == letter(b, at, imm) : at >= na && at >= nb;
    default:
      for (int k = 0; k < na && at + k < most; k++) if (at + k >= nb || letter(a, k, imm) != letter(b, at + k, imm)) return 0;
      return 1;
  }
}

static u32 text_mask(const Half *a, const Half *b, int na, int nb, int imm) {
  int most = imm & 1 ? 8 : 16;
  u32 mask = 0;
  for (int k = 0; k < most; k++) mask |= (u32)text_match(a, b, na, nb, k, imm) << k;
  if (imm >> 4 & 1) mask ^= imm >> 5 & 1 ? (1u << nb) - 1 : (1u << most) - 1;
  return mask;
}
