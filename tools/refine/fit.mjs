import {Ray,Vector3} from 'three'
import {survey} from './hydraulics.mjs'

// Align service fittings on the original skin. Fit the mounting normal
// from a small ring of rays, discarding discontinuities at panel edges.
export function seats(w,doc,blocks) {
  const {groups}=survey(doc,blocks)
  return function seat(bone,anchor,dir,r,up=[0,1,0]) {
    const centre=new Vector3(...anchor), z=new Vector3(...dir).normalize()
    const x=new Vector3(...up).cross(z).normalize()
    const y=z.clone().cross(x)
    const {triangles}=groups.get(bone)
    function depth(u,v) {
      const eye=centre.clone().addScaledVector(x,u).addScaledVector(y,v).addScaledVector(z,1600)
      const ray=new Ray(eye,z.clone().negate()), p=new Vector3()
      let near=Infinity
      for(const t of triangles) {
        if(ray.intersectTriangle(...t,false,p)) near=Math.min(near,eye.distanceTo(p))
      }
      return 1600-near
    }
    const d=depth(0,0)
    if(!Number.isFinite(d)) throw Error('No mounting surface on '+bone+' at '+anchor)
    const normal=z.clone()
    for (const v of [x,y]) {
      const slope=(v===x ? depth(-r,0)-depth(r,0) : depth(0,-r)-depth(0,r))/(2*r)
      if (Math.abs(slope)<.85) normal.addScaledVector(v,slope)
    }
    w.mount(bone,centre.addScaledVector(z,d).toArray(),normal.normalize().toArray(),up)
  }
}
