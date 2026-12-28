import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function catapult(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{MuzzleHigh:[7.25,11.3,6,24],MuzzleLow:[10.23,17.3,8]})
  // The inner columns are only 36.9 units apart. Use thinner lands on
  // those columns and leave the warning tape clear along both outer edges.
  const radii=[16.81,15.47,15.81,17.28]
  banks(w,doc,blocks,32,name=>{
    const col=(Number(name.slice(-2))-1)%4
    return [radii[col],col===0||col===3?2.9:2.35]
  })
  seat('Chassis',[0,88,0],[0,0,1],8)
  scope(w,43,14,'lens')
  for(const s of [-1,1]) {
    const key='Pod.'+(s>0?'L':'R')
    // Set an inner cap at the bottom of the blind side socket.
    mount(key,[324.7*s,412,-105],[s,0,0])
    plug(w,12.3,6,4)
    seat(key,[0,409,-266],[s,0,0],14)
    louver(w,81,48,6,6)
    for(const y of [216,243]) {
      seat('Chassis',[(y===216?34:54)*s,y,0],[0,0,1],4)
      turn([[3.92,-3,'oxide'],[3.92,.6,'edge'],[3.4,1,'armor'],[0,1,'oxide'],[0,-3,'dark']],16)
      screw(0,0,1,2.48)
    }
    mount('Engine',[s*63,150,-190],[0,0,-1])
    for(const x of [-14,0,14]) plate(x,0,3.83,2.2,37,15,.7,'oxide','steel')
  }
  return w.parts()
}
