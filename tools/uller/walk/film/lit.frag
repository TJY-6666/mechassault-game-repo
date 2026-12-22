#version 430
layout(location=0) out vec4 outcol;
layout(location=1) out vec4 outnorm;
in vec3 pos,N;in vec4 T;
in vec2 tex;in vec3 finish;
uniform sampler2D albedo, mr, bump;
uniform sampler2DShadow zmap;
uniform mat4 sunPV;
uniform vec3 eye,lightDir;
uniform vec3 feet[2];
uniform float travel;uniform int mode;

const float PI=3.141592653;
float rnd(vec2 p) {
 vec3 q = fract(vec3(p.xyx) * vec3(.1031,.11369,.13787));
 q += dot(q, q.yzx+19.19);
 return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
 vec2 u=floor(p),v=fract(p);v=v*v*(3.-2.*v);
 return mix(mix(rnd(u),rnd(u+vec2(1.,0.)),v.x),
            mix(rnd(u+vec2(0.,1.)),rnd(u+1.),v.x),v.y);
}
float fbm(vec2 p){
 return .48*noise(p)+.27*noise(p*2.06)+.157*noise(p*4.15)+.093*noise(p*9.35);
}
float occult(vec3 p,vec3 n){
 vec3 c=(sunPV*vec4(p+n*.007,1)).xyz*.5+.5;
 if (min(min(c.x,c.y),min(1.-c.x,1.-c.y))<.005)return 1.;
 c.z-=.00024;
 vec3 d=vec3(.00051,.00051,0);
 return .25*(texture(zmap,c+d)+texture(zmap,c-d)+texture(zmap,c+vec3(d.x,-d.y,0))+texture(zmap,c+vec3(-d.x,d.y,0)));
}
float groove(float x,float p,float w){
 return 1.-smoothstep(w,w+max(.003,fwidth(x)),abs(fract(x/p+.5)-.5)*p);
}
void main(){
 vec3 n=normalize(N);
 vec3 v=normalize(eye-pos);
 vec3 al;
 float m,rough,oc=1.;
 float dst=length(eye-pos);
 vec3 L=lightDir;
 if(mode==0){
  vec3 t=normalize(T.xyz-dot(T.xyz,n)*n);
  vec3 vmap=texture(bump,tex).rgb*2.-1.;
  n=normalize(mat3(t,cross(n,t)*T.w,n)*vmap);
  vec3 srgb=texture(albedo,tex).rgb;
  al=pow(max(srgb,vec3(.01)),vec3(2.15))*1.16;
  vec3 pr=texture(mr,tex).rgb;oc=.56+.44*pr.r;m=min(.895,pr.b);rough=clamp(pr.g,.25,.93);
 }else if(mode==3){al=finish*(.58+.59*fbm((pos.xy-vec2(0.,travel))*2.+pos.z));oc=.38+.62*smoothstep(-.015,.156,pos.z);m=.21;rough=.66;}
 else{
  vec2 q=pos.xy-vec2(0.,travel);
  float grit=noise(q*53.),chalk=noise(q*.77),dust=noise(q*.137);
  float edge=abs(q.x);
  float crack=max(groove(q.x+2.1,4.2,.009),groove(q.y,3.2,.011));
  float seam=max(groove(q.x+2.1,4.2,.045),groove(q.y,3.2,.05));
  float slab=rnd(floor((q+vec2(2.1,0))/vec2(4.2,3.2)));
  float fade=1.-smoothstep(16.,46.,dst);
  float flecks=fbm(q*6.);
  vec3 tarmac=mix(vec3(.114,.113,.114),vec3(.188,.177,.155),dust+.1);
  al=tarmac*(.48+.42*chalk+.15*slab+.34*grit+.16*flecks);
  al=mix(al,al*.19,fade*clamp(.76*crack+.16*seam,0.,1.));
  float line=max(groove(edge-3.74,1000.,.07),groove(edge-3.967,1000.,.018));
  line+=step(3.28,edge)*step(edge,3.72)*groove(q.y,1.6,.056);
  line+=step(3.45,edge)*step(edge,3.72)*groove(q.y-.8,1.6,.029);
  float worn=smoothstep(.31,.65,flecks+grit*.25-chalk*.175);
  al=mix(al,vec3(.63,.363,.107),clamp(line,0.,1.)*worn*.84);
  float shoulders=smoothstep(4.2,5.0,edge+dust*.3);
  al=mix(al,vec3(.255,.201,.144)*(.27+.48*grit+.57*chalk+.47*flecks),shoulders);
  al*=1.-.14*groove(edge+noise(vec2(q.x*3.,q.y*.09))*.12-1.58,1000.,.443);
  n=normalize(vec3(grit-.5,noise(vec2(q.yx)*63.)-.5,mix(18.,6.3,fade*fade)));
  m=.055;rough=.79;
  for(int j=0;j<2;j++){
   vec3 f=feet[j];float elev=max(0.,f.z-.8);
   float len=length((pos.xy-f.xy+vec2(0.,.23))*vec2(1.,.79));
   oc*=1.-.76*exp(-len*len*1.16-elev*2.84);
  }
  oc*=1.-.234*exp(-dot(pos.xy,pos.xy)*.062);
 }
 n=faceforward(n,-v,n);
 float NoL=max(.0,dot(n,L)), NoV=max(.001,dot(n,v));
 vec3 H=normalize(L+v);
 float nh=max(0.,dot(n,H)),vh=max(0.,dot(v,H));
 float a=rough*rough, aa=a*a;
 float nh2=nh*nh*(aa-1.)+1.;
 float D=aa/(PI*nh2*nh2+.00001);
 float k=pow(rough+1.,2.)*.125;
 float Vis=1./max(.001,4.*(NoV*(1.-k)+k)*(NoL*(1.-k)+k));
 vec3 F0=mix(vec3(.043),al,m);
 vec3 F=F0+(vec3(1.)-F0)*pow(1.-vh,5.);
 vec3 B=(1.-F)*(1.-m)*al/PI;
 vec3 sky=mix(vec3(.35,.251,.194),vec3(.87,1.048,1.23),smoothstep(-.72,.85,n.z));
 vec3 R=reflect(-v,n);
 vec3 refl=mix(vec3(.31,.246,.191),vec3(.66,.87,1.125),smoothstep(-.27,.48,R.z));
 vec3 radiance=sky*(al*(1.-m)*.695)+refl*(F0+(1.-F0)*pow(1.-NoV,5.))*(.76-.38*rough);
 float shadow=occult(pos,n);
 radiance+=vec3(1.0,.851,.668)*4.56*NoL*shadow*(B+min(D*Vis*F,vec3(4.5)));
 float rim=pow(1.-NoV,3.0);
 radiance+=(vec3(.6,.81,1.0)*.32*rim+al*.231)*smoothstep(-.24,.89,dot(n,normalize(vec3(-.44,.98,.65))));
 radiance*=oc*(mode==2?.44:(mode==3?.69:1.));
 outcol=vec4(radiance,1);
 outnorm=vec4(n,dst);
}
