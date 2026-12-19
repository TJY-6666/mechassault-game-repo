"""Review film, drawn from the evaluated Blender armature matrices at 30 Hz."""
from hardware import *
import moderngl as gl,cv2
import math,runway,sys,subprocess,os
import imageio_ffmpeg as iof
from math import pi,cos,sin
tim=time.time()
def stamp(*args):print('%6.2f'%(time.time()-tim),*args,flush=True)
mode=sys.argv[1] if len(sys.argv)>1 else 'test'
W,H=(1152,648) if mode=='test' else (3200,1800)
ctx=gl.create_standalone_context(require=430)
stamp(ctx.info['GL_RENDERER'])
def unit(v):return v/np.linalg.norm(v)
def v(x,y,z):return np.array([x,y,z],dtype='d')
def srcfile(file):return (base/file).read_text(encoding='utf-8-sig')
def orientation(eye,target):
 z=unit(eye-target);x=unit(np.cross(v(0,0,1),z));y=np.cross(z,x);return np.stack([x,y,z])
def camera(eye,target,height,ortho=False):
 R=orientation(eye,target);view=np.eye(4);view[:3,:3]=R;view[:3,3]=-R@eye
 if ortho:
  return np.diag([1/height,1/height,-.04,1.])@view,None
 h=height*.5/np.linalg.norm(eye-target);w=h*W/H;n=.215;f=240
 ray=np.array([R[0]*w,R[1]*h,-R[2]]).T
 return np.array([[1/w,0,0,0],[0,1/h,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]])@view,ray
def m(x):return np.ascontiguousarray(x.T,dtype='f').tobytes()
def setv(p,k,x):p[k].value=tuple(map(float,x))
lit=ctx.program(vertex_shader=srcfile('lit.vert'),fragment_shader=srcfile('lit.frag'))
shad=ctx.program(vertex_shader="""#version 430
uniform mat4 PV,world; in vec3 p;void main(){gl_Position=PV*world*vec4(p,1);}""",fragment_shader="""#version 430
void main(){}""")
post=ctx.program(vertex_shader="""#version 430
out vec2 st;void main(){st=vec2(gl_VertexID%2,gl_VertexID/2);gl_Position=vec4(st*2.-1.,0.,1.);}""",fragment_shader=srcfile('post.frag'))
quad=ctx.vertex_array(post,[])
nd=ctx.texture((W,H),4,dtype='f2')
nd.filter=gl.NEAREST,gl.NEAREST
beauty=ctx.texture((W,H),4,dtype='f2')
surface=ctx.framebuffer(color_attachments=[beauty,nd],depth_attachment=ctx.depth_renderbuffer((W,H)))
output=ctx.simple_framebuffer((W,H),components=3)
shadow=ctx.depth_texture((3072,3072));shadow.repeat_x=shadow.repeat_y=False
shadow.filter=gl.LINEAR,gl.LINEAR
shadow_fbo=ctx.framebuffer(depth_attachment=shadow)
doc,buf=glbread(src)
textures=[]
for i,name in enumerate(['albedo','mr']):
 rgb=cv2.imdecode(np.frombuffer(buf(doc['images'][i]['bufferView']),np.uint8),cv2.IMREAD_COLOR)
 tex=ctx.texture((rgb.shape[1],rgb.shape[0]),3,cv2.cvtColor(rgb,cv2.COLOR_BGR2RGB).tobytes())
 tex.build_mipmaps();tex.anisotropy=4;tex.use(i);textures.append(tex);lit[name].value=i
 del rgb
shadow.use(2);lit['zmap'].value=2
beauty.use(3);nd.use(4);post['nd'].value=4;post['beauty'].value=3
M=np.load(base/'baked.npy')
objects=[]
for key,mat,V,F in surfaces():
 vb=ctx.buffer(V.astype('f').tobytes());ib=ctx.buffer(F.astype('i').tobytes())
 va=ctx.vertex_array(lit,[(vb,'3f 2f 3f','p','uv','normal')],ib)
 vs=ctx.vertex_array(shad,[(vb,'3f 20x','p')],ib)
 objects.append((names.index(key),mat,va,vs))
