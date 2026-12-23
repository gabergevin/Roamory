import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const edge=process.argv[2],out=resolve(process.argv[3]||join(tmpdir(),'roamory-ux-shots'));
if(!edge)throw Error('Usage: node smoke.mjs EDGE_PATH OUTPUT_DIR');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const profile=await mkdtemp(join(tmpdir(),'roamory-ux-browser-'));await mkdir(out,{recursive:true});
const root=fileURLToPath(new URL('.',import.meta.url));
let browser,ws;const checks=[],errors=[],remoteRequests=[];
try{
 browser=spawn(edge,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--remote-debugging-port=0','--user-data-dir='+profile,'--window-size=1440,1000','about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
 browser.stderr.on('data',()=>{});let dev;for(let i=0;i<120;i++){try{dev=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];if(dev)break}catch{}await delay(100)}assert.ok(dev,'Chromium DevTools port');
 const targets=await(await fetch('http://127.0.0.1:'+dev+'/json/list')).json();const page=targets.find(x=>x.type==='page');assert.ok(page);ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise((ok,bad)=>{ws.addEventListener('open',ok,{once:true});ws.addEventListener('error',bad,{once:true})});
 let seq=0;const pending=new Map();ws.addEventListener('message',e=>{const x=JSON.parse(e.data);if(x.id){const p=pending.get(x.id);if(p){pending.delete(x.id);x.error?p.reject(Error(JSON.stringify(x.error))):p.resolve(x.result)}}else if(x.method==='Runtime.exceptionThrown')errors.push(x.params.exceptionDetails.text);else if(x.method==='Network.requestWillBeSent'){const u=x.params.request.url;if(!u.startsWith('file:')&&!u.startsWith('data:')&&!u.startsWith('about:'))remoteRequests.push(u)}});
 const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));setTimeout(()=>{if(pending.has(id)){pending.delete(id);reject(Error('timeout '+method))}},10000).unref()});
 const ev=async(expression)=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value};
 const snap=async(name)=>{await delay(300);const r=await send('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});await writeFile(join(out,name),Buffer.from(r.data,'base64'))};
 const click=sel=>ev('document.querySelector('+JSON.stringify(sel)+').click()');
 const visible=id=>ev('!document.querySelector('+JSON.stringify('#'+id)+').hidden');
 await send('Runtime.enable');await send('Page.enable');await send('Network.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:pathToFileURL(join(root,'index.html')).href});

 for(let i=0;i<40;i++){try{if(await ev("!!document.querySelector('#analyse')"))break}catch{}await delay(100)}
 assert.equal(await visible('ingest'),true);assert.equal(await ev("document.querySelector('[data-stage=export]').disabled"),true);await snap("01-ingest.png");
 await click("#analyse");assert.equal(await visible("review"),true);assert.equal(await ev("document.querySelectorAll('#trips .trip').length"),2);assert.equal(await ev("document.querySelectorAll('#exceptions .exception').length"),4);await snap("02-review.png");checks.push("Read-only synthetic analysis: 2 separated trips and 4 exceptions");
 assert.equal(await ev("document.querySelector('#seeMemories').disabled"),true);await click("[data-approve=trip-1]");assert.equal(await ev("document.querySelector('#seeMemories').disabled"),false);
 await click("[data-include='3']");assert.equal(await ev("document.querySelector('#seeMemories').disabled"),true);await click("[data-approve=trip-1]");await click("[data-approve=trip-2]");checks.push("Explicit include and reconfirm; no implicit group approval");
 await click("#seeMemories");assert.equal(await visible('memories'),true);assert.equal(await ev("document.querySelectorAll('#timeline .timeband').length"),2);assert.equal(await ev("document.querySelectorAll('.marker').length"),2);await snap("03-memories.png");checks.push("Chronology and atlas show both confirmed visits");
 await click("#seePlan");assert.match(await ev("document.querySelector('#planCount').textContent"),/7 références/);assert.doesNotMatch(await ev("document.querySelector('#planRows').textContent"),/ancienne-photo|copie.jpg|camera-heure|IMG_4000/);assert.equal(await ev("document.querySelector('#approvePlan').disabled"),true);await snap("04-plan.png");
 await click("#understand");await click("#approvePlan");assert.match(await ev("document.querySelector('#exportStatus').textContent"),/0 fichier créé/);checks.push("Dry-run plan includes confirmed references only, duplicate and unknown excluded; separate confirmation");
 await click('[data-go=review]');await click("[data-approve=trip-1]");await click("#seeMemories");await click("#seePlan");assert.match(await ev("document.querySelector('#planCount').textContent"),/2 références/);assert.equal(await ev("document.querySelector('#approvePlan').disabled"),true);checks.push("Undo confirmation invalidates prior approval and recalculates plan");
 await click("[data-stage=review]");await send("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});await delay(250);assert.equal(await ev("document.documentElement.scrollWidth<=390"),true);await snap("05-mobile-review.png");await click("#reset");assert.equal(await visible("ingest"),true);assert.equal(await ev("document.querySelector('[data-stage=export]').disabled"),true);checks.push("Responsive review and reset restore initial reversible state");
 assert.deepEqual(errors,[]);assert.deepEqual(remoteRequests,[]);checks.push("Zero runtime errors and external requests");
 await writeFile(join(out,"fresh-results.json"),JSON.stringify({checks},null,2));console.log(JSON.stringify({checks,screenshots:out},null,2));
}finally{try{ws?.close()}catch{}browser?.kill()}
