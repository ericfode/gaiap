#include <emmintrin.h>
#include <stdint.h>
#include <stdio.h>

enum { SIZE = 1 << 16, ROUNDS = 40 };
static _Alignas(16) uint8_t left[SIZE], right[SIZE];

static void show(const char *name, __m128i value) {
  uint64_t half[2];
  _mm_storeu_si128((__m128i *)half, value);
  printf("%-8s %016llx%016llx\n", name, (unsigned long long)half[1], (unsigned long long)half[0]);
}

static void scatter(void) {
  uint32_t state = 1;
  for (int k = 0; k < SIZE; k++) {
    state = state * 1103515245 + 12345;
    left[k] = (uint8_t)(state >> 16);
    right[k] = (uint8_t)(state >> 24);
  }
}

int main(void) {
  scatter();
  const __m128i none = _mm_setzero_si128();
  __m128i apart = none, sums = none, mix = _mm_set1_epi32(0x13579bdf);
  for (int round = 0; round < ROUNDS; round++)
    for (int k = 0; k < SIZE; k += 16) {
      __m128i a = _mm_load_si128((const __m128i *)(left + k)), b = _mm_loadu_si128((const __m128i *)(right + k));
      apart = _mm_add_epi64(apart, _mm_sad_epu8(a, b));
      sums = _mm_add_epi32(sums, _mm_madd_epi16(_mm_unpacklo_epi8(a, none), _mm_unpackhi_epi8(b, none)));
      mix = _mm_xor_si128(_mm_mullo_epi16(mix, a), _mm_srli_epi32(_mm_add_epi32(mix, b), 3));
      mix = _mm_add_epi16(_mm_shuffle_epi32(mix, 0x39), _mm_packus_epi16(sums, _mm_max_epi16(a, _mm_avg_epu8(a, b))));
      if (_mm_movemask_epi8(_mm_cmpeq_epi8(a, b)) & 1) sums = _mm_subs_epu8(sums, mix);
    }
  show("apart", apart);
  show("sums", sums);
  show("mix", mix);
}
