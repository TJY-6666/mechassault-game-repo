import {workshop} from './machining.mjs'
import {ports,band} from './ports.mjs'
import {scope,plug} from './fittings.mjs'
import {seats} from './fit.mjs'

export function uller(doc,blocks) {
  const w=workshop(), seat=seats(w,doc,blocks)
  const {mount,plate,screw}=w
  // The legacy rig names its actual moving barrel bones Upper and Lower.
  // Preserve both short left pieces and the longer lower barrel on the right.
  for(const [bone,point,r,d,n] of [
    ['Upper.L',[342.83,60.43,109.56],8.21,12.9,6],
    ['Lower.L',[307.4,-13.15,111.13],10.83,16.22,6],
    ['Upper.R',[-354.98,33.8,151.64],7.97,12.9,6],
    ['Lower.R',[-356.78,-28,309.9],8.3,12.36,6]]) {
    mount(bone,point)
    band(w,r,d,n,32)
  }
  mount('Shoulder.L',[366.78,230,-132.3],[1,0,0])
  plug(w,31.4,8,6)
  mount('Shoulder.R',[-346.97,229,-132.3],[-1,0,0])
  plug(w,30.63,8,6)

  // Twin rear access plates follow the repaired solid tower backs.
  for(const x of [-163,184]) {
    mount('Chassis',[x,391,-250.24],[0,0,-1])
    plate(0,0,.43,62,83,3,6,'rubber','steel')
    plate(0,0,1.14,59.5,80.5,1.38,5,'armor','titanium')
    for(const y of [-32,32]) for(const dx of [-22,22]) screw(dx,y,1.14,2.77)
    plate(0,-17,2.22,33,12,1.57,2.4,'oxide','steel')
    plate(0,-17,3.06,26,5,1.41,1.45,'steel','edge')
    // Internal grille stays set behind the tower's outer painted lips.
    mount('Chassis',[x,396,-124.4])
    for(const dx of [-11,11]) plate(dx,0,2.07,1.91,108,13,.68,'oxide','titanium')
  }
  seat('Chassis',[9.8,331,0],[0,0,1],8)
  scope(w,54,16,'lens')
  mount('Chassis',[10,254,-308.2],[0,0,-1])
  for(const dx of [-41,-20,0,20,41]) plate(dx,0,3.42,2.35,84,22,.78,'oxide','steel')
  return w.parts()
}
