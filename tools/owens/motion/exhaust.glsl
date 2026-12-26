uniform float throttle;
uniform int portCount;
uniform vec3 port[3],axis[3];
vec3 exhaust(vec3 rayDir, float depth) {
    bool twinned=portCount==2;
    vec3 light=vec3(0.);
    for(int j=0;j<portCount;j++){
        vec3 a=axis[j], delta=port[j]-eye;
        float alignment=dot(rayDir,a);
        float t=(dot(rayDir,delta)-alignment*dot(delta,a))/max(.001,1.-alignment*alignment);
        // Clip the luminous volume against the actual scene depth, including the legs.
        float width=twinned?.192:(j==0?.305:.108);
        if(t<=0. || t>depth+width)continue;
        vec3 offset=rayDir*t-delta;
        float along=dot(offset,a);
        float span=(twinned?3.44:(j==0?4.55:1.22))*(.22+.78*throttle);
        if(along<-.06||along>span)continue;
        float h=along/span;
        float r=length(offset-along*a)/(width*(.94+.85*h));
        if(r>2.45)continue;
        float fuel=1.-smoothstep(.08,1.,h);
        float turbulence=noise(vec2(along*4.5-sec*27.,r*4.+float(j)));
        float flame=exp(-r*r*(1.1+h))*(.78+.38*turbulence);
        float bloom=.23*exp(-r*r*.53);
        float visible=smoothstep(-width,width,depth-t)*smoothstep(-.06,.07,along);
        vec3 color=(twinned||j==0) ? mix(vec3(1.,.52,.12),vec3(1.,.95,.71),flame*fuel) : vec3(.54,.72,1.);
        light+=color*(flame*fuel*6.4+bloom)*fuel*visible*throttle;
    }
    return light;
}
