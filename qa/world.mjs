import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { chromium } from 'playwright-core';
import { createWorld } from '../src/world.js';
import { Scene } from 'three';
for(let i=0;i<3;i++){
 const scene=new Scene();
 const world=createWorld(scene,i);
 const rectangles=world.blocks;
 const waypoints=[[0,78],[0,0],[-64,-60],[64,-60],[-62,34],[62,34],[0,-84]];
 for(const block of rectangles){
   assert.ok(Math.abs(block.x)-block.w*.5>=9);
   for(const [x,z] of waypoints){
     const dx=Math.max(0,Math.abs(block.x-x)-block.w*.5);
     const dz=Math.max(0,Math.abs(block.z-z)-block.d*.5);
     assert.ok(Math.hypot(dx,dz)>7);
   }
 }
 world.dispose();
 assert.equal(scene.children.length,0);
}
const bundle = await build({stdin:{contents:`
  import * as THREE from 'three';
  import {createWorld} from './src/world.js';
  import {tower,pickup} from './src/props.js';
  const renderer=new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
  renderer.setSize(1280,720);
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=THREE.PCFShadowMap;
  renderer.toneMapping=THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.1;
  document.body.style='margin:0';
  document.body.appendChild(renderer.domElement);
  const scene=new THREE.Scene();
  const camera=new THREE.PerspectiveCamera(56,16/9,.15,540);
  let world;
  for (const [mesh,x,z] of [[tower('relay'),-9,29],[tower('beacon'),9,29],[tower('zone'),0,11],[pickup('heal'),-3,38],[pickup('upgrade'),3,38]]) {
    mesh.position.set(x,0,z);scene.add(mesh);mesh.userData.tick(1.2);
  }
  window.setWorld=(i)=>{
    world?.dispose();world=createWorld(scene,i);
  };
  window.look=(x,y,z,cx,cy,cz)=>{
    camera.position.set(x,y,z);
    camera.lookAt(cx,cy,cz);
    world.tick(.016,.016);
    renderer.render(scene,camera);
    return renderer.info.render;
  }
`,resolveDir:process.cwd()},bundle:true,write:false});
const browser=await chromium.launch({channel:'chrome', headless:true,args:['--enable-webgl','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:720}});
 let failures=0;
 page.on('console',m=>{console.log(m.type(),m.text()); if(m.type()==='error') failures++});
 page.on('pageerror',e=>{console.log(e);failures++});
 await page.setContent('<html><body></body></html>');
 await page.addScriptTag({content:bundle.outputFiles[0].text});
 for(let i=0;i<3;i++){
   await page.evaluate(i=>window.setWorld(i),i);
   for(const [k,view] of [[0,[0,6.5,88,0,3,63]],[1,[22,9,27,-62,6,-50]],[2,[0,5.5,48,0,2.9,28]]]){
     console.log(i,k,await page.evaluate(v=>window.look(...v),view));
     await page.screenshot({path:'qa/world-'+i+'-'+k+'.jpg',quality:92});
   }
 }
 assert.equal(failures,0);
}finally{await browser.close()}

