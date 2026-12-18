"use strict";
const $ = id => document.getElementById(id);
const PREFIX = "/api/v2/studio";
let overview, selected, requestSeq = 0, refOffset = null, refCriteria = null, refSeq = 0;
const tokenKey = "medikristalEpisodeToken";
const text = (tag, value, cls) => {const e=document.createElement(tag);e.textContent=String(value ?? "—");if(cls)e.className=cls;return e;};
const empty = (id, message) => $(id).replaceChildren(text("p",message,"subtle"));
function notice(message,error=false){$("notice").textContent=message;$("notice").className=error?"notice-error":"";}
async function api(path,params={}){
  const token=sessionStorage.getItem(tokenKey);
  const url=PREFIX+path+(Object.keys(params).length?"?"+new URLSearchParams(params):"");
  const res=await fetch(url,{headers:token?{Authorization:"Bearer "+token}:{},cache:"no-store"});
  const data=await res.json();
  if(!res.ok)throw Error(data.message || data.detail || data.code || `HTTP ${res.status}`);
  return data;
}
function card(title,description,detail){const e=text("article","","item");e.append(text("strong",title),text("p",description),text("small",detail));return e;}
function metrics(data){
  $("metrics").replaceChildren(...[["Concepts",data.counts.concepts],["Relations",data.counts.assertions],["Modèles",data.counts.models],["Fiches",data.fixtures.length]].map(([label,value])=>{const e=text("div","","metric");e.append(text("strong",value),text("span",label));return e;}));
}
async function init(){
  notice("Chargement du corpus…");$("export").disabled=true;$("native-export").disabled=true;
  try{
    overview=await api("/overview");metrics(overview);
    $("release").replaceChildren(...overview.releases.map(r=>{const opt=text("option",r.status==="builtin"?"Corpus incorporé":r.status+" · "+r.release_id.slice(7,19));opt.value=r.selector;opt.disabled=r.status==="revoked";return opt;}));
    $("fixtures").replaceChildren(...overview.fixtures.map(f=>text("li",f.label+" · "+f.questions+" questions")));
    $("reference-status").textContent=({readable:"Index lisible",not_configured:"Non configuré",unavailable:"Index indisponible"})[overview.reference_index]||overview.reference_index;
    await loadKnowledge();
    loadOperations();loadProjectionStatus();loadReviews();loadLifecycle();loadBridges();
  }catch(err){notice(err.message,true);$("auth").open=true;}
}
async function loadKnowledge(){
  const seq=++requestSeq;selected=$("release").value;$("export").disabled=true;$("native-export").disabled=true;
  try{
    const data=await api("/knowledge",{q:$("query").value.trim(),locale:$("locale").value,release:selected});
    if(seq!==requestSeq)return;
    $("release-state").textContent=({builtin:"Corpus incorporé",candidate:"Candidate · export bloqué",published:"Publiée · ingénierie"})[data.status]||data.status;
    $("fingerprint").textContent=data.file.sha256+" · "+data.file.size_bytes+" octets";
    $("match-count").textContent=data.concepts.length+" concept(s)";
    $("concepts").replaceChildren(...data.concepts.map(c=>card(c.display,c.concept.code,c.concept.system+" · v"+c.concept.version)));
    if(!data.concepts.length)empty("concepts","Aucun concept correspondant.");
    $("relations").replaceChildren(...data.assertions.map(a=>{const e=text("div","","relation");e.append(text("span",a.subject.code),text("b",a.predicate+" →"),text("span",a.object.code));e.title=a.source_refs.map(r=>r.source_id+"/"+r.record_id).join(", ");const wrap=text("div","","assertion-wrap");wrap.append(e);
      const details=text("details","");details.append(text("summary","Attribution, portée et estimations associées"),text("p",a.source_refs.map(r=>r.source_id+" v"+r.source_version+" / "+r.record_id).join(", ")),text("p","Portée : "+a.scope.population_id+" · "+a.scope.setting+" · "+a.certainty));
      if(a.evidence_refs.length)for(const ref of a.evidence_refs){const ev=data.evidence.find(x=>x.id===ref.id);details.append(text("p",(ev?ev.measure+" = "+ev.value+" (fixture) · ": "Référence hors filtre · ")+ref.id+" · "+ref.digest));}
      else details.append(text("p","Aucune estimation associée à cette assertion."));
      wrap.append(details);return wrap;}));
    if(!data.assertions.length)empty("relations","Aucune relation correspondant à cette recherche.");
    $("evidence").replaceChildren(...data.evidence.map(e=>{const r=text("div","","evidence-row");const d=text("div","");d.append(text("strong",e.measure+" · "+e.target.code),text("p",e.source_refs.map(s=>s.source_id+" / "+s.record_id).join(", ")+" · "+e.population_ref));const details=text("details","");details.append(text("summary","Limites et paramètres"),text("p","Population : "+e.population_ref+" · "+e.setting),text("p","Effectif : "+(e.sample_size??"non renseigné")+" · intervalle : "+(e.interval_description??"non renseigné")),text("p",e.limitations.join(" ")));d.append(details);r.append(d,text("strong",e.value.toLocaleString("fr-CA")));return r;}));
    if(!data.evidence.length)empty("evidence","Aucune estimation associée.");
    $("models").replaceChildren(...data.models.map(m=>card(m.id,"Modèle · "+m.engine_version,"Version "+m.version)),...data.protocols.map(p=>card(p.id,"Protocole · "+p.steps.length+" étapes","Version "+p.version)));
    if(!data.models.length && !data.protocols.length)empty("models","Aucun modèle ni protocole sélectionné.");
    $("export").disabled=!(overview.can_export && ["builtin","published"].includes(data.status));
    $("native-export").disabled=$("export").disabled;
    loadNative();
    notice("Corpus vérifié · "+data.source.id+" · version "+data.source.version);
  }catch(err){if(seq===requestSeq){notice(err.message,true);for(const id of ["concepts","relations","evidence","models"])empty(id,"Contenu indisponible.");$("fingerprint").textContent="";$("release-state").textContent="Indisponible";}}
}
$("search").addEventListener("submit",e=>{e.preventDefault();loadKnowledge();});
$("release").addEventListener("change",loadKnowledge);$("locale").addEventListener("change",loadKnowledge);
$("login").addEventListener("submit",e=>{e.preventDefault();clearReviewContext();sessionStorage.setItem(tokenKey,$("token").value.trim());$("token").value="";init();});
$("logout").addEventListener("click",()=>{clearReviewContext();requestSeq++;refSeq++;projectionSeq++;$("projection-more").hidden=true;sessionStorage.removeItem(tokenKey);for(const id of ["metrics","concepts","relations","evidence","models","fixtures","ref-results","projection-results","projection-metrics"])$(id).replaceChildren();init();});
$("export").addEventListener("click",async()=>{try{const data=await api("/exchange",{release:selected});const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="medikristal-engineering-exchange.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notice("Échange local préparé · aucune conformité externe revendiquée.");}catch(err){notice(err.message,true);}});
async function searchReference(next=false){
  const seq=++refSeq;$("ref-more").hidden=true;
  if(!next){refCriteria={q:$("ref-query").value.trim(),source:$("ref-source").value};if(!refCriteria.source)delete refCriteria.source;refOffset=0;}
  if(refOffset===null)return;
  empty("ref-results","Recherche…");
  try{
    const data=await api("/reference",{...refCriteria,offset:refOffset});
    if(seq!==refSeq)return;
    $("ref-results").replaceChildren(...data.items.map(r=>{
      const el=card(r.label||r.code,r.source+" · "+r.code,r.filename+" · "+r.sha256);
      if(r.projection_id){const b=text("button","Explorer les relations","secondary");b.type="button";b.addEventListener("click",()=>{ $("projection-code").value=r.projection_id;$("projection-panel").scrollIntoView({block:"start"});loadProjection();});el.append(b);}
      return el;
    }));
    if(!data.items.length)empty("ref-results","Aucun résultat.");
    refOffset=data.next_offset;$("ref-more").hidden=refOffset===null;
  }catch(err){if(seq===refSeq)empty("ref-results",err.message);}
}
async function loadOperations(){
  try{
    const data=await api("/operations");$("ops-panel").hidden=false;
    $("ops-metrics").replaceChildren(...[["Événements en attente",data.pending_events],["Événements traités",data.delivered_events],["Réservations à rapprocher",data.booking_reconciliation]].map(([label,value])=>{const el=text("div","","metric");el.append(text("strong",value),text("span",label));return el;}));
  }catch(err){$("ops-panel").hidden=true;}
}
$("ref-search").addEventListener("submit",e=>{e.preventDefault();searchReference();});
$("ref-more").addEventListener("click",()=>searchReference(true));
$("ops-refresh").addEventListener("click",loadOperations);
let projectionSeq=0, projectionCriteria=null, projectionAfter=null;
async function loadProjectionStatus(){
  try{
    const d=await api("/projection/status");
    const count=Object.values(d.counts).reduce((a,b)=>a+b,0);
    $("projection-status").textContent="Projection disponible · "+count.toLocaleString("fr-CA")+" occurrences";
    $("projection-metrics").replaceChildren(...Object.entries(d.counts).map(([k,v])=>{const el=text("div","","metric");el.append(text("strong",v.toLocaleString("fr-CA")),text("span",k));return el;}));
  }catch(err){$("projection-status").textContent=err.message;$("projection-metrics").replaceChildren();}
}
function endpoint(code,label){
  const el=text("button",label?label+" · "+code:code,"secondary");el.type="button";
  el.addEventListener("click",()=>{$("projection-code").value=code;loadProjection();});
  return el;
}
async function loadProjection(next=false){
  const seq=++projectionSeq;$("projection-more").hidden=true;
  if(!next){projectionCriteria={code:$("projection-code").value.trim(),direction:$("projection-direction").value};if($("graph-source").value)projectionCriteria.source=$("graph-source").value;if($("graph-predicate").value)projectionCriteria.predicate=$("graph-predicate").value;projectionAfter=0;}
  if(projectionAfter===null)return;
  empty("projection-results","Chargement des relations…");$("graph-view").hidden=true;
  try{
    const d=await api("/projection/neighbors",{...projectionCriteria,after:projectionAfter});
    if(seq!==projectionSeq)return;
    if(selectionSource!==d.source_sha256){chosen.clear();selectionSource=d.source_sha256;selectionChanged();}
    $("projection-focus").hidden=false;
    $("projection-focus").textContent="Identité explorée : "+d.code+" · "+d.items.length+" occurrences sur cette page";
    loadIdentity(d.code,seq);renderGraph(d);
    $("projection-results").replaceChildren(...d.items.map(r=>{
      const el=text("article","","item projection-item");
      const rel=text("div","","projection-edge");
      rel.append(endpoint(r.subject,r.subject_label),text("strong",r.predicate),endpoint(r.object,r.object_label));
      const provenance=text("details","");provenance.append(text("summary","Source et attributs · "+r.filename+" / ligne "+r.record_id),text("small","SHA-256 : "+r.sha256),text("pre",JSON.stringify(r.details,null,2)));
      const label=text("label","","occurrence-check");const input=document.createElement("input");input.type="checkbox";input.checked=chosen.has(r.id);input.dataset.edge=String(r.id);
      input.addEventListener("change",()=>{if(input.checked&&chosen.size>=40){input.checked=false;notice("40 occurrences maximum par candidat.",true);return;}if(input.checked)chosen.add(r.id);else chosen.delete(r.id);selectionChanged();});
      label.append(input,text("span","Sélectionner cette occurrence"));el.append(rel);for(const q of qualifiers(r))el.append(text("span",q,"qualifier"));el.append(label,provenance);return el;
    }));
    if(!d.items.length)empty("projection-results","Aucune relation dans la projection pour cette identité.");
    projectionAfter=d.next_after;$("projection-more").hidden=projectionAfter===null;
  }catch(err){if(seq===projectionSeq)empty("projection-results",err.message);}
}
$("projection-search").addEventListener("submit",e=>{e.preventDefault();loadProjection();});
$("projection-more").addEventListener("click",()=>loadProjection(true));
$("native-export").addEventListener("click",async()=>{
  try{
    const token=sessionStorage.getItem(tokenKey);
    const res=await fetch(PREFIX+"/native-candidate?"+new URLSearchParams({release:selected,lexical:"true"}),{headers:token?{Authorization:"Bearer "+token}:{},cache:"no-store"});
    if(!res.ok){const d=await res.json();throw Error(d.message||d.code||"Export impossible");}
    const url=URL.createObjectURL(await res.blob());const a=document.createElement("a");a.href=url;a.download="medikristal-v11-candidate.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    notice("Candidat v11 préparé · non enregistré · non admis cliniquement.");
  }catch(err){notice(err.message,true);}
});

// Selection is transient; only an explicit submission creates a Contribution.
let chosen=new Set(), selectionSource=null, reviewSeq=0, nativeSeq=0, reviewOffset=0, activeReview=null, authEpoch=0, writeBusy=false, retryWrite=null;
function selectionChanged(){
  $("selected-count").textContent=chosen.size+" occurrence(s) sélectionnée(s) · maximum 40";
  $("clear-selection").disabled=!chosen.size||writeBusy;
  $("submit-selection").disabled=!chosen.size||writeBusy;
  for(const input of $("projection-results").querySelectorAll("input[data-edge]"))input.checked=chosen.has(Number(input.dataset.edge));
}
function clearReviewContext(){
  authEpoch++;reviewSeq++;nativeSeq++;projectionSeq++;refSeq++;lifecycleSeq++;bridgeSeq++;lifecycleBusy=false;chosen.clear();selectionSource=null;retryWrite=null;activeReview=null;writeBusy=false;reviewOffset=0;selectionChanged();
  for(const id of ["review-list","review-detail","native-state","native-graph","native-identities","projection-results","ref-results"])$(id).replaceChildren();
  $("review-more").hidden=true;$("projection-more").hidden=true;$("projection-focus").hidden=true;$("graph-view").hidden=true;$("graph-view").replaceChildren();$("lifecycle-list").replaceChildren();$("lifecycle-active").textContent="";for(const k of ["bridge-list","bridge-metrics","bridge-inventory"])$(k).replaceChildren();
}
async function write(path,body,revision=null){
  const token=sessionStorage.getItem(tokenKey), hash=JSON.stringify([path,body,revision,token]);
  if(!retryWrite||retryWrite.hash!==hash)retryWrite={hash,key:crypto.randomUUID()};
  const headers={"Content-Type":"application/json","Idempotency-Key":retryWrite.key};
  if(token)headers.Authorization="Bearer "+token;
  if(revision!==null)headers["If-Match"]=String(revision);
  const res=await fetch(PREFIX+path,{method:"POST",headers,body:JSON.stringify(body),cache:"no-store"});
  const d=await res.json();if(!res.ok)throw Error(d.detail||d.code||"Opération refusée");
  retryWrite=null;return d;
}
$("clear-selection").addEventListener("click",()=>{chosen.clear();selectionChanged();});
$("submit-selection").addEventListener("click",async()=>{
  if(!chosen.size||writeBusy)return;
  const epoch=authEpoch;writeBusy=true;selectionChanged();
  try{
    const body={edge_ids:[...chosen].sort((a,b)=>a-b),source_sha256:selectionSource};
    const d=await write("/reference-candidates",body);
    if(epoch!==authEpoch)return;
    chosen.clear();notice("Candidat de revue locale créé. Aucune identité ni preuve clinique admise.");
    await loadReviews();await showReview(d.id);$("review-panel").scrollIntoView({block:"start"});
  }catch(err){if(epoch===authEpoch)notice(err.message,true);}
  finally{if(epoch===authEpoch){writeBusy=false;selectionChanged();}}
});
async function loadIdentity(code,seq){
  try{
    const d=await api("/projection/identity",{code});
    if(seq!==projectionSeq)return;
    const focus=$("projection-focus");
    const rows=d.occurrences.reduce((acc,r)=>(acc[r.source]=(acc[r.source]||0)+r.occurrences,acc),{});
    focus.append(text("p","Identité native : non résolue · occurrences source : "+Object.entries(rows).map(([k,v])=>k+" "+v).join(" / ")));
    try{
      const bridged=await api("/corpus-bridges/attributions",{code});
      if(seq!==projectionSeq)return;
      if(bridged.candidates.length){const box=text("details","");box.append(text("summary","Attributions Kristal provisoires par corpus"));for(const m of bridged.candidates)box.append(text("p",m.source+" · "+m.native_id+" · "+m.status+" · "+m.namespace_id));focus.append(box);}
    }catch(err){/* No configured bridge does not invalidate source consultation. */}
    if(d.labels.length){const details=text("details","");details.append(text("summary","Libellés source (non normalisés)"));for(const r of d.labels)details.append(text("p",r.label+" · "+r.source+" · "+r.filename));focus.append(details);}
  }catch(err){if(seq===projectionSeq)$("projection-focus").append(text("p",err.message));}
}
async function loadNative(){
  const seq=++nativeSeq;$("native-status").textContent="Vérification…";
  try{
    const d=await api("/native-read",{locale:$("locale").value,release:selected});
    if(seq!==nativeSeq)return;
    $("native-status").textContent="Build local vérifié · non publié";
    const state=card(d.state_ref,d.matches_selected_release?"Contenu identique à la release sélectionnée":"Contenu distinct de la release sélectionnée",d.state_commitment.digest);
    state.append(text("p",d.members.length+" Logical Artifacts · registre provisoire · non activé"),text("p","Couverture lexicale native : "+JSON.stringify(d.view.coverage_counts)+" · termes de fixture uniquement."));
    $("native-state").replaceChildren(state);
    const labels=new Map(d.view.presentation.filter(e=>e.lexical.status!=="missing").map(e=>[e.semantic_id,e.lexical.term]));
    if(d.lexical_status==="legacy_missing_native_labels")for(const e of d.fixture_labels)labels.set(e.id,e.labels[$("locale").value]||e.concept.code);
    $("native-identities").replaceChildren(...d.fixture_labels.map(e=>card(labels.get(e.id)||e.id,e.concept.code+" → "+e.id,"Attribution de fixture · "+e.concept.system)));
    $("native-graph").replaceChildren(...d.graph.assertions.map(a=>card((labels.get(a.subject)||a.subject)+" → "+(labels.get(a.object.id)||a.object.id),
      (labels.get(a.predicate)||a.predicate)+" · "+a.subject+" / "+a.predicate+" / "+a.object.id,a.id+" · sources "+a.sources.join(", "))));
  }catch(err){if(seq===nativeSeq){$("native-status").textContent=err.message;$("native-state").replaceChildren();$("native-graph").replaceChildren();$("native-identities").replaceChildren();}}
}
async function loadReviews(next=false){
  const seq=++reviewSeq;if(!next)reviewOffset=0;$("review-more").hidden=true;
  if(reviewOffset===null)return;
  try{
    const d=await api("/reference-candidates",{offset:reviewOffset});
    if(seq!==reviewSeq)return;
    $("review-list").replaceChildren(...d.items.map(r=>{
      const e=card("Candidat de référence",r.status+" · rév. "+r.revision,r.proposed_artifact_ref.digest);
      const b=text("button","Ouvrir le dossier","secondary");b.type="button";b.addEventListener("click",()=>showReview(r.id));e.append(b);return e;
    }));
    if(!d.items.length)empty("review-list","Aucun candidat soumis.");
    reviewOffset=d.next_offset;$("review-more").hidden=reviewOffset===null;
  }catch(err){if(seq===reviewSeq)empty("review-list",err.message);}
}
let detailSeq=0;
async function showReview(id){
  const seq=++detailSeq,epoch=authEpoch;
  try{
    const d=await api("/reference-candidates/"+encodeURIComponent(id));
    if(seq!==detailSeq||epoch!==authEpoch)return;
    renderReview(d);loadHandoff(id,seq,epoch);
  }catch(err){if(seq===detailSeq&&epoch===authEpoch)empty("review-detail",err.message);}
}
function renderReview(d){
  activeReview=d.contribution;
  const e=text("article","","item review-detail");
  e.append(text("h3","Dossier de revue · "+d.contribution.status),text("small",d.contribution.proposed_artifact_ref.digest),
    text("p",d.packet.occurrences.length+" occurrence(s) vérifiées contre le brut ; résolution d'identité non réalisée."),
    text("p","Source SHA-256 : "+d.packet.source_sha256),text("p","Handoff : "+d.handoff_status+" · aucune inscription native."));
  for(const r of d.packet.occurrences){
    const details=text("details","");details.append(text("summary",r.subject+" · "+r.predicate+" · "+r.object),
      text("small",r.source.filename+" · ligne "+r.source.record_id+" · "+r.source.raw_record_sha256),text("pre",JSON.stringify(r.details,null,2)));e.append(details);
  }
  for(const r of d.reviews)e.append(card("Revue "+r.result_revision+" · "+r.decision.verdict,r.decision.rationale,r.reviewer+" · "+r.decision_digest));
  if(["submitted","screening","under_review","changes_requested"].includes(d.contribution.status)){
    const form=document.createElement("form");form.className="review-form";const rationale=document.createElement("textarea");rationale.required=true;rationale.maxLength=500;rationale.placeholder="Justification technique (aucune donnée personnelle)";
    const verdict=document.createElement("select");for(const [value,label] of [["request_changes","Demander une correction"],["accept","Accepter la revue technique"],["reject","Rejeter"]]){const o=text("option",label);o.value=value;verdict.append(o);}
    const button=text("button","Enregistrer la revue");button.type="submit";form.append(rationale,verdict,button);
    form.addEventListener("submit",async ev=>{
      ev.preventDefault();const epoch=authEpoch;button.disabled=true;
      try{
        const id=d.contribution.id;
        await write("/reference-candidates/"+encodeURIComponent(id)+"/reviews",{verdict:verdict.value,rationale:rationale.value.trim()},d.contribution.revision);
        if(epoch!==authEpoch)return;notice("Décision technique conservée. Aucun effet canonique ou clinique.");
        await loadReviews();await showReview(id);
      }catch(err){if(epoch===authEpoch){notice(err.message,true);button.disabled=false;}}
    });e.append(form);
  }
  e.append(text("div","Vérification du dossier de handoff…","handoff-status"));
  $("review-detail").replaceChildren(e);
}
$("review-refresh").addEventListener("click",()=>loadReviews());
$("review-more").addEventListener("click",()=>loadReviews(true));

function qualifiers(r){
  const d=r.details||{},flags=[];
  if(r.predicate==="hpo_annotation"){
    if(String(d.qualifier||"").split("|").includes("NOT"))flags.push("Annotation NOT");
    if(d.aspect&&d.aspect!=="P")flags.push("Aspect "+d.aspect+" — pas une annotation de phénotype P");
    if(d.frequency)flags.push("Fréquence source : "+d.frequency+" (pas une probabilité clinique)");
  }
  if(r.predicate==="hpo_is_a"&&(d.is_obsolete||[]).includes("true"))flags.push("Terme obsolète dans la source");
  if(r.predicate==="rxnorm_rel_record"&&d.SUPPRESS&&d.SUPPRESS!=="N")flags.push("SUPPRESS="+d.SUPPRESS);
  if(r.predicate==="dpd_status_record")flags.push("Statut source : "+(d.status||"inconnu")+" · historique conservé");
  if(r.predicate==="orpha_association"&&d.frequency_label)flags.push("Catégorie source : "+d.frequency_label);
  return flags;
}
function renderGraph(d){
  const view=$("graph-view");view.hidden=false;
  const center=text("div","","graph-center");
  const first=d.items.find(r=>r.subject===d.code&&r.subject_label||r.object===d.code&&r.object_label);
  center.append(text("strong",first?(first.subject===d.code?first.subject_label:first.object_label)||d.code:d.code),text("small",d.code+" · identité source non mappée"));
  const links=text("div","","graph-links"),groups=new Map();
  for(const r of d.items){
    const outgoing=r.subject===d.code,other=outgoing?r.object:r.subject,label=outgoing?r.object_label:r.subject_label;
    const k=JSON.stringify([other,r.predicate,outgoing,r.source]);
    if(!groups.has(k))groups.set(k,{other,label,predicate:r.predicate,outgoing,source:r.source,count:0,flags:new Set()});
    const g=groups.get(k);g.count++;for(const f of qualifiers(r))g.flags.add(f);
  }
  for(const g of groups.values()){
    const el=text("div","","graph-node");el.append(text("small",(g.outgoing?"Vers → ":"← Depuis ")+g.predicate+" · "+g.source),endpoint(g.other,g.label),
      text("small",g.count+" occurrence(s) sur cette page"));
    for(const f of g.flags)el.append(text("span",f,"qualifier"));links.append(el);
  }
  view.replaceChildren(center,text("p","Voisinage direct · regroupement d’affichage uniquement. Les occurrences exactes restent sélectionnables ci-dessous.","subtle"),links);
  if(!d.items.length)view.append(text("p","Aucun lien pour ces filtres."));
}
for(const b of document.querySelectorAll("[data-demo-code]"))b.addEventListener("click",()=>{
  $("projection-code").value=b.dataset.demoCode;$("graph-source").value="";$("graph-predicate").value="";$("projection-direction").value="both";
  $("projection-panel").scrollIntoView({block:"start"});loadProjection();
});
for(const id of ["graph-source","graph-predicate","projection-direction"])$(id).addEventListener("change",()=>{if($("projection-code").value.trim())loadProjection();});
async function loadHandoff(id,seq,epoch){
  try{
    const d=await api("/reference-candidates/"+encodeURIComponent(id)+"/handoff");
    if(seq!==detailSeq||epoch!==authEpoch)return;
    const e=$("review-detail").querySelector(".handoff-status");if(!e)return;
    e.replaceChildren(text("h3","Préparation du handoff Kristal"),text("p","Source revérifiée · "+d.technical_review+" · "+d.identities.length+" identités non résolues"),text("small",d.readiness_digest));
    const ul=text("ul","");for(const b of d.blocked_by)ul.append(text("li",({technical_review_required:"Revue technique requise",namespace_owner_mapping_required:"Correspondances à approuver par le propriétaire du namespace",source_rights_not_established:"Droits de source non établis",scientific_review_not_performed:"Revue scientifique non effectuée"})[b]||b));e.append(ul);
    const list=text("details","");list.append(text("summary","Identités à résoudre"));for(const i of d.identities)list.append(text("p",i.source_code+" · sans KQ attribué"));e.append(list);
  }catch(err){if(seq===detailSeq&&epoch===authEpoch){const e=$("review-detail").querySelector(".handoff-status");if(e)e.textContent=err.message;}}
}
let lifecycleSeq=0,lifecycleBusy=false;
async function loadLifecycle(){
  const seq=++lifecycleSeq,epoch=authEpoch;
  try{
    const d=await api("/release-lifecycle");
    if(seq!==lifecycleSeq||epoch!==authEpoch)return;
    const active=d.releases.find(r=>r.active_pointer);
    $("lifecycle-active").textContent=active?(active.status==="published"?"Pointeur local : ingénierie active":"Pointeur local : release révoquée, usage bloqué")+" · "+active.release_id:"Aucune release locale activée";
    $("lifecycle-build").disabled=!d.can_build||lifecycleBusy;
    $("lifecycle-list").replaceChildren(...d.releases.map(r=>{
      const el=card("Release "+r.version+" · "+r.status,r.release_id,r.file?.sha256||"Aucun contenu");
      el.classList.add("release-card");
      if(!r.synthetic||r.usage!=="engineering")return el;
      const permitted=[];
      if(r.status==="candidate"&&d.can_publish)permitted.push(["publish","Publier localement"]);
      if(r.status==="published"&&d.can_activate&&!r.active_pointer)permitted.push(["activate","Activer localement"]);
      if(r.status==="published"&&d.can_publish)permitted.push(["revoke","Révoquer"]);
      if(permitted.length){
        const controls=text("div","","release-actions"),reason=document.createElement("input");
        reason.placeholder="Justification d’ingénierie (obligatoire)";reason.maxLength=300;reason.setAttribute("aria-label","Justification d’ingénierie");
        controls.append(reason);
        for(const [action,label] of permitted){const b=text("button",label,action==="revoke"?"danger":"secondary");b.disabled=lifecycleBusy;b.type="button";b.addEventListener("click",()=>{if(!reason.value.trim()){notice("Justification requise.",true);reason.focus();return;}lifecycleWrite("/release-lifecycle/"+encodeURIComponent(r.selector)+"/actions",{action,reason:reason.value.trim()});});controls.append(b);}
        el.append(controls);
      }
      return el;
    }));
    if(!d.releases.length)empty("lifecycle-list","Aucune release locale construite. Le corpus incorporé reste disponible pour la simulation.");
  }catch(err){if(seq===lifecycleSeq&&epoch===authEpoch){$("lifecycle-build").disabled=true;empty("lifecycle-list",err.message);}}
}
async function lifecycleWrite(path,body){
  if(lifecycleBusy||writeBusy)return;
  const epoch=authEpoch;lifecycleBusy=true;writeBusy=true;selectionChanged();$("lifecycle-build").disabled=true;
  for(const b of $("lifecycle-list").querySelectorAll("button"))b.disabled=true;
  try{
    await write(path,body);
    if(epoch!==authEpoch)return;
    notice("Commande du cycle local enregistrée. Aucun effet sur le canon Kristal.");
    await init();
  }catch(err){if(epoch===authEpoch)notice(err.message,true);}
  finally{if(epoch===authEpoch){lifecycleBusy=false;writeBusy=false;selectionChanged();loadLifecycle();}}
}
$("lifecycle-build").addEventListener("click",()=>lifecycleWrite("/release-lifecycle/build",{}));
$("lifecycle-refresh").addEventListener("click",loadLifecycle);

let bridgeSeq=0;
const bridgeLabels={inventory_complete:"Inventaire terminé",scanning:"Vérification des lignes",preparing:"Préparation des graphes natifs",prepared:"Candidats natifs préparés",authoring:"Construction native en cours",native_build_in_progress:"Construction en cours",native_builds_complete:"Builds locaux vérifiés",partial_failure:"Certains builds à reprendre",prepared_not_registered:"Préparé · non enregistré",native_build_verified:"Build local vérifié · non publié",native_build_failed:"Build à reprendre",bridge_supported_indexed:"Pont indexé disponible",inventory_only:"Inventorié · profil à qualifier",not_found_in_scanned_roots:"Non trouvé dans les racines examinées"};
async function loadBridges(){
  const seq=++bridgeSeq,epoch=authEpoch;
  try{
    const d=await api("/corpus-bridges");if(seq!==bridgeSeq||epoch!==authEpoch)return;
    $("bridge-status").textContent=(bridgeLabels[d.phase]||d.phase)+" · observation locale, non clinique";
    $("bridge-status").dataset.state=d.phase;
    $("bridge-metrics").replaceChildren(...[["Lignes source vérifiées",d.scanned_rows],["Occurrences exactes",d.verified_occurrences],["Ponts natifs vérifiés",d.bridges.filter(b=>b.status==="native_build_verified").length],["Copies de contenu dupliqué",d.duplicate_groups]].map(([label,v])=>{const m=text("div","","metric");m.append(text("strong",v.toLocaleString("fr-CA")),text("span",label));return m;}));
    const sourceNames={"cim-11":"CIM-11","dpd":"DPD / BDPP","hpo":"HPO","orphadata":"Orphadata","rxnorm":"RxNorm"};
    $("bridge-list").replaceChildren(...d.bridges.map(b=>{
      const el=text("article","","item");
      el.dataset.state=b.status;
      el.append(text("strong",sourceNames[b.source]||b.source),text("p",bridgeLabels[b.status]||b.status,"bridge-state"));
      const counts=text("div","","bridge-counts");
      for(const [label,value] of [["Relations",b.assertions],["Identités provisoires",b.entities],["Lignes source",b.source_records]]){
        const count=text("span","");count.append(text("strong",value.toLocaleString("fr-CA")),text("span",label));counts.append(count);
      }
      el.append(counts);
      if(b.commitment){const detail=text("details","");detail.append(text("summary","Engagement natif"),text("p",b.commitment,"bridge-commitment"));el.append(detail);}
      return el;
    }));
    $("bridge-inventory").replaceChildren(...d.families.map(f=>card(f.source,bridgeLabels[f.status]||f.status,f.indexed_files+" fichiers indexés · "+f.verified_raw_files+" fichiers bruts vérifiés")));
  }catch(err){if(seq===bridgeSeq&&epoch===authEpoch){$("bridge-status").removeAttribute("data-state");$("bridge-status").textContent=err.message;for(const id of ["bridge-metrics","bridge-list","bridge-inventory"])$(id).replaceChildren();}}
}
$("bridge-refresh").addEventListener("click",loadBridges);
init();
