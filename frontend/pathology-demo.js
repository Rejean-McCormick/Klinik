import {layoutConstellation, splitLabel} from './konstellation-layout.mjs';
const $ = id => document.getElementById(id);
const features = ['a','b','b_repeat'], inputs = [...features,'threshold'];
const statuses = {retained:'Retained',below_threshold:'Below threshold',formally_excluded:'Formal exclusion',unquantified:'Unquantifiable'};
const states = {present:'present',absent:'absent',unknown:'unknown',not_assessed:'not assessed'};
let data = null, branch = null, revision = 0, controller;
const snapshot = () => Object.fromEntries(features.map(k=>[k,$(k).value]));
let history = [snapshot()], cursor = 0;
function node(tag, attrs, content) {
  const n = document.createElementNS('http://www.w3.org/2000/svg',tag);
  for (const [k,v] of Object.entries(attrs)) n.setAttribute(k,String(v));
  if (content !== undefined) n.textContent = content;
  return n;
}
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function probability(c){if(c.probability===null)return 'unquantified';if(c.status==='formally_excluded')return '0%';if(c.probability<.00001)return '< 0.001%';if(c.probability>.99999)return '> 99.999%';return `${(c.probability*100).toFixed(3)} %`;}
function renderDetails(){
  if(!data)return;
  const view=$('view').value;
  const rows=data.conditions.filter(c=>(branch===null||c.branch===branch)&&(view==='all'||(view==='visible'?c.visible:c.status===view)));
  const list=$('condition-list');list.replaceChildren();
  if(!rows.length)list.append(el('p','No hypotheses match this filter.'));
  for(const c of rows){
    const detail=el('details',undefined,'p-detail');detail.append(el('summary',`${c.label} — ${probability(c)} · ${statuses[c.status]}${c.critical?' · monitoring':''}`));
    detail.append(el('p',c.visible?'Visible in the projection.':'De-emphasized in the projection.'));
    const trace=[...c.formal_exclusions.map(r=>`${r.feature}: exclusion (${r.source})`),...c.applied_rules.map(r=>`${r.feature}: LR ${r.lr} (${r.source})`),...c.missing_rules.map(r=>`${r}: missing rule`),...c.dependent_features.map(r=>`${r}: unmodeled dependency`)];
    detail.append(el('p',trace.join(' · ')||'No evidence applied.'));list.append(detail);
  }
}
function renderBranches(){
  const list=$('branch-list');list.replaceChildren();
  for(const b of [{id:null,count:data.conditions.length},...data.branches]){
    const btn=el('button',b.id===null?'All branches':`Branch ${b.id} · ${b.count}${b.formally_excluded?' · excluded':!b.visible?' · de-emphasized':''}`,b.formally_excluded?'excluded':'');btn.type='button';btn.setAttribute('aria-pressed',String(branch===b.id));btn.addEventListener('click',()=>{branch=b.id;$('view').value='all';renderBranches();renderDetails();});list.append(btn);
  }
}
function render(){
  const graph=$('pathology-graph');graph.replaceChildren();
  const shown=data.conditions.filter(c=>c.visible);
  const ordered=[...data.conditions].sort((a,b)=>a.id.localeCompare(b.id));
  graph.append(node('ellipse',{cx:450,cy:280,rx:324,ry:196,class:'p-ring'}));
  const points=layoutConstellation(ordered,900,560);
  for(const p of points)graph.append(node('line',{x1:450,y1:280,x2:p.x,y2:p.y,class:`p-link ${p.visible?'':'p-muted'}`}));
  for(const p of points){
    const g=node('g',{class:p.visible?'':'p-muted'});g.append(node('title',{},`${p.label} · ${statuses[p.status]} · ${probability(p)}`));
    g.append(node('circle',{cx:p.x,cy:p.y,r:p.visible?59:46,class:`p-node ${p.status==='unquantified'?'p-unknown':''} ${p.critical?'p-critical':''} ${p.status==='formally_excluded'?'p-excluded':''}`}));
    splitLabel(p.label,16).forEach((line,i)=>g.append(node('text',{x:p.x,y:p.y-10+i*16,class:'p-text'},line)));
    g.append(node('text',{x:p.x,y:p.y+30,class:'p-text'},p.status==='formally_excluded'?'×':p.probability===null?'?':probability(p)));graph.append(g);
  }
  graph.append(node('circle',{cx:450,cy:280,r:65,class:'p-center'}),node('text',{x:450,y:270,class:'p-text'},'Overlay'),node('text',{x:450,y:296,class:'p-text'},`${shown.length}/${data.conditions.length} visible`));
  $('metrics').replaceChildren(...Object.entries(statuses).map(([key,label])=>{const box=el('div',undefined,'p-metric');box.append(el('strong',String(data.counts[key]||0)),el('span',label));return box;}));
  $('summary').textContent=`Projection calculated · ${shown.length} of ${data.conditions.length} visible.`;
  $('next-step').textContent=features.some(k=>['unknown','not_assessed'].includes(data.observations[k]))?'Next: complete or correct the remaining observations. No clinical investigation recommended.':'Next: review the explanations and adjust the threshold if needed. No clinical diagnosis established.';
  $('reference-status').textContent=`Reference ${data.reference_version} · SHA-256 ${data.reference_sha256} · Fictional marginal probabilities per condition, not normalized.`;
  if(branch!==null&&!data.branches.some(b=>b.id===branch))branch=null;
  renderBranches();renderDetails();$('projection-content').hidden=false;$('details-panel').hidden=false;
}
function renderHistory(){
  $('undo').disabled=cursor===0;$('redo').disabled=cursor===history.length-1;
  $('history-status').textContent=`Revision ${cursor+1}/${history.length} · unsaved local session`;
  $('history-list').replaceChildren(...history.map((s,i)=>el('li',`${i===cursor?'Active · ':''}${features.map(k=>`${k}: ${states[s[k]]}`).join(' · ')}`)));
}
function commit(){const s=snapshot();if(JSON.stringify(s)!==JSON.stringify(history[cursor])){history=history.slice(0,cursor+1);history.push(s);if(history.length>100)history.shift();cursor=history.length-1;}renderHistory();update();}
function restore(index){cursor=index;for(const k of features)$(k).value=history[cursor][k];renderHistory();update();}
async function update(){
  const id=++revision;controller?.abort();controller=new AbortController();const own=controller;
  const timer=setTimeout(()=>own.abort(),5000);
  data=null;$('projection-content').hidden=true;$('details-panel').hidden=true;$('retry').hidden=true;$('summary').classList.remove('p-error');$('summary').textContent='Recalculating projection…';
  try{
    const query=new URLSearchParams(inputs.map(k=>[k,$(k).value]));
    const r=await fetch('/api/v2/pathology-demo?'+query,{cache:'no-store',signal:own.signal});
    if(!r.ok)throw Error(`HTTP ${r.status}`);
    const result=await r.json();if(id!==revision)return;
    if(result.scope!=='synthetic'||result.clinical_use!==false)throw Error('Unexpected scope');
    data=result;render();
  }catch{if(id===revision){data=null;$('projection-content').hidden=true;$('details-panel').hidden=true;$('summary').classList.add('p-error');$('summary').textContent='Projection unavailable. No verified current result. Observations are retained.';$('retry').hidden=false;}}
  finally{clearTimeout(timer);}
}
features.forEach(k=>$(k).addEventListener('change',commit));$('threshold').addEventListener('change',update);$('view').addEventListener('change',renderDetails);$('retry').addEventListener('click',update);$('undo').addEventListener('click',()=>{if(cursor>0)restore(cursor-1);});$('redo').addEventListener('click',()=>{if(cursor<history.length-1)restore(cursor+1);});$('reset').addEventListener('click',()=>{features.forEach(k=>$(k).value='unknown');$('threshold').value='0.01';branch=null;$('view').value='visible';commit();});renderHistory();update();
