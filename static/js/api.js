// Client API partagé : enveloppe {success,...}, CSRF et erreurs explicites.
const API_BASE="/api/v1/";
const MS_PER_DAY=864e5;
function csrfToken(){const m=document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);return m?decodeURIComponent(m[1]):""}
const flattenError=e=>{
  if(e==null)return "";
  if(typeof e==="string")return e;
  if(Array.isArray(e))return e.map(flattenError).filter(Boolean).join(" ; ");
  if(typeof e==="object")return e.message||e.detail||Object.values(e).map(flattenError).filter(Boolean).join(" ; ");
  return String(e);
};
// Codes d'erreur backend -> libellés i18n (FR/EN/RN) quand disponibles.
const _tt=k=>typeof t==="function"?t(k):"";
const errMsg=e=>{
  const body=e&&e.body?e.body:(e&&e.error?e:e);
  const code=body&&body.error&&body.error.code;
  const mapped=code?_tt("err_"+code):"";
  if(mapped)return mapped;
  const d=body&&body.error?body.error:e;
  // Coupure réseau / serveur injoignable : message explicite, jamais vide.
  const network=!e||!e.status||e.name==="TypeError"||/fetch|network|Failed to/i.test(e.message||"");
  if(network&&!flattenError(d))return _tt("err_network")||"Connexion interrompue. Vérifiez votre réseau et réessayez.";
  return flattenError(d)||(e&&e.status?(_tt("err_http")||"Erreur HTTP {n}").replace("{n}",e.status):"")||_tt("genericError")||"Une erreur est survenue."
};
// Retour visuel + protection anti-reclic pour tout bouton déclenchant une action.
async function busyBtn(btn,workingKey,fn){
  if(!btn||btn.disabled)return;
  const original=btn.textContent;
  btn.disabled=true;btn.textContent=_tt(workingKey)||"Traitement…";
  try{return await fn()}
  catch(err){throw err}
  finally{if(document.body.contains(btn)&&btn.dataset.done!=="1"){btn.disabled=false;btn.textContent=original}}
}
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
class ApiError extends Error{
  constructor(status,code,message,body){super(message);this.name="ApiError";this.status=status;this.code=code;this.body=body;this.auth=status===401}
}
async function requestApi(path,method="GET",body){
  const write=["POST","PATCH","PUT","DELETE"].includes(method.toUpperCase());
  const headers={};
  if(write){headers["Content-Type"]="application/json";headers["X-CSRFToken"]=csrfToken()}
  const r=await fetch(API_BASE+path,{credentials:"same-origin",method,headers,...(body!==undefined?{body:JSON.stringify(body)}:{})});
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw new ApiError(r.status,(d&&d.error&&d.error.code)||null,errMsg(d)||"HTTP "+r.status,d);
  if(!d||typeof d.success!=="boolean")throw new ApiError(r.status,"format","Réponse API inattendue",d);
  if(!d.success)throw new ApiError(r.status,(d.error&&d.error.code)||null,errMsg(d)||"Échec de l'opération",d);
  return d
}
