// Administration : validation / rejet des déclarations de paiement.
const API="/api/v1/";
function csrfToken(){const m=document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);return m?decodeURIComponent(m[1]):""}
const msg=e=>typeof e==="string"?e:(e&&e.message)||"Erreur";
async function post(path,body){
  const r=await fetch(API+path,{method:"POST",credentials:"same-origin",headers:{
    "Content-Type":"application/json","X-CSRFToken":csrfToken()
  },body:JSON.stringify(body||{})});
  return r.json()
}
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
