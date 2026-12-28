import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function summoner(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{
    'MuzzleHigh.L':[30.92,39.6,8,32],
    'MuzzleHigh.R':[12.65,19.46,6],
    'MuzzleLow.R':[4.1,8.77,4,24]
  })
  banks(w,doc,blocks,9,name=>name==='Socket.Bank05'?[10.99,3.2]:[7.74,2.71])
  mount('Tower',[82,453,109.9])
  // Spaced locking segments on the raised outer rim of the nine-tube plate.
  for(let i=0;i<8;i++) {
    const a=(i+.5)*Math.PI/4
    turn([[63,-2,'oxide'],[63,.71,'edge'],[62.4,1.25,'armor'],[56.17,1.25,'steel'],
          [55.5,.82,'oxide'],[55.5,-2,'oxide']],8,0,0,a-.36,.72)
    for(const angle of [a-.23,a+.23]) screw(59.2*Math.cos(angle),59.2*Math.sin(angle),1.25,2.51,a)
  }
  // Recess the glazing deep inside the raised, offset observation hood.
  mount('Roof',[-111,349,-55])
  scope(w,40,15,'glass')
  seat('Chassis',[-15,245,0],[0,0,1],6)
  louver(w,52,20,3)
  for(const s of [-1,1]) {
    const key=s>0?'L':'R'
    mount('Shoulder.'+key,[s*277.6,271,-65],[s,0,0])
    plug(w,38,10)
    mount('Engine',[s*63,249,-171],[0,0,-1])
    for(const x of [-16,0,16]) plate(x,0,2.81,2.33,68,6.71,.76,'oxide','steel')
    seat('Chassis',[s*130,254,0],[0,0,1],12)
    for(const x of [-13,13]) for(const y of [-19,19]) {
      turn([[3.4,-3,'steel'],[3.4,.8,'edge'],[3,1,'oxide'],[0,1,'dark'],[0,-3,'dark']],16,x,y)
      screw(x,y,1,2.51)
    }
  }
  return w.parts()
}
