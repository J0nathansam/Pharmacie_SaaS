// Traductions chargées depuis /i18n/<lang>/ (base de données des libellés, pas de texte en dur).
let T={},U={},D={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)throw new Error("Traductions indisponibles ("+r.status+")");const d=await r.json();T=d;U=d;D=d;L=lang;}
// Données réelles chargées depuis l'API — plus aucun stock fictif ni date simulée.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let auth=0,mePharmacy=null,items=[],catalog=[],pays=[],preview=null,plans=[],prescriptions=[],lastRxPending=0;
const t=k=>T[k]||"",nn=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim(),nf=v=>new Intl.NumberFormat(L).format(v);
const medOf=id=>catalog.find(x=>String(x.id)===String(id));
// Nom complet "Paracétamol 500 mg" : priorité aux données renvoyées par le stock
// (medicine_name + dosage), catalogue en secours. Jamais de "#id" si les données existent.
const lineName=x=>{
  const m=medOf(x&&x.medicine_id);
  const name=(x&&x.medicine_name)||(m&&m.name)||"";
  const dose=(m&&m.dosage)||(x&&x.dosage)||"";
  return (name+(dose?" "+dose:""))||"Médicament #"+(x&&x.medicine_id)
};
// client partagé (api.js) : vérifie HTTP, enveloppe et erreurs 401/403.
const api=(path,options={})=>requestApi(path,(options.method||"GET").toUpperCase(),
  options.body!==undefined?JSON.parse(options.body):undefined);
const showErr=(sel,e,fallback)=>{const el=$(sel);if(el)el.textContent=errMsg(e)||t(fallback||"genericError")||"Erreur"};
// Wrapper : toute mutation affiche son erreur au bon endroit, jamais de rejection silencieuse.
async function safe(fn,sel,fallback){try{return await fn()}catch(e){showErr(sel,e,fallback);return null}}
// Retour visuel immédiat sur un bouton cliqué : empêche les reclics inutiles.
async function busy(btn,workingLabel,fn){
  if(!btn||btn.disabled)return;
  const original=btn.textContent;btn.disabled=true;btn.textContent=t(workingLabel)||"…";
  try{return await fn()}finally{if(document.body.contains(btn)){btn.disabled=false;btn.textContent=original}}
}

