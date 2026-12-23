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
    if(!d||!Array.isArray(d.data))throw new Error("Catalogue invalide");
    CATALOG=d.data;CATALOG.forEach(m=>RX[m.id]=m.prescription_only);CATALOG_READY=true;
    $("#dl").innerHTML=CATALOG.map(m=>`<option value="${esc(m.name)}">`).join("");
  }catch(e){console.warn("Catalogue indisponible:",e);$("#err").textContent=t("loadError")||"Catalogue indisponible."}
}
const mn=id=>{const m=CATALOG.find(x=>String(x.id)===String(id));return m?(m.name+(m.dosage?" "+m.dosage:"")):"Médicament "+id;};
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let mode="med",sel=[],ran="",nm="",pending=[];
const t=k=>T[k]||"",nn=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
// Échappement HTML pour toute donnée API injectée dans innerHTML (XSS stocké).
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const safeTel=s=>/^\+?[0-9 ().-]{1,25}$/.test(String(s||""))?encodeURIComponent(String(s)):"";
const km=d=>d===999||d==null?"—":new Intl.NumberFormat(L,{minimumFractionDigits:1}).format(d)+" km",pr=v=>new Intl.NumberFormat(L).format(v)+" FBu";
const fx=p=>`<p class="st ${p.f?"ok":"ck"}">${t(p.f?"ok":"ck")}</p>`;
function tags(){const u=$("#tags");u.innerHTML="";sel.forEach((name,i)=>{const li=document.createElement("li"),b=document.createElement("button");li.append(name);b.type="button";b.textContent="×";b.setAttribute("aria-label",t("rm")+" "+name);b.onclick=()=>{sel.splice(i,1);tags()};li.append(b);u.append(li)})}
function add(){const q=$("#q").value.trim(),e=$("#err");if(q.length<3){e.textContent=t("unk");return 0}e.textContent="";if(!sel.includes(q))sel.push(q);$("#q").value="";tags();return 1}
async function runSearch(){const u=$("#rl");u.innerHTML='<li class="card">…</li>';
try{
let url=API+"search/?";
if(mode=="med")url+="medicaments="+encodeURIComponent(sel.join(","));else url+="pharmacie="+encodeURIComponent(nm);
const r=await fetch(url,{credentials:"same-origin"}),d=await r.json();
if(!d.success)throw new Error("api");const data=d.data;
if(mode=="med"&&data.ambiguous&&data.ambiguous.length){$("#err").textContent=t("unk")+": "+data.ambiguous.join(", ");}
RESULTS=mode=="med"?(data.results||[]):(data.results||[]).map(p=>({id:p.id,name:p.name,address:p.address,f:true,d:null,g:false,h:[null,null],t:p.phone||"",s:{}}));
u.innerHTML=RESULTS.length?RESULTS.map((p,i)=>`<li class="card"><h3>${esc(p.name)}</h3><p>${mode=="med"?t("found")+" : "+esc(p.found)+" "+t("of")+" "+sel.length+" · ":""}${km(p.d)}</p>${fx(p)}<a class="b" href="#pharmacie-${i}">${t("see")}</a></li>`).join(""):`<li class="card">${t(mode=="med"?"none":"nn")}</li>`;
}catch(e){u.innerHTML=`<li class="card">${t("hint2")}</li>`}}
function card(i){const p=RESULTS[i];if(!p)return;const h=(p.h[0]??"")+":00 "+t("to")+" "+(p.h[1]??"")+":00";
const ls=Object.keys(p.s||{});
$("#fiche").innerHTML=`<a class="b o" href="#resultats">${t("back")}</a><h2>${esc(p.name)}</h2><p>${esc(p.address||"")}</p><p>${t("hrs")} : ${esc(h)}${p.g?" · <strong>"+t("gd")+"</strong>":""}</p>${fx(p)}<h3>${t("stock")}</h3><ul class="sl">${ls.length?ls.map(m=>{const s=p.s[m],y=s&&s[0];return`<li><span>${esc(mn(m))}${RX[m]?" <small>("+t("rx")+")</small>":""}</span><span class="${y?"ok":"no"}">${y?t("av")+(s[1]?" · "+pr(s[1]):""):t("out")}</span></li>`}).join(""):`<li>${t("stock")}</li>`}</ul><div class="act">${safeTel(p.t)?`<a class="b" href="tel:${safeTel(p.t)}"><svg class="i" aria-hidden="true"><use href="#p"/></svg>${t("call")}</a>`:""}<a class="b o" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent((p.name||"")+" Bujumbura")}" target="_blank" rel="noopener"><svg class="i" aria-hidden="true"><use href="#r"/></svg>${t("way")}</a></div><p class="hint">${t("hint2")}</p>`}
function view(top){const h=location.hash.slice(1),n=h.match(/^pharmacie-(\d+)$/);let v="accueil";if(ran&&h=="resultats")v=h;if(ran&&n&&RESULTS[+n[1]])v="fiche";
$$("main>section").forEach(s=>s.hidden=s.id!=v);if(v=="resultats")runSearch();if(v=="fiche")card(+n[1]);if(top)scrollTo(0,0)}
function setMode(){$("#lq").textContent=t(mode=="med"?"lm":"lp");$("#add").hidden=mode!="med";$("#tags").hidden=mode!="med";$$(".tabs button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.m==mode))}
const IC=["m1","m2","m3","m4","m5","m6","m7"];
function pz2(){const p=$("#mq").classList.contains("p");$("#pz").textContent=t(p?"pl":"pz");$("#pz").setAttribute("aria-pressed",p)}
function mq(){const c=t("cap").split("|"),f=a=>IC.map((k,i)=>`<div class="mi"${a?' aria-hidden="true"':""}><svg aria-hidden="true"><use href="#${k}"/></svg><span>${c[i]}</span></div>`).join("");$("#mqt").innerHTML=f(0)+f(1);$("#mq").setAttribute("aria-label",t("mql"));pz2()}
function lang(){document.documentElement.lang=L;mq();$$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));$("#dl").innerHTML=CATALOG.map(m=>`<option value="${esc(m.name)}">`).join("");setMode();tags();view()}
$$(".lang button").forEach(b=>b.onclick=async()=>{await loadI18n(b.dataset.l);lang()});
$$(".tabs button").forEach(b=>b.onclick=()=>{mode=b.dataset.m;$("#q").value="";$("#err").textContent="";setMode()});
$("#add").onclick=add;
$("#pz").onclick=()=>{$("#mq").classList.toggle("p");pz2()};
$("#f").onsubmit=e=>{e.preventDefault();if(mode=="med"){if($("#q").value.trim()&&!add())return;if(!sel.length){$("#err").textContent=t("need");return}}else nm=$("#q").value.trim();ran=mode;location.hash="resultats";view(1)};
addEventListener("hashchange",()=>view(1));
(async()=>{await loadI18n("fr");await loadCatalog();lang()})();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/static/sw.js").catch(()=>{});
