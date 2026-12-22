#version 430
uniform mat4 PV,world;
uniform mat4 bones[42];
uniform int mode;
in vec3 p,normal,tint;
in vec2 uv;
in float joint;
in vec4 tangent;
out vec3 finish,pos,N;
out vec2 tex;
out vec4 T;
void main(){
 mat4 skin=mode==0?bones[int(joint)]:world;
 vec4 q=skin*vec4(p,1.);pos=q.xyz;N=mat3(skin)*normal;
 T=vec4(mat3(skin)*tangent.xyz,tangent.w);
 tex=uv;finish=tint;gl_Position=PV*q;
}
