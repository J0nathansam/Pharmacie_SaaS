// Administration : validation / rejet des paiements et tarifs d'abonnement (BIF).
const API="/api/v1/";
function csrfToken(){const m=document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);return m?decodeURIComponent(m[1]):""}
const msg=e=>typeof e==="string"?e:(e&&e.message)||"Erreur";
async function request(path,method,body){
  const r=await fetch(API+path,{method,credentials:"same-origin",headers:{
    "Content-Type":"application/json","X-CSRFToken":csrfToken()
  },...(body?{body:JSON.stringify(body)}:{})});
  return r.json()
}
const post=(p,b)=>request(p,"POST",b);
const $=s=>document.querySelector(s);

// --- Tarifs BIF (source unique : la DB, modifiable ici par l'admin) ---
async function loadTarifs(){
  const d=await request("subscriptions/plans/","GET");
  if(!d.success)return;
  const monthly=d.data.find(p=>p.code==="mensuel"),yearly=d.data.find(p=>p.code==="annuel");
  if(monthly)$("#pm").value=monthly.price_bif;
  if(yearly)$("#pa").value=yearly.price_bif;
}
$("#tf").onsubmit=async e=>{
  e.preventDefault();
  const m=Number($("#pm").value),y=Number($("#pa").value),status=$("#tm");
  if(!(m>0&&y>0)){status.textContent="Les deux montants doivent être positifs.";status.className="st no";return}
  const results=await Promise.all([
    request("subscriptions/admin/plans/mensuel/","PATCH",{price_bif:m}),
    request("subscriptions/admin/plans/annuel/","PATCH",{price_bif:y}),
  ]);
  if(results.every(r=>r.success)){
    status.textContent="Tarifs enregistrés. Le pharmacien verra ces montants.";status.className="st ok"
  }else status.textContent=results.map(r=>msg(r.error)).join(" | ")||"Erreur",status.className="st no"
};

// --- Validation / rejet des déclarations de paiement ---
function card(id){return document.querySelector('[data-payment="'+id+'"]')}
function announce(id,text,ok){
  const p=card(id).querySelector('[data-msg="'+id+'"]');
  p.textContent=text;p.className="st "+(ok?"ok":"no")
}
document.querySelectorAll(".pay-validate").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id;
  if(!confirm("Valider ce paiement et activer l'abonnement ?"))return;
  const d=await post("payments/"+id+"/validate/",{});
  if(d.success){announce(id,"Paiement validé — abonnement activé.",true);b.disabled=true;
    card(id).querySelector(".pay-reject").disabled=true}
  else announce(id,msg(d.error),false)
});
document.querySelectorAll(".pay-reject").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id;
  const reason=prompt("Motif du rejet (obligatoire) :");
  if(reason===null)return;
  if(!reason.trim()){announce(id,"Un motif est obligatoire.",false);return}
  const d=await post("payments/"+id+"/reject/",{reason:reason.trim()});
  if(d.success){announce(id,"Paiement rejeté.",true);b.disabled=true;
    card(id).querySelector(".pay-validate").disabled=true}
  else announce(id,msg(d.error),false)
});
loadTarifs();
