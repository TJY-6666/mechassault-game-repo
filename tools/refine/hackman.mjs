import {workshop} from './machining.mjs'
import {ports} from './ports.mjs'
import {optic} from './fittings.mjs'
import {seats} from './fit.mjs'

export function hackman(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw}=w
  // Match the flats of the outside ferrules. The inner three ports retain
  // a visible ring of the original yellow coating around each steel insert.
  ports(w,doc,blocks,{
    HexLow:[24.38,31.63,0,6],HexHigh:[24.34,31.65,0,6],
    RingLow:[12.43,15.11,0,24],RingMiddle:[12.4,15.24,0,24],RingHigh:[11.93,15.1,0,24]
  })
  mount('Roof',[0,446,33.58])
  optic(w,15.94,'glass')
  mount('Chassis',[0,336,160.33])
  for(const x of [-58,0,58]) {
    plate(x,0,1.33,3.4,28,4,1.06,'oxide','steel')
    for(const y of [-10,10]) screw(x,y,1.33,1.23)
  }
  // Captive fasteners around a removable nose plate.
  mount('Chassis',[0,251,259.56],[0,.13,1])
  plate(0,0,.9,77,22,4,3,'rubber','steel')
  plate(0,0,1.77,74,20,1.3,2.5,'armor','titanium')
  for(const x of [-30,30]) screw(x,0,1.77,2.82)
  for(const x of [-12,-4,4,12]) plate(x,0,2.72,4,11,1.28,1,'oxide','steel')
  mount('Chassis',[0,284,-229],[0,0,-1])
  for(let i=-4;i<=4;i++) plate(16*i,0,4,2.39,48,23,.9,'steel','titanium')
  return w.parts()
}
