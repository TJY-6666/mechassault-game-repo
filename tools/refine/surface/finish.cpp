// Projection and material evaluation in the undeformed mesh's coordinate frame.
#include <algorithm>
#include <cmath>
#include <cstdint>

using std::max;
using std::min;
using Byte = uint8_t;

struct V {
    float x, y, z;
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator*(float s) const { return {x*s, y*s, z*s}; }
    float dot(V b) const { return x*b.x + y*b.y + z*b.z; }
    V cross(V b) const { return {y*b.z-z*b.y, z*b.x-x*b.z, x*b.y-y*b.x}; }
    V unit() const { return *this * (1 / sqrtf(max(1e-20f, dot(*this)))); }
};

struct Vertex { V p, n; float u, v; V t; float sign; };
struct Surface { V p, n, t; float sign; };
struct Face { int a, b, c; };
struct Edge { float high, low; };
static_assert(sizeof(Vertex) == 48 && sizeof(Surface) == 40);

extern "C" void raster(int size, int count, const Vertex *v, const Face *faces,
                       Surface *out, Byte *mask) {
    // Match the four subpixel positions of the LOD transfer. At a triangle
    // boundary, average all covered samples, not the UV-space pixel centre.
    for (int k=0; k<count; ++k) {
        auto f = faces[k];
        auto &a=v[f.a], &b=v[f.b], &c=v[f.c];
        int x0 = max(0, int(size * min({a.u,b.u,c.u})));
        int x1 = min(size-1, int(size * max({a.u,b.u,c.u})));
        int y0 = max(0, int(size * min({a.v,b.v,c.v})));
        int y1 = min(size-1, int(size * max({a.v,b.v,c.v})));
        float du=b.u-a.u, dv=b.v-a.v, eu=c.u-a.u, ev=c.v-a.v;
        float det=du*ev-eu*dv;
        if (fabsf(det) < 1e-18f) continue;
        for (int y=y0; y<=y1; ++y) for (int x=x0; x<=x1; ++x) {
            int n=0;
            float u=0, w=0;
            for (float dy : {.25f, .75f}) for (float dx : {.25f, .75f}) {
                float tx=(x+dx)/size-a.u, ty=(y+dy)/size-a.v;
                float i=(tx*ev-ty*eu)/det, j=(ty*du-tx*dv)/det;
                if (i>=0 && j>=0 && i+j<=1) { u+=i; w+=j; ++n; }
            }
            if (!n) continue;
            int at=y*size+x;
            auto &s=out[at];
            if (mask[at]==0) s={};
            float l=n-u-w;
            s.p=s.p+a.p*l+b.p*u+c.p*w;
            s.n=s.n+a.n*l+b.n*u+c.n*w;
            s.t=s.t+a.t*l+b.t*u+c.t*w;
            s.sign=a.sign;
            mask[at]+=n;
        }
    }
    for (int i=0; i<size*size; ++i) if (mask[i]) {
        auto &s=out[i];
        s.p=s.p*(1.f/mask[i]);
        s.n=s.n.unit();
        s.t=(s.t-s.n*s.t.dot(s.n)).unit();
        mask[i]=1;
    }
}

static float sat(float f) { return std::clamp(f, 0.f, 1.f); }
static float scurve(float f) { return f*f*(3-2*f); }
static float ramp(float a, float b, float x) { return scurve(sat((x-a)/(b-a))); }
template <class T> static T mix(T a, T b, float w) { return a+(b-a)*w; }
static Byte byte(float v) { return Byte(std::clamp(v+.5f, 0.f, 255.f)); }

