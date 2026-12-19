// Exercise the real Battle loop and GLB rigs in Chromium without relying on
// frame rate, live controller hardware, rendering or external audio devices.
// Run from the project root with node qa/simulation.mjs.
import assert from 'node:assert/strict'
import { build } from 'esbuild'
import { chromium } from 'playwright-core'

const bundle = await build({
  stdin: {
    resolveDir:process.cwd(),
    contents:`
      import { Battle } from './src/battle.js'
      import { loadModels } from './src/mech.js'
      import { angle } from './src/data.js'
      window.gameQA = { Battle, angle, ready:loadModels() }
    `
  },
  bundle:true,write:false,loader:{'.glb':'binary'}
})

async function simulate({mission,mode='player',mech=3,rival=0,theme=0,difficulty=1,seconds=180,seed=74,coop=false}){
  const {Battle,angle,ready}=window.gameQA
  await ready
  const previousRandom=Math.random
  Math.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  const audio={}
  const sound={play(name){audio[name]=(audio[name]||0)+1}}
  const battle=new Battle(null,sound,{mission,theme,mech,rival,difficulty,shake:false,coop})
  const dt=1/30
  const idle=()=>({dx:0,dy:0,z:0,x:0,jet:false,fire:false,focus:false,dash:false,special:false,slot:-1,cycle:0})
  const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
  const center=u=>u.p.clone().setY(u.p.y+u.h*.55)
  const report={kind:battle.op.kind,mode,peak:0,travel:0,hot:false,recovered:false,shots:0,maxBots:0,
    ring:false,lock:false,minimumHP:battle.players[0].hp,rivalLock:null,concealed:false,unlocked:false}
  const crew=battle.players.map(u=>({team:u.team,idx:u.idx,shots:0,locks:0,travel:0,downs:0,downSince:null,recoveries:[],onStation:0}))
  const corners=[]
  const destroyed={}
  let step=0
  const bearing=(p,to)=>Math.atan2(p.x-to.x,p.z-to.z)
  function orient(i,u,point){
    // Aim from a shoulder camera and slew at a finite stick-like turn rate.
    const d=dist(point,u.p), yaw=bearing(u.p,point)+Math.asin(Math.min(.7,2.76/Math.max(4,d)))
    i.dx=Math.max(-.2,Math.min(.2,angle(u.yaw-yaw)))
    const pitch=Math.atan2(point.y-u.p.y-u.h-.51,d)
    i.dy=Math.max(-.12,Math.min(.12,u.pitch-pitch))
    return Math.abs(angle(yaw-u.yaw))<.16
  }
  function drive(i,u,destination,minDist){
    if(!destination||dist(u.p,destination)<minDist)return
    let corner=corners[u.player]
    if(!corner||step%6===0||dist(u.p,corner)<1)
      corner=corners[u.player]=battle.nav.next(u.p.x,u.p.z,destination.x,destination.z,1.95)
    const yaw=u.yaw-i.dx, a=yaw-bearing(u.p,corner)
    i.x=Math.sin(a)
    i.z=Math.cos(a)
    i.dash=dist(u.p,corner)>24
  }
  function pilot(u){
    const i=idle()
    const distance=o=>dist(u.p,o.p)
    const near=(a,b)=>distance(a)-distance(b)
    const targets=battle.targets.filter(t=>t.hp>0&&t.kind!=='beacon').sort(near)
    const opponents=battle.others(u).filter(t=>t.hp>0).sort(near)
    const options=[...opponents,...targets.filter(t=>t.kind==='relay')]
    function visible(t){
      const start=center(u), offset=center(t).sub(start)
      return !battle.wall(start,offset.clone().normalize(),offset.length()-3).hit
    }
    const t=options.find(visible)||options[0]
    const salvage=battle.drops.filter(s=>s.kind==='heal'&&u.hp<u.maxHp*.6&&distance(s)<28).sort(near)[0]
    const assigned=battle.targets[u.player]
    const destination=mode==='coordinate'&&assigned?.hp>0?assigned:targets[0]?.kind==='zone'?targets[0]:salvage||t
    if(t){
      i.focus=i.fire=orient(i,u,center(t))
      i.slot=u.active>0&&u.cd[0]>dt&&distance(t)<110?1:0
      i.special=i.fire&&u.abilityCD<=0
    }
    drive(i,u,destination?.p,destination===t&&t&&visible(t)?38:3)
    i.jet=battle.rings.some(r=>!r.done&&dist(u.p,r.p)-r.r<18)
    return i
  }
  function controls(u,index){
    if(u.hp<=0)return idle()
    if(mode==='idle')return idle()
    if(mode==='duel'||mode==='duel-p1')return index===(mode==='duel'?1:0)?pilot(u):idle()
    if(mode==='player'||mode==='coordinate')return pilot(u)
    const i=idle()
    const age=step*dt
    if(mode==='assist'||mode==='down'||mode==='respawn'){
      // Leave one scout exposed while the other backs out of rescue range.
      // Then either let the crew fall, approach the downed scout, or defend
      // alone until the full field recovery timer expires.
      if(index===0){
        if(crew[0].recoveries.length){i.z=1;i.fire=true}
        return i
      }
      if(crew[0].downSince===null){
        if(age<1.75)i.z=-1
      }else if(mode==='assist'){
        drive(i,u,battle.players[0].p,3)
        i.special=true
      }else if(mode==='respawn'){
        return pilot(u)
      }
      return i
    }
    if(mode==='counter'||mode==='salvage'){
      if(index===1){
        i.slot=2;i.focus=true;i.fire=step===63
        return i
      }
      if(mode==='counter'){
        i.special=step===48
        if(mech===1)i.fire=step===83
      }else{
        const pickup=battle.drops.find(d=>d.kind==='upgrade')||battle.drops.find(d=>d.kind==='heal'&&d.p.x>0)
        drive(i,u,pickup?.p,1)
      }
      return i
    }
    if(index===1)return i
    if(mode==='jets'){
      i.jet=step<24
      return i
    }
    if(mode==='cover'){
      const b=battle.blocks[0]
      const aim=u.p.clone().set(b.x,b.h*.4,b.z)
      i.fire=orient(i,u,aim)&&b.hp>0
      i.slot=2
      return i
    }
    if(mode==='mobility'){
      i.z=age<2?1:0;i.x=age>2&&age<3?1:0
      i.dash=step===0;i.jet=age>.45&&age<1.25;i.special=step===0
      i.cycle=step===24?1:0
      return i
    }
    if(mode==='range'){
      // Advance to a flat, empty stretch of center road. Both pilots spawn
      // normally; no direct mutations of HP, positions or AI state.
      const other=battle.players[1]
      const d=dist(u.p,other.p)
      i.z=d>39?1:0
      i.dash=d>78
      if(d<40){
        i.focus=true;i.fire=true
        i.slot=Math.floor((step-firstContact)*dt/2.6)%3
        i.special=firstContact===step
      }
      return i
    }
    if(mode==='surge'){
      i.fire=true;i.special=step===0;i.slot=1;i.dx=.032
    }else if(mode==='heat'){
      i.fire=age<9
      i.slot=0
      i.dx=.032
    }
    return i
  }
  let firstContact=-1
  try{
    while(!battle.result&&step<seconds/dt){
      const player=battle.players[0],before=player.p.clone()
      if(battle.duel&&firstContact<0&&dist(player.p,battle.players[1].p)<40)firstContact=step
      const inputs=battle.players.map(controls)
      const prior=battle.players.map(u=>({seq:u.sequence,pos:u.p.clone()}))
      const enemies=[...battle.bots]
      battle.tick(dt,inputs)
      step++
      for(const bot of enemies)if(bot.hp<=0)destroyed[bot.idx]=(destroyed[bot.idx]||0)+1
      for(const [index,u] of battle.players.entries()){
        const c=crew[index]
        c.shots+=Math.max(0,u.sequence-prior[index].seq)
        c.travel+=dist(u.p,prior[index].pos)
        if(u.lock)c.locks++
        const assigned=battle.targets[index]
        if(assigned?.kind==='zone'&&u.hp>0&&dist(u.p,assigned.p)<=9)c.onStation+=dt
        if(u.hp<=0&&c.downSince===null){
          c.downSince=battle.t
          c.downs++
        }
        if(u.hp>0&&c.downSince!==null){
          c.recoveries.push(battle.t-c.downSince)
          c.backOnline=battle.t
          c.restoreHP=u.hp
          c.visibleAfterRecovery=u.rig.root.visible&&u.shade.visible
          c.downSince=null
        }
        if(coop&&battle.others(u).includes(battle.players[1-index]))
          throw new Error('Co-op teammate was targetable as an enemy')
      }
      for(const u of [...battle.players,...battle.bots]){
        if(![u.p.x,u.p.y,u.p.z,u.hp,u.yaw,u.pitch,u.heat,u.jet].every(Number.isFinite))
          throw new Error('Invalid combat state at t='+battle.t)
      }
      if(player.hot)report.hot=true
      if(report.hot&&!player.hot)report.recovered=true
      report.peak=Math.max(report.peak,player.p.y)
      if(mode==='jets'&&step===24)report.boostHeat=player.heat
      if(mode==='mobility'&&step===30)report.specialHeat=player.heat
      report.travel+=dist(player.p,before)
      report.shots=Math.max(report.shots,battle.shots.length)
      report.lock||=!!player.lock
      report.ring||=battle.rings.length>0
      report.minimumHP=Math.min(report.minimumHP,player.hp)
      if(mode==='counter'){
        if(step===64)report.rivalLock=battle.players[1].lock===player
        if(step===60)report.concealed=player.active>0&&player.rig.cloak
        if(step===90)report.unlocked=player.active===0&&!player.rig.cloak
      }
      report.maxBots=Math.max(report.maxBots,battle.bots.length)
      if(mission===6&&battle.wave>=4&&mode==='player')break
      if((mode==='assist'||mode==='respawn')&&battle.t-crew[0].backOnline>.75)break
      if(mode==='range'&&battle.wins[0]===1)break
    }
    return {...report,crew,destroyed,result:battle.result,seconds:battle.t,hp:battle.players.map(u=>u.hp),
      ranks:battle.players[0].rank,coverHP:battle.blocks[0].hp,coverVisible:battle.blocks[0].mesh.visible,
      players:battle.players.map(u=>({slot:u.slot,heat:u.heat,active:u.active,jet:u.jet,air:u.air,abilityCD:u.abilityCD,pos:u.p.toArray()})),
      bots:battle.bots.map(u=>[u.label||u.c.id,u.hp,...u.p.toArray()]),
      objectives:battle.targets.map(o=>[o.kind,o.hp,o.progress]),kills:battle.kills,wave:battle.wave,captures:battle.captures,
      crown:battle.crown?.hp,wins:battle.wins,victor:battle.victor,round:battle.round,audio}
  }finally{battle.dispose();Math.random=previousRandom}
}

