import * as T from 'three'
import { jumpJets } from '../../shared/jets.js'
import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

// The two guides move with the barrels, independently of the supporting pods.
// A brief flash marks the firing stroke. The weapon implementation is separate.
function effect(stage) {
  const jets = jumpJets()(stage)
  const intensity = {value:0}
  const flash = new T.ShaderMaterial({
    uniforms:{intensity}, transparent:true, depthWrite:false, blending:T.AdditiveBlending,
    vertexShader:`
      varying vec2 point;
      uniform float intensity;
      void main() {
        point=position.xy*5.;
        vec4 center=modelViewMatrix*vec4(0.,0.,0.,1.);
        center.xy+=point*(.012+.045*intensity);
        center.z+=.009;
        gl_Position=projectionMatrix*center;
      }`,
    fragmentShader:`
      varying vec2 point;
      uniform float intensity;
      void main() {
        float r=dot(point,point);
        vec3 fringe=vec3(.035,1.,.69)*3.1*exp(-1.4*r);
        vec3 core=vec3(.74,1.,.96)*4.*exp(-8.5*r);
        gl_FragColor=vec4(fringe+core,intensity);
      }`
  })
  const geometry = new T.PlaneGeometry(1,1)
  const tips = ['SocketMuzzleL','SocketMuzzleR'].map(key=>{
    const muzzle = stage.bones.get(key)
    if (!muzzle) throw Error('Missing Belial mount '+key)
    const marker = new T.Mesh(geometry,flash)
    marker.visible = false
    muzzle.add(marker)
    return marker
  })
  const pulse = new T.NumberKeyframeTrack('recoil',[19,20,21,23,25],[0,1,.82,.2,0]).createInterpolant()
  return (clip, frame)=>{
    jets(clip,frame)
    intensity.value = clip.name==='Recoil' ? pulse.evaluate(frame)[0] : 0
    for (const marker of tips) marker.visible = intensity.value>0
  }
}

libraryPlayer(motion, {
  effect,
  ...motion.soles, armHydraulics:false, jumpClearance:true,
  cameraViews:{home:[-1.49,.81,3.49],leg:[3.05,.33,1.53]}
})