// Hash a 3D integer lattice, independent of UV chart, draw order and thread.
static float hash(uint32_t h) {
    h ^= h >> 16; h *= 0x7feb352du;
    h ^= h >> 15; h *= 0x846ca68bu;
    return float((h ^ (h >> 16)) >> 8) * (1.f / 16777216.f);
}
constexpr uint32_t X=2654435761u, Y=2246822519u, Z=3266489917u;
static float noise(V p, V *gradient=nullptr) {
    V k{floorf(p.x), floorf(p.y), floorf(p.z)};
    uint32_t id=int(k.x)*X+int(k.y)*Y+int(k.z)*Z;
    V f=p-k;
    float x=scurve(f.x), y=scurve(f.y), z=scurve(f.z);
    float a=hash(id), b=hash(id+X), c=hash(id+Y), d=hash(id+X+Y);
    float e=hash(id+Z), g=hash(id+Z+X), h=hash(id+Z+Y), i=hash(id+Z+X+Y);
    float s=mix(a,b,x), t=mix(c,d,x), u=mix(e,g,x), v=mix(h,i,x);
    float j=mix(s,t,y), l=mix(u,v,y);
    if (gradient) {
        *gradient={6*f.x*(1-f.x)*mix(mix(b-a,d-c,y),mix(g-e,i-h,y),z),
                   6*f.y*(1-f.y)*mix(t-s,v-u,z),
                   6*f.z*(1-f.z)*(l-j)};
    }
    return mix(j,l,z);
}

// Short, broken abrasion trails. Their tapered ends stop before cell borders.
static float scratch(float u, float v, float depth) {
    float a=floorf(u), b=floorf(v);
    uint32_t id=int(a)*X+int(b)*Y;
    float t=hash(id+1);
    if (t<.36f) return 0;
    float x=u-a-.35f-.3f*hash(id+2), y=v-b-.35f-.3f*hash(id+3);
    float r=3.14159f*hash(id+4), c=cosf(r), s=sinf(r);
    float along=x*c+y*s, across=y*c-x*s;
    float end=ramp(.32f,.07f,fabsf(along));
    float streak=ramp(.020f,.003f,fabsf(across));
    float secondary=ramp(.014f,0,fabsf(across+.035f+.03f*along));
    return (streak+secondary*.45f)*end*t*(.6f+.4f*sinf(depth*8+t));
}

