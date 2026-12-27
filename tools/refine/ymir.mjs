import { workshop } from './machining.mjs'

// Measurements are in 0.001 glTF units, not a claim of real-world scale.
// The front channels are named for the unmodified sockets, not weapon assignments.
export function upperDetails() {
  const {mount,turn,screw,boltCircle,plate,parts} = workshop()
  const tau=2*Math.PI
  const tilt=16.2*tau/360
  mount('MuzzleTower',[-174.58,478.95,140.93],[0,Math.sin(tilt),Math.cos(tilt)])
  turn([[42.1,-3.6,'oxide'],[42.1,.4,'titanium'],[41.3,1.15,'steel'],[38.7,1.15,'oxide'],
        [38.45,.8,'oxide'],[37.8,.8,'steel'],[37.45,1.15,'steel'],[32.15,1.15,'edge'],
        [31,1.98,'titanium'],[30.3,1.98,'edge'],[29.5,1.12,'oxide'],[29.5,-3.6,'oxide']],48)
  boltCircle(12,34.9,1.15,1.75,tau/24)

  // Blind bearing caps with two concentric seats, an outer seal and hexagonal service plug.
  function trunnion(d) {
    turn([[d,-2,'oxide'],[d,.4,'steel'],[d-.9,1.25,'titanium'],[d-2.2,1.25,'rubber'],
          [d-2.9,.6,'oxide'],[d-3.5,.6,'steel'],[d-4.1,1,'steel'],[9,1,'edge'],
          [8.25,1.7,'titanium'],[6.8,1.7,'dark'],[6.1,1,'dark'],[0,1,'oxide'],[0,-2,'dark']],40)
    turn([[5.5,.85,'steel'],[5.5,2.35,'edge'],[4.9,3,'titanium'],[2.55,3,'oxide'],
          [2.55,1.4,'dark'],[0,1.4,'dark'],[0,.85,'oxide']],6)
    boltCircle(d>24?8:6,d-6.3,1,1.82,tau/12)
  }
  mount('Tower',[-266.1,357,-132],[-1,0,0])
  trunnion(21.4)
  mount('Tower',[-181,367.5,-197.9],[0,0,-1])
  trunnion(29.4)

  for (const [suffix,side] of [['.L',1],['.R',-1]]) {
    mount('MuzzleHigh'+suffix,[side*281,101,210.05])
    turn([[22.45,-2.6,'steel'],[22.45,.1,'edge'],[21.78,.79,'titanium'],[20.30,.79,'oxide'],
          [20.05,.42,'oxide'],[19.48,.42,'steel'],[19.15,.76,'steel'],[16.05,.76,'edge'],
          [15.35,1.23,'titanium'],[14.61,1.23,'edge'],[14,.66,'oxide'],[14,-2.6,'oxide']],36)
    boltCircle(6,17.65,.76,1.15,tau/12)
    mount('MuzzleLow'+suffix,[side*281,23,230.87])
    // Keep the existing yellow armour exposed around the liner.
    turn([[31.65,-4,'oxide'],[31.65,.05,'edge'],[31.05,.7,'steel'],[27.6,.7,'oxide'],
          [27.35,.28,'oxide'],[26.87,.28,'steel'],[26.59,1.1,'edge'],[25.9,1.33,'titanium'],
          [25.3,1.33,'edge'],[24.68,.74,'oxide'],[24.68,-4,'oxide']],48)
    boltCircle(8,29.35,.7,1.23,tau/16)
    mount('Pod'+suffix,[side*376.6,56.2,-84.3],[side,0,0])
    trunnion(20)
    // Add depth only inside the pair of vertical vents already in each forearm.
    for(const z of [-4.0,20.35]) {
      mount('Pod'+suffix,[side*376,30,z],[side,0,0])
      for(let i=-2;i<=2;i++) plate(0,i*6,-1,10.7,1.55,4,.53,'oxide','steel',.24)
    }
    mount('Pod'+suffix,[side*379,30,8],[side,-.006,-.02])
    for(const x of [-30,30]) for(const y of [-23,23]) {
      turn([[2.65,-3,'oxide'],[2.65,.65,'steel'],[2.2,1,'oxide'],[0,1,'oxide'],[0,-3,'dark']],16,x,y)
      screw(x,y,1,1.95)
    }

    // Access covers follow the planar lower facets, clear of the folded shoulder armour.
    mount('Chassis',[side*115,145,107.85],[side*.805,-.267,1])
    plate(0,0,.76,48,54,2.35,6,'rubber','oxide',.42)
    plate(0,0,1.36,45,51,1.2,5.4,'armor','steel',.55)
    for(const x of [-17,17]) for(const y of [-19,19]) screw(x,y,1.36,1.94)
    plate(0,14,1.95,14,3.2,1,.95,'oxide','titanium',.32)
    plate(0,14,2.12,9.3,1.22,.5,.46,'dark','dark',.16)

    // The two recesses alongside the central rib are open at the front.
    mount('Chassis',[side*39,111,69.95],[0,.047,1])
    plate(0,0,4,18.6,82,6,2,'dark','oxide')
    for(let j=-4;j<=4;j++) plate(0,j*8.4,9.8,18.7,2.8,7,1,'oxide','steel')
  }
  // Deep burgundy ballistic glass, stepped housing, rubber gasket, slim retaining rails.
  // All geometry sits inside the existing cavity, below the roof's front edge.
  mount('Roof',[0,273,132])
  plate(0,0,-.95,97,26.7,8,4,'oxide','steel',.75)
  plate(0,0,-.32,94,25.4,1.4,3,'rubber','rubber',.49)
  plate(0,0,.43,89,22.5,1.4,2.45,'glass','wine',.7)
  for(const x of [-23.65,23.65]) plate(x,0,1,1.35,23.7,1,.42,'oxide','steel',.22)
  for(const x of [-53.6,53.6]) for(const y of [-9,9]) screw(x,y,6.24,2.22)
  for(const x of [-39,39]) screw(x,19.7,6.25,1.72)
  // Recessed roof fasteners clear the shoulder carriage at every keyed pose.
  mount('Chassis',[0,303.42,0],[0,1,0],[0,0,-1])
  for (const x of [-74,74]) for (const z of [13,96]) {
    turn([[4.4,-.8,'oxide'],[4.4,.32,'steel'],[3.9,.68,'oxide'],[0,.68,'dark'],[0,-.8,'dark']],20,x,z)
    screw(x,z,.68,3.36)
  }
  // Split retainer. The cutouts clear thigh rise during acceleration.
  mount('Pelvis',[0,0,-54],[0,1,0],[0,0,-1])
  for(const [start,length] of [[156,228],[78,24]]) {
    turn([[82,23,'steel'],[83.65,23.55,'oxide'],[83.65,24.3,'rubber'],[83,24.55,'rubber'],
          [83,25.15,'edge'],[83.65,25.4,'steel'],[83.65,26.5,'edge'],[82.6,27,'oxide'],
          [78.1,27,'oxide'],[78.1,23,'oxide']],length/4,0,0,start*tau/360,length*tau/360)
  }
  // Keep the six rear slots open. Narrow recessed vertical vanes support the horizontal ribs.
  mount('Engine',[0,0,-222],[0,0,-1])
  for(const [y,h] of [[94,15],[119,16],[145,18],[177,23],[209,22],[240,22]]) {
    for(const x of [-20,-10,0,10,20]) plate(x,y,-1,1.65,h,7.5,.55,'oxide','steel',.32)
  }
  return parts()
}
