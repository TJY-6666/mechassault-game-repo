import {workshop} from './machining.mjs'
import {ports,band} from './ports.mjs'
import {optic,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function maddog(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{Muzzle:[12.32,17.72,6]})
  mount('RingAux',[0,273,364.3])
  band(w,11.71,17.46,8,36)
  // Four painted domes in two recessed rows, not open bores. Cut the
  // retainers back to the shoulder of each dome so its centre stays visible.
  for(const s of [-1,1]) {
    for(const [y,z] of [[384,224.2],[348,248.39]]) {
      mount('Chassis',[15*s,y,z],[0,.33,1])
      turn([[13.6,-11,'oxide'],[13.6,.03,'steel'],[13.18,.61,'edge'],
            [11.35,.61,'titanium'],[10.9,.22,'oxide'],[10.9,-11,'dark']],28)
      w.boltCircle(4,12.24,.61,1.02,.78)
    }
    const suffix=s>0?'.L':'.R'
    mount('Shoulder'+suffix,[321*s,282,-270],[s,0,0])
    louver(w,89,37,5)
    mount('Pod'+suffix,[311.5*s,284,-130],[s,0,0])
    plug(w,18)
    seat('Chassis',[s*78,274,0],[0,0,1],6)
    optic(w,9.71)
  }
  mount('Chassis',[0,211,316])
  louver(w,53,26,4)
  // Inspection panel in the horizontal surface behind the canopy.
  seat('Roof',[0,0,-121],[0,1,0],14,[0,0,-1])
  plate(0,0,.83,84,53,7,6,'oxide','steel')
  plate(0,0,1.66,81,50,1.3,5,'armor','titanium')
  for(const x of [-33,33]) for(const y of [-17,17]) screw(x,y,1.66,3.35)
  return w.parts()
}