const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-webgl','--enable-unsafe-swiftshader']})
const errors=[]
try{
  const page=await browser.newPage({viewport:{width:1280,height:720}})
  page.on('pageerror',err=>errors.push(err.message))
  page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
  await page.setContent('<html><body></body></html>')
  await page.addScriptTag({content:bundle.outputFiles[0].text})
  async function run(options,test){
    const r=await page.evaluate(simulate,options)
    console.log(r.kind,options.coop?'coop-'+r.mode:r.mode,Math.round(r.seconds)+'s',r.result?.won??'live','kills',r.kills,'wave',r.wave,'hp',r.hp.map(Math.round))
    if(process.env.VERBOSE)console.log(JSON.stringify(r))
    try{test(r)}catch(error){errors.push(error.message+' '+JSON.stringify(r))}
  }
  for(let mission=0;mission<6;mission++)await run({mission},r=>{
    assert.ok(r.result?.won,'campaign '+mission)
    if(mission===0)assert.equal(r.wave,2)
    if(mission===1)assert.ok(r.objectives.every(o=>o[1]===0))
    if(mission===2)assert.equal(r.captures,2)
    if(mission===3)assert.ok(r.objectives[0][1]>0&&r.wave===3)
    if(mission===4)assert.ok(r.kills>=2)
    if(mission===5)assert.ok(r.crown===0&&r.ring&&r.peak>1.65,'boss encounter')
  })
  await run({mission:6,theme:1},r=>assert.ok(r.wave>=4&&!r.result,'survival waves'))
  await run({mission:6,theme:2,mode:'idle',difficulty:2},r=>assert.equal(r.result?.reason,'Hull breached'))
  await run({mission:7,mode:'duel',mech:0,rival:3,theme:2},r=>assert.ok(r.result?.won&&r.victor===2&&r.wins[1]===3,'P2 duel victory'))
  await run({mission:7,mode:'duel-p1',mech:3,rival:2},r=>assert.ok(r.result?.won&&r.victor===1&&r.wins[0]===3,'P1 duel victory'))
  await run({mission:0,mode:'idle',difficulty:2,mech:1},r=>assert.equal(r.result?.reason,'Hull breached'))
  await run({mission:3,mode:'idle',difficulty:2,mech:2},r=>{
    assert.equal(r.result?.reason,'Beacon destroyed')
    assert.equal(r.result?.score,0,'no points for the enemy destroying the friendly beacon')
  })
  for(let mech=0;mech<4;mech++){
    await run({mission:7,mode:'jets',seconds:3,mech},r=>{
      assert.ok(r.peak>7&&r.crew[0].shots===0,'jump without firing')
      assert.ok(Math.abs(r.boostHeat-10.4)<.01,'jet-only heat after 0.8 seconds')
      assert.equal(r.players[0].heat,0,'release jets and cool')
    })
    await run({mission:7,mode:'mobility',seconds:3.1,mech},r=>{
      if(mech===3)assert.equal(r.specialHeat,0,'cold surge also covers jets')
      assert.ok(r.peak>7&&r.travel>24&&r.players[0].slot===1&&!r.players[0].air)
      assert.ok(r.players[0].active>0&&r.players[0].abilityCD>0)
    })
    await run({mission:7,mode:'range',seconds:31,mech,rival:2},r=>assert.ok(r.wins[0]===1&&r.lock,'range '+mech))
  }
  await run({mission:7,mode:'heat',seconds:14,mech:0},r=>assert.ok(r.hot&&r.recovered&&r.players[0].heat===0))
  await run({mission:7,mode:'surge',seconds:4.5,mech:3},r=>assert.ok(r.audio.pulse>=20&&r.players[0].heat===0,'cold surge'))
  await run({mission:7,mode:'counter',seconds:3.1,mech:0},r=>assert.ok(r.rivalLock&&Math.abs(r.hp[0]-333.6)<.01,'shield damage'))
  await run({mission:7,mode:'counter',seconds:3.1,mech:1},r=>assert.ok(!r.rivalLock&&r.concealed&&r.unlocked,'cloak and reveal'))
  await run({mission:7,mode:'counter',seconds:3.1,mech:2},r=>assert.ok(r.rivalLock&&r.minimumHP===448&&r.hp[0]>448,'fortification and recovery'))
  await run({mission:7,mode:'salvage',seconds:18,mech:0},r=>assert.ok(r.ranks[0]===2&&r.minimumHP<340&&r.hp[0]===340&&r.audio.salvage>=2,'salvage'))
  await run({mission:7,mode:'cover',seconds:6,mech:0},r=>assert.ok(r.coverHP===0&&!r.coverVisible,'cover destruction'))
  function checkCrew(r){
    assert.equal(r.crew.length,2)
    assert.equal(r.crew[0].team,r.crew[1].team)
    assert.ok(r.crew.every(c=>c.shots>0&&c.locks>0&&c.travel>5),'both pilots moved, locked and fired')
  }
  await run({mission:0,coop:true,rival:0},r=>{
    checkCrew(r)
    assert.ok(r.result?.won&&r.wave===2,'co-op campaign victory')
  })
  await run({mission:6,coop:true,rival:2,theme:0},r=>{
    checkCrew(r)
    assert.ok(r.wave>=4&&!r.result,'co-op survival waves')
  })
  await run({mission:2,coop:true,mode:'coordinate',mech:0,rival:3},r=>{
    checkCrew(r)
    assert.ok(r.result?.won&&r.captures===2&&r.crew.every(c=>c.onStation>5.9),'coordinated capture')
  })
  await run({mission:0,coop:true,mode:'down',mech:1,rival:1,difficulty:2},r=>{
    assert.ok(r.result?.won===false&&r.crew.length===2&&r.hp.every(hp=>hp===0),'both pilots down')
    assert.equal(r.result?.reason,'Both pilots down')
  })
  function checkRecovery(r){
    const p=r.crew[0]
    assert.ok(p.visibleAfterRecovery&&p.restoreHP===130,'scout returns with 55% health')
    assert.ok(p.shots>0&&p.travel>5,'recovered pilot can fire and move')
  }
  await run({mission:0,coop:true,mode:'assist',mech:1,rival:2,difficulty:2},r=>{
    checkRecovery(r)
    const delay=r.crew[0].recoveries[0]
    assert.ok(delay>0&&delay<29&&r.hp.every(hp=>hp>0)&&!r.result,'approach to assist a downed pilot')
  })
  await run({mission:6,coop:true,mode:'respawn',mech:1,rival:3,difficulty:1},r=>{
    checkRecovery(r)
    const delay=r.crew[0].recoveries[0]
    assert.ok(Math.abs(delay-30)<.11&&r.hp.every(hp=>hp>0)&&!r.result,'automatic recovery after 30 seconds')
  })
  assert.deepEqual(errors,[])
}finally{await browser.close()}
