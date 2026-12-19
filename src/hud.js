import {clamp,clock,TAU,angle,systems} from './data.js'
import {paths} from './ui.js'
const orange='#ff7939',white='#f7fcff',soft='#bdcfda',red='#ff4f44',ice='#5de2ff',black='#08121ded',gold='#ffc561',green='#61ffa2'
const icons=new Map()
const flat=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
function glyph(ctx,name,x,y,size,color){
 if(!icons.has(name))icons.set(name,new Path2D(paths[name]))
 ctx.save();ctx.translate(x,y);ctx.scale(size/42,size/42);ctx.strokeStyle=color;ctx.lineWidth=2;ctx.stroke(icons.get(name));ctx.restore()
}
export function drawHUD(c,b,u,width,height){
 const duel=b.duel,split=b.split,scale=Math.min(width/(split?730:1330),height/(split?960:817))
 const w=width/scale,h=height/scale,cx=w/2,cy=h/2
 c.scale(scale,scale)
 const rect=(x,y,r,s,color)=>{c.fillStyle=color;c.fillRect(x,y,r,s)}
 const text=(s,x,y,size=18,color=white,align='left',bold=600,font='Cond')=>{
  c.fillStyle=color;c.font=bold+' '+size+'px '+font;c.textAlign=align;c.textBaseline='middle';c.fillText(s,x,y)
 }
 function line(x1,y1,x2,y2,col=white,size=1){
  c.strokeStyle=col;c.lineWidth=size;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()
 }
 function ring(x,y,r,col,size=1,start=0,end=TAU){
  c.strokeStyle=col;c.lineWidth=size;c.beginPath();c.arc(x,y,r,start,end);c.stroke()
 }
 function panel(x,y,w,h,col=black){
  c.fillStyle=col;c.beginPath();c.moveTo(x,y);c.lineTo(x+w,y);c.lineTo(x+w,y+h-8);c.lineTo(x+w-8,y+h);c.lineTo(x,y+h);c.closePath();c.fill()
 }
 function chevron(x,y,d,col){
  c.save();c.translate(x,y);c.rotate(d);c.beginPath();c.moveTo(0,-9);c.lineTo(7,6);c.lineTo(0,3);c.lineTo(-7,6);c.closePath();c.fillStyle=col;c.fill();c.restore()
 }
 function bar(x,y,size,height,amount,col,n=1){
  rect(x,y,size,height,'#65778774')
  rect(x,y,clamp(amount)*size,height,col)
  for(let k=1;k<n;k++)rect(x+k*size/n-1,y,2,height,black)
 }
 const op=b.op
 const enemies=b.others(u).filter(o=>o.hp>0&&!(o.active&&o.spec==='cloak'))
 const objectives=b.targets.filter(o=>o.hp>0)
 const markerPos=(o,y)=>{const p=o.p.clone();p.y+=y;p.project(u.camera);return [(1+p.x)*cx,(1-p.y)*cy,p.z<1&&p.z>0]}
 const glowText=(str,x,y,s,col=white)=>{c.shadowColor='#000';c.shadowBlur=4;text(str,x,y,s,col,'center',700);c.shadowBlur=0}
 const v=c.createRadialGradient(cx,cy,h*.24,cx,cy,Math.hypot(cx,cy))
 v.addColorStop(0,'#00000000');v.addColorStop(1,'#05132366');rect(0,0,w,h,v)
 if(u.hurt>0||u.hp/u.maxHp<.26){
  const g=c.createRadialGradient(cx,cy,h*.28,cx,cy,Math.max(cx,cy)*1.13)
  g.addColorStop(0,'#d8000000');g.addColorStop(1,'rgba(244,33,8,'+Math.max(u.hurt*1.6,u.hp/u.maxHp<.26?.27:0)+')')
  rect(0,0,w,h,g)
  if(u.hurt>0){
   const theta=angle(u.yaw-u.damageYaw)-Math.PI/2
   ring(cx,cy,87,red,4,theta-.34,theta+.34)
  }
 }
 // World-space markers and threat brackets.
 const labels=[]
 for(const o of [...enemies,...objectives]){
  const focus=u.lock===o,dist=flat(o.p,u.p),obj=!!o.kind
  const color=obj?(o.kind==='relay'?gold:ice):focus?orange:red
  const [x,y,on]=markerPos(o,o.kind==='zone'?3:o.h+.51)
  const [tx,ty,centerOn]=markerPos(o,o.h*.55)
  if(!on||x<50||x>w-50||y<64||y>h-64){
   if(!obj&&!o.label)continue
   const theta=angle(u.yaw-Math.atan2(u.p.x-o.p.x,u.p.z-o.p.z))
   const dx=Math.sin(theta),dy=-Math.cos(theta)
   const len=Math.min((cx-55)/Math.max(.0001,Math.abs(dx)),(cy-99)/Math.max(.0001,Math.abs(dy)))
   const mx=cx+dx*len,my=cy+dy*len;chevron(mx,my,theta,color)
   glowText(Math.round(dist)+' M',mx,my+17,14)
   continue
  }
  if(!obj&&!o.label&&!focus&&(!b.sight(u.camera.position,o.p.clone().setY(o.p.y+o.h*.73))))continue
  let top=y-24
  for(const l of labels)if(Math.abs(x-l.x)<86&&Math.abs(top-l.top)<33)top=l.top-36
  labels.push({x,top})
  if(focus&&centerOn){
   const s=clamp((ty-y)*.84,19,108)
   for(let i of [-1,1])for(let j of [-1,1]){
    line(tx+i*s,ty+j*s,tx+i*(s-10),ty+j*s,color,2.5)
    line(tx+i*s,ty+j*s,tx+i*s,ty+j*(s-10),color,2.5)
   }
  }
  const label=(o.label||o.kind||o.c.id).toUpperCase()+'   '+Math.round(dist)+' M'
  const span=label.length*3.1+21
  panel(x-span/2,top-6,span,20,'#0b1723df')
  text(label,x,top+3,13.2,white,'center',600)
  rect(x-span/2,top+14,span,4,black)
  rect(x-span/2,top+14,span*(o.kind==='zone'?o.progress:o.hp/o.maxHp),4,color)
  if(obj||o.label)chevron(x,top+24,Math.PI,color)
 }
 for(const o of b.drops)if(flat(o.p,u.p)<56){
  const [x,y,on]=markerPos(o,3.4)
  if(on&&b.sight(u.camera.position,o.p.clone().setY(1.5)))glowText(o.kind==='heal'?'+':'▲',x,y,20,o.kind==='heal'?green:gold)
 }
 // Reticle and heat.
 c.shadowBlur=3;c.shadowColor='#000a'
 const ac=u.hot?red:u.lock?orange:white
 ring(cx,cy,18,ac,2.2,.45,2.69);ring(cx,cy,18,ac,2.2,3.59,5.83)
 for(let i of [-1,1]){line(cx+i*11,cy,cx+i*28,cy,ac,2);line(cx,cy+i*12,cx,cy+i*23,ac,1.6)}
 rect(cx-2,cy-2,4,4,ac)
 if(u.hit>0)for(const i of [-1,1])for(const j of [-1,1])line(cx+i*5,cy+j*5,cx+i*11,cy+j*11,white,2.7)
 if(u.heat>0){
  ring(cx,cy,32,'#081015aa',4,.64,2.5)
  ring(cx,cy,32,u.heat>80?red:gold,4,.64,.64+u.heat*.0186)
 }
 c.shadowBlur=0
 if(u.hot){panel(cx-60,cy+47,120,25,'#b42e15ef');text('OVERHEATED',cx,cy+59,16,white,'center',800)}
 else if(u.focus&&u.lock)glowText('TRACKING',cx,cy+51,13,white)
 // Tactical scope. Forward is always up, with distant contacts at the rim.
 const r=split?64:75,rx=w-r-31,ry=r+30
 c.save();c.translate(rx,ry);c.beginPath();c.arc(0,0,r,0,TAU);c.fillStyle='#07121ed9';c.fill();c.clip()
 c.beginPath();c.moveTo(0,0);c.lineTo(-.74*r,-r);c.lineTo(.74*r,-r);c.closePath();c.fillStyle='#b8e4fa22';c.fill()
 ring(0,0,r-1,'#c4daef94',2);ring(0,0,r*.55,'#d5efff33')
 line(-r,0,r,0,'#ddeeff30');line(0,-r,0,r,'#ddeeff30')
 const cs=Math.cos(u.yaw),sn=Math.sin(u.yaw),k=r/117
 const radar=o=>{
  let dx=o.x-u.p.x,dz=o.z-u.p.z
  const f=Math.min(k,(r-7)/Math.max(.01,Math.hypot(dx,dz)))
  return [(cs*dx-sn*dz)*f,(cs*dz+sn*dx)*f]
 }
 for(const m of b.blocks)if(m.hp>0&&flat(u.p,m)<112){
  const [x,y]=radar(m)
  c.save();c.translate(x,y);c.rotate(u.yaw);rect(-m.w*k/2,-m.d*k/2,m.w*k,m.d*k,'#acbec739');c.restore()
 }
 for(const o of b.drops){
  const [x,y]=radar(o.p);rect(x-2,y-2,4,4,o.kind==='heal'?green:gold)
 }
 for(const o of [...enemies,...objectives]){
  const [x,y]=radar(o.p)
  const col=o.kind?o.kind==='relay'?gold:ice:red
  c.save();c.translate(x,y);c.rotate(Math.PI/4);rect(-3.4,-3.4,6.8,6.8,col)
  if(o.kind||o.label)ring(0,0,7,col,1.5);c.restore()
 }
 if(b.coop){
  const mate=b.players[1-u.player]
  const [x,y]=radar(mate.p);ring(x,y,5,green,2)
 }
 chevron(0,0,0,white);c.restore()
 if(b.coop){
  const mate=b.players[1-u.player],d=flat(u.p,mate.p)
  const [x,y,on]=markerPos(mate,mate.hp>0?mate.h+.86:1)
  if(on&&d>4)glowText('P'+(mate.player+1)+'   '+Math.round(d)+' M',x,y,16,green)
  if(mate.hp<=0)glowText(d<9?'REBOOTING ALLY':'ALLY DOWN   /   MOVE WITHIN 9 M',cx,158,19,green)
  if(u.hp<=0){
   panel(cx-128,cy-76,256,48)
   text('REBOOT   '+Math.ceil(u.reboot)+' S',cx,cy-53,22,ice,'center',800)
  }
 }
 // Operation readout.
 const ow=duel?292:317
 panel(28,29,ow,duel?70:89);rect(28,29,4,duel?70:89,orange)
 text(duel?'PILOT 0'+(u.player+1)+'   /   '+u.c.id.toUpperCase():op.name.toUpperCase(),46,49,22,white,'left',800)
 text(clock(b.t),ow+9,49,17,soft,'right')
 text(duel?'FIRST TO 3      '+b.wins.join('   –   '):op.goal,46,75,duel?17:15,white,'left',700,duel?'Cond':'Barlow')
 if(!duel){
  const action=b.wave?'WAVE  '+b.wave+(op.waves?' / '+op.waves.length:'')+'      '+enemies.length+(enemies.length===1?' HOSTILE':' HOSTILES'):op.kind==='capture'?b.captures+' / 2  STATIONS':op.kind==='hunt'?enemies.filter(e=>e.label).length+' WARDENS':b.crown?'CROWN  '+Math.ceil(b.crown.hp/b.crown.maxHp*100)+'%':objectives.length+' UPLINKS'
  text(action,46,99,15,orange)
  if(op.kind==='defend'){text('BEACON',225,99,14,ice);bar(272,97,55,5,objectives[0]?.hp/720||0,ice)}
  else text(String(b.score).padStart(6,'0'),ow+9,99,16,soft,'right')
 }
 if(!split){
  const deg=(((-u.yaw/TAU)*360)%360+360)%360
  c.save();c.shadowColor='#0a1321';c.shadowBlur=4
  for(let i=-6;i<=6;i++){
   const d=Math.round(deg/5)*5+i*5,x=cx+(d-deg)*6
   if(d%15===0)text(d%45===0?['N','NE','E','SE','S','SW','W','NW'][((d/45)%8+8)%8]:String((d+360)%360),x,35,14,white,'center')
   line(x,48,x,d%15===0?58:53,'#fff9',1.5)
  }
  c.restore();chevron(cx,65,Math.PI,orange)
 }
 if(b.noticeTime>0){
  const msg=b.toast.toUpperCase(),size=split?21:25
  c.font='800 '+size+'px Cond'
  const span=c.measureText(msg).width+56,y=split?208:142
  c.globalAlpha=clamp(b.noticeTime*4)
  panel(cx-span/2,y-20,span,40,'#091521de')
  rect(cx-span/2,y-20,4,40,orange);text(msg,cx,y,size,white,'center',800)
  c.globalAlpha=1
 }
 // Hull, jump fuel, active system, three independently cooling weapon groups.
 const base=h-30,bw=split?250:299,bc=u.hp/u.maxHp<.27?red:ice
 panel(28,base-116,bw,116)
 text((b.coop?'P'+(u.player+1)+'   ':'')+u.c.id.toUpperCase(),45,base-93,23,white,'left',800)
 text(Math.ceil(u.hp)+' / '+u.maxHp,bw+10,base-93,20,bc,'right')
 bar(45,base-75,bw-34,10,u.hp/u.maxHp,bc,15)
 text('JETS',45,base-50,14,soft);bar(82,base-52,bw-71,5,u.jet,white,8)
 const active=u.active||u.abilityCD
 text((u.player?'H':'E')+'   '+systems[u.spec].name.toUpperCase()+(active?'  '+Math.ceil(active)+'s':''),45,base-22,16,u.active?ice:u.abilityCD?soft:orange)
 text((u.dashCD?u.dashCD.toFixed(1)+'s':'SHIFT')+'  DASH',bw+10,base-22,15,u.dashCD?soft:white,'right')
 const ww=split?239:268
 for(const [i,id] of u.c.kit.entries()){
  const y=base-118+i*41,x=w-28-ww,active=i===u.slot
  panel(x,y,ww,36,active?'#ff7631f7':'#08121bdb')
  const col=active?'#10161c':white
  text(i+1,x+14,y+17,17,col,'center',800)
  glyph(c,id,x+30,y+8,34,col)
  text(systems[id].name.toUpperCase(),x+74,y+17,17,col,'left',active?800:600)
  text('LV '+u.rank[i],w-44,y+17,15,col,'right',600)
  if(u.cd[i]>0)rect(x,y+33,(ww-7)*u.cd[i]/systems[id].cd,3,active?white:orange)
 }
 if(split){
  text(Math.round(u.heat)+'%',cx,base-28,16,white,'center',800)
  bar(cx-52,base-13,104,5,u.heat/100,u.hot?red:orange,8)
 }else{
  panel(cx-109,base-48,218,48,'#0a151fcf')
  text('HEAT',cx-94,base-31,15,soft);text(Math.round(u.heat)+'%',cx+94,base-31,16,u.hot?red:white,'right')
  bar(cx-94,base-17,188,6,u.heat/100,u.heat>=80?red:orange,10)
  if(b.t<12&&b.opts.mission===0){panel(cx-251,base-87,502,31,'#06101bc7');glowText('WASD   MOVE      /      RMB   TRACK      /      LMB   FIRE      /      SPACE   JETS      /      P   PAUSE',cx,base-72,15)}
 }
}

