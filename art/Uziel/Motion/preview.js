import * as T from 'three'
import { jumpJets } from '../../shared/jets.js'
import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

// Both emitters are driven by the sampled muzzle sockets. Scrubbing, pausing and
// the playlist use clip frames so the two light envelopes never fall out of sync.
function effect(stage) {
  const jets = jumpJets()(stage)
  const power = {value:0}, phase = {value:0}
  const shader = new T.ShaderMaterial({
    uniforms:{power,phase}, transparent:true, depthWrite:false, blending:T.AdditiveBlending,
    vertexShader:`
      varying vec2 point;
      uniform float power;
      void main() {
        point=position.xy*5.;
        vec4 origin=modelViewMatrix*vec4(0.,0.,0.,1.);
        origin.xy+=point*(.0175+.0475*power);
        origin.z+=.009;
        gl_Position=projectionMatrix*origin;
      }`,
    fragmentShader:`
      varying vec2 point;
      uniform float power,phase;
      void main() {
        float r=length(point),a=atan(point.y,point.x);
        float arc=.047*sin(14.*a+phase)+.024*sin(31.*a-3.*phase);
        float rim=exp(-38.*abs(r-.74-arc));
        vec3 corona=vec3(.035,.29,1.)*(3.2*exp(-1.42*r*r)+rim*2.75);
        vec3 core=vec3(.73,.94,1.)*4.*exp(-8.5*r*r);
        gl_FragColor=vec4(corona+core,power);
      }`
  })
  const geometry = new T.PlaneGeometry(1,1)
  const indicators = ['SocketMuzzleL','SocketMuzzleR'].map(name=>{
    const tip = stage.bones.get(name)
    if (!tip) throw Error('Missing Uziel mount '+name)
    const light = new T.Mesh(geometry,shader)
    light.visible = false
    tip.add(light)
    return light
  })
  const strength = new T.NumberKeyframeTrack('charge',[0,6,18,20,21,23,27],[0,.13,.85,1,1.25,.35,0]).createInterpolant()
  return (clip, frame)=>{
    jets(clip,frame)
    power.value = clip.name==='Recoil' ? strength.evaluate(frame)[0] : 0
    phase.value = frame
    for (const light of indicators) light.visible = power.value>0
  }
}

libraryPlayer(motion, {
  effect,
  ...motion.soles, armHydraulics:false, jumpClearance:true,
  cameraViews:{home:[-1.43,.73,3.45],leg:[3.05,.33,1.53]}
})
