#version 430
uniform mat4 PV,world;
in vec3 p,normal;
in vec2 uv;in vec3 tint;out vec3 finish;
out vec3 pos,N;
out vec2 tex;
void main(){
 vec4 q=world*vec4(p,1.);pos=q.xyz;N=mat3(world)*normal;tex=uv;finish=tint;
 gl_Position=PV*q;
}
