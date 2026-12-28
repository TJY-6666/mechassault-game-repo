import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,optic,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function bowman(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{MuzzleLow:[10.78,17.6,8],MuzzleHigh:[6.63,12.63,6]})
  // Keep the blocked lower inboard cells intact, with a narrow web of
  // painted metal between neighboring liners on the sloped front panels.
  const rowRadii=[18.48,17.9,17.94,18.29]
  banks(w,doc,blocks,30,name=>[rowRadii[Math.floor((Number(name.slice(-2))-1)/4)],3.12])
  mount('Chassis',[0,99,304.46],[0,-.325,1])
  scope(w,48,15,'lens')
  for(const s of [-1,1]) {
    const bone='Pod.'+(s>0?'L':'R')
    mount(bone,[s*389.86,275,-107],[s,0,0])
    plug(w,29,8)
    seat(bone,[0,393,-245],[s,0,0],12)
    louver(w,57,67,9)
    seat('Chassis',[s*85,100,0],[0,0,1],8)
    optic(w,9.5)
    // Pairs of small canopy fasteners follow the curved central arch.
    for(const [x,y] of [[49,127],[79,169],[105,202]]) {
      seat('Chassis',[x*s,y,0],[0,0,1],4)
      turn([[3.84,-4,'steel'],[3.84,.67,'edge'],[3.4,1.18,'oxide'],
            [0,1.18,'dark'],[0,-4,'dark']],16)
      screw(0,0,1.18,2.74)
    }
  }
  mount('Engine',[0,153,-156.68],[0,0,-1])
  louver(w,123,70,7,2.7)
  for(const x of [-35,0,35]) plate(x,0,3.63,2.15,58,4,.79,'steel','titanium')
  return w.parts()
}