extern "C" void shade(int size, int scheme, const Surface *surface, const Byte *mask,
                      const Edge *edge, Byte *color, Byte *orm, Byte *normal) {
    #pragma omp parallel for num_threads(2) schedule(dynamic, 512)
    for (int j=0; j<size*size; ++j) {
        if (!mask[j]) continue;
        auto &s=surface[j];
        V p=s.p, n=s.n, t=s.t, bitangent=n.cross(t)*s.sign;
        Byte *rgb=color+3*j, *mat=orm+3*j, *nt=normal+3*j;
        V base{float(rgb[0]),float(rgb[1]),float(rgb[2])};
        float ao=mat[0]/255.f, rough=mat[1]/255.f, metal=mat[2]/255.f;
        float luma=base.dot({.2126f,.7152f,.0722f});
        float chroma=max({base.x,base.y,base.z})-min({base.x,base.y,base.z});
        float amber=ramp(26,75,min(base.x,base.y)-base.z)*ramp(55,120,luma);
        float bare=ramp(.60f,.88f,metal)*(1-ramp(15,43,chroma))*ramp(63,118,luma);
        float opaque=ramp(15,55,luma)*(1-ramp(28,75,base.x-base.y));
        // Red enamel sits on the shoulder stripes, toe boxes, roof and lower
        // tube jackets. Exclude the dark red optic from the paint response.
        float red=0;
        if (scheme==1) {
            red=ramp(19,48,base.x-base.y)*ramp(13,34,base.z)*ramp(40,103,base.x);
            opaque=max(opaque,.91f*red);
        }
        // On other machines treat only visibly chromatic areas as paint.
        // Keep glass, decals and bare steel out of the heavy abrasion pass.
        float paint=0;
        if (scheme==2) {
            paint=ramp(15,49,chroma)*ramp(52,107,luma);
            opaque=max(opaque,.63f*paint);
        }
        float outside=opaque*ramp(.12f,.84f,ao);
        float rise=edge[j].high, cut=edge[j].low;
        V gritGrad, skinGrad;
        float grit=noise(p*1.42f, &gritGrad);
        float skin=noise(p*.54f+V{17.5f,10.3f,-3.7f}, &skinGrad);
        float flake=noise(p*.21f);
        float cloudy=noise(p*.041f);
        float uneven=.37f*skin+.31f*grit+.22f*flake+.10f*cloudy;
        float up=ramp(.22f,.91f,n.y);
        float lower=ramp(-220,-495,p.y);
        float runoff=noise({.33f*p.x,.031f*p.y,.33f*p.z});
        float trails=ramp(.55f,.86f,runoff)*ramp(.46f,.74f,cloudy)*(1-std::abs(n.y));
        float occluded=sat((1-ao)*.73f+cut*.69f);
        float oil=ramp(.34f,.77f,occluded)*(.26f+.74f*flake)*(1-bare);
        float dust=opaque*(.02f+.24f*lower+.08f*up+.13f*cut+.14f*trails)
                    *(.20f+.80f*uneven)*(.24f+.76f*ao)*(1-.73f*bare);

        V q=p*.023f;
        float scrape=n.x*n.x*scratch(q.y,q.z,q.x)+n.y*n.y*scratch(q.z,q.x,q.y)
                    +n.z*n.z*scratch(q.x,q.y,q.z);
        float abrasions=ramp(.19f,.63f,scrape)*ramp(.15f,.61f,uneven);
        // Minimise abrasion over the painted high visibility marks on the turret.
        float marking=amber*ramp(330,392,p.y);
        if (scheme==1) {
            float stripe=ramp(67,115,p.y)*ramp(263,220,p.y);
            float pod=ramp(320,356,fabsf(p.x))*ramp(-9,17,p.y);
            marking=max(marking,red*max(stripe,pod));
            metal=mix(metal,.075f,red*.86f);
            rough=mix(rough,.52f,red*.30f);
        }
        if (scheme==2) {
            metal=mix(metal,.115f,.68f*paint);
            rough=mix(rough,.50f,.23f*paint);
            marking=max(marking, .72f*paint);
            // Preserve the painted white stencils on dark armour.
            marking=max(marking,ramp(138,184,luma)*(1-ramp(12,32,chroma)));
            dust*=1-.55f*marking;
        }
        float chipped=ramp(.642f,.813f,uneven+.21f*rise+.044f*lower+.012f*up);
        float wear=outside*sat((.26f+rise*.68f)*chipped+.63f*abrasions)
                   *(1-.67f*bare)*(1-.98f*marking);

        // Keep the aged yellow enamel electrically insulating. Existing high
        // metal values on bright neutral surfaces identify machined steel.
        metal=mix(metal,.075f,amber*.84f);
        metal=mix(metal,.92f,bare*.64f);
        rough=mix(rough,.49f,amber*.29f);
        rough=mix(rough,.33f,bare*.57f);
        V rgbNew=base*(1+outside*(.145f*(skin-.5f)+.11f*(cloudy-.5f)-.098f*trails));
        rough+=opaque*(.18f*(skin-.5f)+.16f*(cloudy-.5f)+.079f*(grit-.5f));
        V steel{153+24*skin,154+25*skin,157+25*skin};
        rgbNew=mix(rgbNew,steel,wear);
        metal=mix(metal,.94f,wear);
        rough=mix(rough,.31f+.10f*grit,wear);
        rgbNew=rgbNew*(1-.23f*oil);
        rough=mix(rough,.31f,.42f*oil);
        rgbNew=mix(rgbNew,V{108,86,64},dust);
        metal*=1-dust;
        rough=mix(rough,.79f,dust);
        ao*=1-.13f*cut;
        rgb[0]=byte(rgbNew.x); rgb[1]=byte(rgbNew.y); rgb[2]=byte(rgbNew.z);
        mat[0]=byte(255*ao); mat[1]=byte(255*std::clamp(rough,.09f,1.f)); mat[2]=byte(255*metal);

        // A differentiable height field gives a consistent tangent-space
        // perturbation on mirrored charts and preserves the baked bevels.
        V slope=(gritGrad*.029f+skinGrad*.020f)*(opaque*(1-.70f*bare)*(1+wear));
        V ts=V{nt[0]-127.5f,nt[1]-127.5f,nt[2]-127.5f}.unit();
        if (ts.z>.2f && opaque>0) {
            V updated=V{ts.x-ts.z*slope.dot(t),ts.y-ts.z*slope.dot(bitangent),ts.z}.unit();
            nt[0]=byte(127.5f*(1+updated.x));
            nt[1]=byte(127.5f*(1+updated.y));
            nt[2]=byte(127.5f*(1+updated.z));
        }
    }
}

// Model-specific seats and port frames in thousandths of a bind-space unit.
struct Bore { V centre, axis; float radius, length; };
static_assert(sizeof(Bore) == 32);

