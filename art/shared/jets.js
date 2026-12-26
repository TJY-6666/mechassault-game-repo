// Three concentric shells fading into the existing depth buffer.
// Attach the assembly to the animated pack in rest space via its inverse bind.
import * as T from 'three'

export function jumpJets(vents, thruster = {}) {
  return ({scene, bones, skin}) => {
    const twin = bones.has('SocketThrusterL')
    const jet = bones.get(thruster.mount ?? (twin ? 'Chassis' : 'Jet'))
    const nozzles = twin ? ['SocketThrusterL','SocketThrusterR'] : ['SocketThruster']
    if (!jet || nozzles.some(n => !bones.has(n))) throw Error('Missing jet attachment')
    const inverse = bone => skin.boneInverses[skin.bones.indexOf(bone)]
    const plume = new T.Group()
    plume.matrixAutoUpdate = false
    scene.add(plume)
    const throttle = {value:0}, seconds = {value:0}
    const ports = []
    function attach(origin, axis, radius, length, central) {
      const port = new T.Group()
      port.position.copy(origin)
      port.quaternion.setFromUnitVectors(new T.Vector3(0,-1,0),axis.normalize())
      plume.add(port)
      ports.push(port)
      for (const [width, opacity, span] of [[.64,.92,.67],[1,.64,.89],[1.65,.19,1]]) {
        const geometry = new T.CylinderGeometry(radius*width,radius*width*1.24,length*span,24,1,true)
        geometry.translate(0,-length*span*.5,0)
        const color = central ? (width<1 ? [1,.98,.8] : [1,.62,.22]) : [.61,.79,1]
        const material = new T.ShaderMaterial({
          transparent:true, depthWrite:false, blending:T.AdditiveBlending,
          uniforms:{ throttle, seconds, tint:{value:new T.Vector3(...color)}, intensity:{value:opacity} },
          vertexShader:`
            varying float height, incidence;
            void main() {
              vec4 p = modelViewMatrix*vec4(position,1.);
              height=1.-uv.y;
              incidence=max(0.,dot(normalize(normalMatrix*normal),normalize(-p.xyz)));
              gl_Position=projectionMatrix*p;
            }`,
          fragmentShader:`
            uniform float seconds,throttle,intensity;
            uniform vec3 tint;
            varying float height,incidence;
            void main() {
              float wave=.935+.065*sin(height*38.-seconds*47.);
              float fade=1.-smoothstep(.09,1.,height);
              float alpha=wave*fade*sqrt(incidence)*throttle*intensity;
              gl_FragColor=vec4(tint,alpha);
            }`
        })
        port.add(new T.Mesh(geometry,material))
      }
    }
    for (const name of nozzles) {
      const base = new T.Vector3().setFromMatrixPosition(inverse(bones.get(name)).clone().invert())
      attach(base, new T.Vector3(...(thruster.axis ?? [0,-1,0])),twin ? .024 : .038,twin ? .43 : .57,true)
    }
    if (!twin && vents) for (const s of [-1,1]) {
      const [x,y,z] = vents
      attach(new T.Vector3(s*x,y,z),new T.Vector3(s*.61,-.42,-.66),.0135,.152,false)
    }
    return ({name,frames}, frame) => {
      const air = name === 'Airborne'
      const pre = name === 'Jump Takeoff'
      const t = pre ? frame-frames : frame
      const fade = air ? 1-.58*T.MathUtils.smoothstep(t,19,frames-12)
                          -.42*T.MathUtils.smoothstep(t,frames-12,frames) : 1
      throttle.value = (air || pre) ? T.MathUtils.smoothstep(t,-9,-1)*fade : 0
      plume.visible = throttle.value>0
      if (!plume.visible) return
      seconds.value = t/30
      plume.matrix.multiplyMatrices(jet.matrixWorld,inverse(jet))
      plume.matrixWorldNeedsUpdate = true
      for (const port of ports) port.scale.y=.22+.78*throttle.value
    }
  }
}
