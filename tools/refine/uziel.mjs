import {workshop} from './machining.mjs'
import {ports,band,slopedBanks} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function uziel(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,turn}=w
  ports(w,doc,blocks,{Muzzle:[14.85,20.72,8],RingBrow:[7.94,12.12,4,28]})
  mount('RingAux',[434,194,283])
  band(w,7.46,11.37,4,24)
  slopedBanks(w,doc,blocks,'Uziel')
  mount('Chassis',[0,276,305])
  scope(w,37,13,'lens')
  mount('Chassis',[0,216,301],[0,.28,1])
  louver(w,32,34,5)
  for(const s of [-1,1]) {
    const key='Pod.'+(s===1?'L':'R')
    mount(key,[s*495.5,238,116],[s,0,0])
    louver(w,41,34,5)
    seat(key,[0,244,28],[s,0,0],10)
    plug(w,13.85,6)
  }
  mount('Engine',[0,248,-160.3],[0,0,-1])
  plug(w,27.8,8,7)
  turn([[45,-8,'oxide'],[45,-2.9,'edge'],[44,-2.3,'titanium'],[39,-2.3,'oxide'],
        [38,-3,'rubber'],[38,-8,'dark']],48)
  w.boltCircle(12,41.5,-2.3,2.16)
  return w.parts()
}
