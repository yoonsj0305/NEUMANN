/* Measurement tool (not an engine): nsub.search._fresh in work-unit mode, same order, same first term per vector, same
   count of operation applications, same deadline test points. It performs the same logical enumeration; what it does not
   do is recompute what cannot matter: a level that is certain to be cut by the deadline or that is the last allowed level
   is only compared with the target (its vectors would never be read again), while its applications are still counted.
   All admitted values are integers in [0, 1e15] < 2^53, so double arithmetic is exact (floor(a/b) included).
   Version 2 (2026-12-22): vector instructions and prefetching (same results), and three more outputs that let a caller answer
   a repeated call without enumerating again: the last deadline test passed, and the sizes of the finished levels.
   Verified call by call against the recorded C-4 and C-5 runs by l3pc_fast.py verify. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include <immintrin.h>

#define LM 16
#define BOUND 1e15
#define BLK 16                                                     /* right-hand vectors per batch */
typedef struct { double v[LM]; } __attribute__((aligned(64))) vec;
typedef struct { uint32_t a, b; uint8_t op, z, zero; } node;      /* op: 0-4 unary, 5-11 binary, 100+i leaf i; zero: some value is 0 */
typedef struct { __m512d lo, hi; } v2;

static vec *V; static node *N; static double *K; static uint64_t *H;
static size_t hcap, n;
static const size_t VMAX = 24000000;                               /* about 4 GiB of vectors, nodes and index; beyond it the call is refused */
static __mmask8 M0, M1;

