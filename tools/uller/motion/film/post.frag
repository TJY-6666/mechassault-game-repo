#version 430
in vec2 st;
out vec4 frag;
uniform sampler2D beauty, nd;
uniform mat3 rays;
uniform vec3 eye,L;
uniform float sec;
uniform vec4 contacts[3]; // world XY, seconds since strike, impulse
uniform int count;
float rnd(vec2 p) {
 vec3 q = fract(vec3(p.xyx) * vec3(.1031,.11369,.13787));
 q += dot(q, q.yzx+19.19);
 return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
 vec2 u=floor(p),v=fract(p);v=v*v*(3.-2.*v);
 return mix(mix(rnd(u),rnd(u+vec2(1.,0.)),v.x),mix(rnd(u+vec2(0.,1.)),rnd(u+1.),v.x),v.y);
}
float fbm(vec2 p){
 return .48*noise(p)+.27*noise(p*2.06)+.157*noise(p*4.15)+.093*noise(p*9.35);
}
vec3 ray(vec2 uv){return normalize(rays*vec3(uv*2.-1.,1.));}
vec3 rangeSky(vec3 dir,vec3 haze){
 float alt=dir.z;
 float sun=pow(max(dot(dir,L),.0),6.);
 vec3 sky=mix(haze,vec3(.087,.145,.256),smoothstep(.004,.42,alt));
 float cloud=fbm(dir.xy/max(.018,alt)*vec2(.75,1.0)+vec2(sec*.005,0));
 sky+=vec3(.28,.27,.25)*smoothstep(.445,.745,cloud)*smoothstep(.018,.16,alt)+vec3(1.3,1.17,.923)*sun;
 for(int i=0;i<3;i++){
  float j=float(i);
  vec2 q=dir.xy*(21.+j*9.)+eye.xy*(.018+.038*j)+j*81.2;
  float fold=noise(q*.203);
  float fine=noise(q*1.83);
  float height=(.042-j*.023)+.117*(fold-.41)+.039*(fine-.36)+.004*noise(q*33.);
  vec3 mountain=mix(vec3(.32,.31,.306),vec3(.638,.55,.425),smoothstep(.28,.78,noise(vec2(atan(dir.y,dir.x)*(39.+j*7.81)+j*6.+dot(eye.xy,dir.yx*vec2(-1.,1.))*.063,alt*97.+33.6*j))));
  vec3 c=mix(haze,mountain,.195+j*.153);
  sky=mix(sky,c,1.-smoothstep(height-.002,height+.002,alt));
 }
 return mix(sky,haze,1.-smoothstep(-.029,.029,alt));
}
vec3 aces(vec3 c){return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
float clouds(vec3 dir,float dst) {
 // Ellipsoidal dust puffs rise, expand and drift at each heel contact.
 float total=0.;
 for(int j=0;j<count;j++){
  vec3 station=vec3(contacts[j].xy,.035);
  float age=contacts[j].z;
  float force=contacts[j].w;
  float number=dot(station.xy,vec2(1.5,2.31));
  for(int k=0;k<4;k++){
   float index=float(k),r=(index-1.5);
   vec3 c=station+vec3(r*.54*(1.+age*.89)+age*.48,.68*sin(index*3.461+number*2.7)+age*.389,.075+age*(.18+.055*r));
   vec3 rad=pow(force,.69)*vec3(.48+.86*age,.63+age*.79,.12+age*.289);
   vec3 toC=c-eye;
   float t=dot(toC/(rad*rad),dir)/dot(dir/rad,dir/rad);
   if(t<0.||t>dst+.1)continue;
   vec3 q=(dir*t-toC)/rad;
   float d=dot(q,q);
   if (d>1.45)continue;
   float spr=fbm(q.xy*1.98+q.z*1.529+index*25.334+number*19.53+age*.2);
   float alpha=smoothstep(.0,.116,age)*(1.-smoothstep(.125,1.39,age))*max(0.,1.-d*.739);
   total+=force*alpha*smoothstep(.221,.761,spr)*.535;
  }
 }
 return min(total,.56);
}
void main(){
 vec3 dir=ray(st);
 vec4 v=texture(nd,st);
 float dst=v.w;
 vec3 haze=vec3(.675,.694,.722);
 vec3 col;
 if(dst<.01||dst>72.){
   col=rangeSky(dir,haze);
 }else{
  vec3 n=normalize(v.xyz);vec3 p=dir*dst;
  float ao=0.;float bias=rnd(gl_FragCoord.xy)*6.28;
  for(int i=0;i<9;i++){
   float r=(float(i)+.4)/9.;
   float a=bias+float(i)*2.3999;
   vec2 s=st+vec2(cos(a),sin(a)*1.7778)*(.004+.484*r*r)/(length(rays[0])*dst*2.);
   float t=texture(nd,s).w;
   vec3 diff=ray(s)*t-p;
   float l=length(diff);
   if(l>.009)ao+=max(0.,dot(n,diff)/l-.123)*(1.-smoothstep(.042,.84,l));
  }
  col=texture(beauty,st).rgb*(1.-clamp((ao/9.)*1.57,0.,.695));
  float fog=smoothstep(23.,71.,dst);
  if(fog>0.)col=mix(col,mix(haze,rangeSky(dir,haze),smoothstep(39.,70.,dst)),fog);
  if(count>0 && dir.z<.08)col=mix(col,vec3(.581,.421,.256),clouds(dir,dst));
 }
 float vign=dot(st-.5,st-.5);
 col=aces(col*vec3(1.045,1.0,.968)*(1.-.42*vign)*.992);
 col=pow(col,vec3(.454545));
 col+=.015*(rnd(gl_FragCoord.xy+floor(sec*30.))-.5);
 frag=vec4(col,1.);
}
