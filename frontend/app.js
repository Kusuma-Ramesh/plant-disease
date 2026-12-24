const $=id=>document.getElementById(id),nice=s=>s.replace(/_+/g," "),pct=v=>(v*100).toFixed(1)+"%";
const el=(tag,text="")=>{const e=document.createElement(tag);e.textContent=text;return e};
const api=async(url,opt)=>{const r=await fetch(url,opt),d=await r.json();if(!r.ok)throw Error(d.detail);return d};
let last,stream;
const predict=f=>{const body=new FormData();body.append("file",f);return api("/api/predict",{method:"POST",body})};
const ring=(e,v)=>{e.style.setProperty("--p",v*100);e.firstElementChild.textContent=Math.round(v*100)+"%"};
const bar=(name,v,text)=>{const p=el("p",`${name}: ${text}`),b=el("progress");b.value=v;p.append(b);return p};
const count=list=>list.reduce((m,x)=>(m[x]=(m[x]||0)+1,m),{});
const bars=(box,list)=>$(box).replaceChildren(...Object.entries(count(list)).sort((a,b)=>b[1]-a[1]).map(([k,n])=>bar(nice(k),n/list.length,n)));
async function scan(file){
 if(!file)return;$("result").hidden=true;$("status").textContent="Analysing…";document.body.classList.add("busy");
 try{
  last=await predict(file);
  $("orig").src=last.original;$("heat").src=last.heatmap;$("label").textContent=nice(last.label);
  $("sev").textContent="Severity: "+last.severity;$("sev").className="pill "+last.severity;
  $("meta").textContent=last.latency_ms+" ms";ring($("gauge"),last.confidence);
  $("warn").textContent=[...last.quality,...(last.uncertain?["Low confidence, retake the photo"]:[])].join(". ");
  $("top").replaceChildren(...last.top.map(t=>bar(nice(t.label),t.confidence,pct(t.confidence))));
  for(const k of ["symptoms","treatment","prevention"])$(k).textContent=last[k];
  $("result").hidden=false;$("status").textContent="";
 }catch(e){$("status").textContent=e.message}finally{document.body.classList.remove("busy")}
}
$("mix").oninput=e=>$("heat").style.clipPath=`inset(0 ${100-e.target.value}% 0 0)`;
$("speak").onclick=()=>{speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(`${nice(last.label)}. ${last.treatment}`))};
$("print").onclick=()=>print();
$("batch").onchange=async e=>{
 const files=[...e.target.files].slice(0,50),done=[];e.target.value="";$("batchrows").replaceChildren();
 for(const [i,f] of files.entries()){$("progress").textContent=`Scanning ${i+1} of ${files.length}…`;
  try{const r=await predict(f);done.push(r);const tr=el("tr");tr.append(...[f.name,nice(r.label),pct(r.confidence),r.severity].map(v=>el("td",v)));$("batchrows").append(tr)}
  catch(err){$("progress").textContent=err.message;return}}
 if(!done.length)return;$("progress").textContent=`${done.length} photos scanned.`;
 ring($("score"),done.filter(r=>r.severity==="None").length/done.length);bars("bars",done.map(r=>r.label));
 $("fieldout").hidden=$("fieldtable").hidden=false};
$("locate").onclick=()=>{$("riskmsg").textContent="Getting forecast…";
 navigator.geolocation.getCurrentPosition(async({coords:c})=>{try{
  const d=(await api(`https://api.open-meteo.com/v1/forecast?latitude=${c.latitude.toFixed(2)}&longitude=${c.longitude.toFixed(2)}&daily=temperature_2m_mean,relative_humidity_2m_mean,precipitation_sum&timezone=auto`)).daily;
  $("days").replaceChildren(...d.time.map((day,i)=>{const t=d.temperature_2m_mean[i],h=d.relative_humidity_2m_mean[i],rain=d.precipitation_sum[i];
   const late=h>=80&&t>=10&&t<=24,early=h>=70&&t>24&&t<=30,level=late?"High":early||rain>5?"Medium":"Low";
   const card=el("div",day);card.className="card";const tag=el("span",level);tag.className="pill "+level;
   card.append(el("b",Math.round(t)+"°C"),el("small",`${h}% humidity, ${rain} mm rain `),tag);return card}));
  $("riskmsg").textContent="Weather data: Open-Meteo.com"}catch{$("riskmsg").textContent="Could not load the forecast."}},
  ()=>$("riskmsg").textContent="Location permission is needed.")};
