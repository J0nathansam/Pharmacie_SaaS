// Finalisation : Google est revenu avec le credential, on envoie le dossier a l'API.
let T={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)return;T=await r.json();L=lang;}
const t=k=>T[k]||"";
const $=s=>document.querySelector(s);
function getCookie(name){const m=document.cookie.match(new RegExp("(?:^|; )"+name+"=([^;]*)"));return m?decodeURIComponent(m[1]):"";}

(async()=>{
await loadI18n("fr");
document.querySelectorAll("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));
const credential=new URLSearchParams(location.search).get("credential")||"";
let fields={};
try{fields=JSON.parse(sessionStorage.getItem("pharma_reg")||"{}");sessionStorage.removeItem("pharma_reg");}catch(e){}
if(!credential){$("#r-err").textContent=t("perr");return;}
const payload={id_token:credential,...fields};
const r=await fetch("/api/v1/auth/register/pharmacy/",{method:"POST",credentials:"same-origin",
headers:{"Content-Type":"application/json","X-CSRFToken":getCookie("csrftoken")},body:JSON.stringify(payload)});
const d=await r.json();
if(d.success){$("#confirm").hidden=false;$("#confirm").textContent=t("regSubmitted");$("#waiting").hidden=true;}
else $("#r-err").textContent=typeof d.error==="string"?d.error:(d.error&&d.error.message)||t("perr");
})();
