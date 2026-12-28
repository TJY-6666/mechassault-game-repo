import {workshop} from './machining.mjs'
import {ports,band} from './ports.mjs'
import {scope,optic,louver} from './fittings.mjs'
import {seats} from './fit.mjs'

export function vulture(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{MuzzleLow:[9.98,13.28,6,28],MuzzleHigh:[9.92,13.29,6,28]})
  mount('RingAux',[46,173,277.4])
  band(w,11.37,14.32,4,28)

  // This launcher has horizontal tubes cut into a pitched face. Mount
  // elliptical bezels on the face, retaining a circular frontal aperture.
  const rows=[[396.2,-24.14],[370.2,-12.46],[345.2,-1.09],[318.2,11.47]]
  for(const s of [-1,1]) {
    const side=s>0?'.L':'.R'
    for (const [y,z] of rows) for(const x of [163.8,191,219.2]) {
      mount('Rack'+side,[x*s,y,z],[0,.457,1])
      turn([[13.42,-2.9,'oxide'],[13.42,.34,'edge'],[13.08,.7,'steel'],
        [12.31,.7,'titanium'],[11.93,.32,'oxide'],[11.93,-2.9,'dark']],
        24,0,0,0,Math.PI*2,.909)
    }
    mount('Pod'+side,[406.84*s,199,12],[s,0,0])
    plate(0,0,.67,65,39,3,5,'oxide','steel')
    plate(0,0,1.6,62,36,1.65,4,'armor','titanium')
    for(const x of [-25,25]) for(const y of [-12,12]) screw(x,y,1.6,2.8)
    plate(0,0,2.34,30,10,1.4,2,'dark','steel')
    plate(0,0,3.49,24,4,1.5,1,'brass','edge')
    seat('Chassis',[50*s,276,0],[0,0,1],4)
    optic(w,7.2)
  }
  seat('Chassis',[0,253,0],[0,0,1],4)
  scope(w,51,14,'lens',7)
  seat('Roof',[0,0,-167],[0,1,0],12,[0,0,-1])
  louver(w,66,59,8,6)
  return w.parts()
}
