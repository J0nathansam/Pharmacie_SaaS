// Administration : validation / rejet des paiements et tarifs d'abonnement (BIF).
const $=s=>document.querySelector(s);
const request=(p,m,b)=>requestApi(p,m,b);
const post=(p,b)=>request(p,"POST",b||{});

// --- Tarifs BIF (source unique : la DB, modifiable ici par l'admin) ---
async function loadTarifs(){
  try{
    const d=await request("subscriptions/plans/","GET");
    if(!Array.isArray(d.data))throw new Error("Liste des tarifs inattendue");
    const monthly=d.data.find(p=>p.code==="mensuel"),yearly=d.data.find(p=>p.code==="annuel");
    if(!monthly||!yearly)throw new Error("Formules mensuelle/annuelle manquantes");
    $("#pm").value=monthly.price_bif;
    $("#pa").value=yearly.price_bif;
  }catch(e){
    $("#tm").textContent=errMsg(e)||"Chargement des tarifs impossible.";
    $("#tm").className="st no"
  }
}
$("#tf").onsubmit=async e=>{
  e.preventDefault();
  const m=Number($("#pm").value),y=Number($("#pa").value),status=$("#tm");
  if(!(m>0&&y>0)){status.textContent="Les deux montants doivent être positifs.";status.className="st no";return}
  try{
    await Promise.all([
      request("subscriptions/admin/plans/mensuel/","PATCH",{price_bif:m}),
      request("subscriptions/admin/plans/annuel/","PATCH",{price_bif:y}),
    ]);
    status.textContent="Tarifs enregistrés. Le pharmacien verra ces montants.";status.className="st ok"
  }catch(err){status.textContent=errMsg(err)||"Erreur inattendue";status.className="st no"}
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
  try{
    await post("payments/"+id+"/validate/");
    announce(id,"Paiement validé — abonnement activé.",true);b.disabled=true;
    card(id).querySelector(".pay-reject").disabled=true
  }catch(err){announce(id,errMsg(err)||"Erreur inattendue",false)}
});
document.querySelectorAll(".pay-reject").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id;
  const reason=prompt("Motif du rejet (obligatoire) :");
  if(reason===null)return;
  if(!reason.trim()){announce(id,"Un motif est obligatoire.",false);return}
  try{
    await post("payments/"+id+"/reject/",{reason:reason.trim()});
    announce(id,"Paiement rejeté.",true);b.disabled=true;
    card(id).querySelector(".pay-validate").disabled=true
  }catch(err){announce(id,errMsg(err)||"Erreur inattendue",false)}
});
// --- Autorisations d'exercer ---
function announceLicense(id,text,ok){
  const p=document.querySelector('[data-licmsg="'+id+'"]');
  if(p){p.textContent=text;p.className="st "+(ok?"ok":"no")}
}
document.querySelectorAll(".lic-approve, .lic-reject").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id,approve=b.classList.contains("lic-approve");
  if(!approve&&!confirm("Rejeter cette autorisation d'exercer ?"))return;
  try{
    await request("admin/licenses/"+id+"/review/","PATCH",{
      status:approve?"approuve":"rejete",
      reason:approve?"":(prompt("Motif du rejet :")||""),
    });
    announceLicense(id,approve?"Autorisation approuvée.":"Autorisation rejetée.",true);
    document.querySelectorAll('.lic-approve[data-id="'+id+'"], .lic-reject[data-id="'+id+'"]')
      .forEach(x=>x.disabled=true)
  }catch(err){announceLicense(id,errMsg(err)||"Erreur inattendue",false)}
});
loadTarifs();
