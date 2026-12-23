import argparse, json, re, subprocess, tempfile, pathlib, os
parser=argparse.ArgumentParser()
parser.add_argument('--edge',default=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
parser.add_argument('--output',required=True)
a=parser.parse_args()
out=pathlib.Path(a.output);out.mkdir(parents=True,exist_ok=True)
src=pathlib.Path(__file__).with_name('index.html').read_text(encoding='utf-8')
base=pathlib.Path(__file__).with_name('before.html').read_text(encoding='utf-8')
script=r"""<script>
const count=()=>((document.body.innerText.match(/[\p{L}\p{N}]+(?:['’-][\p{L}\p{N}]+)*/gu)||[]).length);
const before=count(),checks=[];
const assert=(name,value)=>checks.push([name,Boolean(value)]);
assert('1 initial gate',el('preview').disabled&&confirmed.size===0&&planFiles().length===0);
if(el('exclusions')){
 assert('disclosures closed; optional off',!el('exclusions').open&&!el('group-proof').open&&!el('gps-proof').open&&!el('optional').checked);
 assert('details have native summary',Array.from(document.querySelectorAll('details')).every(d=>d.querySelector('summary')));
 for(const id of ['exclusions','group-proof','gps-proof']){
  const d=el(id),summary=d.querySelector('summary');summary.focus();summary.click();
  assert(id+' opens and retains focus',d.open&&document.activeElement===summary);
 }
 assert('technical evidence discoverable',document.body.innerText.includes('IMG_1001.jpg')&&document.body.innerText.includes('Fuseau horaire inconnu')&&document.body.innerText.includes('50 km'));
 assert('no automatic inclusion',!el('optional').checked&&confirmed.size===0&&el('preview').disabled);
}
el('optional').focus();el('optional').click();if(el('exclusions'))assert('focus after rerender',document.activeElement.id==='optional');
el('confirm').click();assert('2 confirm Spain + optional 5',confirmed.has('spain')&&planFiles().length===5);
document.querySelector('[data-trip="madrid"]').click();el('confirm').click();assert('3 Madrid totals 7 distinct',confirmed.size===2&&planFiles().length===7&&new Set(planFiles().map(r=>r.dest)).size===7);
el('preview').click();assert('4 gated plan',el('plan').open&&el('planrows').children.length===7&&el('validate').disabled);
el('verify').click();el('validate').click();assert('5 validated simulation',el('result').textContent.includes('0 fichier'));
el('plan').close();
if(el('exclusions')){
 document.querySelector('[data-trip="spain"]').click();el('optional').click();
 assert('changing optional cancels Spain',!confirmed.has('spain')&&planFiles().length===2);
 assert('switch confirmation retained',confirmed.has('madrid'));
}
const q=document.createElement('pre');q.id='qa-result';q.style='position:fixed;inset:0 auto auto 0;z-index:9999;background:#fff;color:#000;padding:8px;font:18px monospace';q.textContent='WORDS '+before+' | '+(checks.every(x=>x[1])?'PASS':'FAIL')+' '+checks.filter(x=>x[1]).length+'/'+checks.length+'\n'+checks.map(x=>x.join(': ')).join('\n');document.body.append(q);
</script>"""

for name,html in [('before',base),('after',src)]:
 (out/(name+'.html')).write_text(html,encoding='utf8')
 (out/(name+'-test.html')).write_text(html.replace('</body>',script+'</body>'),encoding='utf8')
print('Prepared HTML+test overlays, render with Edge headless as documented')


