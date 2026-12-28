import {workshop} from './machining.mjs'
import {ports} from './ports.mjs'

export function atlas(doc,blocks) {
  const w=workshop()
  const {mount,turn,plate,screw}=w
  ports(w,doc,blocks,{
    MuzzleChest:[10.93,18.80,8,36],
    MuzzleHigh:[10.24,18.12,6],
    MuzzleLow:[9.83,18.14,6]
  })
  for(const [key,sign] of [['L',1],['R',-1]]) {
    // The eyes are shallower and closer to the nose than on Prometheus.
    mount('Roof',[23.65*sign,437.3,59.5],[.51*sign,-.22,1])
    turn([[6.52,-2,'oxide'],[6.52,3.7,'steel'],[6.17,4.15,'titanium'],
          [5.74,4.15,'oxide'],[5.54,3.48,'dark'],[5.04,3.48,'dark'],[5.04,-2,'dark']],28)
    turn([[5.35,1.4,'dark'],[5.35,3.24,'ruby'],[4.41,3.74,'ruby'],[3.4,4.08,'signal'],
          [2.03,4.42,'ruby'],[0,4.57,'ruby'],[0,1.4,'dark']],28)
    // Recessed inspection plate rolls slightly around each green arm housing.
    mount('Pod.'+key,[401.8*sign,153,48],[sign,.021,-.168])
    plate(0,0,.76,49,34,3,5,'rubber','oxide')
    plate(0,0,1.57,46,31,1.4,4.4,'armor','steel',.48)
    for(const x of [-18,18]) for(const y of [-10,10]) screw(x,y,1.57,1.86)
    plate(0,0,2.5,19,7.5,1.5,1.7,'oxide','steel',.32)
    plate(0,0,3.34,14,3.55,1,1.35,'brass','edge',.32)
    for(const z of [-5,94]) {
      mount('Pod.'+key,[(z<0?389.12:407.27)*sign,151,z],[sign,.017,z<0?-.31:-.10])
      for(const y of [-21,21]) {
        turn([[3.85,-1.55,'steel'],[3.85,.47,'edge'],[3.43,.87,'oxide'],[0,.87,'dark'],[0,-1.55,'dark']],16,0,y)
        screw(0,y,.87,2.75)
      }
    }
    // Narrow vertical strakes behind the gold-framed chest grilles.
    mount('ChestPod.'+key,[104*sign,331,89])
    for(const x of [-8.5,0,8.5]) plate(x,0,1.55,1.29,55,5,.52,'oxide','steel',.21)
    for(const x of [-16,16]) for(const y of [-31,32]) {
      turn([[2.4,4.6,'steel'],[2.4,9.4,'edge'],[2.09,9.81,'oxide'],[0,9.81,'dark'],[0,4.6,'oxide']],16,x,y)
      screw(x,y,9.81,1.7)
    }
  }
  // The recessed centre beneath the painted chest beam.
  mount('Chassis',[0,281,56.52],[0,-.041,1])
  plate(0,0,.53,36,44,2.75,3,'dark','oxide')
  for(let i=-3;i<=3;i++) plate(0,5.3*i,4.68,34,2.35,4.4,.76,'oxide','titanium',.28)
  // Follow the staggered slats of the sloping rear grille. Each fin
  // intersects a transverse rib on the Engine joint, behind its front edge.
  mount('Engine',[0,0,0],[0,0,-1])
  for(let i=-7;i<=7;i++) {
    for(const [y,z] of [[270,159],[288,164],[305,170],[322,178],[340,185]]) {
      plate(i*6.5,y,z,1.55,17.75,7,.55,'oxide','steel',.25)
    }
  }
  return w.parts()
}