static void init(void) {
    if (V) return;
    V = mmap(0, VMAX * sizeof(vec), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    N = mmap(0, VMAX * sizeof(node), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    K = mmap(0, VMAX * sizeof(double), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
}

static inline uint64_t hashv(v2 w) {
    const __m512i c0 = _mm512_set_epi64(0x9E3779B97F4A7C15ll, 0xC2B2AE3D27D4EB4Fll, 0x165667B19E3779F9ll, 0xD6E8FEB86659FD93ll,
        0xA0761D6478BD642Fll, 0xE7037ED1A0B428DBll, 0x8EBC6AF09C88C6E3ll, 0x589965CC75374CC3ll);
    const __m512i c1 = _mm512_set_epi64(0x1D8E4E27C47D124Fll, 0xEB44ACCAB455D165ll, 0x9FB21C651E98DF25ll, 0xCB9C59B3F9F87D4Dll,
        0xAEF17502108EF2D9ll, 0xF1357AEA2E62A9C5ll, 0x2545F4914F6CDD1Dll, 0xD1342543DE82EF95ll);
    uint64_t h = (uint64_t)_mm512_reduce_add_epi64(_mm512_add_epi64(_mm512_mullo_epi64(_mm512_cvttpd_epi64(w.lo), c0),
                                                                    _mm512_mullo_epi64(_mm512_cvttpd_epi64(w.hi), c1)));
    h ^= h >> 32; h *= 0xD6E8FEB86659FD93ull; h ^= h >> 32; h *= 0xD6E8FEB86659FD93ull; h ^= h >> 32;
    return h;
}
static inline v2 ld(const vec *a) { return (v2){_mm512_load_pd(a->v), _mm512_load_pd(a->v + 8)}; }
static inline int eq2(v2 a, const vec *b) {
    return !(_mm512_cmp_pd_mask(a.lo, _mm512_load_pd(b->v), _CMP_NEQ_UQ) | _mm512_cmp_pd_mask(a.hi, _mm512_load_pd(b->v + 8), _CMP_NEQ_UQ));
}
static inline int within(v2 a) {
    const __m512d B = _mm512_set1_pd(BOUND);
    return !(_mm512_cmp_pd_mask(a.lo, B, _CMP_GT_OQ) | _mm512_cmp_pd_mask(a.hi, B, _CMP_GT_OQ));
}
static inline int anyzero(v2 a) {
    const __m512d z = _mm512_setzero_pd();
    return (_mm512_mask_cmp_pd_mask(M0, a.lo, z, _CMP_EQ_OQ) | _mm512_mask_cmp_pd_mask(M1, a.hi, z, _CMP_EQ_OQ)) != 0;
}
static inline __m512d fl(__m512d x) { return _mm512_roundscale_pd(x, _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC); }

static inline int un(int op, v2 a, v2 *w) {                        /* 1 = admitted */
    const __m512d one = _mm512_set1_pd(1), h = _mm512_set1_pd(0.5), z = _mm512_setzero_pd();
    switch (op) {
    case 0: w->lo = _mm512_maskz_add_pd(M0, a.lo, one); w->hi = _mm512_maskz_add_pd(M1, a.hi, one); return within(*w);
    case 1: w->lo = _mm512_maskz_max_pd(M0, _mm512_sub_pd(a.lo, one), z); w->hi = _mm512_maskz_max_pd(M1, _mm512_sub_pd(a.hi, one), z); return 1;
    case 2: w->lo = _mm512_maskz_add_pd(M0, a.lo, a.lo); w->hi = _mm512_maskz_add_pd(M1, a.hi, a.hi); return within(*w);
    case 3: w->lo = fl(_mm512_maskz_mul_pd(M0, a.lo, h)); w->hi = fl(_mm512_maskz_mul_pd(M1, a.hi, h)); return 1;
    default: w->lo = _mm512_maskz_mul_pd(M0, a.lo, a.lo); w->hi = _mm512_maskz_mul_pd(M1, a.hi, a.hi); return within(*w);
    }
}
/* the seven binary results in operation order; returns the admitted ones as bits */
static inline unsigned seven(v2 a, v2 b, int bzero, v2 *w) {
    const __m512d z = _mm512_setzero_pd();
    unsigned ok = 0x62;                                            /* sub, max, min always admitted */
    w[0].lo = _mm512_maskz_add_pd(M0, a.lo, b.lo); w[0].hi = _mm512_maskz_add_pd(M1, a.hi, b.hi); ok |= within(w[0]);
    w[1].lo = _mm512_maskz_max_pd(M0, _mm512_sub_pd(a.lo, b.lo), z); w[1].hi = _mm512_maskz_max_pd(M1, _mm512_sub_pd(a.hi, b.hi), z);
    w[2].lo = _mm512_maskz_mul_pd(M0, a.lo, b.lo); w[2].hi = _mm512_maskz_mul_pd(M1, a.hi, b.hi); ok |= (unsigned)within(w[2]) << 2;
    if (!bzero) {
        w[3].lo = fl(_mm512_maskz_div_pd(M0, a.lo, b.lo)); w[3].hi = fl(_mm512_maskz_div_pd(M1, a.hi, b.hi));
        w[4].lo = _mm512_maskz_sub_pd(M0, a.lo, _mm512_mul_pd(w[3].lo, b.lo)); w[4].hi = _mm512_maskz_sub_pd(M1, a.hi, _mm512_mul_pd(w[3].hi, b.hi));
        ok |= 0x18;
    }
    w[5].lo = _mm512_maskz_max_pd(M0, a.lo, b.lo); w[5].hi = _mm512_maskz_max_pd(M1, a.hi, b.hi);
    w[6].lo = _mm512_maskz_min_pd(M0, a.lo, b.lo); w[6].hi = _mm512_maskz_min_pd(M1, a.hi, b.hi);
    return ok;
}

static void rehash(size_t want) {
    size_t c = 1024; while (c < want * 2) c <<= 1;
    if (c != hcap) { free(H); H = malloc(c * 8); hcap = c; }
    memset(H, 0, hcap * 8);
    for (size_t i = 0; i < n; i++) {
        uint64_t h = hashv(ld(&V[i])); size_t p = h & (hcap - 1);
        while (H[p]) p = (p + 1) & (hcap - 1);
        H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(i + 1);
    }
}
/* 1 = new (stored), 0 = already present */
static inline int put(v2 w, uint64_t h, uint32_t a, uint32_t b, uint8_t op, uint8_t z, int key) {
    size_t p = h & (hcap - 1);
    while (H[p]) {
        if ((H[p] >> 32) == (h >> 32) && eq2(w, &V[(uint32_t)H[p] - 1])) return 0;
        p = (p + 1) & (hcap - 1);
    }
    _mm512_store_pd(V[n].v, w.lo); _mm512_store_pd(V[n].v + 8, w.hi);
    K[n] = V[n].v[key]; N[n] = (node){a, b, op, z, (uint8_t)anyzero(w)};
    H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(n + 1); n++;
    return 1;
}

static int emit(uint32_t i, int32_t *out, int len, int max) {      /* prefix tokens */
    if (len >= max) return max + 1;
    out[len++] = N[i].op;
    if (N[i].op >= 100) return len;
    len = emit(N[i].a, out, len, max);
    if (N[i].op >= 5 && len <= max) len = emit(N[i].b, out, len, max);
    return len;
}
static int emit_top(int op, uint32_t a, uint32_t b, int32_t *out, int max) {
    int len = 0; out[len++] = op;
    len = emit(a, out, len, max);
    if (op >= 5 && len <= max) len = emit(b, out, len, max);
    return len;
}

/* returns token count of the found term, 0 = None. apps_out: counter at the end. chk: counter at the last deadline test that was
   passed (-1 = none). cut: 1 if stopped by the deadline. sizes[0..nlev-1]: vectors in each finished level */
int enum_first(int nleaf, int m, const double *leaves, const double *ysp, int zleaf, int max_ops, int64_t apps, double k,
               double t_end, int64_t *apps_out, int32_t *out, int outmax, int64_t *stored, int64_t *chk, int *cut, int64_t *sizes, int *nlev) {
    init(); n = 0; *chk = -1; *cut = 0; *nlev = 0;
    M0 = m >= 8 ? 0xFF : (__mmask8)((1u << m) - 1); M1 = m <= 8 ? 0 : m >= 16 ? 0xFF : (__mmask8)((1u << (m - 8)) - 1);
    vec ys; memset(&ys, 0, sizeof ys); for (int i = 0; i < m; i++) ys.v[i] = ysp[i];
    int key = m - 1;                                               /* lane used by the compare-only scan */
    size_t lo[64], hi[64];
    if (hcap != 1024) rehash(512); else memset(H, 0, hcap * 8);
    int taken = 0;                                                 /* ys already has a term (first term wins) */
#define FOUND(len) do { *stored = n; return (len); } while (0)
    for (int l = 0; l < nleaf; l++) {
        vec w; memset(&w, 0, sizeof w); for (int i = 0; i < m; i++) w.v[i] = leaves[l * m + i];
        v2 x = ld(&w);
        if (!put(x, hashv(x), 0, 0, (uint8_t)(100 + l), (uint8_t)(l == zleaf), key)) continue;
        if (eq2(x, &ys)) { taken = 1; if (zleaf < 0 || l == zleaf) { out[0] = 100 + l; *apps_out = apps; FOUND(1); } }
    }
    lo[0] = 0; hi[0] = n; sizes[0] = n; *nlev = 1;
    for (int s = 1; max_ops < 0 || s <= max_ops; s++) {
        size_t nu = hi[s - 1] - lo[s - 1];
        int64_t total = (int64_t)nu * 5 * m, last = 5 * m;
        for (int a = 0; a < s; a++) {
            int64_t inner = (int64_t)(hi[s - 1 - a] - lo[s - 1 - a]) * 7 * m;
            total += (int64_t)(hi[a] - lo[a]) * inner; last = inner;
        }
        int final = s == max_ops || (double)(apps + total - last) * k > t_end;
        if (!final) {
            size_t need = n + total / m; if (need > ((size_t)1 << 25)) need = (size_t)1 << 25;
            if (hcap < 2 * (n + 1024) || (hcap < 2 * need && hcap < ((size_t)1 << 20))) rehash(need < ((size_t)1 << 19) ? need : n + 1024);
        }
        lo[s] = n;
        v2 w;
        for (size_t i = lo[s - 1]; i < hi[s - 1]; i++) {
            if ((double)apps * k > t_end) goto deadline;
            *chk = apps;
            v2 x = ld(&V[i]);
            if (final) {
                apps += 5 * m;
                if (taken) continue;
                for (int op = 0; op < 5; op++)
                    if (un(op, x, &w) && eq2(w, &ys)) {
                        taken = 1;
                        if (zleaf < 0 || N[i].z) { *apps_out = apps - (4 - op) * m; FOUND(emit_top(op, i, 0, out, outmax)); }
                        break;
                    }
                continue;
            }
            if ((n + 8) * 2 > hcap) rehash(n * 2);
            for (int op = 0; op < 5; op++) {
                apps += m;
                if (!un(op, x, &w) || !put(w, hashv(w), (uint32_t)i, 0, (uint8_t)op, N[i].z, key)) continue;
                if (!taken && eq2(w, &ys)) { taken = 1; if (zleaf < 0 || N[n - 1].z) { *apps_out = apps; FOUND(emit(n - 1, out, 0, outmax)); } }
            }
        }
        double yk = ys.v[key];
        for (int a = 0; a < s; a++) {
            size_t bl = lo[s - 1 - a], bh = hi[s - 1 - a];
            for (size_t i = lo[a]; i < hi[a]; i++) {
                if ((double)apps * k > t_end) goto deadline;
                *chk = apps;
                v2 x = ld(&V[i]);
                if (final) {
                    if (!taken) {
                        const __m512d p = _mm512_set1_pd(K[i]), y = _mm512_set1_pd(yk), z = _mm512_setzero_pd();
                        for (size_t j0 = bl; j0 < bh && !taken; j0 += 8) {
                            size_t e = bh - j0 < 8 ? bh - j0 : 8;
                            __m512d b = _mm512_loadu_pd(K + j0), d = fl(_mm512_div_pd(p, b));
                            unsigned hit = _mm512_cmp_pd_mask(_mm512_add_pd(p, b), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(_mm512_max_pd(_mm512_sub_pd(p, b), z), y, _CMP_EQ_OQ)
                                | _mm512_cmp_pd_mask(_mm512_mul_pd(p, b), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(d, y, _CMP_EQ_OQ)
                                | _mm512_cmp_pd_mask(_mm512_sub_pd(p, _mm512_mul_pd(d, b)), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(p, y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(b, y, _CMP_EQ_OQ);
                            if (e < 8) hit &= (1u << e) - 1;
                            while (hit && !taken) {
                                unsigned t = (unsigned)__builtin_ctz(hit); hit &= hit - 1;
                                v2 r[7]; unsigned ok = seven(x, ld(&V[j0 + t]), N[j0 + t].zero, r);
                                for (int op = 0; op < 7; op++)
                                    if ((ok >> op & 1) && eq2(r[op], &ys)) {
                                        taken = 1;
                                        if (zleaf < 0 || N[i].z || N[j0 + t].z) {
                                            *apps_out = apps + ((int64_t)(j0 + t - bl) * 7 + op + 1) * m;
                                            FOUND(emit_top(5 + op, i, j0 + t, out, outmax));
                                        }
                                        break;
                                    }
                            }
                        }
                    }
                    apps += (int64_t)(bh - bl) * 7 * m;
                    continue;
                }
                for (size_t j0 = bl; j0 < bh; j0 += BLK) {
                    size_t e = bh - j0 < BLK ? bh - j0 : BLK;
                    v2 r[BLK][7]; uint64_t h[BLK][7]; unsigned ok[BLK];
                    if ((n + 7 * BLK + 8) * 2 > hcap) rehash(n * 2 + 1024);
                    if (n + 7 * BLK + 8 > VMAX) { *apps_out = apps; return -1; }
                    for (size_t t = 0; t < e; t++) {
                        ok[t] = seven(x, ld(&V[j0 + t]), N[j0 + t].zero, r[t]);
                        for (int op = 0; op < 7; op++) if (ok[t] >> op & 1) { h[t][op] = hashv(r[t][op]); _mm_prefetch((char *)&H[h[t][op] & (hcap - 1)], _MM_HINT_T0); }
                    }
                    for (size_t t = 0; t < e; t++)
                        for (int op = 0; op < 7; op++) if (ok[t] >> op & 1) {
                            uint64_t q = H[h[t][op] & (hcap - 1)];
                            if (q && (q >> 32) == (h[t][op] >> 32)) { char *c = (char *)&V[(uint32_t)q - 1]; _mm_prefetch(c, _MM_HINT_T0); _mm_prefetch(c + 64, _MM_HINT_T0); }
                        }
                    for (size_t t = 0; t < e; t++)
                        for (int op = 0; op < 7; op++) {
                            apps += m;
                            if (!(ok[t] >> op & 1)) continue;
                            size_t j = j0 + t;
                            if (!put(r[t][op], h[t][op], (uint32_t)i, (uint32_t)j, (uint8_t)(5 + op), (uint8_t)(N[i].z | N[j].z), key)) continue;
                            if (!taken && eq2(r[t][op], &ys)) { taken = 1; if (zleaf < 0 || N[n - 1].z) { *apps_out = apps; FOUND(emit(n - 1, out, 0, outmax)); } }
                        }
                }
            }
        }
        if (!final && n == lo[s]) break;                           /* nothing new: exhausted */
        hi[s] = n;
        if (!final) { sizes[s] = n - lo[s]; *nlev = s + 1; }
    }
    *apps_out = apps; *stored = n; return 0;
deadline:
    *cut = 1; *apps_out = apps; *stored = n; return 0;
}
