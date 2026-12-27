/* Analysis tool (not an engine): demand matching. After the problem's own terms have been enumerated (enum_first of
   l3pc_enum.c, no knowledge among the leaves), every offered knowledge vector z is tested against what the target still
   demands, instead of enumerating terms again with z as an extra leaf.
     inverse part  z' in {z, u(z), z op c, c op z, z op z} (c = an own leaf); the value b that the target demands beside z' under an
                   operation with a unique inverse there (y = z'+b, z'-b, b-z' where y > 0, z'*b where z' > 0) is looked up among
                   the problem's own terms by its observation vector
     forward part  every term with z and at most two operations is compared with the target, one observation first
   apps counts the operation applications performed (a comparison that fails at the first observation costs one).
   All demands are exact on the observed indices; nothing is estimated. */
#include "l3pc_enum.c"
typedef struct { double v[LM]; int ops, op, c, side; } zt;         /* side 0: op(z) or z op c, 1: c op z, 2: z op z, -1: z */

static double ap1(int op, double a) { return op == 0 ? a + 1 : op == 1 ? (a > 1 ? a - 1 : 0) : op == 2 ? 2 * a : op == 3 ? floor(a * 0.5) : a * a; }
static double ap2(int op, double a, double b) {                    /* -1 = undefined */
    switch (op) {
    case 5: return a + b; case 6: return a > b ? a - b : 0; case 7: return a * b;
    case 8: return b ? floor(a / b) : -1; case 9: return b ? a - floor(a / b) * b : -1;
    case 10: return a > b ? a : b; default: return a < b ? a : b;
    }
}
static int64_t find(const double *b, int m) {
    vec w; memset(&w, 0, sizeof w); memcpy(w.v, b, m * sizeof(double));
    v2 x = ld(&w); uint64_t h = hashv(x); size_t p = h & (hcap - 1);
    while (H[p]) {
        if ((H[p] >> 32) == (h >> 32) && eq2(x, &V[(uint32_t)H[p] - 1])) return (int64_t)((uint32_t)H[p] - 1);
        p = (p + 1) & (hcap - 1);
    }
    return -1;
}
static int zemit(const zt *t, int32_t *out, int len) {
    if (t->side < 0) { out[len++] = 104; return len; }
    out[len++] = t->op;
    if (t->op < 5) { out[len++] = 104; return len; }
    if (t->side == 1) { len = emit((uint32_t)t->c, out, len, 4000); out[len++] = 104; }
    else { out[len++] = 104; if (t->side == 2) out[len++] = 104; else len = emit((uint32_t)t->c, out, len, 4000); }
    return len;
}
/* bank levels are given by sizes[0..nlev-1]. Returns the token count of the smallest term with a knowledge vector (first in the
   order of the vectors and forms among equals), its operation count in *bops and the vector in *bz; 0 = none below limit_ops.
   parts: 1 forward, 2 inverse, 3 both */
