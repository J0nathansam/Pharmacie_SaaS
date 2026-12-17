// Client API partagé : enveloppe {success,...}, CSRF et erreurs explicites.
const API_BASE="/api/v1/";
const MS_PER_DAY=864e5;
function csrfToken(){const m=document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);return m?decodeURIComponent(m[1]):""}
const errMsg=e=>typeof e==="string"?e:(e&&e.message)||"";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function requestApi(path,method="GET",body){
  const write=["POST","PATCH","PUT","DELETE"].includes(method.toUpperCase());
  const headers={};
  if(write){headers["Content-Type"]="application/json";headers["X-CSRFToken"]=csrfToken()}
  const r=await fetch(API_BASE+path,{credentials:"same-origin",method,headers,...(body!==undefined?{body:JSON.stringify(body)}:{})});
  if(r.status===401||r.status===403){const d=await r.json().catch(()=>({}));throw Object.assign(new Error(errMsg(d&&d.error)||"Session expirée"),{auth:true,status:r.status})}
  if(!r.ok)throw new Error("HTTP "+r.status);
  const d=await r.json();
  if(!d||typeof d.success!=="boolean")throw new Error("Réponse API inattendue");
  return d
}
