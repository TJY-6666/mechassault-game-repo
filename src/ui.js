import {chassis,systems,sectors,missions,operation,clock} from './data.js'
export const $=id=>document.getElementById(id)
export const paths={
 mute:'M3 9h4l5-4v14l-5-4H3z M16 9l6 6m0-6-6 6',
 volume:'M3 9h4l5-4v14l-5-4H3z M16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14',
 fullscreen:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',
 settings:'M9.6 4l.7-2h3.4l.7 2 2.1.9 2-.8 2.4 2.4-.8 2 .9 2.1 2 .7v3.4l-2 .7-.9 2.1.8 2-2.4 2.4-2-.8-2.1.9-.7 2h-3.4l-.7-2-2.1-.9-2 .8-2.4-2.4.8-2L3 14.4l-2-.7v-3.4l2-.7.9-2.1-.8-2 2.4-2.4 2 .8z M15.5 12a3.5 3.5 0 1 0-7 0 3.5 3.5 0 1 0 7 0',
 close:'M5 5l14 14m0-14L5 19',
 mission:'M12 2 22 12 12 22 2 12z M12 7l5 5-5 5-5-5z',
 arrow:'M6 15l6-6 6 6',
 spin:'M5 9c4-3 13-2 16 1s-1 8-10 7l3 3m-3-3 3-3 M3 12l1.5-5 5 1',
 pulse:'M2 11h6l4-5h15l-2 3h9v5H21l-4 4H8l2-4H2z M12 10h9m-8 4h4 M36 9h3m-3 4h5',
 volley:'M13 4h22l5 4-5 4H13l4-4z M8 15h20l4 3-4 3H8l3-3z M3 6h5m-7 5h8M19 6v4M14 16v4',
 lance:'M5 7h15l5 5-5 5H5l3-5z M24 10h10m-10 4h10m3-4h4m-4 4h3M14 10h4v4h-4z',
 burst:'M3 7h21l3 3h11v4H27l-3 3H3l4-5z M11 7l-3 9m8-9-3 9m8-9-3 9',
 nova:'M14 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0 M18 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M3 12h8m20 0h8M6 7h5m-5 10h5',
 arc:'M10 14 23 3l-3 7h11L16 22l4-8z M3 10h7m24 2h5M4 18h8',
 shield:'M21 2 31 6v5q0 6-10 11-10-5-10-11V6z M21 6l6 3v3l-6 6z',
 cloak:'M4 12q17-17 34 0-17 17-34 0z M17 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M10 22 31 2',
 fortify:'M18 3h6v6h6v6h-6v6h-6v-6h-6V9h6z M6 8v8m30-8v8',
 surge:'M21 2v20M12 7l18 10m-18 0L30 7m-13-3 4 3 4-3m-8 16 4-3 4 3'
}
export const icon=k=>'<svg viewBox="0 0 '+(systems[k]?42:24)+' 24" aria-hidden="true"><path d="'+paths[k]+'"/></svg>'
const pad=n=>String(n).padStart(2,'0')
const next=' <span>❯❯</span>'
const names=['Campaign','Survival','Local duel']
const controlRows=[
 ['Action','Pilot 1','Pilot 2','Gamepad'],
 ['Move','W A S D','Arrows','Left stick'],['Look','Mouse','I J K L','Right stick'],['Fire','Left click','U','RT'],['Track target','Hold right click','O','LT'],
 ['Switch weapon','1 2 3  /  Q  /  Wheel','Y','Y  /  LB  /  RB'],['Jump jets','Hold Space','N','A'],['Dash','Left Shift','Right Shift','B'],['Special','E','H','X'],['Pause','Esc  /  P','P','Start']
]
function choices(key,label,values,selected){
 return '<div class="option"><label>'+label+'</label><div class="row">'+values.map((n,i)=>'<button class="opt '+(i===selected?'active':'')+'" data-go="'+key+'" data-i="'+i+'">'+n+'</button>').join('')+'</div></div>'
}
export class UI{
 constructor(cfg,portraits,action){
  this.cfg=cfg
  for(const k of ['settings','fullscreen'])document.querySelector('[data-go="'+k+'"]').innerHTML=icon(k)
  $('spin').innerHTML=icon('spin')+'Drag to rotate'
  $('frames').innerHTML=chassis.map((c,i)=>'<button data-go="mech" data-i="'+i+'" aria-label="'+c.id+'"><img alt="" draggable="false" src="'+portraits[i]+'"><span>'+c.id+'</span></button>').join('')
  document.body.addEventListener('click',e=>{
   let b=e.target.closest('[data-go]')
   if(b)action(b.dataset.go,Number(b.dataset.i))
   else if(e.target===$('overlay'))action('close')
  })
  this.refresh()
 }
 refresh(){
  const cfg=this.cfg,c=chassis[cfg.mech],op=operation(cfg.mission,cfg.theme)
  const sound=document.querySelector('[data-go="mute"]')
  sound.innerHTML=icon(cfg.muted?'mute':'volume');sound.title=(cfg.muted?'Enable sound':'Mute')+' (M)'
  $('name').textContent=c.id
  $('role').textContent=c.role+'  /  '+c.type+'  '+c.tons+'T'
  $('count').textContent=pad(cfg.mech+1)+' / 04'
  $('stats').innerHTML=[['Armor',c.hp,480],['Speed',Math.round(c.speed*3.6),65],['Cooling',c.cool,24]].map(([name,x,max])=>'<div class="stat"><b>'+name+'</b><div class="meter">'+Array.from({length:12},(_,i)=>'<span class="'+(i<Math.round(x/max*12)?'on':'')+'"></span>').join('')+'</div><em>'+x+'</em></div>').join('')
  $('weapons').innerHTML=[...c.kit,c.ability].map((k,i)=>'<div class="tool '+(i===3?'special':'')+'">'+icon(k)+'<b>'+systems[k].name+'</b><small>'+(i===3?'E':'0'+(i+1))+'</small></div>').join('')
  Array.from($('frames').children).forEach((b,i)=>{b.classList.toggle('selected',cfg.mech===i);b.setAttribute('aria-pressed',i===cfg.mech)})
  $('mission').innerHTML=icon('mission')+'<span><small>'+(cfg.mission<6?(cfg.coop?'Co-op':'Campaign')+' &nbsp; / &nbsp; '+pad(cfg.mission+1):cfg.mission===6&&cfg.coop?'Co-op survival':names[cfg.mission-5])+'</small>'+(cfg.mission<6?op.name:sectors[cfg.theme])+'</span>'+icon('arrow')
 }
 hide(){this.panel='';$('overlay').hidden=true}
 show(panel,battle){
  this.panel=panel
  const cfg=this.cfg
  let html='',heading='',tag='Riftguard',wide=false,close=true
  if(panel==='missions'){
   wide=true;heading='Operations';tag='Mission select'
   const op=operation(cfg.mission,cfg.theme)
   html='<div class="opgrid"><div class="oplist">'+[...missions,operation(6,0),operation(7,0)].map((o,i)=>'<button data-go="mission" data-i="'+i+'" class="'+(cfg.mission===i?'active':'')+'"><em>'+(i>5?'//':pad(i+1))+'</em>'+(i===7?'Local duel':o.name)+'<small>'+(i<6?(cfg.cleared.includes(i)?'Clear ✓':sectors[o.theme]):i===6?'Survival':'2 pilots')+'</small></button>').join('')+'</div><div id="brief"><div class="micro orange">'+(cfg.mission<6?sectors[op.theme]:cfg.mission===6?'Best wave  /  '+cfg.best:'Split-screen')+'</div><h3>'+op.name+'</h3><p>'+op.text+'</p>'+(cfg.mission>5?choices('theme','Battlefield',sectors,cfg.theme):'')+(cfg.mission!==7?choices('coop','Pilots',['Solo','Local co-op'],+cfg.coop):'')+(cfg.mission===7||cfg.coop?choices('rival','Pilot 2 mech',chassis.map(c=>c.id.toUpperCase()),cfg.rival):'')+'<button class="primary wide" data-go="close">Select'+next+'</button></div></div>'
  }else if(panel==='controls'){
   heading='Field guide';tag='Pilot handbook';wide=true
   html='<div class="row"><button class="opt active">Controls</button><button class="opt" data-go="gear">Combat systems</button></div><div class="keys">'+controlRows.map((row,i)=>row.map((value,j)=>'<span class="'+(i?'':'cap')+'">'+value+'</span>').join('')).join('')+'</div><p>In solo play, arrow keys also aim, R fires and C tracks. If the pointer stays visible, drag with the middle button to look around.</p><p>The first gamepad controls pilot 1 in solo play or pilot 2 in split-screen. In co-op, move within 9 m of a downed teammate to speed up their reboot.</p>'
  }else if(panel==='gear'){
   heading='Field guide';tag='Pilot handbook';wide=true
   const c=chassis[cfg.mech]
   html='<div class="row"><button class="opt" data-go="controls">Controls</button><button class="opt active">Combat systems</button></div><div class="opgrid"><div><h3 style="margin-top:1.4rem">'+c.id+'</h3>'+[...c.kit,c.ability].map(k=>'<p><b class="orange">'+systems[k].name+'</b><br>'+systems[k].desc+'</p>').join('')+'</div><div><h3 style="margin-top:1.4rem">In the field</h3><p>Hold aim to follow a visible enemy. The diamond marks your target. Buildings can block shots and collapse under fire.</p><p>Firing and jump jets build heat. At 100%, your systems lock until heat drops below 33%.</p><p>Walk over green crosses to repair armor and vent heat. Gold chevrons raise your selected weapon up to level 3.</p><p>Jump jets refill on the ground. Dash to dodge fire or ram an enemy.</p></div></div>'
  }else if(panel==='settings'){
   tag='System';heading='Settings'
   html=choices('difficulty','Campaign & survival difficulty',['Story','Standard','Veteran'],cfg.difficulty)+choices('quality','Rendering',['Fast','Balanced','High'],cfg.quality)+'<div class="option"><label>Look sensitivity &nbsp; <span id="sens">'+cfg.sensitivity.toFixed(1)+'</span></label><input aria-label="Look sensitivity" id="sensitivity" type="range" min=".2" max="2.5" step=".1" value="'+cfg.sensitivity+'"></div>'+choices('shake','Camera shake',['Off','On'],+cfg.shake)+choices('audio','Game audio',['Off','On'],+!cfg.muted)+(battle?'<p>Difficulty applies to the next deployment.</p>':'')+'<button class="primary wide" data-go="close">Done'+next+'</button>'
  }else if(panel==='pause'){
   heading='Paused';tag=battle.op.name;close=false
   html='<p>'+battle.op.text+'</p><button class="primary wide" data-go="resume">Resume'+next+'</button>'+[['controls','Field guide'],['settings','Settings'],['deploy','Restart'],['home','Return to hangar']].map(([k,n])=>'<button class="ghost wide" data-go="'+k+'">'+n+'</button>').join('')
  }else if(panel==='result'){
   const r=battle.result,win=r.won
   tag=battle.op.name;close=false
   heading=battle.duel?'Pilot '+battle.victor+' wins':cfg.mission===6?'Run complete':win?'Mission clear':'Mission failed'
   const nextOp=win&&cfg.mission<5
   const detail=battle.duel?'Final score  '+battle.wins.join('  –  '):cfg.mission===6?'Best wave   '+cfg.best:r.reason||['The convoy crossed the pass. A signal is drawing more machines into the basin.','The valley has fallen silent. A missing survey team sent one last ping from the ice.','Coordinates confirmed. The ferry will need a clear beacon for the rescue.','The survey crew is safe. Their logs trace the rogue signal to two machines in Neon Reach.','The wardens are down. One core still holds the city grid.','Crown has fallen. Power returns to Neon Reach.'][cfg.mission]
   html='<p>'+detail+'</p><div class="results">'+(battle.duel?[['Rounds',battle.round],['Time',clock(r.time)]]:[[cfg.mission===6?'Wave':'Score',cfg.mission===6?r.wave:r.score],['Kills',r.kills],['Time',clock(r.time)]]).map(([k,n])=>'<div><span>'+k.toUpperCase()+'</span><b>'+n+'</b></div>').join('')+'</div><button class="primary wide" data-go="'+(nextOp?'next':'deploy')+'">'+(nextOp?'Next mission':'Play again')+next+'</button><button class="ghost wide" data-go="home">Return to hangar</button>'
  }
  $('sheet').classList.toggle('narrow',!wide)
  $('sheet').innerHTML=(close?'<button class="close" aria-label="Close" data-go="close">'+icon('close')+'</button>':'')+'<div class="toptag">'+tag+'</div><h2>'+heading+'</h2>'+html
  $('overlay').hidden=false
 }
}