extern "C" void recess(int size, int count, int measured, const Surface *surface, const Byte *mask,
                       const float *bounds, const Bore *bores, const float *seats,
                       Byte *color, Byte *orm) {
    V offset{bounds[0], bounds[1], bounds[2]};
    #pragma omp parallel for num_threads(2) schedule(dynamic, 512)
    for (int j=0; j<size*size; ++j) {
        if (!mask[j]) continue;
        V p = surface[j].p * bounds[3] + offset;
        auto *rgb = color + 3*j;
        auto *mat = orm + 3*j;
        V base{float(rgb[0]), float(rgb[1]), float(rgb[2])};
        float ao = mat[0], rough = mat[1], metal = mat[2];

        // The narrow annulus outside the measured bore is the original paint.
        // Blend at its inner edge, then reduce incident light with axial depth.
        auto bore = [&](V centre, V axis, float radius, float length) {
            V q = p - centre;
            float depth = -axis.dot(q);
            if (depth <= 0 || depth >= length) return;
            V radial = q + axis * depth;
            float r = sqrtf(radial.dot(radial));
            if (r > radius + 2) return;
            float interior = ramp(radius+2, radius, r) * ramp(0, 3.4f, depth)
                             * ramp(length, length-4, depth);
            if (measured) {
                float fade = std::clamp(radius*.16f, .55f, 1.6f);
                interior = ramp(radius+fade, radius-.2f, r)
                           * ramp(0, min(3.4f, radius*.53f), depth)
                           * ramp(length, length-4, depth);
            }
            float deep = 1 - expf(-depth / (.47f * radius));
            float carbon = noise(p * .49f) * .6f + noise(p * .13f) * .4f;
            float steel = (10 + 6*carbon) + (1-deep)*(47 + 18*carbon);
            V lining{steel, steel+1.5f, steel+3};
            if (measured) {
                // Do not brighten a recess already blackened on the source.
                float energy = base.dot({.2126f,.7152f,.0722f});
                lining = lining * min(1.f,energy/(steel+1.5f));
            }
            base = mix(base, lining, interior);
            ao = mix(ao, min(ao, 6 + 122*(1-deep)), interior);
            rough = mix(rough, 127 + 73*deep + carbon*25, interior);
            metal = mix(metal, 182 - 67*deep, interior);
        };
        for (int i=0; i<count; ++i) {
            auto &port = bores[i];
            bore(port.centre, port.axis, port.radius, port.length);
        }

        // Cap planes have smoothed vertex normals. Restrict the grease to the
        // contact planes themselves rather than relying on a normal threshold.
        float contact = 0, radial = 0;
        auto plane = [&](float h) { return ramp(.72f, .12f, fabsf(p.y-h)); };
        if (measured && seats[1]>seats[0]) {
            radial = hypotf(p.x-seats[2], p.z-seats[3]);
            contact = ramp(131,109,radial)*max(plane(seats[0]),plane(seats[1]));
        }
        if (!measured && fabsf(p.x) < 124 && fabsf(p.z+54) < 121 && p.y > 6 && p.y < 35) {
            radial = hypotf(p.x, p.z+54);
            contact = max(plane(seats[0]), plane(seats[1]));
        }
        if (!measured && p.x < -95 && p.x > seats[4]-83 && p.y > 315 && p.y < 318) {
            radial = hypotf(p.x-seats[4], p.z-seats[5]);
            contact = ramp(102, 92, radial) * max(plane(seats[2]), plane(seats[3]));
        }
        if (contact > 0) {
            float grime = .58f*noise(p*.22f) + .42f*noise(p*.75f);
            float score = .5f + .5f*sinf(radial*1.71f + .66f*grime);
            float iron = 21 + 12*grime + 5*score;
            base = mix(base, V{iron+1, iron+1, iron+2}, contact);
            ao = mix(ao, min(ao, 23 + 47*ramp(60, 114, radial)), contact);
            rough = mix(rough, 154 + 31*grime - 10*score, contact);
            metal = mix(metal, 164 + 15*score, contact);
        }
        rgb[0]=byte(base.x); rgb[1]=byte(base.y); rgb[2]=byte(base.z);
        mat[0]=byte(ao); mat[1]=byte(rough); mat[2]=byte(metal);
    }
}
