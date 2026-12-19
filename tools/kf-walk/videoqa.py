from pathlib import Path
import subprocess,imageio_ffmpeg as iof, numpy as np
base=Path(__file__).parent
out=base.parents[1]/'art/KitFox/Walk'
cmd=[iof.get_ffmpeg_exe(),'-hide_banner','-y','-i',str(out/'KitFox-Walk.mp4')]
p=subprocess.run(cmd+['-f','null','-'],check=True,stderr=subprocess.PIPE)
for s in p.stderr.decode().splitlines():
 if 'Duration:' in s or 'Stream #' in s or 'frame=' in s:print(s)
p=subprocess.run(cmd+['-loglevel','error','-vf',"select='not(mod(n,30))',scale=432:243,tile=3x4",'-frames:v','1',str(base/'reviewQA.png')],check=True)
p=subprocess.run(cmd+['-loglevel','error','-map','0:a:0','-f','f32le','-'],check=True,stdout=subprocess.PIPE)
wav=np.frombuffer(p.stdout,'<f4').reshape(-1,2)
assert len(wav)>=576000 and len(wav)<578000
e=np.mean(wav[:576000].reshape(12,100,-1)**2,axis=-1)
print('audio peak abs',abs(wav).max(),'rms max after each strike in ms',e.argmax(axis=-1)*10)
print('total time (including AAC padding)',len(wav)/48000)
