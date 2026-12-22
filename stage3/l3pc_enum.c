/* Measurement tool (not an engine): nsub.search._fresh in work-unit mode, same order, same first term per vector, same
   count of operation applications, same deadline test points. It performs the same logical enumeration; what it does not
   do is recompute what cannot matter: a level that is certain to be cut by the deadline or that is the last allowed level
   is only compared with the target (its vectors would never be read again), while its applications are still counted.
   All admitted values are integers in [0, 1e15] < 2^53, so double arithmetic is exact (floor(a/b) included).
   Verified call by call against the recorded C-4 and C-5 runs by l3pc_fast.py verify. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>

#define LM 16
#define BOUND 1e15
typedef struct { double v[LM]; } vec;
typedef struct { uint32_t a, b; uint8_t op, z; } node;            /* op: 0-4 unary, 5-11 binary, 100+i leaf i */

static vec *V; static node *N; static double *K; static uint64_t *H;
static size_t cap, hcap, n;
static const size_t VMAX = (size_t)1 << 26;                        /* reserved address space only */

static void init(void) {
    if (V) return;
    V = mmap(0, VMAX * sizeof(vec), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    N = mmap(0, VMAX * sizeof(node), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    K = mmap(0, VMAX * sizeof(double), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    cap = VMAX; hcap = 0;
}

static inline uint64_t hashv(const vec *w) {
    static const uint64_t C[LM] = {0x9E3779B97F4A7C15ull, 0xC2B2AE3D27D4EB4Full, 0x165667B19E3779F9ull, 0xD6E8FEB86659FD93ull,
        0xA0761D6478BD642Full, 0xE7037ED1A0B428DBull, 0x8EBC6AF09C88C6E3ull, 0x589965CC75374CC3ull, 0x1D8E4E27C47D124Full,
        0xEB44ACCAB455D165ull, 0x9FB21C651E98DF25ull, 0xCB9C59B3F9F87D4Dull, 0xAEF17502108EF2D9ull, 0xF1357AEA2E62A9C5ull,
        0x2545F4914F6CDD1Dull, 0xD1342543DE82EF95ull};
    uint64_t h = 0;
    for (int i = 0; i < LM; i++) h += (uint64_t)(int64_t)w->v[i] * C[i];
    h ^= h >> 32; h *= 0xD6E8FEB86659FD93ull; h ^= h >> 32; h *= 0xD6E8FEB86659FD93ull; h ^= h >> 32;
    return h;
}
static inline int eqv(const vec *a, const vec *b) { return memcmp(a, b, sizeof(vec)) == 0; }

static void rehash(size_t want) {
    size_t c = 1024; while (c < want * 2) c <<= 1;
    if (c != hcap) { free(H); H = malloc(c * 8); hcap = c; }
    memset(H, 0, hcap * 8);
    for (size_t i = 0; i < n; i++) {
        uint64_t h = hashv(&V[i]); size_t p = h & (hcap - 1);
        while (H[p]) p = (p + 1) & (hcap - 1);
        H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(i + 1);
    }
}
/* slot of w, or an empty slot; *found tells which */
static inline size_t probe(const vec *w, uint64_t h, int *found) {
    size_t p = h & (hcap - 1);
    while (H[p]) {
        if ((H[p] >> 32) == (h >> 32) && eqv(&V[(uint32_t)H[p] - 1], w)) { *found = 1; return p; }
        p = (p + 1) & (hcap - 1);
    }
    *found = 0; return p;
}

static inline int un(int op, const vec *a, int m, vec *w) {        /* 1 = admitted */
    double mx = 0; memset(w, 0, sizeof *w);
    switch (op) {
    case 0: for (int i = 0; i < m; i++) { w->v[i] = a->v[i] + 1; mx = fmax(mx, w->v[i]); } break;
    case 1: for (int i = 0; i < m; i++) w->v[i] = a->v[i] > 0 ? a->v[i] - 1 : 0; break;
    case 2: for (int i = 0; i < m; i++) { w->v[i] = 2 * a->v[i]; mx = fmax(mx, w->v[i]); } break;
    case 3: for (int i = 0; i < m; i++) w->v[i] = floor(a->v[i] * 0.5); break;
    default: for (int i = 0; i < m; i++) { w->v[i] = a->v[i] * a->v[i]; mx = fmax(mx, w->v[i]); }
    }
    return mx <= BOUND;
}
static inline int bi(int op, const vec *a, const vec *b, int m, vec *w) {
    double mx = 0; int z = 0; memset(w, 0, sizeof *w);
    switch (op) {
    case 0: for (int i = 0; i < m; i++) { w->v[i] = a->v[i] + b->v[i]; mx = fmax(mx, w->v[i]); } break;
    case 1: for (int i = 0; i < m; i++) w->v[i] = a->v[i] > b->v[i] ? a->v[i] - b->v[i] : 0; break;
    case 2: for (int i = 0; i < m; i++) { w->v[i] = a->v[i] * b->v[i]; mx = fmax(mx, w->v[i]); } break;
    case 3: for (int i = 0; i < m; i++) z |= b->v[i] == 0; if (z) return 0;
            for (int i = 0; i < m; i++) w->v[i] = floor(a->v[i] / b->v[i]); break;
    case 4: for (int i = 0; i < m; i++) z |= b->v[i] == 0; if (z) return 0;
            for (int i = 0; i < m; i++) w->v[i] = a->v[i] - floor(a->v[i] / b->v[i]) * b->v[i]; break;
    case 5: for (int i = 0; i < m; i++) w->v[i] = a->v[i] > b->v[i] ? a->v[i] : b->v[i]; break;
    default: for (int i = 0; i < m; i++) w->v[i] = a->v[i] < b->v[i] ? a->v[i] : b->v[i];
    }
    return mx <= BOUND;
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

/* returns token count of the found term, 0 = None. counters: vectors stored, applications of operations */
int enum_first(int nleaf, int m, const double *leaves, const double *ysp, int zleaf, int max_ops, int64_t apps, double k,
               double t_end, int64_t *apps_out, int32_t *out, int outmax, int64_t *stored) {
    init(); n = 0;
    vec ys; memset(&ys, 0, sizeof ys); for (int i = 0; i < m; i++) ys.v[i] = ysp[i];
    int key = m - 1;                                               /* lane used by the compare-only scan */
    size_t lo[64], hi[64];
    rehash(512);
    int taken = 0;                                                 /* ys already has a term (first term wins) */
    for (int l = 0; l < nleaf; l++) {
        vec w; memset(&w, 0, sizeof w); for (int i = 0; i < m; i++) w.v[i] = leaves[l * m + i];
        int f; uint64_t h = hashv(&w); size_t p = probe(&w, h, &f);
        if (f) continue;
        V[n] = w; K[n] = w.v[key]; N[n] = (node){0, 0, (uint8_t)(100 + l), (uint8_t)(l == zleaf)};
        H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(n + 1);
        if (eqv(&w, &ys)) { taken = 1; if (zleaf < 0 || l == zleaf) { out[0] = 100 + l; *apps_out = apps; *stored = n; return 1; } }
        n++;
    }
    lo[0] = 0; hi[0] = n;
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
        vec w;
        for (size_t i = lo[s - 1]; i < hi[s - 1]; i++) {
            if ((double)apps * k > t_end) goto none;
            if (final) {
                apps += 5 * m;
                if (taken) continue;
                for (int op = 0; op < 5; op++)
                    if (un(op, &V[i], m, &w) && eqv(&w, &ys)) {
                        taken = 1;
                        if (zleaf < 0 || N[i].z) { *apps_out = apps - (4 - op) * m; *stored = n; return emit_top(op, i, 0, out, outmax); }
                        break;
                    }
                continue;
            }
            for (int op = 0; op < 5; op++) {
                apps += m;
                if (!un(op, &V[i], m, &w)) continue;
                int f; uint64_t h = hashv(&w); size_t p = probe(&w, h, &f); if (f) continue;
                V[n] = w; K[n] = w.v[key]; N[n] = (node){(uint32_t)i, 0, (uint8_t)op, N[i].z};
                H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(n + 1); n++;
                if (n * 2 > hcap) rehash(n * 2);
                if (!taken && eqv(&w, &ys)) { taken = 1; if (zleaf < 0 || N[n - 1].z) { *apps_out = apps; *stored = n; return emit(n - 1, out, 0, outmax); } }
            }
        }
        double yk = ys.v[key];
        for (int a = 0; a < s; a++) {
            size_t bl = lo[s - 1 - a], bh = hi[s - 1 - a];
            for (size_t i = lo[a]; i < hi[a]; i++) {
                if ((double)apps * k > t_end) goto none;
                if (final) {
                    if (!taken) {
                        double p = K[i];
                        for (size_t j0 = bl; j0 < bh && !taken; j0 += 64) {
                            size_t e = bh - j0 < 64 ? bh - j0 : 64; const double *q = K + j0; unsigned char hit[64]; unsigned any = 0;
                            for (size_t t = 0; t < e; t++) {
                                double b = q[t], d = floor(p / b);
                                unsigned char c = (p + b == yk) | ((p > b ? p - b : 0) == yk) | (p * b == yk) | (d == yk) | (p - d * b == yk) | (p == yk) | (b == yk);
                                hit[t] = c; any |= c;
                            }
                            if (!any) continue;
                            for (size_t t = 0; t < e && !taken; t++) if (hit[t])
                                for (int op = 0; op < 7; op++)
                                    if (bi(op, &V[i], &V[j0 + t], m, &w) && eqv(&w, &ys)) {
                                        taken = 1;
                                        if (zleaf < 0 || N[i].z || N[j0 + t].z) {
                                            *apps_out = apps + ((int64_t)(j0 + t - bl) * 7 + op + 1) * m; *stored = n;
                                            return emit_top(5 + op, i, j0 + t, out, outmax);
                                        }
                                        break;
                                    }
                        }
                    }
                    apps += (int64_t)(bh - bl) * 7 * m;
                    continue;
                }
                for (size_t j = bl; j < bh; j++)
                    for (int op = 0; op < 7; op++) {
                        apps += m;
                        if (!bi(op, &V[i], &V[j], m, &w)) continue;
                        int f; uint64_t h = hashv(&w); size_t p = probe(&w, h, &f); if (f) continue;
                        if (n >= cap) { *apps_out = apps; return -1; }
                        V[n] = w; K[n] = w.v[key]; N[n] = (node){(uint32_t)i, (uint32_t)j, (uint8_t)(5 + op), (uint8_t)(N[i].z | N[j].z)};
                        H[p] = (h & 0xFFFFFFFF00000000ull) | (uint32_t)(n + 1); n++;
                        if (n * 2 > hcap) rehash(n * 2);
                        if (!taken && eqv(&w, &ys)) { taken = 1; if (zleaf < 0 || N[n - 1].z) { *apps_out = apps; *stored = n; return emit(n - 1, out, 0, outmax); } }
                    }
            }
        }
        if (final && s != max_ops) goto none;                      /* unreachable: a cut level leaves by the deadline test */
        if (!final && n == lo[s]) goto none;
        hi[s] = n;
    }
none:
    *apps_out = apps; *stored = n; return 0;
}
