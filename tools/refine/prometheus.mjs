import {workshop} from './machining.mjs'
import {ports} from './ports.mjs'

export function prometheus(doc,blocks) {
  const w=workshop()
  const {mount,plate,screw,turn}=w
  ports(w,doc,blocks,{
    MuzzleChest:[5.92,10.25,4,24],
    MuzzleHigh:[8.68,14.84,6],
    MuzzleLow:[7.3,13.01,6]
  })
  for(const [key,sign] of [['L',1],['R',-1]]) {
    // The stagger and pitch differ between the two columns. Follow the existing
    // elliptical recesses instead of substituting a regular grid.
    for(const [x,rows] of [[78.45,[264.1,279.25,294.38,309.75,325.62]],
                           [101.88,[267,284.62,300.25,314.75,329.88]]]) {
      for(const y of rows) {
        mount('ChestPod.'+key,[x*sign,y,59])
        turn([[5.56,-2.8,'oxide'],[5.56,.03,'steel'],[5.12,.66,'titanium'],
              [4.64,.66,'edge'],[4.07,.38,'oxide'],[4.07,-3.1,'dark']],24,0,0,0,2*Math.PI,1.715)
      }
    }
    // Small optical barrels sit behind the brows in the pre-existing dark wells.
    mount('Roof',[22.8*sign,450.8,23.8],[.56*sign,-.083,1])
    turn([[6.95,-2.7,'oxide'],[6.95,3.3,'steel'],[6.59,3.75,'oxide'],
          [5.88,3.75,'rubber'],[5.48,3.22,'brass'],[5.12,3.62,'dark'],[5.12,-2.7,'dark']],32)
    turn([[5.48,1.4,'dark'],[5.48,2.7,'lens'],[4.71,3.13,'lens'],
          [3.45,3.58,'lens'],[1.88,3.82,'lens'],[0,3.91,'lens'],[0,1.4,'dark']],32)
    // Four studs on the ivory shoulder plate, and reinforced forearm hatches.
    mount('Shoulder.'+key,[315.45*sign,293.4,-94],[sign,0,-.124])
    for(const x of [-12,12])for(const y of [-12,12]) screw(x,y,.03,2.42)
    mount('Pod.'+key,[352.12*sign,135,34],[sign,0,0])
    plate(0,0,.64,52,27,1.87,2.4,'rubber','oxide')
    plate(0,0,1.18,49.8,24.8,1.02,2.08,'armor','titanium')
    for(let j=-2;j<=2;j++) plate(0,3.89*j,2.87,37.7,1.99,2.1,.71,'oxide','steel',.29)
    for(const x of [-22,22])for(const y of [-9.15,9.15]) screw(x,y,1.18,1.45)
  }
  // Set the cooler's vertical fins behind the five original transverse slats.
  mount('Engine',[0,283,-157],[0,0,-1])
  for(let i=-10;i<=10;i++) plate(i*5.37,0,3.33,1.24,90.5,4.6,.48,'oxide','steel',.23)
  return w.parts()
}
