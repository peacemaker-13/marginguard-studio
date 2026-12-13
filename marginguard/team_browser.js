"use strict";
const q=id=>document.getElementById(id);
const lng={ru:0,en:1,el:2}, tag={ru:"ru-RU",en:"en-GB",el:"el-GR"};
let key="", current="", running=false, ui="ru", panel="work";
let reportData=null, draftData=null, history=[], feedback=null;
const fields=["orders","deliveries","invoices"];
const reportActions=["xlsx","reviewed","follow","remove"];
const statuses={unreviewed:"unreviewed",reviewed:"reviewed",follow_up:"follow"};
const status=q("status");
const isDemo=document.body.dataset.demo==="true";
try{const saved=localStorage.getItem("mg-studio-ui");if(Object.hasOwn(lng,saved)) ui=saved;}catch(_){}
const t=id=>MG_STRINGS[id]?.[lng[ui]]??MG_STRINGS.genericIssue[lng[ui]];
const text=(el,s)=>{el.textContent=s;};
function fail(code){const e=new Error(code);e.uiKey=code;return e;}
function msg(code,error=false){
  feedback=code?{code,error}:null;
  status.hidden=!feedback;
  text(status,feedback?t(feedback.code):"");
  status.classList.toggle("error",Boolean(feedback?.error));
}
function visit(name,focus=false){
  panel=name==="guide"?"guide":"work";
  for(const node of document.querySelectorAll("[data-view]"))node.hidden=node.dataset.view!==panel;
  for(const node of document.querySelectorAll("[data-page]")){
    const on=node.dataset.page===panel;
    node.classList.toggle("is-active",on);
    if(on)node.setAttribute("aria-current","page");
    else node.removeAttribute("aria-current");
  }
  text(q("crumb"),t(panel));
  if(focus){
    const h=q("page-"+panel).querySelector("h1");
    h.tabIndex=-1; h.focus({preventScroll:true});
  }
}
function fileLabels(){
  for(const id of [...fields,"scan"]){
    const label=q(id+"Name");
    text(label,q(id).files[0]?.name||t("choose"));
  }
}
function localize(){
  document.documentElement.lang=ui;
  q("language").value=ui;
  for(const el of document.querySelectorAll("[data-i]"))text(el,t(el.dataset.i));
  for(const el of document.querySelectorAll("[data-label]"))el.setAttribute("aria-label",t(el.dataset.label));
  for(const el of document.querySelectorAll("[data-placeholder]"))el.placeholder=t(el.dataset.placeholder);
  text(q("mode"),t(isDemo?"synthetic":"pilot"));
  renderAccess();
  visit(panel);
  if(feedback)msg(feedback.code,feedback.error);
  fileLabels(); drawList(); drawDraft(); drawReport();
}
function drawList(){
  const prev=q("audits").value;
  q("audits").replaceChildren();
  const placeholder=document.createElement("option");placeholder.value="";text(placeholder,t("chooseSaved"));q("audits").append(placeholder);
  for(const item of history){
    const option=document.createElement("option");option.value=item.audit_id;
    text(option,item.created_utc+" UTC · "+t(statuses[item.state]||"unreviewed")+" · "+item.audit_id.slice(0,8));
    q("audits").append(option);
  }
  q("audits").value=current||prev||"";
}
function amount(value,currency){
  if(typeof value!=="string"||!/^\d+\.\d{2}$/.test(value))return "—";
  const [whole,cents]=value.split(".");
  const fmt=new Intl.NumberFormat(tag[ui]);
  const point=fmt.formatToParts(1.1).find(x=>x.type==="decimal")?.value||".";
  return fmt.format(BigInt(whole))+point+cents+" "+currency;
}
function numeric(raw){
  if(typeof raw!=="string"||!/^\d+(?:\.\d+)?$/.test(raw))return "—";
  const [whole,fraction=""]=raw.split(".");
  const fmt=new Intl.NumberFormat(tag[ui]);
  const point=fmt.formatToParts(1.1).find(x=>x.type==="decimal")?.value||".";
  const digits=fraction.replace(/0+$/,"");
  return fmt.format(BigInt(whole))+(digits?point+digits:"");
}
function detail(item){
  const v=item.values;
  const keys=item.code==="QUANTITY_EXCESS"?["billed","verified","excess"]:
    item.code==="PRICE_INCREASE"?["agreed","billed","covered"]:[];
  if(keys.length&&v&&keys.every(k=>typeof v[k]==="string")){
    const id=item.code==="QUANTITY_EXCESS"?"detailQty":"detailPrice";
    return t(id).replace(/\{([012])\}/g,(_,i)=>numeric(v[keys[Number(i)]]));
  }
  if(item.code==="DUPLICATE_INVOICE_LINE")return t("detailDuplicate");
  return t("detailManual");
}
function drawReport(){
  const v=reportData;
  q("empty").hidden=Boolean(v); q("metrics").hidden=!v; q("resultActions").hidden=!v;
  q("findings").replaceChildren();text(q("sum"),"");text(q("count"),"");text(q("reviewState"),"");
  for(const id of reportActions)q(id).disabled=!v||running;
  if(!v)return;
  const r=v.report;
  text(q("sum"),Object.entries(r.potential_exposure_by_currency).map(([c,d])=>amount(d,c)).join("\n")||"—");
  text(q("count"),new Intl.NumberFormat(tag[ui]).format(r.issues.length));
  text(q("reviewState"),t(statuses[v.state]||"unreviewed"));
  for(const item of r.issues){
    const row=document.createElement("article");row.className="finding";
    const left=document.createElement("div"), name=document.createElement("h3");
    text(name,t(Object.hasOwn(MG_STRINGS,item.code)?item.code:"genericIssue"));
    const meta=document.createElement("p");
    text(meta,[item.supplier,item.sku,item.order_id&&t("metaOrder")+" "+item.order_id,item.invoice_id&&t("metaInvoice")+" "+item.invoice_id,item.line_id&&t("metaLine")+" "+item.line_id].filter(Boolean).join(" · "));
    const content=document.createElement("p");text(content,detail(item));left.append(name,meta,content);
    const val=document.createElement("strong");text(val,item.potential_exposure===null?"—":amount(item.potential_exposure,item.currency));
    row.append(left,val);q("findings").append(row);
  }
  if(!r.issues.length){const p=document.createElement("p");text(p,t("noneIssues"));q("findings").append(p);}
}
function drawDraft(){
  q("draft").hidden=!draftData;
  text(q("draft"),draftData?(draftData.pages||[{page:1,lines:draftData.lines}]).map(
    p=>t("page")+" "+p.page+"\n"+p.lines.map(l=>(l.review_requested?"⚑ ":"")+l.text).join("\n")).join("\n\n"):"");
}
function resetReport(){current=""; reportData=null; drawReport();}
function selected(){
  if(!current||q("audits").value!==current){resetReport();throw fail("chooseReport");}
  return current;
}
function renderAccess(){
  const active=!q("workspace").hidden;
  q("key").hidden=active;q("connect").hidden=active;q("leave").hidden=!active;
  text(q("accessTitle"),t(active?"accessActive":"access"));
  text(q("accessHelp"),t(active?"accessActiveHelp":"accessHelp"));
}
function reset(){
  key="";q("key").value="";q("workspace").hidden=true;renderAccess();
  history=[];resetReport();drawList();draftData=null;drawDraft();
  q("manual").value="";q("confirm").checked=false;q("mapped").checked=false;
  for(const id of [...fields,"scan"])q(id).value="";
  fileLabels();
}
async function request(path,options={}){
  const res=await fetch(path,{...options,cache:"no-store",headers:{...options.headers,Authorization:"Bearer "+key}});
  if(!res.ok){
    if(res.status===401)reset();
    throw fail(({401:"badKey",403:"forbidden",404:"missing",413:"large",415:"media",422:"invalid",429:"busy",503:"offlineOCR"})[res.status]||"fail");
  }
  return res;
}
function action(id,fn){
  const b=q(id);b.addEventListener("click",async()=>{
    if(running)return;
    running=true;b.disabled=true;msg("working");
    const locked=[...fields,"manual","mapped","confirm","audits","key","scan","lang"].map(k=>[q(k),q(k).disabled]);
    for(const [el] of locked)el.disabled=true;
    try{await fn();}catch(e){msg(e.uiKey||"fail",true);}
    finally{
      for(const [el,old] of locked)el.disabled=old;
      running=false;
      if(current&&q("audits").value!==current)resetReport();
      else for(const control of reportActions)q(control).disabled=!reportData;
      if(!reportActions.includes(id))b.disabled=false;
      if(feedback?.code==="working")msg(null);
    }
  });
}
async function listing(){history=await (await request("/api/audits")).json();drawList();}
async function show(id){
  if(!id)throw fail("chooseReport");
  reportData=await (await request("/api/audits/"+encodeURIComponent(id))).json();
  current=id;drawList();drawReport();
}
const encode=file=>new Promise((resolve,reject)=>{
  const r=new FileReader();r.onload=()=>resolve({name:file.name,data:r.result.split(",")[1]});
  r.onerror=()=>reject(fail("fail"));r.readAsDataURL(file);
});
async function submit(files,mode){
  const data=await (await request("/api/import",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({files,mode})})).json();
  await listing();await show(data.audit_id);msg(data.created?"saved":"repeat");
}
action("connect",async()=>{
  const candidate=q("key").value.trim();reset();key=candidate;
  try{await listing();}catch(e){reset();throw e;}
  q("workspace").hidden=false;renderAccess();q("demo").hidden=!isDemo;msg("openOk");
});
action("leave",async()=>{reset();msg("closed");});
action("audit",async()=>{
  resetReport();
  const manual=q("manual").value, hasManual=q("manualPanel").open&&Boolean(manual.trim());
  const confirmed=q("confirm").checked,mapped=q("mapped").checked;
  if(hasManual&&q("invoices").files.length)throw fail("sourceConflict");
  if(hasManual&&(!confirmed||mapped))throw fail("confirmManual");
  const snapshot=fields.map(name=>[name,name==="invoices"&&hasManual?
    new File([manual],"verified.csv",{type:"text/csv"}):q(name).files[0]]);
  if(snapshot.some(([,f])=>!f||!f.size||f.size>2*1024*1024))throw fail("needFiles");
  const files=Object.fromEntries(await Promise.all(snapshot.map(async ([name,file])=>[name,await encode(file)])));
  await submit(files,mapped?"mapped":"standard");
});
action("demo",async()=>{
  resetReport();const files={};
  for(const name of fields){
    const filename=name==="invoices"?"mapped.csv":name+".csv";
    const res=await fetch("/demo/"+filename);
    if(!res.ok)throw fail("noDemo");
    files[name]=await encode(new File([await res.blob()],filename,{type:"text/csv"}));
  }
  await submit(files,"mapped");
});
action("ocr",async()=>{
  draftData=null;drawDraft();q("confirm").checked=false;
  const file=q("scan").files[0];
  if(!file||!file.size||file.size>5*1024*1024)throw fail("oneScan");
  const mime={pdf:"application/pdf",png:"image/png",jpg:"image/jpeg",jpeg:"image/jpeg"}[file.name.split(".").pop().toLowerCase()];
  if(!mime)throw fail("scanType");
  const res=await request("/api/ocr?language="+encodeURIComponent(q("lang").value),
    {method:"POST",headers:{"Content-Type":mime},body:file});
  draftData=await res.json();drawDraft();msg("ocrOk");
});
q("audits").addEventListener("change",()=>{if(!running)resetReport();});
q("manual").addEventListener("input",()=>{q("confirm").checked=false;});
for(const id of fields)q(id).addEventListener("change",()=>{
  if(id==="invoices")q("confirm").checked=false;
  fileLabels();
});
q("scan").addEventListener("change",()=>{
  q("confirm").checked=false;draftData=null;drawDraft();fileLabels();
});
q("manualPanel").addEventListener("toggle",()=>{
  if(!q("manualPanel").open)q("confirm").checked=false;
});
action("read",async()=>{await show(q("audits").value);msg("reportOpen");});
action("xlsx",async()=>{
  const data=await (await request("/api/audits/"+selected()+"/xlsx")).blob();
  const url=URL.createObjectURL(data);const link=document.createElement("a");
  link.href=url;link.download="MarginGuard-review.xlsx";link.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
});
for(const [id,s] of [["reviewed","reviewed"],["follow","follow_up"]]) action(id,async()=>{
  const chosen=selected();
  await request("/api/audits/"+chosen+"/review",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({state:s})});
  resetReport();
  try{await listing();await show(chosen);msg("stateSaved");}
  catch(_){msg("reviewSavedRefresh",true);}
});
action("remove",async()=>{
  const id=selected();if(!confirm(t("deleteAsk")+id))return;
  await request("/api/audits/"+id,{method:"DELETE",headers:{"X-Confirm-Audit":id}});
  resetReport();await listing();msg("deleted");
});
for(const link of document.querySelectorAll("[data-page]"))link.addEventListener("click",()=>visit(link.dataset.page,true));
q("back").addEventListener("click",()=>visit("work",true));
q("language").addEventListener("change",()=>{
  ui=q("language").value;
  try{localStorage.setItem("mg-studio-ui",ui);}catch(_){}
  localize();
});
localize();
