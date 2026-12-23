// Traductions chargées depuis /i18n/<lang>/ (base de données des libellés, pas de texte en dur).
let T={},U={},D={},L="fr";
async function loadI18n(lang){const r=await fetch("/i18n/"+lang+"/");if(!r.ok)return;const d=await r.json();T=d;U=d;D=d;L=lang;}
// Données réelles chargées depuis l'API — plus aucun stock fictif ni date simulée.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let auth=0,mePharmacy=null,items=[],catalog=[],pays=[],preview=null,plans=[];
const t=k=>T[k]||"",nn=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim(),nf=v=>new Intl.NumberFormat(L).format(v);
const mn=id=>{const m=catalog.find(x=>String(x.id)===String(id));return m?m.name:"#"+id};
// client partagé (api.js) : vérifie r.ok, enveloppe et erreurs 401/403.
const api=(path,options={})=>requestApi(path,(options.method||"GET").toUpperCase(),
  options.body!==undefined?JSON.parse(options.body):undefined);
async function loadPlans(){const d=await api("subscriptions/plans/");if(d.success)plans=d.data||[];applyPlanPrice()}
function applyPlanPrice(){const chosen=plans.find(p=>p.code===$("#pl").value);$("#am").value=chosen?chosen.price_bif:""}
async function loadAll(){
  const [me,stock,cats,sub,pay]=await Promise.all([api("auth/me/"),api("pharmacies/me/stocks/"),api("catalog/medicines/"),api("subscriptions/me/"),api("payments/")]);
  if(!me.success){auth=0;mePharmacy=null;view();return}auth=1;const p=me.data.pharmacy||null;mePharmacy=p;
  if(!p){view();return}
  $("#pn").textContent=p.name||"";
  items=stock.data||[];catalog=cats.data||[];pays=pay.data||[];
  $("#f1").value=p.name||"";$("#f2").value=p.address||"";$("#f3").value=p.phone||"";$("#f4").value=p.whatsapp||"";
  if(p.opening_hour)$("#f5").value=p.opening_hour;$("#f6").value=p.closing_hour||"";$("#f7").checked=!!p.on_duty;$("#f8").checked=!!p.show_prices;
  const s=sub.data;
  if(s&&s.plan){
    $("#ai").innerHTML="<strong>"+esc(t("plan"))+" : "+esc(s.plan)+"</strong><br>"+esc(t("exp"))+" "+new Date(s.ends_at).toLocaleDateString(L,{dateStyle:"long"})+" ("+(Number.isFinite(s.days_left)?s.days_left:"—")+" j)";
  }else $("#ai").innerHTML="<strong>"+t("plan")+" : "+t("pilot")+"</strong>";
  // Message de suivi : échéance (grace / expiré) puis état de la demande.
  const pm=$("#pmsg");
  let parts=[];
  if(s){
    if(s.plan==="pilote"&&s.effective_status==="active"){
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
    parts.push(t(s.pending_payment?"reqReview":s.payment_status==="valide"?"reqValidated":"reqStatus")+" "+s.payment_status);
  }
  pm.hidden=parts.length===0;
  if(parts.length){pm.className="st "+(s&&s.effective_status==="active"?"ok":"ck");pm.innerHTML=parts.map(esc).join("<br>")}
  status();rows();hist();view()
}
function status(){const n=items.filter(x=>x.available).length;$("#kp").innerHTML="<div><b>"+n+"</b>"+t("k1")+"</div><div><b>"+(items.length-n)+"</b>"+t("k2")+"</div><div><b>"+items.length+"</b>"+t("k3")+"</div>";
if(!items.length){$("#stt").className="stt";$("#stt").innerHTML=t("hint2");return}
const newest=Math.min(...items.map(x=>(Date.now()-new Date(x.last_confirmed_at))/864e5)),k=newest<=2?"ok":newest<=7?"ck":"no";
$("#stt").className="stt "+k;$("#stt").innerHTML="<strong>"+t("vis")+" "+t("s"+k)+"</strong>";}
async function touch(){const d=await api("pharmacies/me/stocks/confirm-all/",{method:"POST",body:"{}"});if(d.success){$("#msg").textContent=t("done");loadAll()}}
function rows(){const q=nn($("#sq").value);$("#sl").innerHTML=items.filter(x=>!q||nn(mn(x.medicine_id)).includes(q)).map(x=>`<li class="it"><div><strong>${esc(mn(x.medicine_id))}</strong></div><div class="ct"><button type="button" class="sb" data-k="${x.id}" data-v="1" aria-pressed="${x.available}">${t("av")}</button><button type="button" class="sb r" data-k="${x.id}" data-v="0" aria-pressed="${!x.available}">${t("out")}</button><label class="pl">${t("pr")}<input class="pi" type="number" min="0" inputmode="numeric" data-k="${x.id}" value="${x.price_bif||""}"></label></div></li>`).join("")}
function hist(){const u=$("#ph");u.innerHTML="";pays.forEach(p=>{const li=document.createElement("li"),a=document.createElement("div"),b=document.createElement("p");li.className="card";a.textContent=p.method+" · "+nf(p.amount_bif)+" FBu · "+p.reference;b.className="st "+(p.status==="valide"?"ok":"ck");b.textContent=p.status;li.append(a,b);u.prepend(li)})}
function view(){const needsReg=auth&&!mePharmacy;const h=location.hash.slice(1),v=auth?(["stock","profil","abonnement"].includes(h)?h:"stock"):"connexion";
  $("#connexion").hidden=!!auth;$("#inscription").hidden=!needsReg;$("#app").hidden=!auth||needsReg;
  ["stock","profil","abonnement"].forEach(k=>$("#p-"+k).hidden=k!=v);$$(".tabs a").forEach(a=>a.setAttribute("aria-current",a.getAttribute("href")=="#"+v?"page":"false"))}
function lang(){document.documentElement.lang=L;$$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l==L));applyPlanPrice();status();rows();hist();$("#msg").textContent="";$("#pm").textContent="";view()}
$$(".lang button").forEach(b=>b.onclick=async()=>{await loadI18n(b.dataset.l);lang()});
// Connexion Google : le jeton est vérifié côté serveur, aucun mot de passe.
async function onGoogle(response){const d=await api("auth/google/",{method:"POST",body:JSON.stringify({id_token:response.credential})});if(d.success){auth=1;location.hash="stock";loadAll()}else $("#msg").textContent=t("perr")}
function initGoogle(){
if(!window.google||!google.accounts||!window.GOOGLE_CLIENT_ID){$("#msg").textContent="Connexion Google non configurée (GOOGLE_CLIENT_ID manquant).";return false}
google.accounts.id.initialize({
client_id:window.GOOGLE_CLIENT_ID,
ux_mode:"redirect",
login_uri:location.origin+"/api/v1/auth/google/callback/"
});
google.accounts.id.renderButton($("#gbtn"),{theme:"outline",size:"large"});
$("#gsubmit").hidden=true;
return true;
}
if(window.google)initGoogle();else addEventListener("google-ready",initGoogle);
$("#out").onclick=async()=>{await api("auth/logout/",{method:"POST",body:"{}"});auth=0;mePharmacy=null;location.hash="connexion";view()};
$("#cf").onclick=touch;
$("#sq").oninput=rows;
$("#sl").onclick=async e=>{const b=e.target.closest(".sb");if(!b)return;const d=await api("pharmacies/me/stocks/"+b.dataset.k+"/",{method:"PATCH",body:JSON.stringify({available:b.dataset.v==="1"})});if(d.success){b.parentNode.querySelectorAll(".sb").forEach(x=>x.setAttribute("aria-pressed",x==b));$("#msg").textContent=t("done")}};
$("#sl").oninput=async e=>{if(e.target.matches(".pi")){await api("pharmacies/me/stocks/"+e.target.dataset.k+"/",{method:"PATCH",body:JSON.stringify({price_bif:+e.target.value||null})});$("#msg").textContent=""}};
$("#imp").onchange=async e=>{const f=e.target.files[0];if(!f)return;const fd=new FormData();fd.append("file",f);const r=await fetch(API_BASE+"pharmacies/me/stocks/import/preview/",{method:"POST",body:fd,credentials:"same-origin",headers:{"X-CSRFToken":csrfToken()}});if(!r.ok){$("#msg").textContent=errMsg(await r.json().catch(()=>({})))||t("perr");return}const d=await r.json();if(!d.success){$("#msg").textContent=t("perr");return}const v=d.data;let ok=v.valid_rows,ko=v.errors.length;
const apply=confirm(ok+" "+t("imres")+" "+ko+"?");if(apply){const a=await api("pharmacies/me/stocks/import/apply/",{method:"POST",body:JSON.stringify({preview:v})});if(a.success)$("#msg").textContent=a.data.imported+" "+t("imres");loadAll()}};
$("#qf").onsubmit=async e=>{e.preventDefault();const d=await api("pharmacies/me/",{method:"PATCH",body:JSON.stringify({name:$("#f1").value,address:$("#f2").value,phone:$("#f3").value,whatsapp:$("#f4").value,opening_hour:$("#f5").value,closing_hour:$("#f6").value,on_duty:$("#f7").checked,show_prices:$("#f8").checked})});$("#pm").textContent=d.success?t("saved"):errMsg(d.error)};
$("#rf").onsubmit=async e=>{
  e.preventDefault();
  const name=$("#rn").value.trim(),err=$("#re");
  if(!name){err.textContent=t("perr");return}
  err.textContent="";
  try{
    const d=await api("auth/register/pharmacy/",{method:"POST",body:JSON.stringify({
      pharmacy_name:name,address:$("#ra").value.trim(),quarter:$("#rqr").value.trim(),
      phone:$("#rt").value.trim(),whatsapp:$("#rw").value.trim(),
      opening_hour:$("#ro").value,closing_hour:$("#rc").value,
      on_duty:$("#rd").checked,show_prices:$("#rp").checked,
      license_number:$("#rl").value.trim(),
    })});
    if(d.success)await loadAll();else err.textContent=errMsg(d.error)||t("perr")
  }catch(ex){err.textContent=errMsg(ex)||t("perr")}
};
$("#pl").onchange=applyPlanPrice;
$("#pf").onsubmit=async e=>{
  e.preventDefault();
  const a=+$("#am").value,r=$("#rf").value.trim();
  if(!a||!r){$("#pe").textContent=t("perr");return}
  $("#pe").textContent="";
  const d=await api("payments/",{method:"POST",body:JSON.stringify({amount_bif:a,method:$("#mt").value,reference:r})});
  if(d.success){$("#rf").value="";hist();loadAll()}
  else $("#pe").textContent=errMsg(d.error)||t("perr")
};
addEventListener("hashchange",()=>{view();scrollTo(0,0)});
(async()=>{
await loadI18n("fr");
lang();               // affiche les textes immediatement, avant toute API
try{await Promise.all([loadPlans(),loadAll()]);}
catch(e){ // 401 = session expirée (déjà géré dans api) ; toute autre erreur est visible.
  if(!e.auth)$("#msg").textContent=errMsg(e)||t("loadError")||"Chargement impossible, rechargez la page."
}
lang();               // re-affiche avec les donnees reelles si chargees
})();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/static/sw.js").catch(()=>{});
