import {workshop} from './machining.mjs'
import {ports} from './ports.mjs'
import {scope,optic,louver} from './fittings.mjs'
import {seats} from './fit.mjs'

export function owens(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{
    HexLow:[23.1,30.75,0,6],HexHigh:[23.49,31.53,0,6],
    RingLow:[12.09,14.56,0,24],RingMiddle:[11.96,14.59,0,24],RingHigh:[12.17,14.95,0,24]
  })
  // A separate diaphragm, glass element and retainer in the roof recess.
  mount('Roof',[0,450,22.6])
  optic(w,14.72,'amber')
  turn([[15.45,-3,'oxide'],[15.45,10,'edge'],[14.95,10.36,'steel'],
        [13.45,10.36,'oxide'],[13.45,-3,'oxide']],32)
  mount('Chassis',[0,334,177.16])
  scope(w,48,14,'lens')
  for(const s of [-1,1]) {
    mount('Chassis',[s*66,335,173.5],[s*.1,0,1])
    plate(0,0,1.53,4.5,27,4,1.14,'armor','titanium')
    for(const y of [-9,9]) screw(0,y,1.53,1.75)
    mount('Pod.'+(s>0?'L':'R'),[s*351,215,49])
    louver(w,39,14,2,4)
  }
  // Small two-piece latch on the angled metal nose plate.
  mount('Chassis',[0,259,255.5],[0,.31,1])
  plate(0,0,.88,56,26,4,3,'rubber','steel')
  plate(0,0,1.71,53,23,1.2,2.4,'armor','titanium')
  for(const x of [-20,20]) screw(x,0,1.71,2.77)
  plate(0,0,2.2,27,14,.99,2.2,'dark','steel')
  for(const x of [-8,8]) plate(x,0,4,4,9,2.1,1.23,'steel','titanium')
  plate(0,0,5.2,19,4,1.82,1,'titanium','edge')
  return w.parts()
}
