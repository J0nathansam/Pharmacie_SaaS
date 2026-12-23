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
const errMsg=e=>flattenError(e&&e.error?e.error:e)||(e&&e.status?"Erreur HTTP "+e.status:"")||"";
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
