import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const executablePath=process.env.CHROME||process.env.LOCALAPPDATA+'/ms-playwright/chromium-1228/chrome-win64/chrome.exe'
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-first-run']})
try{
 const page=await browser.newPage({viewport:{width:+process.env.W||1440,height:+process.env.H||900}})
 page.on('console',msg=>{if(msg.type()!=='debug')console.log(msg.type(),msg.text().slice(0,350))})
 page.on('pageerror',e=>console.error(e))
 await page.goto(pathToFileURL(resolve('qa/check.html')).href)
 await page.waitForFunction(()=>window.inspectGame?.mode==='menu',null,{timeout:18000})
 const snap=async name=>{await page.waitForTimeout(540);await page.screenshot({path:'qa/'+name+'.jpg',type:'jpeg',quality:94});console.log(name,await page.evaluate(()=>[inspectGame.mode,inspectGame.renderer.info.render,inspectGame.battle?.t]))}
 for(const arg of process.argv.slice(2)){
 const [key,n]=arg.split(':')
 if(key==='snap')await snap(n)
 else if(key==='time')await page.waitForTimeout(+n)
 else if(key==='input')await page.keyboard.down(n)
 else if(key==='up')await page.keyboard.up(n)
 else if(key==='click')await page.click('[data-go='+n+']')
 else if(key==='yaw')await page.evaluate(n=>inspectGame.hangar.yaw=inspectGame.hangar.target=Number(n),n)
 else await page.evaluate(([key,n])=>window.inspectGame.action(key,Number(n)),[key,n])
 }
}finally{await browser.close()}