int match(int m, int nz, const double *zs, const double *ysp, const int64_t *sizes, int nlev, int limit_ops, int parts,
          int64_t *apps, int *bops, int *bz, int32_t *out) {
    int best = limit_ops, len = 0, key = m - 1; int64_t ap = 0;    /* a term must have fewer than `best` operations */
    size_t top[65]; top[0] = 0; for (int i = 0; i < nlev; i++) top[i + 1] = top[i] + (size_t)sizes[i];
    size_t n0 = top[1], n1 = nlev > 1 ? top[2] : top[1];
    int pos = 1; for (int i = 0; i < m; i++) if (ysp[i] <= 0) pos = 0;
    zt *Z = malloc(sizeof(zt) * (8 + 14 * (n0 + 1)));
    for (int q = 0; q < nz; q++) {
        const double *z = zs + q * m; int k = 0;
        memcpy(Z[0].v, z, m * 8); Z[0].ops = 0; Z[0].side = -1; Z[0].op = -1; Z[0].c = -1; k = 1;
        for (int op = 0; op < 5; op++) {
            zt *t = &Z[k]; int ok = 1; for (int i = 0; i < m; i++) { t->v[i] = ap1(op, z[i]); if (t->v[i] > BOUND) ok = 0; }
            ap += m; if (ok) { t->ops = 1; t->side = 0; t->op = op; t->c = -1; k++; }
        }
        for (int op = 5; op < 12; op++)
            for (int side = 0; side < 3; side++)
                for (size_t c = 0; c < (side == 2 ? 1 : n0); c++) {
                    zt *t = &Z[k]; int ok = 1;
                    for (int i = 0; i < m && ok; i++) {
                        double a = side == 1 ? V[c].v[i] : z[i], b = side == 1 ? z[i] : side == 2 ? z[i] : V[c].v[i];
                        t->v[i] = ap2(op, a, b); if (t->v[i] < 0 || t->v[i] > BOUND) ok = 0;
                    }
                    ap += m; if (ok) { t->ops = 1; t->side = side; t->op = op; t->c = (int)c; k++; }
                }
        if (parts & 1) {
            for (int a = 0; a < k; a++) {                          /* at most one operation */
                if (Z[a].ops >= best) continue;
                int e = 1; for (int i = 0; i < m && e; i++) e = Z[a].v[i] == ysp[i];
                if (e) { best = Z[a].ops; len = zemit(&Z[a], out, 0); *bz = q; }
            }
            if (best > 2) {                                        /* two operations: one observation first */
                #define TRY(EX, EMIT) do { ap++; double r_ = (EX(key)); if (r_ != ysp[key]) break; int e_ = 1; \
                    for (int i = 0; i < m && e_; i++) { if (i == key) continue; ap++; e_ = (EX(i)) == ysp[i]; } \
                    if (e_ && best > 2) { best = 2; *bz = q; len = 0; EMIT; } } while (0)
                for (int a = 1; a < k && best > 2; a++) {
                    for (int op = 0; op < 5; op++) {
                        #define E1(i) ap1(op, Z[a].v[i])
                        TRY(E1, { out[len++] = op; len = zemit(&Z[a], out, len); });
                    }
                    for (int op = 5; op < 12 && best > 2; op++)
                        for (size_t c = 0; c <= n0 && best > 2; c++) {
                            const double *w = c < n0 ? V[c].v : z;
                            #define E2(i) ap2(op, Z[a].v[i], w[i])
                            TRY(E2, { out[len++] = op; len = zemit(&Z[a], out, len); if (c < n0) len = emit((uint32_t)c, out, len, 4000); else out[len++] = 104; });
                            #define E3(i) ap2(op, w[i], Z[a].v[i])
                            TRY(E3, { out[len++] = op; if (c < n0) len = emit((uint32_t)c, out, len, 4000); else out[len++] = 104; len = zemit(&Z[a], out, len); });
                        }
                }
                for (size_t c = n0; c < n1 && best > 2; c++)
                    for (int op = 5; op < 12; op++) {
                        #define E4(i) ap2(op, z[i], V[c].v[i])
                        TRY(E4, { out[len++] = op; out[len++] = 104; len = emit((uint32_t)c, out, len, 4000); });
                        #define E5(i) ap2(op, V[c].v[i], z[i])
                        TRY(E5, { out[len++] = op; len = emit((uint32_t)c, out, len, 4000); out[len++] = 104; });
                    }
            }
        }
        if (parts & 2)
            for (int a = 0; a < k; a++) {
                if (Z[a].ops + 1 >= best) continue;
                for (int f = 0; f < 4; f++) {                      /* y = z'+b | z'-b | b-z' | z'*b */
                    double b[LM]; int ok = 1;
                    if ((f == 1 || f == 2) && !pos) continue;
                    for (int i = 0; i < m && ok; i++) {
                        double w = Z[a].v[i], y = ysp[i]; ap++;
                        b[i] = f == 0 ? y - w : f == 1 ? w - y : f == 2 ? y + w : w > 0 ? floor(y / w) : -1;
                        if (b[i] < 0 || b[i] > BOUND || (f == 3 && b[i] * w != y)) ok = 0;
                    }
                    if (!ok) continue;
                    int64_t j = find(b, m); if (j < 0) continue;
                    int lv = 0; while ((size_t)j >= top[lv + 1]) lv++;
                    int tot = Z[a].ops + 1 + lv;
                    if (tot >= best) continue;
                    best = tot; *bz = q; len = 0;
                    out[len++] = f == 0 ? 5 : f == 3 ? 7 : 6;
                    if (f == 2) { len = emit((uint32_t)j, out, len, 4000); len = zemit(&Z[a], out, len); }
                    else { len = zemit(&Z[a], out, len); len = emit((uint32_t)j, out, len, 4000); }
                }
            }
    }
    free(Z); *apps = ap; *bops = best; return len;
}

/* the shortest description of the target that does not explain it: the best approximation among the problem's own terms with at
   most two operations (index in their order of size) and the offered vectors, plus the signed differences in the substrate's
   integer code. Returns bits. */
static double vb(double d) { d = d >= 0 ? 2 * d : -2 * d - 1; return 2 * floor(log2(d + 1) + 1e-12) + 1; }
double nullcode(int m, int nz, const double *zs, const double *ysp, const int64_t *sizes, int nlev) {
    size_t top = 0; for (int i = 0; i < nlev && i < 3; i++) top += (size_t)sizes[i];
    double best = 1e300;
    for (size_t i = 0; i < top + (size_t)nz; i++) {
        const double *p = i < (size_t)nz ? zs + i * m : V[i - nz].v;
        double l = log2((double)i + 2);
        for (int j = 0; j < m && l < best; j++) l += vb(ysp[j] - p[j]);
        if (l < best) best = l;
    }
    return best;
}
