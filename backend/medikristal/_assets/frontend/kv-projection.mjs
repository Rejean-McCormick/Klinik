// Derived presentation only. This is NOT a NavigationProjection 1.0 DTO.
const labels={positive_reference:'Positive reference',negative_or_zero_reference:'Negative / zero reference',mixed_reference:'Mixed evidence',no_reference_group:'Not documented',unclassified_reference:'Needs review'};
const focusLabels={not_assessed:'Not assessed',all_active_documented:'All observations documented',some_active_documented:'Some observations documented',no_active_documentation:'No documentation found'};
export function reasoningState(input){
 if(input.clinical_use!==false || input.excluded!==0 || input.retained!==input.sample_size || input.identity_admitted!==false || input.formal_exclusion_enabled!==false || input.probability_inference_enabled!==false || input.critical_status_qualified!==false || input.conditions.length>9)throw Error('Unexpected engineering projection');
 const active=Object.entries(input.observations).filter(([,s])=>s==='present'||s==='absent').map(([id,state])=>({id,label:input.features[id],state}));
 const rows=input.conditions.map(c=>{
  if(c.probability!==null||c.decision!=='retained_unqualified'||!c.visible||c.critical_status!=='unknown_unqualified')throw Error('Unexpected reference state');
  return {id:c.id,label:c.label,focus:c.focus,coverage:{documented:c.documented_features,total:c.active_features},probability:null,formalExclusion:false,concordance:'unqualified',critical:'unknown_unqualified',evidence:active.map(a=>{const t=c.trace.find(x=>x.feature_key===a.id);if(!t)throw Error('Missing trace');return {feature:a.id,label:a.label,observation:a.state,polarity:t.status,conflict:t.status==='mixed_reference',records:t.annotations};})};
 });
 return {format:'klinik.reasoning-presentation/1',retained:input.retained,counts:{...input.counts},active,rows};
}
export function comparison(s){return {rows:s.rows.map(({id,label})=>({id,label})),columns:[{id:'coverage',label:'Documentation'},...s.active.map(a=>({id:a.id,label:a.label+' · '+a.state}))],cells:s.rows.flatMap(r=>[{entityId:r.id,dimensionId:'coverage',value:r.coverage.total?`${r.coverage.documented}/${r.coverage.total}`:'Not assessed'},...r.evidence.map(e=>({entityId:r.id,dimensionId:e.feature,value:labels[e.polarity]||'Needs review'}))])};}
export function groups(s){return {nodes:s.rows.map(({id,label})=>({id,label})),layers:Object.entries(focusLabels).filter(([id])=>s.rows.some(r=>r.focus===id)).map(([id,label])=>({id,label,axis:'Visible page'})),memberships:s.rows.map(r=>({entityId:r.id,layerId:r.focus})),crossLinks:[]};}
export function traceability(s,selected){const r=s.rows.find(x=>x.id===selected);if(!r)return {nodes:[],edges:[]};const nodes=[{id:'reference',entityId:r.id,label:r.label}],edges=[];
 for(const [i,e] of r.evidence.entries()){if(!e.records.length)continue;const id='finding-'+i;nodes.push({id,label:e.label});edges.push({source:'reference',target:id,kind:labels[e.polarity]||'Needs review'});const sourceCounts=new Map();for(const a of e.records)sourceCounts.set(a.source,(sourceCounts.get(a.source)||0)+1);for(const [j,[source,count]] of [...sourceCounts].entries()){const sid=id+'-source-'+j;nodes.push({id:sid,label:(source==='HPOA'?'HPO':source)+' · '+count+' source record'+(count===1?'':'s')});edges.push({source:id,target:sid,kind:'Documented in'});}}
 return {nodes,edges};}

// Family aggregates are calculated by Klinik over the complete retained universe.
// The native renderer receives only bounded branch nodes; counts are not scores.
export function familyGroups(n,active){
 if(!n||n.format!=='klinik.pathos-source-classifications/1'||n.identity_admitted!==false||n.children.length>36)throw Error('Unexpected classification projection');
 const buckets=active?[['full','Contains fully documented entries'],['partial','Contains partially documented entries'],['none','No documentation for active observations']]:[['browse','Source classifications']];
 const layer=x=>!active?'browse':x.counts.all_active_documented?'full':x.counts.some_active_documented?'partial':'none';
 const number=x=>Number(x).toLocaleString('en-CA');
 const nodes=n.children.map(x=>({id:x.id,label:x.label+' · '+number(x.total)+' entries'+(active?' · '+number(x.counts.all_active_documented||0)+' full / '+number(x.counts.some_active_documented||0)+' partial':'')}));
 const memberships=n.children.map(x=>({entityId:x.id,layerId:layer(x)}));
 return {nodes,layers:buckets.filter(([id])=>memberships.some(x=>x.layerId===id)).map(([id,label])=>({id,label,axis:'Classification branches'})),memberships,crossLinks:[]};
}
