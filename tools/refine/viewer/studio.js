import * as T from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'

// Lightweight directional key plus reflected soft boxes. The floor is transparent
// so the sweep at the horizon can be lit independently from the steel.
export function studio(renderer, ground) {
  const scene = new T.Scene()
  const environment = new RoomEnvironment()
  const pmrem = new T.PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(environment, .025).texture
  scene.environmentIntensity = .92
  pmrem.dispose()
  environment.dispose()
  scene.add(new T.HemisphereLight(0xeef7ff, 0xa8b0ad, .38))
  const sun = new T.DirectionalLight(0xfff2e1, 2.85)
  sun.position.set(-3,5,4)
  sun.castShadow = true
  const resolution = innerWidth <= 680 ? 1024 : 2048
  sun.shadow.mapSize.set(resolution, resolution)
  Object.assign(sun.shadow.camera, {left:-.86,right:.86,bottom:-.9,top:.9,near:4,far:10})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias = .0011
  sun.shadow.bias = -.00011
  sun.shadow.radius = 2.5
  scene.add(sun)
  for (const [x,y,z,color,energy] of [
    [2,2,-3,0xcde5ff,2.8], [3,1,3,0xe5f5ff,.65], [-2,1,-2,0xf6eada,1.65]
  ]) {
    const rim = new T.DirectionalLight(color,energy)
    rim.position.set(x,y,z)
    scene.add(rim)
  }

  function decal(size, draw) {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = size
    const ctx = canvas.getContext('2d')
    ctx.translate(size/2,size/2)
    ctx.scale(size/2, size/2)
    draw(ctx)
    const map = new T.CanvasTexture(canvas)
    map.colorSpace = T.SRGBColorSpace
    map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
    return map
  }
  const geometry = new T.PlaneGeometry(1,1)
  function plane(material,width,height,order=0) {
    const mesh = new T.Mesh(geometry,material)
    mesh.rotation.x = -Math.PI/2
    mesh.scale.set(width,height,1)
    mesh.position.y = ground
    mesh.renderOrder = order
    scene.add(mesh)
    return mesh
  }
  function stamp(map,width,height,opacity) {
    return plane(new T.MeshBasicMaterial({
      map, transparent:true, toneMapped:false, opacity, depthWrite:false
    }),width,height,1)
  }
  const shadow = plane(new T.ShadowMaterial({opacity:.28, color:0x35404c, depthWrite:false}),3,3)
  shadow.receiveShadow = true
  // Soften the projected shadow away from the soles, without blurring the
  // occlusion between small mechanical parts on the chassis itself.
  shadow.material.onBeforeCompile = shader=>{
    shader.vertexShader = 'varying vec2 floorPoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nfloorPoint = position.xy * 3.;')
    shader.fragmentShader = shader.fragmentShader.replace('#include <shadowmask_pars_fragment>', `
      varying vec2 floorPoint;
      float getShadowMask() {
        float spread = smoothstep(.18, .92, length(floorPoint));
        if (spread >= 1.) return 1.;
        vec3 q = vDirectionalShadowCoord[0].xyz / vDirectionalShadowCoord[0].w;
        float angle = rand(gl_FragCoord.xy) * 6.2831853;
        vec2 v = vec2(cos(angle), sin(angle));
        mat2 turn = mat2(-.73737, .67549, -.67549, -.73737);
        float light = 0.;
        for (int i=0; i<16; ++i) {
          vec2 uv = q.xy + v * (.012 + .044*spread) * sqrt((float(i)+.5)/16.);
          light += texture2DCompare(directionalShadowMap[0], uv, q.z - .0002);
          v = turn * v;
        }
        return mix(light/16., 1., spread);
      }`)
  }
  const soft = decal(256,ctx=>{
    const falloff = ctx.createRadialGradient(0,0,0,0,0,1)
    for (const [position,alpha] of [[0,1],[.22,.8],[.65,.2],[1,0]])
      falloff.addColorStop(position,'rgba(17,29,35,' + alpha + ')')
    ctx.fillStyle = falloff
    ctx.fillRect(-1,-1,2,2)
  })
  stamp(soft,1.18,.95,.31)
  const ring = decal(2048,ctx=>{
    ctx.strokeStyle = '#53636a'
    ctx.lineWidth = .002
    for (const radius of [.83,.935]) {
      ctx.beginPath()
      ctx.arc(0,0,radius,0,Math.PI*2)
      ctx.stroke()
    }
    for (let n=0; n<180; n++) {
      ctx.beginPath()
      ctx.lineWidth = n%15===0 ? .006 : .002
      ctx.moveTo(.935,0)
      ctx.lineTo(n%15===0 ? .862 : n%5===0 ? .89 : .917,0)
      ctx.stroke()
      ctx.rotate(Math.PI/90)
    }
  })
  stamp(ring,1.18,1.18,.45)
  const contact = Array.from({length:6},()=>stamp(soft,.28,.25,.72))
  // Follow the heel, midpoint and toe of each foot, including ankle rotation.
  const position = new T.Vector3()
  return {
    scene,
    updateFeet(feet) {
      for (const [i,{bone,local}] of feet.entries()) {
        position.copy(local).applyMatrix4(bone.matrixWorld)
        const lift = T.MathUtils.smoothstep(position.y-ground,0,.105)
        contact[i].position.set(position.x, ground, position.z)
        contact[i].material.opacity = .76 * (1-lift)
        contact[i].scale.set(.27+.15*lift,.26+.14*lift,1)
      }
    }
  }
}
