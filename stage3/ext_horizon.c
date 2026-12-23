/* ANALYSIS ONLY (external failure audit): labs_enum.c with one change. It does not stop at the first term that reproduces the
   table but records up to MAXH of them and completes the size horizon max_ops. Not used by any engine.
   The enumerator of nsub.search._fresh with the operation list and the leaf list as arguments, so that learned concepts can be
   ordinary operations (one or two holes) or leaves (no hole). With empty lists it is nsub's enumeration: same order, first term
   per vector, same count of operation applications, same deadline tests (checked by abs_enum.py check).
   A concept is a term over its holes, the problem's own leaves and the base operations. Applying it costs as many operation
   applications as its body has operations; its value is admitted only if every value inside the body is defined and within the
   bound, exactly as if the body had been written out.
   As in l3pc_enum.c, a level that is certain to be cut by the deadline or that is the last allowed level is only compared with
   the target; its applications are counted. Values are integers in [0, 1e15] < 2^53: double arithmetic is exact. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include <immintrin.h>

#define LM 16
#define BOUND 1e15
#define BLK 16
#define MAXC 32
#define MAXI 48
typedef struct { double v[LM]; } __attribute__((aligned(64))) vec;
typedef struct { uint32_t a, b; uint8_t op, zero; } node;          /* op: 0-4, 5-11 base; 40+i unary concept; 60+i binary concept; 100+l leaf */
typedef struct { __m512d lo, hi; } v2;
typedef struct { int n, k; uint8_t op[MAXI]; } prog;               /* postfix: 0-11 base operation, 20/21 hole, 30+l leaf l; k operations */

static vec *V; static node *N; static double *K; static uint64_t *H; static size_t hcap, n;
static const size_t VMAX = 24000000;
static __mmask8 M0, M1;
static vec LF[LM]; static int nlf;                                  /* leaf vectors as given (own leaves), for concept bodies */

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

