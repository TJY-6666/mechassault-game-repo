// Concentrate the glow on the sampled muzzle sockets. Mask occlusion at the body.
uniform float power;
uniform vec3 tips[2];
vec3 charge(vec3 dir,float depth){
    vec3 light=vec3(0.);
    for(int i=0;i<2;i++){
        vec3 delta=tips[i]-eye;
        float t=dot(dir,delta);
        if(t<=0. || t>depth+.44)continue;
#ifdef TWIN_GAUSS
        float r=length(dir*t-delta)/(.096+.36*power);
        if(r>2.5)continue;
        vec3 corona=vec3(.035,1.,.69)*3.1*exp(-1.4*r*r);
        vec3 core=vec3(.74,1.,.96)*4.*exp(-8.5*r*r);
#else
        float r=length(dir*t-delta)/(.14+.38*power);
        if(r>2.5)continue;
        float edge=abs(r-.74-.14*(noise(st*136.-sec*29.)-.5));
        float rim=exp(-edge*38.);
        vec3 corona=vec3(.035,.29,1.)*(exp(-r*r*1.42)*3.2+rim*2.75);
        vec3 core=vec3(.73,.94,1.)*exp(-r*r*8.5)*4.;
#endif
        light+=(corona+core)*power*smoothstep(-.44,-.03,depth-t);
    }
    return light;
}
