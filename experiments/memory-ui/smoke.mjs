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
 for(let i=0;i<40;i++){try{if(await ev("document.querySelectorAll('#journeys .card').length===3"))break}catch{}await delay(100)}
 assert.equal(await visible('library'),true);await snap('01-souvenirs.png');checks.push('Souvenirs opens directly with 3 fictional trips');
 await ev("document.querySelector('#search').value='Cap-Brume';document.querySelector('#search').dispatchEvent(new Event('input'))");assert.equal(await ev("document.querySelectorAll('#journeys .card').length"),1);await ev("document.querySelector('#search').value='';document.querySelector('#search').dispatchEvent(new Event('input'));document.querySelector('#year').value='2025';document.querySelector('#year').dispatchEvent(new Event('change'))");assert.equal(await ev("document.querySelectorAll('#journeys .card').length"),1);await ev("document.querySelector('#year').value='all';document.querySelector('#year').dispatchEvent(new Event('change'))");checks.push('search and year filter are functional');
 await click('#featureOpen');assert.equal(await visible('story'),true);assert.match(await ev("document.querySelector('#storyHero h2').textContent"),/Rivage fictif/);await snap('02-recit.png');checks.push('featured trip opens its own story');
 await click('#editStory');await ev("document.querySelector('#editName').value='Côte fictive modifiée';document.querySelector('#editForm').requestSubmit()");assert.match(await ev("document.querySelector('#storyHero h2').textContent"),/modifiée/);assert.match(await ev("document.querySelector('#storyStatus').textContent"),/mémoire uniquement/);checks.push('story edit is explicit ephemeral simulation');
 await click('#storyMap');assert.equal(await visible('atlas'),true);assert.match(await ev("document.querySelector('#mapDetail h2').textContent"),/modifiée/);await click('[data-pin=alpine]');assert.match(await ev("document.querySelector('#mapDetail h2').textContent"),/Vallée de démo/);await snap('03-atlas.png');await click('#mapOpen');assert.match(await ev("document.querySelector('#storyHero h2').textContent"),/Vallée de démo/);checks.push('Atlas pin, selected detail and story navigation agree');
 await click('#storyReview');assert.equal(await visible('review'),true);await snap('04-a-revoir.png');await click('[data-review-resolve="1"]');assert.equal(await ev("document.querySelectorAll('.review-row').length"),1);await click('#undoReview');assert.equal(await ev("document.querySelectorAll('.review-row').length"),2);checks.push('review queue classifies and undo restores only mock state');
 await click('#sources');assert.equal(await ev("document.querySelector('#sourceDialog').open"),true);assert.match(await ev("document.querySelector('#sourceDialog').textContent"),/Non connecté/);assert.equal(await ev("document.querySelectorAll('#sourceDialog input').length"),0);await snap('05-sources.png');await click('#sourceDialog [data-close]');checks.push('source sheet truthful, no credentials or connection form');
 await click('[data-view=library]');await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await delay(250);assert.equal(await ev('document.documentElement.scrollWidth<=390'),true);await snap('06-mobile-souvenirs.png');await click('[data-view=atlas]');assert.equal(await ev('document.documentElement.scrollWidth<=390'),true);await snap('07-mobile-atlas.png');checks.push('mobile library and atlas no horizontal overflow');
 assert.deepEqual(errors,[]);assert.deepEqual(remoteRequests,[]);checks.push('zero runtime errors and external requests');
 await writeFile(join(out,'ux-results.json'),JSON.stringify({checks},null,2));console.log(JSON.stringify({checks,screenshots:out},null,2));
}finally{try{ws?.close()}catch{}browser?.kill()}
