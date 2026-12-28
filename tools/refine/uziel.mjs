import {workshop} from './machining.mjs'
import {ports,band} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function uziel(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,turn}=w
  ports(w,doc,blocks,{Muzzle:[14.85,20.72,8],RingBrow:[7.94,12.12,4,28]})
  mount('RingAux',[434,194,283])
  band(w,7.46,11.37,4,24)
  // Survey the recessed surface along the normal of the inclined plate.
  // The closely spaced side rows have less room than the central two.
  for(const [x,y,r,d] of [[0,394.6,6.9,2.54],[0,368,7.25,2.5],
      ...[-1,1].flatMap(s=>[[24*s,381.25,7.18,1.52],[25*s,363.5,6.94,1.64],[12.5*s,343,7.44,2.47]])]) {
    mount('Roof',[x,y,233.16-.258*(y-368)],[0,.258,1])
    turn([[r+d,-4,'oxide'],[r+d,.71,'edge'],[r+.78*d,1.13,'steel'],
          [r+.17*d,1.13,'titanium'],[r,.73,'oxide'],[r,-4,'dark']],24)
  }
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
