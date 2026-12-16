// Parcours d'inscription pharmacie : Google verifie l'identite, le backend cree le dossier.
let T={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)return;T=await r.json();L=lang;}
const t=k=>T[k]||"";
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const API="/api/v1/";

function getCookie(name){const m=document.cookie.match(new RegExp("(?:^|; )"+name+"=([^;]*)"));return m?decodeURIComponent(m[1]):"";}
const errText=e=>typeof e==="string"?e:(e&&e.message)||"";
async function api(path,options={}){
const r=await fetch(API+path,{credentials:"same-origin",headers:{"Content-Type":"application/json","X-CSRFToken":getCookie("csrftoken")},...options});
return r.json();
}

async function onGoogle(response){
const payload={
id_token:response.credential,
pharmacy_name:$("#r-name").value.trim(),
address:$("#r-address").value.trim(),
phone:$("#r-phone").value.trim(),
license_number:$("#r-license").value.trim()
};
if(!payload.pharmacy_name){$("#r-err").textContent=t("need");return;}
const d=await api("auth/register/pharmacy/",{method:"POST",body:JSON.stringify(payload)});
if(d.success){$("#confirm").hidden=false;$("#confirm").textContent=t("regSubmitted");$("#r-err").textContent="";}
else $("#r-err").textContent=errText(d.error);
}

function initGoogle(){
if(!window.google||!google.accounts||!window.GOOGLE_CLIENT_ID){
$("#g-note").textContent="Connexion Google non configurée (GOOGLE_CLIENT_ID manquant).";return false;
}
// On garde les champs du formulaire avant la redirection Google (mode redirect).
try{sessionStorage.setItem("pharma_reg",JSON.stringify({
pharmacy_name:$("#r-name").value.trim(),address:$("#r-address").value.trim(),
phone:$("#r-phone").value.trim(),license_number:$("#r-license").value.trim()
}));}catch(e){}
google.accounts.id.initialize({
client_id:window.GOOGLE_CLIENT_ID,
ux_mode:"redirect",
login_uri:location.origin+"/api/v1/auth/register/pharmacy/callback/"
});
google.accounts.id.renderButton($("#gbtn"),{theme:"outline",size:"large"});
return true;
}
if(window.google)initGoogle();else addEventListener("google-ready",initGoogle);

function lang(){document.documentElement.lang=L;$$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));}
$$(".lang button").forEach(b=>b.onclick=async()=>{await loadI18n(b.dataset.l);lang();});
(async()=>{await loadI18n("fr");lang();})();
