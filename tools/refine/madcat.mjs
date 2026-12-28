import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,optic,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function madcat(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw}=w
  ports(w,doc,blocks,{MuzzleHigh:[15.2,21.06,8,32],MuzzleLow:[6.19,9,4,24]})
  // The lowest row has larger sockets. Keep the red inserts visible.
  banks(w,doc,blocks,30,(name,pos)=>[pos.y<350?10.77:10.33,3.08])
  seat('Chassis',[0,263,0],[0,0,1],8)
  scope(w,43,14,'lens')
  for(const s of [-1,1]) {
    const key=s>0?'L':'R'
    // Two recessed lenses below the canopy, aligned with the existing apertures.
    seat('Chassis',[s*33,217,0],[0,0,1],10)
    optic(w,10.6,'glass')
    seat('Chassis',[s*67,232,0],[0,0,1],5)
    plug(w,6.4,4)
    mount('Rack.'+key,[369.1*s,389,-75],[s,0,0])
    // Short hinges either side of the gold side panel's horizontal seam.
    for (const x of [-77,77]) {
      plate(x,0,.46,23,45,4,3,'oxide','steel')
      for(const y of [-14,14]) {
        plate(x,y,1.53,21,15,1.5,2,'armor','titanium')
        for(const dx of [-5,5]) screw(x+dx,y,1.53,2.3)
      }
      mount('Rack.'+key,[371.3*s,389,-75-x*s],[0,0,1])
      for(const z of [-12,-4,4]) w.turn([[5,z,'steel'],[5,z+7.6,'edge'],[4.7,z+7.94,'oxide'],
                                         [0,z+7.94,'oxide'],[0,z,'oxide']],16)
      mount('Rack.'+key,[369.1*s,389,-75],[s,0,0])
    }
    mount('Pod.'+key,[422.2*s,49,91],[s,0,0])
    louver(w,55,39,5)
    for(const x of [-35,35]) for(const y of [-22,22]) screw(x,y,.12,2.84)
    // Set the stays just behind the gold perimeter of the two heat exchangers.
    mount('Engine',[s*77,253,-139],[0,0,-1])
    for(const x of [-9,0,9]) plate(x,0,2.64,1.67,87,3.48,.56,'oxide','steel',.21)
  }
  mount('Engine',[0,282,-161.7],[0,0,-1])
  plug(w,12)
  return w.parts()
}
