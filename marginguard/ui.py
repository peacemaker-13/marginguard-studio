"""Private, local browser UI for the three-document audit."""
HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MarginGuard AI · Сверка закупок</title>
<style>
:root{color-scheme:light;--text:#142f2b;--acc:#155f50;--muted:#465e58}*{box-sizing:border-box}
body{margin:0;background:#f1f7f4;color:var(--text);font:16px/1.5 system-ui,sans-serif}
main{width:min(920px,94%);margin:clamp(22px,6vw,74px) auto}h1{font-size:clamp(34px,6vw,58px);letter-spacing:-.05em;line-height:1.04;margin:.25em 0}
h2{font-size:24px;margin:0 0 8px}p{margin:.5em 0 1em;color:var(--muted)}
.kicker{font-size:13px;font-weight:700;letter-spacing:.15em;text-transform:uppercase}
.panel{padding:clamp(16px,4vw,36px);background:white;border:1px solid #d5e5de;border-radius:20px;margin-top:22px}
.inputs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:10px}
label{display:block;background:#edf5f1;padding:13px;border-radius:12px;font-weight:650}
input{display:block;margin-top:8px;width:100%;font-size:14px}
button,.download{font:inherit;font-weight:700;display:inline-block;background:var(--acc);color:white;padding:11px 18px;border:0;border-radius:9px;text-decoration:none;cursor:pointer}
button:disabled{opacity:.55;cursor:progress}.secondary{background:#e5f1eb;color:var(--acc)}
.actions{display:flex;flex-wrap:wrap;gap:9px;margin:18px 0 8px}a{color:var(--acc)}[hidden]{display:none!important}
#summary{padding-left:22px}#summary li{margin:.35em 0}#status.error{color:#9c1e19}
details{margin-top:15px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style></head>
<body><main><p class="kicker">MarginGuard AI / локальный MVP</p>
<h1>Сверка закупок</h1><p>Сравните счёт с заказом и накладной. Найдите расхождения до оплаты, не смешивая валюты.</p>
<section class="panel"><h2>Загрузите документы</h2>
<p id="limits">CSV или XLSX, до 2 МиБ и 5 000 строк на файл. Только первый лист XLSX, без формул. Для проверки используйте демоданные.</p>
<form id="files" aria-describedby="limits"><div class="inputs">
<label>1. Заказ<input required type="file" name="orders" accept=".csv,.xlsx"></label>
<label>2. Накладная<input required type="file" name="deliveries" accept=".csv,.xlsx"></label>
<label>3. Счёт<input required type="file" name="invoices" accept=".csv,.xlsx"></label></div>
<div class="actions"><button id="submit" type="submit">Сверить документы</button><button class="secondary" id="demo" type="button">Запустить демо</button></div></form>
<details><summary>Скачать образцы CSV</summary><p>
<a href="/samples/orders.csv" download>Заказ</a> · <a href="/samples/deliveries.csv" download>Накладная</a> · <a href="/samples/invoices.csv" download>Счёт</a></p></details>
<p id="status" role="status" aria-live="polite"></p></section>
<section class="panel" id="result" hidden><h2>Результат сверки</h2><p id="count"></p>
<ul id="summary"></ul><p>Оценка без НДС для ручной проверки, не подтверждённая экономия.</p>
<a class="download" id="download" download>Скачать Excel</a>
<details><summary>Подробности</summary><pre id="details"></pre></details></section></main>
<script>
const form=document.getElementById('files'), statusLine=document.getElementById('status');
const demo=document.getElementById('demo'), submit=document.getElementById('submit');
const result=document.getElementById('result'), summary=document.getElementById('summary');
const keys=['orders','deliveries','invoices'];
function base64(file){return new Promise((resolve,reject)=>{
  const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);
  reader.onerror=()=>reject(new Error('Не удалось прочитать файл.'));reader.readAsDataURL(file);
});}
async function run(makePayload){
  result.hidden=true;statusLine.className='';statusLine.textContent='Сверяю документы…';demo.disabled=submit.disabled=true;
  try{
    const body=await makePayload();
    const response=await fetch('/audit/files',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const data=await response.json();
    if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Не удалось обработать файлы.');
    statusLine.textContent='Сверка завершена.';
    document.getElementById('count').textContent='Позиций для проверки: '+data.issues.length;
    summary.replaceChildren();
    for(const [currency,amount] of Object.entries(data.potential_exposure_by_currency)){
      const row=document.createElement('li');
      row.textContent=(typeof amount==='string'?amount.replace('.',','):String(amount))+' '+currency;
      summary.append(row);
    }
    document.getElementById('download').href='/reports/'+encodeURIComponent(data.audit_id);
    document.getElementById('details').textContent=JSON.stringify(data.issues,null,2);result.hidden=false;
  }catch(error){statusLine.className='error';statusLine.textContent=error.message||'Ошибка сверки.';}
  finally{demo.disabled=submit.disabled=false;}
}
form.addEventListener('submit',event=>{
  event.preventDefault();
  run(async()=>Object.fromEntries(await Promise.all(keys.map(async key=>{
    const file=form.elements[key].files[0];
    if(!file||!file.size||file.size>2*1024*1024)throw new Error('Проверьте размер всех трёх файлов: до 2 МиБ на файл.');
    return [key,{name:file.name,data:await base64(file)}];
  }))));
});
demo.addEventListener('click',()=>run(async()=>Object.fromEntries(await Promise.all(keys.map(async key=>{
  const response=await fetch('/samples/'+key+'.csv');
  if(!response.ok)throw new Error('Демо недоступно.');
  const file=await response.blob();
  return [key,{name:key+'.csv',data:await base64(file)}];
})))));
</script></body></html>"""