static inline int un(int op, v2 a, v2 *w) {
    const __m512d one = _mm512_set1_pd(1), h = _mm512_set1_pd(0.5), z = _mm512_setzero_pd();
    switch (op) {
    case 0: w->lo = _mm512_maskz_add_pd(M0, a.lo, one); w->hi = _mm512_maskz_add_pd(M1, a.hi, one); return within(*w);
    case 1: w->lo = _mm512_maskz_max_pd(M0, _mm512_sub_pd(a.lo, one), z); w->hi = _mm512_maskz_max_pd(M1, _mm512_sub_pd(a.hi, one), z); return 1;
    case 2: w->lo = _mm512_maskz_add_pd(M0, a.lo, a.lo); w->hi = _mm512_maskz_add_pd(M1, a.hi, a.hi); return within(*w);
    case 3: w->lo = fl(_mm512_maskz_mul_pd(M0, a.lo, h)); w->hi = fl(_mm512_maskz_mul_pd(M1, a.hi, h)); return 1;
    default: w->lo = _mm512_maskz_mul_pd(M0, a.lo, a.lo); w->hi = _mm512_maskz_mul_pd(M1, a.hi, a.hi); return within(*w);
    }
}
static inline int bi(int op, v2 a, v2 b, v2 *w) {
    const __m512d z = _mm512_setzero_pd();
    switch (op) {
    case 5: w->lo = _mm512_maskz_add_pd(M0, a.lo, b.lo); w->hi = _mm512_maskz_add_pd(M1, a.hi, b.hi); return within(*w);
    case 6: w->lo = _mm512_maskz_max_pd(M0, _mm512_sub_pd(a.lo, b.lo), z); w->hi = _mm512_maskz_max_pd(M1, _mm512_sub_pd(a.hi, b.hi), z); return 1;
    case 7: w->lo = _mm512_maskz_mul_pd(M0, a.lo, b.lo); w->hi = _mm512_maskz_mul_pd(M1, a.hi, b.hi); return within(*w);
    case 8: case 9: {
        if (anyzero(b)) return 0;
        __m512d l = fl(_mm512_maskz_div_pd(M0, a.lo, b.lo)), g = fl(_mm512_maskz_div_pd(M1, a.hi, b.hi));
        if (op == 8) { w->lo = l; w->hi = g; }
        else { w->lo = _mm512_maskz_sub_pd(M0, a.lo, _mm512_mul_pd(l, b.lo)); w->hi = _mm512_maskz_sub_pd(M1, a.hi, _mm512_mul_pd(g, b.hi)); }
        return 1; }
    case 10: w->lo = _mm512_maskz_max_pd(M0, a.lo, b.lo); w->hi = _mm512_maskz_max_pd(M1, a.hi, b.hi); return 1;
    default: w->lo = _mm512_maskz_min_pd(M0, a.lo, b.lo); w->hi = _mm512_maskz_min_pd(M1, a.hi, b.hi); return 1;
    }
}
static inline int run(const prog *p, v2 h0, v2 h1, v2 *w) {         /* a concept on whole vectors */
    v2 s[MAXI]; int t = 0;
    for (int i = 0; i < p->n; i++) {
        int o = p->op[i];
        if (o >= 30) s[t++] = ld(&LF[o - 30]);
        else if (o >= 20) s[t++] = o == 20 ? h0 : h1;
        else if (o < 5) { if (!un(o, s[t - 1], &s[t - 1])) return 0; }
        else { v2 r; if (!bi(o, s[t - 2], s[t - 1], &r)) return 0; s[--t - 1] = r; }
    }
    *w = s[0]; return 1;
}
/* a concept on one observation for eight right-hand values at once: bits of the values equal to y */
static inline unsigned lane(const prog *p, double h0, __m512d h1, int key, double y) {
    __m512d s[MAXI]; int t = 0; __mmask8 ok = 0xFF; const __m512d z = _mm512_setzero_pd(), one = _mm512_set1_pd(1), B = _mm512_set1_pd(BOUND);
    for (int i = 0; i < p->n; i++) {
        int o = p->op[i]; __m512d a, b;
        if (o >= 30) { s[t++] = _mm512_set1_pd(LF[o - 30].v[key]); continue; }
        if (o >= 20) { s[t++] = o == 20 ? _mm512_set1_pd(h0) : h1; continue; }
        if (o < 5) {
            a = s[t - 1];
            a = o == 0 ? _mm512_add_pd(a, one) : o == 1 ? _mm512_max_pd(_mm512_sub_pd(a, one), z) : o == 2 ? _mm512_add_pd(a, a) : o == 3 ? fl(_mm512_mul_pd(a, _mm512_set1_pd(0.5))) : _mm512_mul_pd(a, a);
        } else {
            b = s[--t]; a = s[t - 1];
            if (o == 8 || o == 9) {
                ok &= _mm512_cmp_pd_mask(b, z, _CMP_NEQ_OQ); b = _mm512_mask_blend_pd(ok, one, b);
                __m512d d = fl(_mm512_div_pd(a, b)); a = o == 8 ? d : _mm512_sub_pd(a, _mm512_mul_pd(d, b));
            } else a = o == 5 ? _mm512_add_pd(a, b) : o == 6 ? _mm512_max_pd(_mm512_sub_pd(a, b), z) : o == 7 ? _mm512_mul_pd(a, b) : o == 10 ? _mm512_max_pd(a, b) : _mm512_min_pd(a, b);
        }
        ok &= _mm512_cmp_pd_mask(a, B, _CMP_LE_OQ); a = _mm512_mask_blend_pd(ok, z, a);
        s[t - 1] = a;
    }
    return ok & _mm512_cmp_pd_mask(s[0], _mm512_set1_pd(y), _CMP_EQ_OQ);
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
static inline int put(v2 w, uint64_t h, uint32_t a, uint32_t b, uint8_t op, int key) {
    size_t p = h & (hcap - 1);
    while (H[p]) {
        if ((H[p] >> 32) == (h >> 32) && eq2(w, &V[(uint32_t)H[p] - 1])) return 0;
        p = (p + 1) & (hcap - 1);
    }
    _mm512_store_pd(V[n].v, w.lo); _mm512_store_pd(V[n].v + 8, w.hi);
    K[n] = V[n].v[key]; N[n] = (node){a, b, op, (uint8_t)anyzero(w)};
    H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(n + 1); n++;
    return 1;
}
static int emit(uint32_t i, int32_t *out, int len, int max) {
    if (len >= max) return max + 1;
    int o = N[i].op; out[len++] = o;
    if (o >= 100) return len;
    len = emit(N[i].a, out, len, max);
    if (((o >= 5 && o < 12) || o >= 60) && len <= max) len = emit(N[i].b, out, len, max);
    return len;
}
static int emit_top(int o, uint32_t a, uint32_t b, int32_t *out, int max) {
    int len = 0; out[len++] = o; len = emit(a, out, len, max);
    if (((o >= 5 && o < 12) || o >= 60) && len <= max) len = emit(b, out, len, max);
    return len;
}

#define MAXH 64
static int nh, hlen[MAXH]; static int32_t hits[MAXH][64]; static int64_t nhits;
int hit_count(void) { return nh; }
int64_t hit_total(void) { return nhits; }
int hit_get(int i, int32_t *o) { memcpy(o, hits[i], 4 * (size_t)hlen[i]); return hlen[i]; }
static void rec(int o, uint32_t a, uint32_t b) { nhits++; if (nh < MAXH) { int l = emit_top(o, a, b, hits[nh], 64); if (l <= 64) hlen[nh++] = l; } }
/* leaves: own leaves first, then values of concepts without holes (their applications are counted by the caller).
   pu, pb: unary and binary concepts, each as [n, k, op...] rows of MAXI + 2 ints. Outputs as in l3pc_enum.c */
int enum_lang(int nleaf, int nown, int m, const double *leaves, const double *ysp, int nu, const int32_t *pu, int nb, const int32_t *pb, int max_ops,
              int64_t apps, double k, double t_end, int64_t *apps_out, int32_t *out, int outmax, int64_t *stored, int64_t *chk, int *cut, int64_t *sizes, int *nlev) {
    init(); n = 0; nh = 0; nhits = 0; *chk = -1; *cut = 0; *nlev = 0;
    if (nu > MAXC - 5 || nb > MAXC - 7 || nown > LM) return -2;
    static prog PU[MAXC], PB[MAXC]; int64_t cu[MAXC + 1], cb[MAXC + 1]; int U = 5 + nu, BN = 7 + nb;
    for (int i = 0; i < nu; i++) { const int32_t *r = pu + i * (MAXI + 2); PU[i].n = r[0]; PU[i].k = r[1]; for (int j = 0; j < r[0]; j++) PU[i].op[j] = (uint8_t)r[2 + j]; }
    for (int i = 0; i < nb; i++) { const int32_t *r = pb + i * (MAXI + 2); PB[i].n = r[0]; PB[i].k = r[1]; for (int j = 0; j < r[0]; j++) PB[i].op[j] = (uint8_t)r[2 + j]; }
    cu[0] = cb[0] = 0;
    for (int o = 0; o < U; o++) cu[o + 1] = cu[o] + (int64_t)m * (o < 5 ? 1 : PU[o - 5].k);     /* cost of the operations up to o */
    for (int o = 0; o < BN; o++) cb[o + 1] = cb[o] + (int64_t)m * (o < 7 ? 1 : PB[o - 7].k);
    M0 = m >= 8 ? 0xFF : (__mmask8)((1u << m) - 1); M1 = m <= 8 ? 0 : m >= 16 ? 0xFF : (__mmask8)((1u << (m - 8)) - 1);
    vec ys; memset(&ys, 0, sizeof ys); for (int i = 0; i < m; i++) ys.v[i] = ysp[i];
    int key = m - 1; double yk = ys.v[key]; size_t lo[64], hi[64];
    nlf = nown; for (int l = 0; l < nown; l++) { memset(&LF[l], 0, sizeof(vec)); for (int i = 0; i < m; i++) LF[l].v[i] = leaves[l * m + i]; }
    if (hcap != 1024) rehash(512); else memset(H, 0, hcap * 8);
#define FOUND(len) do { *stored = n; return (len); } while (0)
    for (int l = 0; l < nleaf; l++) {
        vec w; memset(&w, 0, sizeof w); for (int i = 0; i < m; i++) w.v[i] = leaves[l * m + i];
        v2 x = ld(&w);
        if (!put(x, hashv(x), 0, 0, (uint8_t)(100 + l), key)) continue;
    }
    for (size_t i = 0; i < n; i++) if (eq2(ld(&V[i]), &ys)) { nhits++; hits[nh][0] = N[i].op; hlen[nh++] = 1; }
    lo[0] = 0; hi[0] = n; sizes[0] = n; *nlev = 1;
    for (int s = 1; max_ops < 0 || s <= max_ops; s++) {
        size_t nup = hi[s - 1] - lo[s - 1];
        int64_t total = (int64_t)nup * cu[U], last = cu[U], cand = (int64_t)nup * U;
        for (int a = 0; a < s; a++) {
            int64_t in = (int64_t)(hi[s - 1 - a] - lo[s - 1 - a]);
            total += (int64_t)(hi[a] - lo[a]) * in * cb[BN]; last = in * cb[BN]; cand += (int64_t)(hi[a] - lo[a]) * in * BN;
        }
        int final = s == max_ops || (double)(apps + total - last) * k > t_end;
        if (!final) {
            size_t need = n + cand; if (need > ((size_t)1 << 25)) need = (size_t)1 << 25;
            if (hcap < 2 * (n + 1024) || (hcap < 2 * need && hcap < ((size_t)1 << 20))) rehash(need < ((size_t)1 << 19) ? need : n + 1024);
        }
        lo[s] = n;
        v2 w;
        for (size_t i = lo[s - 1]; i < hi[s - 1]; i++) {
            if ((double)apps * k > t_end) goto deadline;
            *chk = apps;
            v2 x = ld(&V[i]);
            if ((n + U + 8) * 2 > hcap) rehash(n * 2);
            for (int o = 0; o < U; o++) {
                int ok = o < 5 ? un(o, x, &w) : run(&PU[o - 5], x, x, &w);
                if (!ok) continue;
                int code = o < 5 ? o : 40 + o - 5;
                if (eq2(w, &ys)) rec(code, i, 0);
                if (final) continue;
                if (!put(w, hashv(w), (uint32_t)i, 0, (uint8_t)code, key)) continue;
            }
            apps += cu[U];
        }
        for (int a = 0; a < s; a++) {
            size_t bl = lo[s - 1 - a], bh = hi[s - 1 - a];
            for (size_t i = lo[a]; i < hi[a]; i++) {
                if ((double)apps * k > t_end) goto deadline;
                *chk = apps;
                v2 x = ld(&V[i]);
                if (final) {
                    const __m512d p = _mm512_set1_pd(K[i]), y = _mm512_set1_pd(yk), z = _mm512_setzero_pd();
                    for (size_t j0 = bl; j0 < bh; j0 += 8) {
                        size_t e = bh - j0 < 8 ? bh - j0 : 8;
                        __m512d b = _mm512_loadu_pd(K + j0), d = fl(_mm512_div_pd(p, b));
                        unsigned hit = _mm512_cmp_pd_mask(_mm512_add_pd(p, b), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(_mm512_max_pd(_mm512_sub_pd(p, b), z), y, _CMP_EQ_OQ)
                            | _mm512_cmp_pd_mask(_mm512_mul_pd(p, b), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(d, y, _CMP_EQ_OQ)
                            | _mm512_cmp_pd_mask(_mm512_sub_pd(p, _mm512_mul_pd(d, b)), y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(p, y, _CMP_EQ_OQ) | _mm512_cmp_pd_mask(b, y, _CMP_EQ_OQ);
                        for (int o = 7; o < BN; o++) hit |= lane(&PB[o - 7], K[i], b, key, yk);
                        if (e < 8) hit &= (1u << e) - 1;
                        while (hit) {
                            unsigned t = (unsigned)__builtin_ctz(hit); hit &= hit - 1; v2 q = ld(&V[j0 + t]);
                            for (int o = 0; o < BN; o++) {
                                int ok = o < 7 ? bi(5 + o, x, q, &w) : run(&PB[o - 7], x, q, &w);
                                if (ok && eq2(w, &ys)) rec(o < 7 ? 5 + o : 60 + o - 7, i, j0 + t);
                            }
                        }
                    }
                    apps += (int64_t)(bh - bl) * cb[BN];
                    continue;
                }
                for (size_t j0 = bl; j0 < bh; j0 += BLK) {
                    size_t e = bh - j0 < BLK ? bh - j0 : BLK;
                    static v2 r[BLK][MAXC]; static uint64_t h[BLK][MAXC]; uint32_t ok[BLK];
                    if ((n + BN * BLK + 8) * 2 > hcap) rehash(n * 2 + 1024);
                    if (n + BN * BLK + 8 > VMAX) { *apps_out = apps; return -1; }
                    for (size_t t = 0; t < e; t++) {
                        v2 q = ld(&V[j0 + t]); ok[t] = 0;
                        for (int o = 0; o < BN; o++)
                            if (o < 7 ? bi(5 + o, x, q, &r[t][o]) : run(&PB[o - 7], x, q, &r[t][o])) {
                                ok[t] |= 1u << o; h[t][o] = hashv(r[t][o]); _mm_prefetch((char *)&H[h[t][o] & (hcap - 1)], _MM_HINT_T0);
                            }
                    }
                    for (size_t t = 0; t < e; t++)
                        for (int o = 0; o < BN; o++) {
                            if (!(ok[t] >> o & 1)) continue;
                            size_t j = j0 + t;
                            if (eq2(r[t][o], &ys)) rec(o < 7 ? 5 + o : 60 + o - 7, i, (uint32_t)j);
                            if (!put(r[t][o], h[t][o], (uint32_t)i, (uint32_t)j, (uint8_t)(o < 7 ? 5 + o : 60 + o - 7), key)) continue;
                        }
                }
                apps += (int64_t)(bh - bl) * cb[BN];
            }
        }
        if (!final && n == lo[s]) break;
        hi[s] = n;
        if (!final) { sizes[s] = n - lo[s]; *nlev = s + 1; }
    }
    *apps_out = apps; *stored = n; return 0;
deadline:
    *cut = 1; *apps_out = apps; *stored = n; return 0;
}