$("file").onchange=e=>{scan(e.target.files[0]);e.target.value=""};
$("drop").ondragover=e=>e.preventDefault();
$("drop").ondrop=e=>{e.preventDefault();scan(e.dataTransfer.files[0])};
function stopCam(){stream?.getTracks().forEach(t=>t.stop());stream=null;$("video").hidden=$("shot").hidden=true}
$("cam").onclick=async()=>{if(stream)return stopCam();
 try{stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"}});$("video").srcObject=stream;$("video").hidden=$("shot").hidden=false}
 catch{$("status").textContent="Camera unavailable or permission denied."}};
$("shot").onclick=()=>{const v=$("video"),c=el("canvas");c.width=v.videoWidth;c.height=v.videoHeight;c.getContext("2d").drawImage(v,0,0);
 c.toBlob(b=>{stopCam();scan(new File([b],"camera.jpg"))},"image/jpeg")};
async function loadHistory(){
 const {items,stats}=await api("/api/history");
 $("stats").replaceChildren(...[["Total scans",stats.total],["Diseased",stats.diseased],["Avg confidence",pct(stats.avg)]].map(([k,v])=>{const d=el("div",k);d.className="card";d.append(el("b",v));return d}));
 bars("dist",items.map(r=>r.label));
 $("rows").replaceChildren(...items.map(r=>{const tr=el("tr");tr.append(...[r.ts,r.file,nice(r.label),pct(r.confidence),r.severity].map(v=>el("td",v)));return tr}));
}
$("clear").onclick=async()=>{if(confirm("Delete all scan history?")){await api("/api/history",{method:"DELETE"});loadHistory()}};
async function route(){
 const page=["scan","field","library","risk","history","model"].includes(location.hash.slice(1))?location.hash.slice(1):"home";
 document.querySelectorAll("section").forEach(s=>s.hidden=s.id!==page);
 document.querySelectorAll("nav a").forEach(a=>a.classList.toggle("on",a.hash==="#"+page));
 if(page!=="scan")stopCam();
 if(page==="history")loadHistory();
 if(page==="home"){const {items,stats}=await api("/api/history");
  $("kpis").replaceChildren(...[["Leaves analysed",stats.total],["Diseases flagged",stats.diseased],["Average confidence",pct(stats.avg)],["Conditions covered",15]].map(([k,v])=>{const d=el("div",k);d.className="card";d.append(el("b",v));return d}));
  $("recent").replaceChildren(...(items.length?items.slice(0,5).map(r=>{const tr=el("tr");tr.append(el("td",nice(r.label)),el("td",pct(r.confidence)),el("td",r.severity));return tr}):[el("tr","No scans yet.")]))}
 if(page==="model"){const m=await api("/api/metrics");$("report").textContent=m.report||"Add report.txt to models/.";$("matrix").hidden=!m.matrix;if(m.matrix)$("matrix").src=m.matrix}
}
onhashchange=route;route();
api("/api/health").then(h=>{$("health").textContent=h.model_loaded?`Model ready · ${h.classes} classes`:"Model not loaded";$("health").classList.toggle("bad",!h.model_loaded);$("alert").hidden=h.model_loaded;$("alert").textContent="Model not loaded. "+h.error+". Fix this, then restart the server."});
api("/api/samples").then(list=>$("samples").replaceChildren(...list.map(n=>{const b=el("button"),i=el("img");i.src="/samples/"+n;i.alt=b.title=nice(n.slice(0,-4));b.append(i);
 b.onclick=async()=>scan(new File([await (await fetch(i.src)).blob()],n));return b})));

function openDetail(d){
 const img=el("img");img.src=`/library/${d.name}.jpg`;img.alt=nice(d.name);
 $("dbody").replaceChildren(img,el("h2",nice(d.name)),el("p","Severity: "+d.severity),...["symptoms","treatment","prevention"].flatMap(k=>[el("h3",k[0].toUpperCase()+k.slice(1)),el("p",d[k])]));
 $("detail").showModal()}
api("/api/library").then(list=>{
 const cards=list.map(d=>{const b=el("button"),i=el("img"),t=el("span",d.severity);i.src=`/library/${d.name}.jpg`;i.alt="";t.className="pill "+d.severity;b.append(i,el("strong",nice(d.name)),t);b.onclick=()=>openDetail(d);b.dataset.q=nice(d.name).toLowerCase();return b});
 $("cards").replaceChildren(...cards);
 $("find").oninput=e=>cards.forEach(c=>c.hidden=!c.dataset.q.includes(e.target.value.toLowerCase()))});