stamp(len(objects),'surfaces')
terrain=runway.build()
rocks=ctx.buffer(terrain.tobytes());del terrain
city=ctx.vertex_array(lit,[(rocks,'3f 3f 3f','p','normal','tint')])
city_shadow=ctx.vertex_array(shad,[(rocks,'3f 24x','p')])
plane=ctx.buffer(np.array([[i*168,j*168,-.002,0,0,1] for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]],'f').tobytes())
ground=ctx.vertex_array(lit,[(plane,'3f 3f','p','normal')])
sun=unit(v(.71,-.516,1.16))
depth=camera(sun*8+v(0,0,3.81),v(0,0,3.81),11.78,True)[0]
setv(lit,'lightDir',sun);setv(post,'L',sun);lit['sunPV'].write(m(depth));shad['PV'].write(m(depth))
def shot(sec):
 if sec<4.:
  a=math.radians(23+15*sec/4);dist=18.67
  eye=v(dist*sin(a),-dist*cos(a),2.75+sec*.294)
  look=v(0,-.156,3.79)
  height=10.45
 elif sec<7.:
  a=math.radians(84+4.3*(sec-4.));dist=24.5
  eye=v(dist*sin(a),-dist*cos(a),3.56)
  look=v(0,-.526,3.92);height=10.22
 elif sec<9.:
  a=math.radians(70+12*(sec-7));dist=11.8
  eye=v(-dist*sin(a),-dist*cos(a),1.276)
  look=v(0,.052,2.083);height=5.89
 else:
  a=math.radians(215+8*(sec-9));dist=18.1
  eye=v(dist*sin(a),-dist*cos(a),3.924+.56*(sec-9))
  look=v(0,-.29,3.885);height=10.68
 # restrained recoil after each impact
 t=sec%1
 eye[2]+=.031*math.exp(-7*t)*sin(t*43)
 look[2]-=.018*math.exp(-8*t)*sin(t*35)
 return eye,look,height
def draw(frame):
 sec=frame/30;step=frame%60
 S=M[step].copy();S[:,1,3]-=S[0,1,3]
 travel=sec*2.13
 mats=[m(r) for r in S]
 eye,look,height=shot(sec)
 PV,rays=camera(eye,look,height)
 t=np.eye(4);t[1,3]=travel
 z=m(t)
 ctx.enable(gl.DEPTH_TEST)
 shadow_fbo.use();shadow_fbo.clear(depth=1.)
 for i,mat,main,depthpass in objects:
  shad['world'].write(mats[i]);depthpass.render()
 shad['world'].write(z);city_shadow.render()
 surface.use();surface.clear(0,0,0,0,depth=1.)
 lit['PV'].write(m(PV));setv(lit,'eye',eye);lit['travel'].value=travel
 fe=[]
 for k in ['Foot_L','Foot_R']:
  skin=S[names.index(k)];fe.append(tuple(skin[:3,:3]@anchors[k]+skin[:3,3]))
 lit['feet'].value=fe
 lit['world'].write(m(np.eye(4)));lit['mode'].value=2;ground.render(gl.TRIANGLE_STRIP)
 lit['mode'].value=3;lit['world'].write(z);city.render()
 for i,mat,main,depthpass in objects:
  lit['world'].write(mats[i]);lit['mode'].value=0 if mat<0 else 1
  if mat>=0:
   label,rgb,metal,r=materials[mat]
   lit['coat'].value=tuple((a/255.)**2.2 for a in bytes.fromhex(rgb[1:]))
   lit['metalRough'].value=metal,r
  main.render()
 output.use();ctx.disable(gl.DEPTH_TEST)
 post['rays'].write(m(rays));post['sec'].value=sec;post['travel'].value=travel;setv(post,'eye',eye)
 quad.render(gl.TRIANGLE_STRIP,vertices=4)
 return output.read(components=3,alignment=1)
if mode=='test':
 for frame in (list(map(int,sys.argv[2:])) or [0,13,72,135,227,287,350]):
  b=draw(frame)
  cv2.imwrite(str(base/('pass%03d.png'%frame)),np.frombuffer(b,'uint8').reshape(H,W,3)[::-1,:,::-1])
  stamp(frame)
else:
 ff=iof.get_ffmpeg_exe()
 a=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',str(W)+'x'+str(H),'-r','30','-i','-','-i',str(base/'audio/walk_mix.wav'),'-vf','vflip,scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','5','-crf','16','-preset','fast','-c:a','aac','-b:a','224k','-movflags','+faststart',str(out/'KitFox-Walk.mp4')]
 ffproc=subprocess.Popen(a,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 for frame in range(360):
  ffproc.stdin.write(draw(frame))
  if frame%30==0:stamp(frame)
 ffproc.stdin.close()
 assert ffproc.wait()==0
 stamp('done')