async function loadPlans(){const d=await api("subscriptions/plans/");plans=Array.isArray(d.data)?d.data:[];applyPlanPrice()}
function applyPlanPrice(){const chosen=plans.find(p=>p.code===$("#pl").value);$("#am").value=chosen?chosen.price_bif:""}
async function loadAll(){
  // 1) La session est la source de vérité : un compte Google sans pharmacie
  //    reçoit 403 sur les endpoints métier, mais doit voir #inscription.
  const me=await api("auth/me/");
  const gm=$("#globalmsg");if(gm)gm.hidden=true;
  auth=1;const p=me.data.pharmacy||null;mePharmacy=p;
  if(!p){view();return}
  // 2) Données métier : les erreurs remontent et sont affichées dans #app.
  const [stock,cats,sub,pay,rx]=await Promise.all([
    api("pharmacies/me/stocks/"),api("catalog/medicines/"),
    api("subscriptions/me/"),api("payments/"),
    api("pharmacies/me/prescriptions/"),
  ]);
  prescriptions=rx.data||[];
  $("#pn").textContent=p.name||"";
  const st=p.status||"brouillon";
  $("#pstat").textContent=t("st_"+st)||st;
  $("#pstat").className="chip "+(st==="validee"?"ok":st==="suspendue"||st==="refusee"?"bad":"");
  items=stock.data||[];catalog=cats.data||[];pays=pay.data||[];
  $("#f1").value=p.name||"";$("#f2").value=p.address||"";$("#f9").value=p.quarter||"";$("#f3").value=p.phone||"";$("#f4").value=p.whatsapp||"";
  $("#f5").value=p.opening_hour||"";$("#f6").value=p.closing_hour||"";$("#f7").checked=!!p.on_duty;$("#f8").checked=!!p.show_prices;
  $("#flat").value=p.latitude??"";$("#flon").value=p.longitude??"";
  const s=sub.data;
  if(s&&s.plan&&s.effective_status!=="en_attente"){
    const d=Number.isFinite(Date.parse(s.ends_at))?new Date(s.ends_at).toLocaleDateString(L,{dateStyle:"long"}):"—";
    $("#ai").innerHTML="<strong>"+esc(t("plan"))+" : "+esc(s.plan)+"</strong><br>"+esc(t("exp"))+" "+esc(d)+" ("+(Number.isFinite(s.days_left)?s.days_left:"—")+" j)";
  }else $("#ai").innerHTML="<strong>"+esc(t("plan"))+" : "+esc(s&&s.plan?s.plan:t("pilot"))+"</strong>";
  // Message de suivi : échéance (grace / expiré) puis état de la demande.
  const pm=$("#pmsg");
  let parts=[];
  if(s){
    if(s.effective_status==="en_attente")parts.push(t("expAttente"));
    else if(s.effective_status==="pending")parts.push(t("expPending"));
    else if(s.plan==="pilote"&&s.effective_status==="active"&&s.days_left>0){
      parts.push(t("pilotInfo")+" "+s.days_left+" "+t("days")+". "+t("pilotThen"));
    }else if(s.effective_status==="grace"){
      parts.push(t("expGrace")+" "+s.days_left+" "+t("days"));
    }else if(s.effective_status==="expired"){
      parts.push(t("expOver")+" "+(s.publicly_visible?t("expStill"):t("expHidden")));
    }else if(s.effective_status==="suspended"){
      parts.push(t("expSuspended"));
    }
  }
  if(s&&s.payment_status){
    const ps=s.payment_status;
    parts.push(t(s.pending_payment?"reqReview":ps==="valide"?"reqValidated":"reqStatus")+(ps==="valide"||s.pending_payment?"":" "+esc(t("pay_"+ps)||ps)));
  }
  pm.hidden=parts.length===0;
  if(parts.length){pm.className="st "+(s&&s.effective_status==="active"?"ok":"ck");pm.innerHTML=parts.map(esc).join("<br>")}
  status();rows();hist();rxList();view()
}
function rxList(){
  const targets=[$("#rxl"),$("#rxl2")].filter(Boolean);
  if(!targets.length)return;
  const pending=prescriptions.filter(d=>d.status==="envoyee").length;
  lastRxPending=pending;
  const badge=$("#rxbadge");
  if(badge){badge.hidden=pending===0;badge.textContent=String(pending);
    const tab=badge.closest("a");if(tab)tab.classList.toggle("has-new",pending>0)}
  const alertBox=$("#rxdalert");
  if(alertBox){
    alertBox.hidden=pending===0;
    if(pending>0){
      $("#rxdalerttxt").textContent=(pending===1?t("rxNewAlert"):t("rxNewAlerts"))+" ("+pending+")";
      $("#rxdalertbtn").setAttribute("aria-label",t("rxAlertClick"))
    }
  }
  targets.forEach(u=>{
    u.innerHTML="";
    if(!prescriptions.length){u.innerHTML="<li class=\"card\">"+esc(t("rxEmpty"))+"</li>";return}
    prescriptions.forEach(d=>{
      const li=document.createElement("li");li.className="card"+(d.status==="envoyee"?" rx-new":"");
      // Nom de fichier et message facultatif clairement distincts (aucun séparateur improvisé).
      const title=document.createElement("div");title.className="rx-title";
      title.textContent=d.original_name||t("rxDefaultName");
      const meta=document.createElement("p");meta.className="rx-meta";
      meta.textContent=t("rx_"+d.status)||d.status;
      if(d.created_at){
        const dt=new Date(d.created_at);
        if(!isNaN(dt.getTime())){
          const when=document.createElement("p");when.className="rx-time";
          when.textContent=t("rxSentAt")+" "+dt.toLocaleString(L,{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"});
          meta.after(when)
        }
      }
      const div=document.createElement("div");div.className="ct";
      const link=document.createElement("a");link.className="b o";link.href=API_BASE+"pharmacies/me/prescriptions/"+d.id+"/file/";
      link.target="_blank";link.rel="noopener";link.textContent=t("rxView");
      div.append(link);
      if(d.status!=="traitee"){
        const label=d.status==="lue"?t("rxAlreadyRead"):t("rxMark");
        const btn=document.createElement("button");btn.type="button";btn.className="b"+(d.status==="lue"?" o":"");btn.textContent=label;
        btn.onclick=async()=>{
          if(btn.disabled)return;
          btn.disabled=true;btn.textContent=t("rxMarking");
          await safe(async()=>{
            await api("pharmacies/me/prescriptions/"+d.id+"/status/",{method:"PATCH",body:JSON.stringify({status:"lue"})});
            await loadAll()
          },"#rxl2","genericError");
          // Reste cliquable après mise à jour, avec le libellé « Déjà lue ».
          if(document.body.contains(btn)){btn.disabled=false;btn.textContent=t("rxAlreadyRead")}
        };
        div.append(btn)
      }
      li.append(title,meta);
      if(d.note){const note=document.createElement("p");note.className="rx-note";
        const lbl=document.createElement("strong");lbl.textContent=t("rxNoteLabel")+" : ";
        note.append(lbl,document.createTextNode(d.note));li.append(note)}
      li.append(div);u.append(li)
    })
  })
}
function status(){const n=items.filter(x=>x.available).length;$("#kp").innerHTML="<div><b>"+n+"</b>"+t("k1")+"</div><div><b>"+(items.length-n)+"</b>"+t("k2")+"</div><div><b>"+items.length+"</b>"+t("k3")+"</div>";
if(!items.length){$("#stt").className="stt";$("#stt").innerHTML=t("hint2");return}
const newest=Math.min(...items.map(x=>(Date.now()-new Date(x.last_confirmed_at))/864e5)),k=newest<=2?"ok":newest<=7?"ck":"no";
$("#stt").className="stt "+k;$("#stt").innerHTML="<strong>"+esc(t("vis"))+" "+esc(t("s"+k))+"</strong>";}
async function touch(){const d=await safe(()=>api("pharmacies/me/stocks/confirm-all/",{method:"POST",body:"{}"}),"#msg","genericError");if(d){$("#msg").textContent=t("done");await safe(loadAll,"#msg","loadError")}}
function rows(){
  const q=nn($("#sq").value);
  const shown=items.filter(x=>!q||nn(lineName(x)).includes(q));
  $("#sl").innerHTML=shown.map(x=>`<li class="it"><div><strong>${esc(lineName(x))}</strong></div><div class="ct"><button type="button" class="sb" data-k="${x.id}" data-v="1" aria-pressed="${x.available}">${t("av")}</button><button type="button" class="sb r" data-k="${x.id}" data-v="0" aria-pressed="${!x.available}">${t("out")}</button><label class="pl">${t("pr")}<input class="pi" type="number" min="0" inputmode="numeric" data-k="${x.id}" value="${x.price_bif||""}"></label><label class="pl">${t("dosage")}<input class="di" type="text" data-k="${x.id}" data-m="${x.medicine_id}" value="${esc(x.dosage||(medOf(x.medicine_id)||{}).dosage||"")}" placeholder="500 mg"></label><button type="button" class="sb del" data-k="${x.id}" aria-label="${esc(t("delMed"))}">×</button></div></li>`).join("");
  // Si la recherche ne correspond à aucun médicament de sa liste, proposer l'ajout.
  const add=$("#addm");
  add.hidden=!q||shown.length>0;
  if(!add.hidden&&$("#nm").value.trim()!==q){$("#nm").value=$("#sq").value.trim();$("#ae").textContent=""}
}
function hist(){const u=$("#ph");u.innerHTML="";pays.forEach(p=>{const li=document.createElement("li"),a=document.createElement("div"),b=document.createElement("p");li.className="card";a.textContent=p.method+"  "+nf(p.amount_bif)+" FBu  "+p.reference;b.className="st "+(p.status==="valide"?"ok":"ck");b.textContent=t("pay_"+p.status)||p.status;li.append(a,b);u.prepend(li)})}
function view(){const needsReg=auth&&!mePharmacy;const h=location.hash.slice(1),v=auth?(["stock","profil","abonnement","ordonnances"].includes(h)?h:"stock"):"connexion";
  $("#connexion").hidden=!!auth;$("#inscription").hidden=!needsReg;$("#app").hidden=!auth||needsReg;
  ["stock","profil","abonnement","ordonnances"].forEach(k=>$("#p-"+k).hidden=k!=v);$$(".tabs a").forEach(a=>a.setAttribute("aria-current",a.getAttribute("href")=="#"+v?"page":"false"))}
function lang(){
  document.documentElement.lang=L;
  $$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));
  $$("[data-ph]").forEach(e=>e.placeholder=t(e.dataset.ph));
  $$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));
  applyPlanPrice();status();rows();hist();view()
}
// Géolocalisation optionnelle : remplit latitude/longitude, jamais stockée ailleurs.
function fillGeo(latId,lonId,msgId){
  if(!navigator.geolocation){$(msgId).textContent=t("gpsUnavailable");return}
  navigator.geolocation.getCurrentPosition(
    pos=>{$(latId).value=pos.coords.latitude.toFixed(6);$(lonId).value=pos.coords.longitude.toFixed(6);$(msgId).textContent=t("gpsOk")},
    ()=>{$(msgId).textContent=t("gpsDenied")},
    {timeout:8000,maximumAge:600000}
  )
}
$("#rgeo").onclick=e=>busy(e.currentTarget,"processing",()=>fillGeo("#rlat","#rlon","#re"));
$("#fgeo").onclick=e=>busy(e.currentTarget,"processing",()=>fillGeo("#flat","#flon","#pm"));
$$(".lang button").forEach(b=>b.onclick=async()=>{try{await loadI18n(b.dataset.l);lang()}catch(e){console.warn(e)}});
// Connexion Google (mode redirect : le callback serveur ouvre la session).
function initGoogle(){
if(!window.GOOGLE_CLIENT_ID){$("#msg").textContent="Connexion Google non configurée (GOOGLE_CLIENT_ID manquant).";return true}
if(!window.google||!google.accounts||!google.accounts.id)return false;
google.accounts.id.initialize({client_id:window.GOOGLE_CLIENT_ID,ux_mode:"redirect",login_uri:location.origin+"/api/v1/auth/google/callback/"});
google.accounts.id.renderButton($("#gbtn"),{theme:"outline",size:"large"});
$("#gsubmit").hidden=true;
return true;
}
// GIS charge `google.accounts` de façon asynchrone : on attend qu'il soit prêt,
// même si l'événement `google-ready` a déjà été émis avant ce script.
let gisTries=0;
function waitGoogle(){
  if(initGoogle())return;
  if(++gisTries<30)setTimeout(waitGoogle,300);
  else{$("#msg").textContent="Connexion Google indisponible (script bloqué).";console.error("Google GIS indisponible : vérifier la CSP / le script accounts.google.com")}
}
if(window.google)waitGoogle();else addEventListener("google-ready",waitGoogle,{once:true});
setTimeout(waitGoogle,800);
$("#out").onclick=e=>busy(e.currentTarget,"processing",async()=>{
  try{await api("auth/logout/",{method:"POST",body:"{}"})}
  catch(err){$("#msg").textContent=errMsg(err)||t("err_network")}
  auth=0;mePharmacy=null;location.hash="connexion";view()
});
$("#cf").onclick=e=>busy(e.currentTarget,"working",touch);
$("#sq").oninput=rows;
$("#sl").onclick=async e=>{
  const b=e.target.closest("button");if(!b)return;
  if(b.classList.contains("del")){
    if(!confirm(t("confirmDel")))return;
    await busy(b,"processing",()=>safe(async()=>{
      await api("pharmacies/me/stocks/"+b.dataset.k+"/",{method:"DELETE"});
      $("#msg").textContent=t("done");await loadAll()
    },"#msg","genericError"));return
  }
  if(!b.classList.contains("sb"))return;
  await busy(b,"processing",()=>safe(async()=>{await api("pharmacies/me/stocks/"+b.dataset.k+"/",{method:"PATCH",body:JSON.stringify({available:b.dataset.v==="1"})});
    b.parentNode.querySelectorAll(".sb:not(.del)").forEach(x=>x.setAttribute("aria-pressed",x==b));$("#msg").textContent=t("done")},"#msg","genericError"))
};
$("#sl").oninput=async e=>{
  if(e.target.matches(".pi")){const v=e.target.value.trim();
    await safe(()=>api("pharmacies/me/stocks/"+e.target.dataset.k+"/",{method:"PATCH",body:JSON.stringify({price_bif:v===""?null:Number(v)})}),"#msg","genericError");return}
  if(e.target.matches(".di")){
    const v=e.target.value.trim();
    await safe(async()=>{
      await api("pharmacies/me/stocks/"+e.target.dataset.k+"/",{method:"PATCH",body:JSON.stringify({dosage:v})});
      const m=medOf(e.target.dataset.m);if(m)m.dosage=v;
      const line=items.find(x=>String(x.id)===String(e.target.dataset.k));if(line)line.dosage=v;
      rows()
    },"#msg","genericError")
  }
};
$("#addm").onsubmit=async e=>{
  e.preventDefault();
  const name=$("#nm").value.trim(),dose=$("#nd").value.trim(),price=$("#np").value.trim(),err=$("#ae");
  if(!name){err.textContent=t("regRequired");return}
  err.textContent="";
  await busy(e.target.querySelector("button[type=submit]"),"processing",()=>safe(async()=>{
    await api("pharmacies/me/stocks/",{method:"POST",body:JSON.stringify({
      new_medicine_name:name,new_dosage:dose,
      price_bif:price===""?null:Number(price),available:true,
    })});
    $("#sq").value="";$("#nm").value="";$("#nd").value="";$("#np").value="";
    $("#msg").textContent=t("done");await loadAll()
  },"#ae","genericError"))
};
$("#imp").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  $("#msg").textContent=t("processing");
  await safe(async()=>{
    const fd=new FormData();fd.append("file",f);
    const r=await fetch(API_BASE+"pharmacies/me/stocks/import/preview/",{method:"POST",body:fd,credentials:"same-origin",headers:{"X-CSRFToken":csrfToken()}});
    const d=await r.json().catch(()=>({}));
    if(!r.ok||!d.success)throw new ApiError(r.status,(d.error&&d.error.code)||null,errMsg(d)||"HTTP "+r.status,d);
    const v=d.data,ok=v.valid_rows,ko=v.errors.length;
    if(!confirm(ok+" "+t("imres")+" "+ko+"?"))return;
    const a=await api("pharmacies/me/stocks/import/apply/",{method:"POST",body:JSON.stringify({preview:v})});
    $("#msg").textContent=a.data.imported+" "+t("imres");await loadAll()
  },"#msg","genericError")
};
$("#qf").onsubmit=async e=>{e.preventDefault();
  const lat=$("#flat").value.trim(),lon=$("#flon").value.trim();
  await busy(e.target.querySelector("button[type=submit]"),"working",()=>safe(()=>api("pharmacies/me/",{method:"PATCH",body:JSON.stringify({
    name:$("#f1").value,address:$("#f2").value,quarter:$("#f9").value.trim(),
    phone:$("#f3").value,whatsapp:$("#f4").value,
    opening_hour:$("#f5").value||null,closing_hour:$("#f6").value||null,
    on_duty:$("#f7").checked,show_prices:$("#f8").checked,
    latitude:lat===""?null:Number(lat),longitude:lon===""?null:Number(lon),
  })}).then(()=>{$("#pm").textContent=t("saved")}),"#pm","genericError"))
};
$("#rf-inscription").onsubmit=async e=>{
  e.preventDefault();
  const name=$("#rn").value.trim(),err=$("#re"),btn=e.target.querySelector("button[type=submit]");
  if(!name){err.textContent=t("regRequired");return}
  err.textContent="";
  // Vérifier le justificatif AVANT de créer la pharmacie : sinon un dossier
  // orphelin bloque toute nouvelle tentative (409 "déjà rattaché").
  const f=$("#rfile").files[0];
  if(!f){err.textContent=t("regProofRequired");return}
  if(f.size>5*1024*1024||!/\.(pdf|jpe?g|png)$/i.test(f.name||"")){
    err.textContent=t("regProofHint");return
  }
  btn.disabled=true;btn.textContent=t("working")||"…";
  try{
    await api("auth/register/pharmacy/",{method:"POST",body:JSON.stringify({
      pharmacy_name:name,address:$("#ra").value.trim(),quarter:$("#rqr").value.trim(),
      phone:$("#rt").value.trim(),whatsapp:$("#rw").value.trim(),
      opening_hour:$("#ro").value||null,closing_hour:$("#rc").value||null,
      on_duty:$("#rd").checked,show_prices:$("#rp").checked,
      license_number:$("#rl").value.trim(),
      latitude:$("#rlat").value.trim()===""?null:Number($("#rlat").value.trim()),
      longitude:$("#rlon").value.trim()===""?null:Number($("#rlon").value.trim()),
    })});
    // Le backend revérifie le contenu par magic bytes (PDF/JPEG/PNG).
    const fd=new FormData();fd.append("file",f);
    const ur=await fetch(API_BASE+"auth/register/pharmacy/license/",{
      method:"POST",body:fd,credentials:"same-origin",headers:{"X-CSRFToken":csrfToken()}
    });
    const ud=await ur.json().catch(()=>({}));
    if(!ur.ok||!ud.success)throw new ApiError(ur.status,(ud.error&&ud.error.code)||null,errMsg(ud)||"HTTP "+ur.status,ud);
    try{await loadAll()}catch(loadErr){err.textContent=t("regSavedReload");return}
  }catch(ex){err.textContent=errMsg(ex)||t("genericError")}
  finally{btn.disabled=false;btn.textContent=t("regSubmit")}
};
// Suppression de la pharmacie : confirmation + motif obligatoire + case à cocher.
$("#rxdalertbtn").onclick=()=>{location.hash="ordonnances";view();scrollTo(0,0)};
// Vérification légère de nouvelles ordonnances pendant la session (60 s).
setInterval(async()=>{
  if(!auth||!mePharmacy)return;
  try{
    const d=await api("pharmacies/me/prescriptions/");
    const list=Array.isArray(d.data)?d.data:[];
    const n=list.filter(x=>x.status==="envoyee").length;
    if(n>lastRxPending){prescriptions=list;rxList();loadAll()}
    lastRxPending=n
  }catch(e){/* connexion coupée : on réessaiera au prochain tick */}
},60000);
$("#del-open").onclick=()=>{$("#delf").hidden=!$("#delf").hidden;$("#delerr").textContent=""};
$("#delf").onsubmit=async e=>{
  e.preventDefault();
  const reason=$("#delreason").value.trim(),err=$("#delerr"),btn=e.target.querySelector("button[type=submit]");
  err.textContent="";
  if(reason.length<10){err.textContent=t("delReasonShort");return}
  if(!$("#delcheck").checked){err.textContent=t("delCheckRequired");return}
  if(!confirm(t("delFinalConfirm")))return;
  await busy(btn,"processing",async()=>{
    try{
      await api("pharmacies/me/delete/",{method:"DELETE",body:JSON.stringify({confirm:true,reason})});
      auth=0;mePharmacy=null;items=[];pays=[];prescriptions=[];
      location.hash="connexion";view();
      const gm=$("#globalmsg");if(gm){gm.textContent=t("delDone");gm.hidden=false}
    }catch(ex){err.textContent=errMsg(ex)||t("genericError")}
  })
};
$("#pl").onchange=applyPlanPrice;
$("#pf").onsubmit=async e=>{
  e.preventDefault();
  const a=+$("#am").value,r=$("#rf").value.trim(),btn=e.target.querySelector("button[type=submit]");
  if(!a||!r){$("#pe").textContent=t("perr");return}
  $("#pe").textContent="";btn.disabled=true;btn.textContent=t("working")||"…";
  try{
    await api("payments/",{method:"POST",body:JSON.stringify({amount_bif:a,method:$("#mt").value,reference:r})});
    $("#rf").value="";hist();await loadAll()
  }catch(ex){$("#pe").textContent=errMsg(ex)||t("genericError")}
  finally{btn.disabled=false;btn.textContent=t("decl")}
};
addEventListener("hashchange",()=>{view();scrollTo(0,0)});
(async()=>{
try{await loadI18n("fr")}catch(e){console.warn(e)}
lang();
try{await Promise.all([loadPlans(),loadAll()]);lang()}
catch(e){
  const box=document.querySelector("#app")&&!$("#app").hidden?$("#pm"):($("#inscription").hidden?$("#msg"):$("#re"));
  if(e&&e.auth){if(box)box.textContent=t("sessionExpired")||"Session expirée, reconnectez-vous."}
  else if(box)box.textContent=errMsg(e)||t("loadError")||"Chargement impossible, rechargez la page."
}
})();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/static/sw.js").catch(e=>console.warn(e));
