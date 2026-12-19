export const chassis = [
 {id:'rook',role:'Vanguard',type:'Medium',tons:56,hp:340,speed:13,cool:19,jets:1.45,kit:['pulse','volley','lance'],ability:'shield',code:'02',hue:0xff7030},
 {id:'kite',role:'Scout',type:'Light',tons:32,hp:235,speed:18,cool:22,jets:2,kit:['burst','arc','volley'],ability:'cloak',code:'01',hue:0x42cece},
 {id:'anvil',role:'Siege',type:'Heavy',tons:86,hp:480,speed:9.2,cool:15,jets:1,kit:['nova','burst','volley'],ability:'fortify',code:'03',hue:0xffbc39},
 {id:'vesper',role:'Marksman',type:'Medium',tons:49,hp:280,speed:14.8,cool:24,jets:1.6,kit:['lance','pulse','arc'],ability:'surge',code:'04',hue:0xc5a3ff}
]
export const systems = {
 pulse:{name:'Pulse repeater',color:0x6efaff,cd:.147,dmg:11,heat:5.4,range:126,desc:'A stream of blue energy bolts. Hold fire to keep up the pressure.'},
 volley:{name:'Swarm pods',color:0xff9f38,cd:1.36,dmg:20,heat:33,range:172,desc:'Four seekers follow your target. Hold aim to track a moving mech.'},
 lance:{name:'Prism lance',color:0xff575d,cd:.88,dmg:64,heat:30,range:245,desc:'Instant long-range beam. Strikes hard even at the far end of the sector.'},
 burst:{name:'Shard driver',color:0xffdc87,cd:.34,dmg:9,heat:11,range:89,desc:'Four shards in a tight spread. Most effective up close.'},
 nova:{name:'Nova core',color:0xcd88ff,cd:1.28,dmg:100,heat:38,range:140,desc:'Slow plasma orb. The shock wave damages nearby hostiles and cover.'},
 arc:{name:'Arc caster',color:0x8baeff,cd:.54,dmg:43,heat:18,range:62,desc:'Discharges lightning at close range. It jumps to a second nearby target.'},
 shield:{name:'Aegis shield',duration:4,cd:13,desc:'Absorb 90% of incoming damage for four seconds.'},
 cloak:{name:'Phase cloak',duration:5,cd:12,desc:'Vanish from enemy tracking for five seconds. Firing breaks the cloak.'},
 fortify:{name:'Hull forge',duration:5,cd:19,desc:'Recover up to 25% hull over five seconds while taking half damage.'},
 surge:{name:'Cold surge',duration:5,cd:15,desc:'Instantly vent all heat and fire without heat for five seconds.'}
}
export const sectors=['Ochre Basin','Pale Divide','Neon Reach']
export const missions=[
 {name:'Dust Line',theme:0,kind:'sweep',goal:'Clear both patrols',text:'A convoy is stranded on the south road. Clear the two patrols before the drivers make a break for the pass.',waves:[[1,0],[1,4,3,0]]},
 {name:'Dead Air',theme:0,kind:'raid',goal:'Destroy all three uplinks',text:'A rogue network controls the valley. Break its three red uplinks. Reinforcements will keep arriving until the network goes dark.'},
 {name:'White Signal',theme:1,kind:'capture',goal:'Sync the two weather stations',text:'A blizzard buried the survey team’s trail. Stand inside each marked ring for six seconds to recover their coordinates.'},
 {name:'Last Ferry',theme:1,kind:'defend',goal:'Defend the ferry beacon',text:'The rescue ferry needs a steady signal. Protect the blue beacon in the center of the valley through three waves.',waves:[[1,4,1],[0,3,1],[0,2,3,4]]},
 {name:'Black Circuit',theme:2,kind:'hunt',goal:'Eliminate the two wardens',text:'The city is running on backup power. Bring down both armored wardens to reconnect the district. Their escorts are expendable.'},
 {name:'Daybreak',theme:2,kind:'boss',goal:'Break the grid and defeat Crown',text:'Destroy both power towers to shut down the sentries and restore 30% armor. Then face Crown. Jump over the expanding rings.'}
]
export function operation(index,theme){
 return missions[index] || {theme,kind:index===6?'survival':'duel',name:index===6?'Endless watch':'Versus',goal:index===6?'Survive the waves':'First to three eliminations',text:index===6?'Face escalating patrols. Collect salvage to restore hull and upgrade weapons. Your best wave is saved on this device.':'Local split-screen. Player one uses the mouse and keyboard. Player two can use a gamepad or the separate keyboard controls.'}
}
export const clamp=(x,min=0,max=1)=>Math.min(max,Math.max(x,min))
export const damp=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt))
export const angle=(a)=>Math.atan2(Math.sin(a),Math.cos(a))
export const TAU=Math.PI*2
export const clock=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0')

