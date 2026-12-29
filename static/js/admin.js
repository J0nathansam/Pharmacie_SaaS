// Administration : validation / rejet des paiements, tarifs BIF, autorisations, ordonnances.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const request=(p,m,b)=>requestApi(p,m,b);
const post=(p,b)=>request(p,"POST",b||{});
let T={},L="fr";
const FALLBACK={
  adminConfirmPay:"Valider ce paiement et activer l'abonnement ?",
  adminPayValidated:"Paiement validé — abonnement activé.",
  adminPayRejected:"Paiement rejeté.",
  adminRejectReason:"Motif du rejet (obligatoire) :",
  adminReasonRequired:"Un motif est obligatoire.",
  adminConfirmLic:"Rejeter cette autorisation d'exercer ?",
  adminLicApproved:"Autorisation approuvée.",
  adminLicRejected:"Autorisation rejetée.",
  adminUnexpected:"Erreur inattendue",
  adminTarifsInvalid:"Liste des tarifs inattendue",
  adminTarifsMissing:"Formules mensuelle/annuelle manquantes",
  adminTarifsLoadErr:"Chargement des tarifs impossible.",
  adminTarifsPositive:"Les deux montants doivent être positifs.",
  adminTarifsSaved:"Tarifs enregistrés. Le pharmacien verra ces montants.",
};
const t=k=>T[k]||FALLBACK[k]||k;
async function loadAdminI18n(){
  try{
    const r=await fetch("/i18n/"+L+"/");
    if(!r.ok){console.warn("i18n admin HTTP "+r.status);return}
    T=await r.json();
    document.documentElement.lang=L;
    $$("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));
    $$("[data-ph]").forEach(e=>e.placeholder=t(e.dataset.ph));
  }catch(e){console.warn(e)}
}
loadAdminI18n();
$$("[data-al]").forEach(b=>b.onclick=async()=>{L=b.dataset.al;await loadAdminI18n();$$("[data-al]").forEach(x=>x.setAttribute("aria-pressed",x.dataset.al===L))});

// --- Tarifs BIF (source unique : la DB, modifiable ici par l'admin) ---
async function loadTarifs(){
  try{
    const d=await request("subscriptions/plans/","GET");
    if(!Array.isArray(d.data))throw new Error(t("adminTarifsInvalid"));
    const monthly=d.data.find(p=>p.code==="mensuel"),yearly=d.data.find(p=>p.code==="annuel");
    if(!monthly||!yearly)throw new Error(t("adminTarifsMissing"));
    $("#pm").value=monthly.price_bif;
    $("#pa").value=yearly.price_bif;
  }catch(e){
    $("#tm").textContent=errMsg(e)||t("adminTarifsLoadErr");
    $("#tm").className="st no"
  }
}
$("#tf").onsubmit=async e=>{
  e.preventDefault();
  const m=Number($("#pm").value),y=Number($("#pa").value),status=$("#tm");
  if(!(m>0&&y>0)){status.textContent=t("adminTarifsPositive");status.className="st no";return}
  status.textContent=t("processing");status.className="st ck";
  await busyBtn(e.target.querySelector("button[type=submit]"),"processing",async()=>{
    try{
      await Promise.all([
        request("subscriptions/admin/plans/mensuel/","PATCH",{price_bif:m}),
        request("subscriptions/admin/plans/annuel/","PATCH",{price_bif:y}),
      ]);
      status.textContent=t("adminTarifsSaved");status.className="st ok"
    }catch(err){status.textContent=errMsg(err)||t("adminUnexpected");status.className="st no"}
  })
};

// --- Validation / rejet des déclarations de paiement ---
function card(id){return document.querySelector('[data-payment="'+id+'"]')}
function announce(id,text,ok){
  const p=card(id).querySelector('[data-msg="'+id+'"]');
  p.textContent=text;p.className="st "+(ok?"ok":"no")
}
document.querySelectorAll(".pay-validate").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id;
  if(!confirm(t("adminConfirmPay")))return;
  announce(id,t("processing"),false);
  await busyBtn(b,"processing",async()=>{
    try{
      await post("payments/"+id+"/validate/");
      announce(id,t("adminPayValidated"),true);b.dataset.done="1";b.disabled=true;
      card(id).querySelector(".pay-reject").disabled=true
    }catch(err){announce(id,errMsg(err)||t("adminUnexpected"),false)}
  })
});
document.querySelectorAll(".pay-reject").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id;
  const reason=prompt(t("adminRejectReason"));
  if(reason===null)return;
  if(!reason.trim()){announce(id,t("adminReasonRequired"),false);return}
  announce(id,t("processing"),false);
  await busyBtn(b,"processing",async()=>{
    try{
      await post("payments/"+id+"/reject/",{reason:reason.trim()});
      announce(id,t("adminPayRejected"),true);b.dataset.done="1";b.disabled=true;
      card(id).querySelector(".pay-validate").disabled=true
    }catch(err){announce(id,errMsg(err)||t("adminUnexpected"),false)}
  })
});

// --- Autorisations d'exercer ---
function announceLicense(id,text,ok){
  const p=document.querySelector('[data-licmsg="'+id+'"]');
  if(p){p.textContent=text;p.className="st "+(ok?"ok":"no")}
}
document.querySelectorAll(".lic-approve, .lic-reject").forEach(b=>b.onclick=async()=>{
  const id=b.dataset.id,approve=b.classList.contains("lic-approve");
  if(!approve&&!confirm(t("adminConfirmLic")))return;
  announceLicense(id,t("processing"),false);
  await busyBtn(b,"processing",async()=>{
    try{
      await request("admin/licenses/"+id+"/review/","PATCH",{
        status:approve?"approuve":"rejete",
        reason:approve?"":(prompt(t("adminRejectReason"))||""),
      });
      announceLicense(id,approve?t("adminLicApproved"):t("adminLicRejected"),true);
      document.querySelectorAll('.lic-approve[data-id="'+id+'"], .lic-reject[data-id="'+id+'"]')
        .forEach(x=>{x.dataset.done="1";x.disabled=true})
    }catch(err){announceLicense(id,errMsg(err)||t("adminUnexpected"),false)}
  })
});
loadTarifs();
