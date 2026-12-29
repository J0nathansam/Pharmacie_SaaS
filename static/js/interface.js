// Traductions chargées depuis /i18n/<lang>/ (base de données des libellés, pas de texte en dur).
let T={},U={},D={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)return;const d=await r.json();T=d;U=d;D=d;L=lang;}
// Données réelles chargées depuis l'API (plus aucun tableau fictif).
let CATALOG=[], RESULTS=[], CATALOG_READY=false;
const API="/api/v1/";
const RX={}; // renseigné par le catalogue (prescription_only)
async function loadCatalog(){
  try{
    const r=await fetch(API+"catalog/medicines/");
    if(!r.ok)throw new Error("Catalogue HTTP "+r.status);
    const d=await r.json();
    if(!d||!Array.isArray(d.data))throw new Error(t("catInvalid"));
    CATALOG=d.data;CATALOG.forEach(m=>RX[m.id]=m.prescription_only);CATALOG_READY=true;
    $("#dl").innerHTML=CATALOG.map(m=>`<option value="${esc(m.name)}">`).join("");
  }catch(e){console.warn("Catalogue indisponible:",e);$("#err").textContent=t("loadError")||"Catalogue indisponible."}
}
const mn=id=>{const m=CATALOG.find(x=>String(x.id)===String(id));return m?(m.name+(m.dosage?" "+m.dosage:"")):"Médicament "+id;};
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let mode="med",sel=[],ran="",nm="",pending=[],geo=null;
// Position optionnelle : jamais conservée (ni DB ni localStorage), uniquement
// transmise en mémoire pour calculer la distance. Seul le booléen d'acceptation
// est mémorisé localement pour ne plus reparler de position une fois acceptée.
const GEO_OK_KEY="joca-geo-ok";
const geoAccepted=()=>{try{return localStorage.getItem(GEO_OK_KEY)==="1"}catch(e){return false}};
const setGeoAccepted=()=>{try{localStorage.setItem(GEO_OK_KEY,"1")}catch(e){}};
function askGeo(silent=false){
  const box=$("#geostatus"),btn=$("#geoenable");
  const show=(msg,ask)=>{if(box)box.textContent=msg;if(btn)btn.hidden=!ask};
  if(geoAccepted()&&geo){show(t("geoOk"),false);return}
  if(!navigator.geolocation){show(t("geoNo"),false);return}
  if(geoAccepted())silent=true;  // déjà autorisé : pas de message transitoire
  if(!silent)show(t("geoAsking"),false);
  navigator.geolocation.getCurrentPosition(
    pos=>{
      geo={lat:pos.coords.latitude,lon:pos.coords.longitude};
      setGeoAccepted();
      show(t("geoOk"),false);
      if(ran)runSearch();
      if(location.hash.startsWith("#pharmacie-"))card(Number(location.hash.slice("#pharmacie-".length)))
    },
    ()=>{show(t("geoDenied"),true)},
    {timeout:8000,maximumAge:600000,enableHighAccuracy:false}
  );
}
$("#geoenable").onclick=()=>askGeo(false);
const t=k=>T[k]||"",nn=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
// esc(), errMsg() et csrfToken() proviennent de api.js (chargé avant ce script).
const safeTel=s=>/^\+?[0-9 ().-]{1,25}$/.test(String(s||""))?encodeURIComponent(String(s)):"";
// Distance précise : mètres si < 1 km, sinon km. 999 = inconnue (jamais "999 km").
const dist=d=>{
  if(d===999||d==null||!Number.isFinite(d))return "—";
  if(d<1)return new Intl.NumberFormat(L,{maximumFractionDigits:0}).format(Math.round(d*1000))+" m";
  return new Intl.NumberFormat(L,{minimumFractionDigits:1,maximumFractionDigits:1}).format(d)+" km";
};
const km=dist,pr=v=>new Intl.NumberFormat(L).format(v)+" FBu";
// Horaire lisible : "08:30" -> "08h30".
const hhmm=s=>s?String(s).replace("h",":").replace(":","h"):"";
// Adresse affichée du plus large au plus précis (décroissant) :
// Bujumbura, Quartier/Commune, Avenue/Rue, N° maison/bâtiment.
const formatAddress=raw=>{
  const parts=String(raw||"").split(",").map(s=>s.trim()).filter(Boolean);
  // Si le numéro de maison/bâtiment a été saisi en tête, on le déplace en fin.
  const first=parts[0]||"";
  if(parts.length>1&&/^(?:n[°o]\s*|num[ée]ro\s*)?\d+[a-z]?(?:\s+bis)?$/i.test(first)){
    parts.push(parts.shift());
  }
  return parts.join(", ")
};
const fullAddress=p=>["Bujumbura",p.quarter,formatAddress(p.address)].filter(Boolean).join(", ");
const waLink=s=>{const d=String(s||"").replace(/[^\d]/g,"");return d.length>=8?"https://wa.me/"+d:""};
// Itinéraire Google Maps avec ligne reliant le point du patient au point de la pharmacie
// quand les deux positions sont connues ; sinon recherche par adresse complète.
const okCoord=v=>v!==null&&v!==undefined&&Number.isFinite(Number(v))&&Number(v)!==0;
const mapUrl=p=>{
  const plat=p&&p.latitude,plon=p&&p.longitude;
  if(geo&&okCoord(plat)&&okCoord(plon)){
    return "https://www.google.com/maps/dir/?api=1"
      +"&origin="+encodeURIComponent(geo.lat+","+geo.lon)
      +"&destination="+encodeURIComponent(Number(plat)+","+Number(plon))
      +"&travelmode=walking";
  }
  return "https://www.google.com/maps/search/?api=1&query="+encodeURIComponent(fullAddress(p));
};
const fx=p=>`<p class="st ${p.f?"ok":"ck"}">${t(p.f?"ok":"ck")}</p>`;
function tags(){const u=$("#tags");u.innerHTML="";sel.forEach((name,i)=>{const li=document.createElement("li"),b=document.createElement("button");li.append(name);b.type="button";b.textContent="×";b.setAttribute("aria-label",t("rm")+" "+name);b.onclick=()=>{sel.splice(i,1);tags()};li.append(b);u.append(li)})}
function add(){const q=$("#q").value.trim(),e=$("#err");if(q.length<3){e.textContent=t("unk");return 0}e.textContent="";if(!sel.includes(q))sel.push(q);$("#q").value="";tags();return 1}
async function runSearch(){const u=$("#rl");u.innerHTML='<li class="card">…</li>';
try{
let url=API+"search/?";
if(mode=="med")url+="medicaments="+encodeURIComponent(sel.join(","));else url+="pharmacie="+encodeURIComponent(nm||"");
if(geo)url+="&lat="+encodeURIComponent(geo.lat)+"&lon="+encodeURIComponent(geo.lon);
const r=await fetch(url,{credentials:"same-origin"}),d=await r.json();
if(!d.success)throw new Error("api");const data=d.data;
if(mode=="med"&&data.ambiguous&&data.ambiguous.length){$("#err").textContent=t("unk")+": "+data.ambiguous.join(", ");}
RESULTS=data.results||[];
const header=mode==="ph"?`<li class="card hint">${esc(nm?t("phFiltered"):t("phNearby"))}${geo?"<br>"+esc(t("geoOk")):""}</li>`:"";
u.innerHTML=(header+(RESULTS.length?RESULTS.map((p,i)=>`<li class="card"><h3>${esc(p.name)}</h3><p>${esc(fullAddress(p))}</p><p>${mode=="med"?t("found")+" : "+esc(p.found)+" "+t("of")+" "+sel.length+". ":""}${esc(dist(p.d))}${p.h&&p.h[0]?". "+esc(hhmm(p.h[0])+" "+t("to")+" "+hhmm(p.h[1])):""}</p>${p.g?'<p><strong>'+esc(t("gd"))+'</strong></p>':""}${fx(p)}<a class="b" href="#pharmacie-${i}">${esc(t("see"))}</a></li>`).join(""):`<li class="card">${esc(t(mode=="med"?"none":"nn"))}</li>`));
}catch(e){
  console.warn("Recherche indisponible:",e);
  u.innerHTML=`<li class="card">${esc(t("searchUnavailable")||t("hint2"))}</li>`
}}
function card(i){
  const p=RESULTS[i];if(!p)return;
  const h=(hhmm(p.h&&p.h[0])||"")+" "+t("to")+" "+(hhmm(p.h&&p.h[1])||"");
  const ls=Object.keys(p.s||{}).sort((a,b)=>mn(a).localeCompare(mn(b),L));
  const call=safeTel(p.t),wa=waLink(p.whatsapp||p.t),map=mapUrl(p);
  $("#fiche").innerHTML=`<a class="b o" href="#resultats">${esc(t("back"))}</a>`
    +`<h2>${esc(p.name)}</h2><p>${esc(fullAddress(p))}</p>`
    +`<p>${esc(t("hrs"))} : ${esc(h)}${p.d!=null&&p.d!==999?"  "+esc(dist(p.d)):""}</p>${p.g?'<p><strong>'+esc(t("gd"))+'</strong></p>':""}${fx(p)}`
    +`<h3>${esc(t("stock"))}</h3><ul class="sl">`
    + (ls.length?ls.map(m=>{const s=p.s[m],y=s&&s[0];return`<li><span>${esc(mn(m))}${RX[m]?" <small>("+esc(t("rx"))+")</small>":""}</span><span class="${y?"ok":"no"}">${y?esc(t("av"))+(s[1]?"  "+esc(pr(s[1])):""):esc(t("out"))}</span></li>`}).join(""):`<li>${esc(t("stock"))}</li>`)
    +`</ul><div class="act">`
    + (call?`<a class="b" href="tel:${call}"><svg class="i" aria-hidden="true"><use href="#p"/></svg>${esc(t("call"))}</a>`:"")
    + (wa?`<a class="b" href="${wa}" target="_blank" rel="noopener">${esc(t("whatsapp"))}</a>`:"")
    + `<a class="b o" href="${map}" target="_blank" rel="noopener"><svg class="i" aria-hidden="true"><use href="#r"/></svg>${esc(geo&&okCoord(p.latitude)&&okCoord(p.longitude)?t("wayFromMe"):t("way"))}</a>`
    +`</div>`
    +`<div class="rx-send"><button class="b o" type="button" id="rxbtn" data-pharm="${esc(p.id)}">${esc(t("sendRx"))}</button>`
    +`<p class="st" id="rxstate" role="status" hidden></p>`
    +`<form id="rxform" hidden novalidate><label for="rxfile">${esc(t("rxFile"))}</label><input id="rxfile" type="file" accept=".pdf,.jpg,.jpeg,.png">`
    +`<div id="rxpreview" class="rx-preview" hidden></div>`
    +`<label for="rxnote">${esc(t("rxNote"))}</label><input id="rxnote" data-ph="phRxNote">`
    +`<button class="b" type="submit">${esc(t("sendRxNow"))}</button></form>`
    +`<p class="err" id="rxerr" role="alert"></p><p class="st ok" id="rxok" role="status"></p></div>`
    +`<p class="hint">${esc(t("hint2"))}</p>`;
  const rxRef=(f)=>{
    const raw=p.id+":"+((f&&f.name)||"")+":"+((f&&f.size)||"");
    let h=0;for(let i=0;i<raw.length;i++)h=((h<<5)-h+raw.charCodeAt(i))>>>0;
    return "rx-"+h.toString(36);
  };
  const rxStoreKey="joca-rx-"+p.id;
  const rxLastRef=()=>{try{return localStorage.getItem(rxStoreKey)||""}catch(e){return ""}};
  const rxRemember=(ref)=>{try{localStorage.setItem(rxStoreKey,ref)}catch(e){}};
  // Affiche l'état de l'ordonnance déjà envoyée à cette pharmacie, si elle existe.
  const showRxState=async(f)=>{
    const box=$("#rxstate");if(!box)return;
    const ref=f?rxRef(f):rxLastRef();
    if(!ref){box.hidden=true;box.textContent="";return}
    try{
      const r=await fetch(API+"prescriptions/status/?pharmacy_id="+encodeURIComponent(p.id)
        +"&reference="+encodeURIComponent(ref),{credentials:"same-origin"});
      if(!r.ok)return;
      const d=await r.json();
      const st=d&&d.data&&d.data.status;
      if(st){box.textContent=t("rxState_"+st)||st;box.className="st "+(st==="lue"||st==="traitee"?"ok":"ck");box.hidden=false}
      else{box.hidden=true;box.textContent=""}
    }catch(e){/* état indisponible : on laisse le formulaire accessible */}
  };
  $("#rxbtn").onclick=()=>{$("#rxform").hidden=!$("#rxform").hidden;$("#rxerr").textContent="";$("#rxok").textContent="";if(!$("#rxform").hidden)showRxState($("#rxfile").files[0])};
  // Aperçu compact du fichier choisi ; clic -> plein écran (lightbox), sans reflow.
  let rxUrl=null;
  const closeLightbox=()=>{
    const lb=$("#rxlightbox");if(!lb)return;
    lb.hidden=true;lb.innerHTML="";
    if(rxUrl){URL.revokeObjectURL(rxUrl);rxUrl=null}
  };
  const openLightbox=(url,isPdf)=>{
    let lb=$("#rxlightbox");
    if(!lb){lb=document.createElement("div");lb.id="rxlightbox";lb.className="rx-lightbox";document.body.append(lb)}
    lb.innerHTML="";
    const close=document.createElement("button");close.type="button";close.className="b o lb-close";close.textContent=t("close");
    const body=document.createElement("div");body.className="lb-body";
    const view=document.createElement(isPdf?"iframe":"img");
    view.src=url;if(!isPdf)view.alt=t("rxFile");else view.title=t("rxFile");
    body.append(view);lb.append(close,body);lb.hidden=false;
    close.onclick=closeLightbox;
    lb.onclick=e=>{if(e.target===lb)closeLightbox()};
    document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("#rxlightbox").hidden)closeLightbox()})
  };
  $("#rxfile").onchange=()=>{
    const box=$("#rxpreview");box.innerHTML="";box.hidden=true;
    const f=$("#rxfile").files[0];if(f)rxRemember(rxRef(f));showRxState(f);if(!f)return;
    const info=document.createElement("p");info.className="rx-file-info";
    info.textContent=t("rxSelected")+" : "+f.name+"  ("+Math.max(1,Math.round(f.size/1024))+" Ko)";
    box.append(info);
    const isPdf=!/^image\/(jpeg|png)$/.test(f.type);
    if(rxUrl){URL.revokeObjectURL(rxUrl);rxUrl=null}
    rxUrl=URL.createObjectURL(f);
    const media=document.createElement(isPdf?"iframe":"img");
    media.className="rx-thumb";
    if(!isPdf)media.alt=t("rxFile");else media.title=t("rxFile");
    media.src=rxUrl;
    media.onclick=()=>openLightbox(rxUrl,isPdf);
    box.append(media);box.hidden=false
  };
  let sendingRx=false;
  $("#rxform").onsubmit=async e=>{
    e.preventDefault();
    if(sendingRx)return;  // un seul envoi, même avec 3 clics rapides
    const f=$("#rxfile").files[0],err=$("#rxerr"),okBox=$("#rxok"),submitBtn=e.target.querySelector("button[type=submit]");
    err.textContent="";okBox.textContent="";
    if(!f){err.textContent=t("rxRequired");return}
    if(f.size>5*1024*1024||!/\.(pdf|jpe?g|png)$/i.test(f.name||"")){err.textContent=t("rxRequired");return}
    sendingRx=true;submitBtn.disabled=true;submitBtn.textContent=t("sending");
    try{
      // Référence anonyme stable : évite les doubles envois à la même pharmacie.
      const fd=new FormData();
      fd.append("pharmacy_id",p.id);fd.append("file",f);
      fd.append("note",$("#rxnote").value.trim());fd.append("reference",rxRef(f));
      const r=await fetch(API+"prescriptions/",{method:"POST",body:fd,credentials:"same-origin",headers:{"X-CSRFToken":csrfToken()}});
      const d=await r.json().catch(()=>({}));
      if(!r.ok||!d.success){
        const code=d&&d.error&&d.error.code;
        err.textContent=(code==="already_sent"?t("rxAlreadySent"):null)||errMsg(d)||t("genericError");
        if(code==="already_sent")showRxState(f);
        return
      }
      closeLightbox();
      const pv=$("#rxpreview");if(pv){pv.hidden=true;pv.innerHTML=""}
      const sentAt=new Date().toLocaleString(L,{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"});
      okBox.textContent=t("rxSent")+" "+p.name+"  "+t("rxSelected")+" : "+f.name+"  "+t("rxSentAt")+" "+sentAt;
      rxRemember(rxRef(f));
      $("#rxfile").value="";$("#rxnote").value="";$("#rxform").hidden=true;
      showRxState(f);
    }catch(ex){err.textContent=errMsg(ex)||t("genericError")}
    finally{sendingRx=false;submitBtn.disabled=false;submitBtn.textContent=t("sendRxNow")}
  };
}
function view(top){const h=location.hash.slice(1),n=h.match(/^pharmacie-(\d+)$/);let v="accueil";if(ran&&h=="resultats")v=h;if(ran&&n&&RESULTS[+n[1]])v="fiche";
$$("main>section").forEach(s=>s.hidden=s.id!=v);if(v=="resultats")runSearch();if(v=="fiche")card(+n[1]);if(top)scrollTo(0,0)}
function setMode(){
  $("#lq").textContent=t(mode=="med"?"lm":"lp");
  $("#q").placeholder=mode=="med"?t("phSearch"):t("phSearchPh");
  $("#add").hidden=mode!="med";$("#tags").hidden=mode!="med";
  $$(".tabs button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.m==mode))
}
const IC=["m1","m2","m3","m4","m5","m6","m7"];
function pz2(){const p=$("#mq").classList.contains("p");$("#pz").textContent=t(p?"pl":"pz");$("#pz").setAttribute("aria-pressed",p)}
function mq(){const c=t("cap").split("|"),f=a=>IC.map((k,i)=>`<div class="mi"${a?' aria-hidden="true"':""}><svg aria-hidden="true"><use href="#${k}"/></svg><span>${c[i]}</span></div>`).join("");$("#mqt").innerHTML=f(0)+f(1);$("#mq").setAttribute("aria-label",t("mql"));pz2()}
function lang(){document.documentElement.lang=L;mq();$$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));$$("[data-ph]").forEach(e=>e.placeholder=t(e.dataset.ph));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));$("#dl").innerHTML=CATALOG.map(m=>`<option value="${esc(m.name)}">`).join("");setMode();tags();view()}
$$(".lang button").forEach(b=>b.onclick=async()=>{await loadI18n(b.dataset.l);lang()});
let phTimer=null;
// En mode Pharmacie : filtrage progressif à la saisie (nom ou distance), sans toucher au mode Médicament.
$("#q").oninput=()=>{
  if(mode!=="ph")return;
  nm=$("#q").value.trim();
  clearTimeout(phTimer);
  phTimer=setTimeout(()=>{if(ran==="ph")runSearch()},250)
};
$$(".tabs button").forEach(b=>b.onclick=()=>{
  mode=b.dataset.m;$("#q").value="";$("#err").textContent="";nm="";setMode();
  // Clic sur « Pharmacie » : afficher immédiatement les pharmacies enregistrées près du patient.
  // hashchange déclenche déjà view(1) -> une seule requête search/.
  if(mode==="ph"){ran="ph";if(location.hash==="#resultats")view(1);else location.hash="resultats"}
});
$("#add").onclick=add;
$("#pz").onclick=()=>{$("#mq").classList.toggle("p");pz2()};
$("#f").onsubmit=e=>{
  e.preventDefault();
  if(mode=="med"){if($("#q").value.trim()&&!add())return;if(!sel.length){$("#err").textContent=t("need");return}}
  else nm=$("#q").value.trim();
  const btn=e.target.querySelector("button[type=submit]");
  if(btn){btn.disabled=true;const original=btn.innerHTML;btn.textContent=t("processing")||"…";
    setTimeout(()=>{if(document.body.contains(btn)){btn.disabled=false;btn.innerHTML=original}},400)}
  ran=mode;location.hash="resultats";view(1)
};
addEventListener("hashchange",()=>view(1));
(async()=>{await loadI18n("fr");await loadCatalog();lang();askGeo()})();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/static/sw.js").catch(()=>{});
