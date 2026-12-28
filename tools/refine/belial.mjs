import {workshop} from './machining.mjs'
import {banks,ports,band} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function belial(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,screw,turn}=w
  ports(w,doc,blocks,{Muzzle:[12.18,18.24,6],RingBrow:[7.85,11.94,4,28]})
  mount('RingAux',[-426,201,169])
  band(w,7.42,11.4,4,28)
  // Sockets sit on the proud outer rim. The actual circular face is
  // recessed ten units. Rasterized openings measure 17.5 to 17.75 across.
  banks(w,doc,blocks,6,[8.93,3.41,-9.87])
  mount('Roof',[0,419,128])
  turn([[54.5,-2.3,'oxide'],[54.5,.5,'edge'],[53.9,1.1,'steel'],
        [48,1.1,'oxide'],[47.5,.3,'rubber'],[47.5,-2.3,'dark']],48)
  w.boltCircle(12,51,1.1,2.36,.25)
  mount('Chassis',[0,268,187],[0,.06,1])
  scope(w,60,15,'lens',6)
  for(const s of [-1,1]) {
    mount('Pod.'+(s>0?'L':'R'),[497.62*s,253,26],[s,0,0])
    louver(w,51,32,4)
    for(const x of [-25,25]) for(const y of [-20,20]) {
      turn([[3.8,-4,'oxide'],[3.8,.42,'edge'],[3.38,.91,'steel'],
            [0,.91,'dark'],[0,-4,'dark']],14,x,y)
      screw(x,y,.91,2.73)
    }
  }
  mount('Engine',[0,269,-290.2],[0,0,-1])
  plug(w,43.6,12,8)
  for(let i=0;i<4;i++) {
    const a=i*Math.PI/2
    turn([[52,-9.56,'oxide'],[52,-2.7,'edge'],[51.2,-2.1,'titanium'],
          [47,-2.1,'steel'],[46,-2.9,'oxide'],[46,-9.56,'oxide']],12,0,0,a+.07,1.43)
  }
  return w.parts()
}
