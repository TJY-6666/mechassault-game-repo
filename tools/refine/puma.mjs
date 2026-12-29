import {knee} from './knee.mjs'
import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function puma(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,screw,turn}=w
  ports(w,doc,blocks,{MuzzleHigh:[14.8,19.63,6],MuzzleLow:[23.15,28.31,8,36]})
  banks(w,doc,blocks,12,(name,p)=>p.y>330?[13.16,2.53]:[13.42,2.68])
  // Follow the amber strip on the angled windscreen and leave the
  // original window frame and both side lights exposed.
  mount('Chassis',[0,347,270],[0,1.23,1])
  scope(w,57,20,'amber')
  mount('Chassis',[0,254,331],[0,.3,1])
  louver(w,45,24,4)
  mount('Jet',[0,267,-338.55],[0,0,-1])
  plug(w,17,6,6)
  for(const s of [-1,1]) {
    knee(w,s,'Puma')
    const key=s>0?'L':'R'
    mount('Shoulder.'+key,[448.52*s,258,-22],[s,.022,.03])
    plug(w,25,8,7)
    seat('Pod.'+key,[0,142,69],[s,0,0],8)
    plug(w,15.75)
    for(const [x,y] of [[205,312],[205,355],[339,311],[339,356]]) {
      seat('Chassis',[s*x,y,0],[0,0,1],3)
      turn([[4,-3,'oxide'],[4,.66,'edge'],[3.6,1.16,'steel'],[0,1.16,'dark'],[0,-3,'dark']],16)
      screw(0,0,1.16,2.62)
    }
  }
  return w.parts()
}
