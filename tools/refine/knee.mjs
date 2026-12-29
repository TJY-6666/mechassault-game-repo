// The original KneeAxle has no surface. Run a pin through a captured
// journal on the shin, coaxial with the rig's lateral knee pivot.
export function knee(w,s,name,lod=null) {
  if (!['Cougar','Puma'].includes(name)) throw Error('No measured linkage for '+name)
  const [pivot,seat,pad]=name==='Cougar'
    ? [[189*s,-109.1,-134.5],50,28]
    : [[193*s,-115.6,-132.9],59,43]
  const sides=lod===null?40:[32,24,20,16][lod]
  const detailed=lod===null
  const side=s>0?'.L':'.R', axis=[s,0,0]
  const up=[0,-.46,Math.sqrt(1-.46*.46)]
  const {mount,turn,plate,screw}=w
  mount('Thigh'+side,pivot,axis,up)
  turn([[12.6,seat-6,'oxide'],[12.6,seat-.6,'steel'],[12,seat,'titanium'],
    [6.7,seat,'steel'],[6.7,seat+9.3,'oxide'],[10.9,seat+9.3,'edge'],
    [10.9,seat+11,'steel'],[10.1,seat+11.8,'oxide'],[0,seat+11.8,'dark'],
    [0,seat-6,'dark']],sides)
  if(detailed) screw(0,0,seat+11.8,6.4)

  // Allow .1 at each end and .2 at the bore before faceting.
  const shin='Shin'+side
  mount(shin,pivot,axis,up)
  turn([[14,seat+.1,'armor'],[14,seat+8.5,'steel'],[13.3,seat+9.2,'brass'],
    [6.9,seat+9.2,'steel'],[6.9,seat+.1,'oxide']],sides)
  plate(0,34,seat+8.7,16,45,8.2,2,'armor','steel',.65)
  if(detailed) plate(0,35,seat+9.55,6,30,1.8,2,'steel','titanium')
  plate(0,98,pad+6,21,29,13,3,'armor','steel',.8)
  if(detailed) for(const x of [-5.4,5.4]) screw(x,105,pad+6,3.1)

  // The strut steps inward from the journal to the narrower shin.
  const drop=seat-pad+2, run=36
  const mid=pivot.map((p,i)=>p+72*up[i]+(seat+4.6-drop/2)*axis[i])
  const normal=axis.map((z,i)=>z*run+drop*up[i])
  const along=up.map((y,i)=>y*run-drop*axis[i])
  mount(shin,mid,normal,along)
  plate(0,0,4.05,15.8,Math.hypot(run,drop)+4,8.1,1.8,'armor','steel',.65)
}
