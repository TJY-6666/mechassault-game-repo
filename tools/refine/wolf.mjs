import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {louver,scope,plug} from './fittings.mjs'

export function wolf(doc,blocks) {
  const w=workshop()
  const {mount,screw,plate}=w
  ports(w,doc,blocks,{
    MuzzleHigh:[14.3,21.9,8,36],
    MuzzleLow:[7.4,11.64,6,28],
    MuzzleCheek:[7.32,10.61,4,24]
  })
  banks(w,doc,blocks,32,[11.82,3.87,-.48])
  // Instrument at the base of the curved canopy, inside the painted arch.
  mount('Chassis',[0,290,239.6])
  scope(w,34,16,'lens',7)
  for(const s of [-1,1]) {
    mount('Chassis',[s*35,252,221.5],[.43*s,-.49,1])
    plug(w,7.2,4)
    const key=s===1?'L':'R'
    mount('Rack.'+key,[s*352.6,415,-154],[s,0,0])
    louver(w,64,41,6,6)
    for(const x of [-44,44]) for(const y of [-43,43]) {
      w.turn([[4.68,-6,'oxide'],[4.68,.72,'steel'],[4.21,1.06,'dark'],[0,1.06,'dark'],[0,-6,'dark']],16,x,y)
      screw(x,y,1.06,3.28)
    }
    mount('Rack.'+key,[s*347.4,422,-82],[s,0,0])
    plate(0,0,1.16,11,61,3,2,'oxide','steel')
    for(const y of [-22,22]) screw(0,y,1.16,2.6)
    mount('Pod.'+key,[s*383.1,88,-111],[s,0,0])
    plug(w,12.33)
  }
  mount('Engine',[0,321,-227.9],[0,0,-1])
  louver(w,31,71,11,4)
  return w.parts()
}
