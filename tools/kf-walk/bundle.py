from pathlib import Path
import zipfile,sys,base64
p=Path(__file__).resolve().parents[2]/'art/KitFox/Walk'
html=(p/'Inspect.html').read_bytes()
assert base64.b64decode(html.split(b'<script id="model" type="application/octet-stream">')[1].split(b'</script>')[0],validate=True)==(p/'KitFox-Walk.glb').read_bytes()
del html
z=p.parent/'KitFox-Walk.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as pack:
 for entry in ['使用说明.txt','KitFox-Walk.mp4','KitFox-Walk.blend','KitFox-Walk.glb','Inspect.html']:
  pack.write(p/entry,'KitFox-Walk/'+entry)
with zipfile.ZipFile(z,'r') as pack:
 assert pack.testzip() is None
 print(pack.namelist(), 'bytes',z.stat().st_size)
