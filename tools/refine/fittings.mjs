// Auxiliary fittings use the current local mounting plane. A recessed seal
// and a raised lip keep the dark insert separated from the painted panels.
export function louver(w,width,height,count,depth=4,lip='titanium') {
  const pitch=(height-5)/count
  w.plate(0,0,.48,width,height,depth,2.3,'dark','steel')
  for (let i=0;i<count;i++)
    w.plate(0,pitch*(i-(count-1)/2),2.8,width-5,pitch*.51,2.9,.59,'oxide',lip,.22)
  for(const x of [-1,1]) w.plate(x*(width*.5-1.6),0,3.22,2.8,height-4,3.4,.81,'armor','steel')
}

export function scope(w,width,height,finish='glass',depth=5) {
  w.plate(0,0,.77,width,height,depth,3.2,'rubber','steel')
  w.plate(0,0,1.82,width-2.4,height-2.4,1.48,2.5,'armor','titanium')
  w.plate(0,0,2.56,width-6,height-5.2,1.1,1.54,'dark','oxide')
  w.plate(0,0,2.92,width-9,height-7.8,.89,1.12,finish,'lens',.27)
  w.plate(0,height*.5-2.38,4,width-6,1.85,3.82,.52,'steel','edge',.19)
}
export function plug(w,r,studs=6,depth=4) {
  w.turn([[r,-depth,'oxide'],[r,.4,'edge'],[r*.94,1,'steel'],[r*.61,1,'oxide'],
          [r*.55,.23,'dark'],[0,.23,'dark'],[0,-depth,'dark']],24)
  w.boltCircle(studs,r*.786,1,r*.103,.33)
  w.turn([[r*.5,.13,'titanium'],[r*.5,1.3,'edge'],[r*.45,1.65,'armor'],
          [0,1.65,'armor'],[0,.13,'oxide']],8)
  w.screw(0,0,1.65,r*.3)
}

// Concentric lens elements inside the dark baffle. The curved front has
// no emission by default and picks up the light of the surrounding studio.
export function optic(w,r,finish='lens') {
  const scaled=profile=>profile.map(([a,b,f])=>[a*r,b*r,f])
  w.turn(scaled([[1,-.55,'oxide'],[1,.12,'edge'],[.92,.21,'steel'],[.76,.21,'oxide'],
    [.72,.15,'brass'],[.68,.15,'dark'],[.68,-.55,'dark']]),28)
  w.turn(scaled([[.73,-.21,'dark'],[.73,.08,finish],[.61,.14,finish],[.4,.185,finish],
    [.24,.201,finish],[0,.21,finish],[0,-.21,'dark']]),28)
}
