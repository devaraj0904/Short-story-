// இலவச CPU 3D ரெண்டரர்: sphere-tracing (SDF) + soft shadows + spot/point/dir lights + reflections + fog.
// gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC render3d.c -o librender3d.so -lm
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

typedef struct { float x, y, z; } V3;
static inline V3 v3(float x, float y, float z) { V3 r = {x, y, z}; return r; }
static inline V3 add(V3 a, V3 b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V3 sub(V3 a, V3 b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V3 mul(V3 a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V3 mulv(V3 a, V3 b) { return v3(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(V3 a) { return sqrtf(dot(a, a)); }
static inline V3 norm(V3 a) { float l = len(a); return l > 1e-9f ? mul(a, 1.f / l) : a; }
static inline V3 mix3(V3 a, V3 b, float t) { return add(mul(a, 1 - t), mul(b, t)); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline float fract(float x) { return x - floorf(x); }

typedef struct { float f[32]; } Prim;
typedef struct { float f[16]; } Light;
typedef struct { float f[64]; } Env;

enum { T_ELL = 0, T_BOX = 1, T_CYL = 2, T_CAP = 3, T_RCONE = 4 };

#define P_POS(p) v3((p)->f[1], (p)->f[2], (p)->f[3])
#define P_COL(p) v3((p)->f[17], (p)->f[18], (p)->f[19])
#define P_EMI(p) v3((p)->f[23], (p)->f[24], (p)->f[25])

static float sd_prim(const Prim *p, V3 w, float time) {
    V3 q = sub(w, P_POS(p));
    const float *r = p->f + 4;
    V3 l = v3(r[0] * q.x + r[1] * q.y + r[2] * q.z, r[3] * q.x + r[4] * q.y + r[5] * q.z, r[6] * q.x + r[7] * q.y + r[8] * q.z);
    float a = p->f[13], b = p->f[14], c = p->f[15], rd = p->f[16];
    switch ((int)p->f[0]) {
    case T_ELL: {
        V3 rr = v3(a, b, c);
        V3 u = v3(l.x / rr.x, l.y / rr.y, l.z / rr.z);
        V3 u2 = v3(l.x / (rr.x * rr.x), l.y / (rr.y * rr.y), l.z / (rr.z * rr.z));
        float k0 = len(u), k1 = len(u2);
        if (k1 < 1e-8f) return -fminf(a, fminf(b, c));
        return k0 * (k0 - 1.f) / k1;
    }
    case T_BOX: {
        float qx = fabsf(l.x) - a + rd, qy = fabsf(l.y) - b + rd, qz = fabsf(l.z) - c + rd;
        float mx = fmaxf(qx, 0), my = fmaxf(qy, 0), mz = fmaxf(qz, 0);
        return sqrtf(mx * mx + my * my + mz * mz) + fminf(fmaxf(qx, fmaxf(qy, qz)), 0) - rd;
    }
    case T_CYL: {
        float dx = sqrtf(l.x * l.x + l.z * l.z) - a + rd, dy = fabsf(l.y) - b + rd;
        float mx = fmaxf(dx, 0), my = fmaxf(dy, 0);
        return fminf(fmaxf(dx, dy), 0) + sqrtf(mx * mx + my * my) - rd;
    }
    case T_CAP: {
        float y = clampf(l.y, -b, b);
        return sqrtf(l.x * l.x + (l.y - y) * (l.y - y) + l.z * l.z) - a;
    }
    default: { // RCONE: அடி ஆரம் a (y=0), மேல் ஆரம் c (y=b)
        float h = b, r1 = a, r2 = c;
        float bb = (r1 - r2) / h, aa = sqrtf(fmaxf(1e-6f, 1 - bb * bb));
        float qx = sqrtf(l.x * l.x + l.z * l.z), qy = l.y;
        float k = qx * (-bb) + qy * aa;
        float d;
        if (k < 0) d = sqrtf(qx * qx + qy * qy) - r1;
        else if (k > aa * h) d = sqrtf(qx * qx + (qy - h) * (qy - h)) - r2;
        else d = qx * aa + qy * bb - r1;
        if (p->f[28] > 0) { // அலை (பேய் கீழ் விளிம்பு)
            float ang = atan2f(l.z, l.x);
            d += p->f[28] * sinf(7.f * ang + time * 3.f) * (1.f - smooth(0.f, 0.55f * h, l.y));
        }
        return d;
    }
    }
}

#define MAXC 96
typedef struct { int n; int idx[MAXC]; } Cands;

static void gather(const Prim *P, int np, V3 ro, V3 rd, float tmax, Cands *c) {
    c->n = 0;
    for (int i = 0; i < np; i++) {
        V3 oc = sub(ro, P_POS(&P[i]));
        float R = P[i].f[27];
        float b = dot(oc, rd), cc = dot(oc, oc) - R * R;
        float disc = b * b - cc;
        if (disc < 0) continue;
        float sq = sqrtf(disc);
        if (-b + sq < 0 || -b - sq > tmax) continue;
        if (c->n < MAXC) c->idx[c->n++] = i;
    }
}

static float sdf_c(const Prim *P, const Cands *c, V3 p, float time, int *which) {
    float best = 1e9f;
    int wi = -1;
    for (int k = 0; k < c->n; k++) {
        const Prim *pr = &P[c->idx[k]];
        V3 d0 = sub(p, P_POS(pr));
        float db = len(d0) - pr->f[27];
        if (db > best) continue;
        float d = sd_prim(pr, p, time);
        if (d < best) { best = d; wi = c->idx[k]; }
    }
    if (which) *which = wi;
    return best;
}

static float hash2(float x, float y) { float h = sinf(x * 127.1f + y * 311.7f) * 43758.5453f; return h - floorf(h); }
static float vnoise(float x, float y) {
    float ix = floorf(x), iy = floorf(y), fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    float a = hash2(ix, iy), b = hash2(ix + 1, iy), c = hash2(ix, iy + 1), d = hash2(ix + 1, iy + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}

// ---------- environment (Env.f) ----------
// 0-2 sky_top, 3-5 sky_horizon, 6-8 ambient_sky, 9-11 ambient_ground, 12-14 fog_color, 15 fog_density,
// 16-18 moon_dir (ஒளி வரும் திசை நோக்கி), 19-21 moon_col, 22 moon_size(cos), 23 stars, 24 floor_style, 25 road_half,
// 26-28 floorA, 29-31 floorB, 32 floor_refl, 33 time, 34 exposure, 35 sun_disc(1=day)
#define E(i) env->f[i]

static V3 sky_color(const Env *env, V3 d) {
    float h = clampf(d.y, 0, 1);
    V3 top = v3(E(0), E(1), E(2)), hor = v3(E(3), E(4), E(5));
    V3 c = mix3(hor, top, powf(h, 0.5f));
    V3 md = norm(v3(E(16), E(17), E(18)));
    float md_dot = dot(d, md);
    float cs = E(22);
    if (cs > 0) {
        float disc = smooth(cs - 0.0006f, cs + 0.0004f, md_dot);
        float halo = powf(fmaxf(md_dot, 0.f), 60.f) * 0.5f + powf(fmaxf(md_dot, 0.f), 8.f) * 0.08f;
        V3 mc = v3(E(19), E(20), E(21));
        c = add(c, mul(mc, disc * 1.5f + halo * 0.3f));
    }
    if (E(23) > 0 && d.y > 0.05f) {
        float gx = d.x / (d.y + 0.2f) * 60.f, gy = d.z / (d.y + 0.2f) * 60.f;
        float hh = hash2(floorf(gx), floorf(gy));
        if (hh > 0.985f) c = add(c, v3(0.8f, 0.85f, 1.f));
    }
    return c;
}

static void floor_mat(const Env *env, V3 p, V3 *col, float *refl, float *spec) {
    int st = (int)E(24);
    float n = vnoise(p.x * 4.f, p.z * 4.f) * 0.5f + vnoise(p.x * 17.f, p.z * 17.f) * 0.5f;
    *spec = 0.2f; *refl = 0;
    if (st == 0) { // இரவு சாலை
        float rh = E(25), ax = fabsf(p.x);
        if (ax < rh) {
            V3 a = v3(E(26), E(27), E(28));
            *col = mul(a, 0.7f + 0.6f * n);
            if (ax < 0.09f && fract(p.z / 6.f) < 0.5f) *col = v3(0.45f, 0.4f, 0.18f);
            if (fabsf(ax - (rh - 0.35f)) < 0.07f) *col = v3(0.35f, 0.35f, 0.33f);
            *refl = E(32); *spec = 1.2f;
        } else if (ax < rh + 1.4f) { *col = mul(v3(0.08f, 0.07f, 0.06f), 0.7f + 0.6f * n); }
        else { *col = mul(v3(E(29), E(30), E(31)), 0.6f + 0.8f * n); }
    } else if (st == 1) { // புல் + பாதை
        float ax = fabsf(p.x + 0.4f * sinf(p.z * 0.15f));
        if (ax < 1.3f) *col = mul(v3(0.55f, 0.42f, 0.25f), 0.8f + 0.4f * n);
        else *col = mul(v3(E(26), E(27), E(28)), 0.7f + 0.6f * n);
    } else if (st == 2) { // மர தரை
        float plank = floorf(p.x / 0.45f);
        float h = hash2(plank, 3.f);
        *col = mul(v3(E(26), E(27), E(28)), 0.75f + 0.35f * h + 0.1f * n);
        if (fract(p.x / 0.45f) < 0.03f) *col = mul(*col, 0.5f);
        *refl = E(32); *spec = 0.6f;
    } else { *col = mul(v3(E(26), E(27), E(28)), 0.85f + 0.3f * n); *refl = E(32); }
}

// ---------- lights ----------
// 0 type(0 point,1 spot,2 dir), 1-3 pos, 4-6 dir, 7-9 color*intensity, 10 radius, 11 cos_outer, 12 cos_inner, 13 shadow
static float soft_shadow(const Prim *P, int np, V3 ro, V3 rd, float tmax, float time, float k) {
    Cands c; gather(P, np, ro, rd, tmax, &c);
    if (c.n == 0) return 1.f;
    float res = 1.f, t = 0.03f;
    for (int i = 0; i < 28 && t < tmax; i++) {
        float h = sdf_c(P, &c, add(ro, mul(rd, t)), time, NULL);
        if (h < 0.0015f) return 0.f;
        res = fminf(res, k * h / t);
        t += clampf(h, 0.03f, 0.9f);
        if (res < 0.01f) return 0.f;
    }
    return clampf(res, 0, 1);
}

static V3 lighting(const Prim *P, int np, const Light *L, int nl, const Env *env, V3 pos, V3 n, V3 vdir,
                   V3 alb, float spec, float shin, int do_shadow, float time) {
    float hemi = n.y * 0.5f + 0.5f;
    V3 col = mulv(alb, mix3(v3(E(9), E(10), E(11)), v3(E(6), E(7), E(8)), hemi));
    for (int i = 0; i < nl; i++) {
        const float *l = L[i].f;
        V3 Ld; float att = 1.f, dist = 1e4f;
        int ty = (int)l[0];
        if (ty == 2) { Ld = norm(v3(-l[4], -l[5], -l[6])); }
        else {
            V3 d = sub(v3(l[1], l[2], l[3]), pos);
            dist = len(d); Ld = mul(d, 1.f / fmaxf(dist, 1e-4f));
            float r = fmaxf(l[10], 0.05f);
            att = 1.f / (1.f + (dist / r) * (dist / r));
            att *= clampf(1.f - (dist / (r * 10.f)) * (dist / (r * 10.f)), 0, 1);
            if (ty == 1) att *= smooth(l[11], l[12], dot(mul(Ld, -1.f), norm(v3(l[4], l[5], l[6]))));
        }
        float nl_ = fmaxf(dot(n, Ld), 0.f);
        if (nl_ <= 0 || att < 0.002f) continue;
        float sh = 1.f;
        if (do_shadow && l[13] > 0.5f) sh = soft_shadow(P, np, add(pos, mul(n, 0.02f)), Ld, fminf(dist, 60.f), time, ty == 1 ? 12.f : 18.f);
        V3 lc = v3(l[7], l[8], l[9]);
        V3 h = norm(add(Ld, mul(vdir, -1.f)));
        float sp = powf(fmaxf(dot(n, h), 0.f), shin) * spec;
        col = add(col, mul(mulv(lc, add(mul(alb, nl_), v3(sp, sp, sp))), att * sh));
    }
    return col;
}

typedef struct { int kind; float t; V3 pos, n; int obj; } Hit; // kind 0 sky, 1 floor, 2 obj

static Hit trace(const Prim *P, int np, const Cands *c, const Env *env, V3 ro, V3 rd, float tmax, float time, float tmin) {
    Hit h; h.kind = 0; h.t = tmax; h.obj = -1;
    float tfl = 1e9f;
    if (rd.y < -1e-4f) tfl = -ro.y / rd.y;
    float lim = fminf(tmax, tfl);
    float t = tmin;
    for (int i = 0; i < 90 && t < lim; i++) {
        V3 p = add(ro, mul(rd, t));
        int wi;
        float d = sdf_c(P, c, p, time, &wi);
        if (d < 0.0012f * t + 0.0008f) { h.kind = 2; h.t = t; h.obj = wi; h.pos = p; break; }
        t += d * 0.9f;
    }
    if (h.kind == 0 && tfl < tmax && tfl > 0) { h.kind = 1; h.t = tfl; h.pos = add(ro, mul(rd, tfl)); h.n = v3(0, 1, 0); }
    if (h.kind == 2) {
        const float e = 0.002f; int w;
        V3 p = h.pos;
        float dx = sdf_c(P, c, v3(p.x + e, p.y, p.z), time, &w) - sdf_c(P, c, v3(p.x - e, p.y, p.z), time, &w);
        float dy = sdf_c(P, c, v3(p.x, p.y + e, p.z), time, &w) - sdf_c(P, c, v3(p.x, p.y - e, p.z), time, &w);
        float dz = sdf_c(P, c, v3(p.x, p.y, p.z + e), time, &w) - sdf_c(P, c, v3(p.x, p.y, p.z - e), time, &w);
        h.n = norm(v3(dx, dy, dz));
    }
    return h;
}

static V3 shade_hit(const Prim *P, int np, const Light *L, int nl, const Env *env, Hit h, V3 rd, float time, int do_shadow, int depth,
                    float *alpha_out, float *refl_out) {
    V3 alb, em = v3(0, 0, 0); float spec, shin = 40.f, refl = 0, alpha = 1.f;
    if (h.kind == 1) { floor_mat(env, h.pos, &alb, &refl, &spec); shin = 70.f; }
    else {
        const Prim *p = &P[h.obj];
        alb = P_COL(p); spec = p->f[20]; shin = p->f[21]; refl = p->f[22]; em = P_EMI(p); alpha = p->f[26];
    }
    V3 c = lighting(P, np, L, nl, env, h.pos, h.n, rd, alb, spec, shin, do_shadow, time);
    // விளிம்பு ஒளி (fresnel) — ஆழம் தரும்
    float fr = powf(1.f - fmaxf(dot(h.n, mul(rd, -1.f)), 0.f), 3.f);
    c = add(c, mul(mulv(alb, v3(E(3), E(4), E(5))), fr * 0.25f));
    c = add(c, em);
    *alpha_out = alpha; *refl_out = refl * (0.25f + 0.75f * fr + (h.kind == 1 ? 0.5f : 0.f));
    if (h.kind == 1) *refl_out = refl * (0.1f + 0.9f * fr);
    return c;
}

void render(const Prim *P, int np, const Light *L, int nl, const float *envf, const float *cam, int W, int H, float *out) {
    Env envs; memcpy(envs.f, envf, sizeof(float) * 64);
    const Env *env = &envs;
    V3 cp = v3(cam[0], cam[1], cam[2]), cr = v3(cam[3], cam[4], cam[5]), cu = v3(cam[6], cam[7], cam[8]), cf = v3(cam[9], cam[10], cam[11]);
    float tany = cam[12], tanx = tany * (float)W / (float)H;
    float time = E(33);
    float fogd = E(15);
    V3 fogc = v3(E(12), E(13), E(14));
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            float u = ((x + 0.5f) / W * 2.f - 1.f) * tanx, v = (1.f - (y + 0.5f) / H * 2.f) * tany;
            V3 rd = norm(add(cf, add(mul(cr, u), mul(cu, v))));
            V3 ro = cp;
            V3 acc = v3(0, 0, 0);
            float trans = 1.f, travelled = 0.f;
            float tmin = 0.05f;
            for (int layer = 0; layer < 3 && trans > 0.03f; layer++) {
                Cands c; gather(P, np, ro, rd, 140.f, &c);
                Hit h = trace(P, np, &c, env, ro, rd, 140.f, time, tmin);
                V3 col; float alpha = 1.f, refl = 0;
                float tt = h.t;
                if (h.kind == 0) { col = sky_color(env, rd); tt = 120.f; alpha = 1.f; }
                else {
                    col = shade_hit(P, np, L, nl, env, h, rd, time, 1, 0, &alpha, &refl);
                    if (refl > 0.01f) { // ஒரு பிரதிபலிப்பு
                        V3 rr = sub(rd, mul(h.n, 2.f * dot(rd, h.n)));
                        V3 ro2 = add(h.pos, mul(h.n, 0.03f));
                        Cands c2; gather(P, np, ro2, rr, 90.f, &c2);
                        Hit h2 = trace(P, np, &c2, env, ro2, rr, 90.f, time, 0.02f);
                        V3 rc;
                        if (h2.kind == 0) { rc = sky_color(env, rr); rc = v3(fminf(rc.x, 1.4f), fminf(rc.y, 1.4f), fminf(rc.z, 1.4f)); }
                        else { float a2, r2; rc = shade_hit(P, np, L, nl, env, h2, rr, time, 0, 1, &a2, &r2);
                               float f2 = expf(-fogd * (h.t + h2.t)); rc = mix3(fogc, rc, f2); }
                        col = mix3(col, mul(rc, 0.7f), clampf(refl, 0, 1));
                    }
                }
                if (h.kind != 0) { float f = expf(-fogd * (travelled + tt)); col = mix3(fogc, col, f); }
                acc = add(acc, mul(col, trans * (h.kind == 2 ? alpha : 1.f)));
                if (h.kind != 2 || alpha >= 0.999f) { trans = 0; break; }
                trans *= (1.f - alpha);
                travelled += h.t; ro = add(h.pos, mul(rd, 0.06f)); tmin = 0.0f;
            }
            float *o = out + ((size_t)y * W + x) * 3;
            o[0] = acc.x; o[1] = acc.y; o[2] = acc.z;
        }
    }
}
