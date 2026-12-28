// KitFox-Walk uses animated rigid nodes. All dimensions below are mm in
// each node's own axes. The glTF hierarchy supplies the pose at runtime.
import {Vector3} from 'three'

function knee(w,side,s) {
  // The lower leg owns both the exposed 18-sided steel seat and the
  // dark octagonal end of the axle. Leave the chipped outer race intact.
  w.mount('Shin_'+side,[442*s,0,0],[s,0,0])
  w.turn([[120,-3,'oxide'],[120,4,'edge'],[117,7,'steel'],
          [94,7,'titanium'],[91,4,'rubber'],[91,-3,'oxide']],36)
  w.boltCircle(8,105,7,10.1,Math.PI/8)
  w.turn([[66,19,'oxide'],[66,28,'edge'],[62,32,'titanium'],
          [53,32,'brass'],[50,35,'oxide'],[44,35,'steel'],[42,32,'dark'],
          [0,32,'dark'],[0,19,'dark']],32)
  w.turn([[37,29,'steel'],[37,45,'titanium'],[33,49,'steel'],
          [20,49,'edge'],[17,46,'oxide'],[17,35,'dark'],[0,35,'dark'],[0,29,'dark']],6,0,0,.18)
}

function ankle(w,side,s) {
  // The ankle uses the foot frame. Keep the original ochre ring visible
  // between the three retaining dogs and around the decagonal end cap.
  w.mount('Foot_'+side,[387*s,0,0],[s,0,0])
  for(let j=0;j<3;j++) {
    const a=(j*2/3+.5)*Math.PI
    w.turn([[112,-3,'oxide'],[112,5,'edge'],[109,8,'steel'],
            [90,8,'titanium'],[87,5,'rubber'],[87,-3,'oxide']],
           12,0,0,a-.73,1.46)
    for(const t of [a-.4,a+.4]) w.screw(99*Math.cos(t),99*Math.sin(t),8,9,t)
  }
  w.turn([[56,17,'oxide'],[56,26,'steel'],[51,31,'edge'],
          [42,31,'rubber'],[39,28,'dark'],[0,28,'dark'],[0,17,'oxide']],28)
  w.screw(0,0,28,34,.37)
}

function pivot(w,name,origin,s) {
  // Oil plug and safety screws on the exposed face of each cross pin.
  w.mount(name,origin,[s,0,0])
  w.boltCircle(4,55,0,8.1,Math.PI/4)
  w.turn([[29,6,'oxide'],[29,14,'edge'],[26.5,16.5,'brass'],
          [22,16.5,'rubber'],[20,14,'dark'],[0,14,'dark'],[0,6,'dark']],24)
  w.screw(0,0,14,17,.24)
}

function hydraulics(w,side,s) {
  // The GLB retains the neutral diagonal of the two pins in both parts.
  // Only their node rotations track the changing direction during a step.
  const axis=new Vector3(98*s,-1220,-106).normalize()
  const radial=new Vector3(s,0,0)
  radial.addScaledVector(axis,-radial.dot(axis)).normalize()
  w.mount('Ram_'+side,[0,0,0],axis.toArray(),radial.toArray())
  // Two clamp bands between the copper ferrule and the orange label.
  for(const z of [259,419]) {
    w.turn([[88,z,'oxide'],[99,z+5,'steel'],[99,z+12,'oxide'],
            [96,z+15,'rubber'],[96,z+23,'edge'],[100,z+26,'titanium'],
            [100,z+35,'oxide'],[88,z+40,'oxide']],28)
  }
  w.mount('Ram_'+side,axis.clone().multiplyScalar(359).toArray(),radial.toArray(),axis.toArray())
  w.plate(0,0,101,59,164,23,9,'oxide','steel',3)
  w.plate(0,0,107,50,151,9,7,'armor','titanium',2)
  for(const y of [-58,58]) w.screw(0,y,107,10,y*.03)
  w.turn([[21,104,'steel'],[21,115,'edge'],[18,118,'brass'],
          [14,118,'oxide'],[14,121,'dark'],[0,121,'dark'],[0,104,'oxide']],18)
  w.screw(0,0,121,12,.18)

  // At full compression the 717 mm barrel nose reaches station 172
  // on the slide. Keep the lock ring between the shin and copper collar.
  w.mount('Slide_'+side,[0,0,0],axis.negate().toArray(),radial.toArray())
  w.turn([[72,135,'oxide'],[79,135,'steel'],[82,138,'brass'],
          [82,144,'edge'],[78,148,'rubber'],[72,148,'oxide']],28)
}

export function kitfoxLegs(w) {
  for(const [side,s] of [['L',1],['R',-1]]) {
    knee(w,side,s)
    ankle(w,side,s)
    pivot(w,'Thigh_'+side,[613*s,-468,-258],s)
    pivot(w,'Shin_'+side,[591*s,-518,480],s)
    hydraulics(w,side,s)
  }
}
