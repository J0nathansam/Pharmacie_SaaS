// Traductions chargées depuis /i18n/<lang>/ (base de données des libellés, pas de texte en dur).
let T={},U={},D={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)return;const d=await r.json();T=d;U=d;D=d;L=lang;}
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const t=k=>T[k]||"",get=()=>{try{return localStorage.getItem("ck")}catch(e){return null}};
function save(v){try{localStorage.setItem("ck",v)}catch(e){}$("#cb").hidden=true}
const SECTIONS=["confidentialite","conditions","cookies","remboursement"];
function view(top){const h=location.hash.slice(1),v=SECTIONS.includes(h)?h:"confidentialite";$("#doc").innerHTML=t(v);$$(".tabs a").forEach(a=>a.setAttribute("aria-current",a.getAttribute("href")=="#"+v?"page":"false"));if(top)scrollTo(0,0)}
function lang(){document.documentElement.lang=L;$$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));$("#fb").textContent=t("fb");$("#fb").hidden=!t("fb");$("#up").textContent=t("up")+" "+new Date().toLocaleDateString(L,{dateStyle:"long"});$("#cb").setAttribute("aria-label",t("mg"));view()}
$$(".lang button").forEach(b=>b.onclick=async()=>{await loadI18n(b.dataset.l);lang()});
$("#mg").onclick=()=>{$("#cb").hidden=false};
$("#ok").onclick=()=>save("yes");
$("#no").onclick=()=>save("no");
addEventListener("hashchange",()=>view(1));
(async()=>{await loadI18n("fr");lang()})();
$("#cb").hidden=!!get();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/static/sw.js").catch(()=>{});
