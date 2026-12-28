import {workshop} from './machining.mjs'
import {banks,ports} from './ports.mjs'
import {scope,optic,louver,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function thor(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{MuzzleHigh:[15.38,21.4,8],MuzzleLow:[8.91,14,6]})
  // The seven bores form a slightly skewed hexagon on this launcher.
  const bores=[11.57,11.26,11.35,11.71,11.4,11.13,11.96]
  banks(w,doc,blocks,7,name=>[bores[Number(name.slice(-2))-1],3.43])
  mount('Tower',[175,458,201.9])
  turn([[64,-5,'steel'],[64,.3,'edge'],[63.2,.84,'armor'],[60.7,.84,'oxide'],
        [60.2,.44,'rubber'],[59.4,.44,'steel'],[58.9,.85,'titanium'],
        [57.8,.85,'oxide'],[57.8,-5,'oxide']],60)
  w.boltCircle(12,62,.84,1.61,.23)
  // Follow the steep slope of the sunken windshield.
  mount('Roof',[-86,391,43.55],[0,1.61,1])
  scope(w,39,16,'glass')
  seat('Chassis',[-98,311,0],[0,0,1],14)
  optic(w,12.4)
  seat('Chassis',[37,270,0],[0,0,1],8)
  louver(w,54,16,3)
  mount('Engine',[0,256,-207.7],[0,0,-1])
  plate(0,0,.62,46,76,2,6,'oxide','steel')
  plate(0,0,1.32,43,72,1.3,5,'armor','titanium')
  for(const x of [-16,16]) for(const y of [-29,29]) screw(x,y,1.32,2.73)
  for(const y of [-10,10]) plate(0,y,3,26,3,2,1,'steel','edge')
  for(const s of [-1,1]) {
    const key=s>0?'L':'R'
    seat('Pod.'+key,[0,93,14],[s,0,0],10)
    plug(w,21,8,5)
    seat('Shoulder.'+key,[0,285,-33],[s,0,0],11)
    louver(w,42,41,6,6)
  }
  return w.parts()
}
