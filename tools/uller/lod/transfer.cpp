// Surface transfer in the local space of a single rigid part. No rays hit other
// parts.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <vector>
using namespace std;
struct Vec {
  float x, y, z;
  Vec operator+(Vec b) const { return {x + b.x, y + b.y, z + b.z}; }
  Vec operator-(Vec b) const { return {x - b.x, y - b.y, z - b.z}; }
  Vec operator*(float t) const { return {x * t, y * t, z * t}; }
  float dot(Vec b) const { return x * b.x + y * b.y + z * b.z; }
  float length2() const { return dot(*this); }
  Vec norm() const { return (*this) * (1.f / sqrtf(max(1e-30f, length2()))); }
  Vec cross(Vec b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  float at(int i) const { return i == 0 ? x : i == 1 ? y : z; }
};
struct Source {
  Vec p, n;
  float u, v;
};
struct Low {
  Vec p, n;
  float u, v;
  Vec t;
  float w;
};
struct Tri {
  int a, b, c;
};
struct Hit {
  int id = -1;
  float dist = 1e10f, b, c;
};
struct Box {
  Vec l{100, 100, 100}, h{-100, -100, -100};
  int left = 0, right = 0, lo, hi;
  void include(Vec a) {
    l = {min(l.x, a.x), min(l.y, a.y), min(l.z, a.z)};
    h = {max(h.x, a.x), max(h.y, a.y), max(h.z, a.z)};
  }
  float bound(Vec a) const {
    return Vec{max(0.f, max(l.x - a.x, a.x - h.x)),
               max(0.f, max(l.y - a.y, a.y - h.y)),
               max(0.f, max(l.z - a.z, a.z - h.z))}
        .length2();
  }
  bool visible(Vec o, Vec inv, float limit) const {
    float mn = 0, mx = limit;
    for (int i = 0; i < 3; i++) {
      float a = (l.at(i) - o.at(i)) * inv.at(i),
            b = (h.at(i) - o.at(i)) * inv.at(i);
      mn = max(mn, min(a, b));
      mx = min(mx, max(a, b));
    }
    return mn <= mx;
  }
};
struct Face {
  Vec a, b, c, center, n;
};
struct Tree {
  vector<Box> boxes;
  vector<int> ids;
  vector<Face> faces;
  Tree(const Source *v, const Tri *f, int count) : ids(count), faces(count) {
    iota(ids.begin(), ids.end(), 0);
    for (int i = 0; i < count; i++) {
      Vec a = v[f[i].a].p, b = v[f[i].b].p, c = v[f[i].c].p;
      faces[i] = {a, b, c, (a + b + c) * (1.f / 3),
                  (b - a).cross(c - a).norm()};
    }
    build(0, count);
  }
  int build(int lo, int hi) {
    int j = boxes.size();
    boxes.emplace_back();
    Box box;
    box.lo = lo;
    box.hi = hi;
    for (int i = lo; i < hi; i++) {
      auto &f = faces[ids[i]];
      box.include(f.a);
      box.include(f.b);
      box.include(f.c);
    }
    if (hi - lo > 7) {
      Vec d = box.h - box.l;
      int axis = d.x > d.y ? 0 : 1;
      if (d.z > d.at(axis))
        axis = 2;
      int mid = (lo + hi) / 2;
      nth_element(ids.begin() + lo, ids.begin() + mid, ids.begin() + hi,
                  [&](int a, int b) {
                    return faces[a].center.at(axis) < faces[b].center.at(axis);
                  });
      box.left = build(lo, mid);
      box.right = build(mid, hi);
    }
    boxes[j] = box;
    return j;
  }
  // Closest point in barycentric coordinates, including edges and corners.
  static void closest(Vec p, const Face &t, float &b, float &c) {
    Vec u = t.b - t.a, v = t.c - t.a, ap = p - t.a;
    float d1 = u.dot(ap), d2 = v.dot(ap);
    b = c = 0;
    if (d1 <= 0 && d2 <= 0)
      return;
    Vec bp = p - t.b;
    float d3 = u.dot(bp), d4 = v.dot(bp);
    if (d3 >= 0 && d4 <= d3) {
      b = 1;
      return;
    }
    float vc = d1 * d4 - d3 * d2;
    if (vc <= 0 && d1 >= 0 && d3 <= 0) {
      b = d1 / max(1e-30f, d1 - d3);
      return;
    }
    Vec cp = p - t.c;
    float d5 = u.dot(cp), d6 = v.dot(cp);
    if (d6 >= 0 && d5 <= d6) {
      c = 1;
      return;
    }
    float vb = d5 * d2 - d1 * d6;
    if (vb <= 0 && d2 >= 0 && d6 <= 0) {
      c = d2 / max(1e-30f, d2 - d6);
      return;
    }
    float va = d3 * d6 - d5 * d4;
    if (va <= 0 && d4 >= d3 && d5 >= d6) {
      c = (d4 - d3) / max(1e-30f, (d4 - d3) + (d5 - d6));
      b = 1 - c;
      return;
    }
    float inv = 1.f / max(1e-30f, va + vb + vc);
    b = vb * inv;
    c = vc * inv;
  }
  void nearest(int j, Vec p, Vec n, Hit &hit) const {
    auto &box = boxes[j];
    if (box.left) {
      int a = box.left, b = box.right;
      float da = boxes[a].bound(p), db = boxes[b].bound(p);
      if (db < da) {
        swap(a, b);
        swap(da, db);
      }
      if (da <= hit.dist)
        nearest(a, p, n, hit);
      if (db <= hit.dist)
        nearest(b, p, n, hit);
    } else
      for (int i = box.lo; i < box.hi; i++) {
        int id = ids[i];
        auto &t = faces[id];
        float b, c;
        closest(p, t, b, c);
        float score = (t.a - p + (t.b - t.a) * b + (t.c - t.a) * c).length2();
        // Suppress back-side transfers across thin plates.
        float facing = t.n.dot(n);
        if (facing < 0)
          score = score * (1 - 8 * facing) - facing * 1e-8f;
        if (score < hit.dist)
          hit = {id, score, b, c};
      }
  }
  bool blocked(int j, Vec o, Vec d, Vec inv, float limit) const {
    auto &box = boxes[j];
    if (!box.visible(o, inv, limit))
      return false;
    if (box.left)
      return blocked(box.left, o, d, inv, limit) ||
             blocked(box.right, o, d, inv, limit);
    for (int i = box.lo; i < box.hi; i++) {
      auto &t = faces[ids[i]];
      Vec ab = t.b - t.a, ac = t.c - t.a, det = d.cross(ac), op = o - t.a;
      float denom = det.dot(ab);
      if (fabsf(denom) < 1e-15f)
        continue;
      float s = 1.f / denom, u = op.dot(det) * s;
      if (u < 0 || u > 1)
        continue;
      Vec q = op.cross(ab);
      float v = d.dot(q) * s;
      if (v < 0 || v + u > 1)
        continue;
      float z = ac.dot(q) * s;
      if (z > 0 && z < limit)
        return true;
    }
    return false;
  }
};
static Vec sample(const uint8_t *img, float u, float v) {
  float x = clamp(u * 8192 - .5f, 0.f, 8190.999f),
        y = clamp(v * 8192 - .5f, 0.f, 8190.999f);
  int off = int(y) * 8192 + int(x);
  x -= int(x);
  y -= int(y);
  auto px = [&](int k) {
    auto a = img + 3 * k;
    return Vec{float(a[0]), float(a[1]), float(a[2])};
  };
  return (px(off) * (1 - x) + px(off + 1) * x) * (1 - y) +
         (px(off + 8192) * (1 - x) + px(off + 8193) * x) * y;
}
struct Pixel {
  Vec rgb, mr, tn;
  float count;
};
extern "C" void bake(const Source *hi, int nv, const Tri *hf, int nf,
                     const int *mat, const float *colors, const uint8_t *albedo,
                     const uint8_t *props, float *ao, int rays, const Low *low,
                     const Tri *lf, int nt, int size, Pixel *image) {
  Tree tree(hi, hf, nf);
  if (rays) {
#pragma omp parallel for schedule(dynamic, 512)
    for (int i = 0; i < nv; i++) {
      Vec n = hi[i].n.norm(),
          u = n.cross(fabsf(n.y) < .8f ? Vec{0, 1, 0} : Vec{1, 0, 0}).norm(),
          v = n.cross(u);
      int hits = 0;
      for (int j = 0; j < rays; j++) {
        float r2 = (j + .5f) / rays, a = j * 2.39996323f;
        Vec d = n * sqrtf(1 - r2) + (u * cosf(a) + v * sinf(a)) * sqrtf(r2);
        hits += tree.blocked(0, hi[i].p + n * .00008f, d,
                             {1.f / d.x, 1.f / d.y, 1.f / d.z}, .025f);
      }
      ao[i] = 1 - float(hits) / rays;
    }
  }
// Assign disjoint horizontal scanline bands to workers to avoid races on UV
// edges.
#pragma omp parallel for schedule(dynamic, 1)
  for (int band = 0; band < size; band += 64) {
    for (int fi = 0; fi < nt; fi++) {
      Tri tri = lf[fi];
      auto &a = low[tri.a], &b = low[tri.b], &c = low[tri.c];
      int y0 = max(band, int(min({a.v, b.v, c.v}) * size)),
          y1 = min(min(size, band + 64) - 1, int(max({a.v, b.v, c.v}) * size));
      if (y0 > y1)
        continue;
      int x0 = max(0, int(min({a.u, b.u, c.u}) * size)),
          x1 = min(size - 1, int(max({a.u, b.u, c.u}) * size));
      float du = b.u - a.u, dv = b.v - a.v, eu = c.u - a.u, ev = c.v - a.v;
      float inv = 1.f / (du * ev - eu * dv);
      Vec fn = (b.p - a.p).cross(c.p - a.p).norm();
      for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
          float dx = (x + .5f) / size - a.u, dy = (y + .5f) / size - a.v;
          float j = (dx * ev - dy * eu) * inv, k = (dy * du - dx * dv) * inv,
                i = 1 - j - k;
          if (min({i, j, k}) < 0)
            continue;
          Vec p = a.p * i + b.p * j + c.p * k;
          Vec n = (a.n * i + b.n * j + c.n * k).norm(),
              t = (a.t * i + b.t * j + c.t * k).norm();
          t = (t - n * n.dot(t)).norm();
          Vec bit = n.cross(t) * a.w;
          Hit hit;
          tree.nearest(0, p, fn, hit);
          Tri f = hf[hit.id];
          auto &A = hi[f.a], &B = hi[f.b], &C = hi[f.c];
          float s = hit.b, r = hit.c, h = 1 - s - r;
          Vec high = (A.n * h + B.n * s + C.n * r).norm();
          Vec ts =
              Vec{high.dot(t), high.dot(bit), max(.09f, high.dot(n))}.norm();
          Vec color, mr;
          if (mat[hit.id] == 0) {
            float u = A.u * h + B.u * s + C.u * r,
                  v = A.v * h + B.v * s + C.v * r;
            color = sample(albedo, u, v);
            mr = sample(props, u, v);
          } else {
            auto col = colors + 5 * mat[hit.id];
            color = {col[0], col[1], col[2]};
            mr = {255, col[3], col[4]};
          }
          mr.x = 255 * (ao[f.a] * h + ao[f.b] * s + ao[f.c] * r);
          image[y * size + x] = {color, mr, ts, 1};
        }
    }
  }
}

