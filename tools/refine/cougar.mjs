import {knee} from './knee.mjs'
import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function cougar(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,screw,turn}=w
  ports(w,doc,blocks,{MuzzleHigh:[13.29,17.91,6],MuzzleLow:[17.89,23.7,8]})
  // The outer sockets sit 10 units behind the innermost pair.
  banks(w,doc,blocks,8,name=>[name.includes('Bank2')?13.12:13.78,2.36])
  mount('Chassis',[0,240,322.93])
  scope(w,41,15,'lens',6)
  mount('Jet',[0,276,-329.86],[0,0,-1])
  plug(w,22.42,8,8)
  for(const s of [-1,1]) {
    knee(w,s,'Cougar')
    const side=s>0?'.L':'.R'
    mount('Shoulder'+side,[s*447.4,275,-22],[s,0,0])
    plug(w,29.42,8,6)
    mount('Pod'+side,[s*472.4,155,70],[s,0,0])
    plug(w,18.9,6,5)
    seat('Chassis',[s*126,268,0],[0,0,1],10)
    louver(w,32,39,5)
    for(const [x,y] of [[212,305],[328,304],[258,303]]) {
      seat('Chassis',[s*x,y,0],[0,0,1],5)
      turn([[5.4,-4,'oxide'],[5.4,.57,'edge'],[5,1.04,'titanium'],[0,1.04,'dark'],[0,-4,'dark']],18)
      screw(0,0,1.04,3.71)
    }
  }
  return w.parts()
}