// Double-sided orthographic coverage at pixel centers for silhouette
// comparison.
extern "C" void silhouette(const Vec *vertices, const Tri *faces, int count,
                           int size, float cosYaw, float sinYaw,
                           uint8_t *mask) {
  auto project = [=](Vec p) -> Vec {
    return {size * (.5f + .9f * (p.x * cosYaw - p.z * sinYaw)),
            size * (.5f - .9f * p.y), 0};
  };
  for (int i = 0; i < count; i++) {
    Tri f = faces[i];
    Vec a = project(vertices[f.a]), b = project(vertices[f.b]),
        c = project(vertices[f.c]);
    Vec d = b - a, e = c - a;
    float det = d.x * e.y - d.y * e.x;
    if (fabs(det) < 1e-10f)
      continue;
    int x0 = max(0, int(min({a.x, b.x, c.x}))),
        x1 = min(size - 1, int(max({a.x, b.x, c.x})));
    int y0 = max(0, int(min({a.y, b.y, c.y}))),
        y1 = min(size - 1, int(max({a.y, b.y, c.y})));
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float u = x + .5f - a.x, v = y + .5f - a.y;
        float j = (u * e.y - v * e.x) / det, k = (v * d.x - u * d.y) / det;
        if (j >= 0 && k >= 0 && j + k <= 1)
          mask[y * size + x] = 1;
      }
  }
}
