/* AllGov: voice input on every page, search + answer engine on the home page */
(()=>{
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const low=s=>String(s).toLowerCase();
const ROOT=document.body.dataset.root||'./';
const q=$('#q'), form=$('#sform'), mic=$('#mic'), vstat=$('#vstat'), qx=$('#qx');
const isHome=!!$('#list');

/* ---------- voice ---------- */
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
let rec=null, listening=false;
if(SR&&mic){
  mic.hidden=false;
  mic.addEventListener('click',()=>{
    if(listening){rec.stop();return}
    rec=new SR();rec.lang='th-TH';rec.interimResults=true;rec.maxAlternatives=1;
    let finalText='';
    rec.onstart=()=>{listening=true;mic.setAttribute('aria-pressed','true');mic.setAttribute('aria-label','หยุดฟัง');vstat.textContent='กำลังฟัง พูดเรื่องที่อยากทำได้เลย'};
    rec.onresult=ev=>{
      let t='';for(const r of ev.results){t+=r[0].transcript;if(r.isFinal)finalText=t}
      q.value=t;if(qx)qx.hidden=!t;
    };
    rec.onerror=ev=>{
      const m={'not-allowed':'เบราว์เซอร์ยังไม่อนุญาตให้ใช้ไมค์ เปิดสิทธิ์ไมค์ในการตั้งค่าเบราว์เซอร์แล้วลองอีกครั้ง',
        'service-not-allowed':'เบราว์เซอร์ยังไม่อนุญาตให้ใช้ไมค์ เปิดสิทธิ์ไมค์ในการตั้งค่าเบราว์เซอร์แล้วลองอีกครั้ง',
        'no-speech':'ไม่ได้ยินเสียง กดไมค์แล้วพูดอีกครั้ง','audio-capture':'ไม่พบไมโครโฟนในเครื่องนี้ ลองพิมพ์คำถามแทน',
        'network':'ระบบรู้จำเสียงต้องใช้อินเทอร์เน็ต ลองพิมพ์คำถามแทน','language-not-supported':'เบราว์เซอร์นี้ยังไม่รองรับการพูดภาษาไทย ลองพิมพ์คำถามแทน'};
      vstat.textContent=m[ev.error]||'ฟังเสียงไม่สำเร็จ ลองอีกครั้งหรือพิมพ์คำถามแทน';finalText='';
    };
    rec.onend=()=>{
      listening=false;mic.setAttribute('aria-pressed','false');mic.setAttribute('aria-label','พูดคำถาม');
      const t=(finalText||q.value).trim();
      if(!t)return;
      vstat.textContent='ได้ยินว่า “'+t+'”';
      if(isHome){q.value=t;q.dispatchEvent(new Event('input'))}else form.requestSubmit?form.requestSubmit():form.submit();
    };
    try{rec.start()}catch(err){vstat.textContent='ฟังเสียงไม่สำเร็จ ลองอีกครั้งหรือพิมพ์คำถามแทน'}
  });
}
if(q&&qx){
  q.addEventListener('input',()=>{qx.hidden=!q.value});
  if(!isHome)qx.addEventListener('click',()=>{q.value='';qx.hidden=true;q.focus()});
}
document.addEventListener('keydown',ev=>{if(ev.key==='/'&&q&&!/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)){ev.preventDefault();q.focus()}});
if(!isHome)return;

/* ---------- home ---------- */
const D=JSON.parse($('#data').textContent);
const NEEDS=D.needs, APPS=D.apps, INTENTS=D.intents;
const NL=Object.fromEntries(NEEDS.map(n=>[n.k,n]));
const NORDER=Object.fromEntries(NEEDS.map((n,i)=>[n.k,i]));
const BY=Object.fromEntries(APPS.map(a=>[a.i,a]));
const ST={A:'พบช่องทางทางการ',C:'ยุติบริการ',H:'หลักฐานย้อนหลัง',M:'ประกาศย้ายระบบ'};
const CH={tangrath:'ทำผ่านแอปทางรัฐ',bizportal:'ยื่นผ่าน Biz Portal',nsw:'ผ่านระบบ NSW',agency:'เว็บไซต์ระบบงาน'};
const th=(a,b)=>a.localeCompare(b,'th');
const mq=matchMedia('(max-width:899px)');
const EXT='<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>';
const ext=(u,t,c)=>`<a${c?` class="${c}"`:''} href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(t)}${EXT}</a>`;
const isApp=a=>!!(a.a||a.p);
const kind=a=>isApp(a)?'แอปมือถือ':'เว็บไซต์';
for(const a of APPS)a.h={n:low(a.n),y:low(a.y),x:low(a.x),d:low(a.d),g:low(a.g+' '+a.o),kw:low(NL[a.k].kw)};
const AGS=[...new Set(APPS.map(a=>a.g))].sort(th);

const S={q:'',need:'',pf:'',ag:'',sort:'need'};
let sel=null, esShown=20, ES=null, esLoading=null;

/* normalise a question: drop polite words and question tails so "ไฟดับต้องแจ้งที่ไหนครับ" reads as "ไฟดับแจ้ง" */
const FILL=/((?:นะคะ|นะครับ|ครับ|ค่ะ|คะ|จ้า|จ้ะ|หน่อย|ได้ไหม|ได้มั้ย|ไหม|มั้ย|บ้าง)(?![\u0E00-\u0E7F])|ยังไง|อย่างไร|ที่ไหน|ตรงไหน|ใช้แอปไหน|ใช้แอพไหน|แอปไหน|แอพไหน|ต้องการ|ต้องทำ|ต้อง|อยากจะ|อยาก|กรุณา|ขอถาม|สอบถาม|เรื่อง)/g;
const clean=s=>low(s).replace(FILL,' ');
const toks=()=>clean(S.q).trim().split(/\s+/).filter(Boolean);
const VERB=/^(อยาก|ต้องการ|ตรวจสอบ|ตรวจ|เช็ก|เช็ค|ดู|ขอ|หา|จ่าย|ชำระ|ทำ|สมัคร|ต่อ|จอง|แจ้ง)+/;

function one(a,k){
  let s=0;const h=a.h;
  if(h.n===k)s=30;else if(h.n.startsWith(k))s=20;else if(h.n.includes(k))s=14;
  if(h.y.includes(k))s=Math.max(s,16);
  if(h.d.includes(k))s=Math.max(s,9);
  if(h.g.includes(k))s=Math.max(s,7);
  if(h.x.includes(k))s=Math.max(s,6);
  if(h.kw.includes(k))s=Math.max(s,4);
  if(!s&&k.length>=4){
    const w=h.kw.split(' ').filter(x=>x.length>=3&&k.includes(x));
    if(w.length)s=2+Math.min(w.length,2);
    else if(h.y.split(' ').some(x=>x.length>=3&&k.includes(x)))s=3;
    else if(h.d.split(' ').some(x=>x.length>=4&&k.includes(x)))s=2;
  }
  return s;
}
function score(a,tk){
  if(!tk.length)return 1;
  let t=0;
  for(const k0 of tk){
    let s=one(a,k0);
    const k1=k0.replace(VERB,'');
    if(k1!==k0&&k1.length>=2)s=Math.max(s,one(a,k1)*.9);
    if(!s)return 0;
    t+=s;
  }
  return t;
}
function intentFor(text){
  const qn=clean(text).replace(/\s+/g,'');
  if(qn.length<2)return null;
  let best=null,bs=0;
  for(const it of INTENTS){
    let s=0;
    for(const k of it.kw){
      const kn=low(k).replace(/\s+/g,'');
      if(qn.includes(kn))s+=kn.length;
      else if(qn.length>=3&&kn.includes(qn))s+=qn.length*.8;
    }
    if(s>bs){bs=s;best=it}
  }
  return bs>=3?best:null;
}

function base(skip,intent){
  const tk=toks();
  const boost=intent?Object.fromEntries(intent.apps.map((s,i)=>[s,200-i])):{};
  return APPS.map(a=>{let s=score(a,tk);if(boost[a.i])s=boost[a.i]*1000+s;return [a,s]}).filter(([a,s])=>s>0
    &&(skip==='pf'||!S.pf||(S.pf==='app'?isApp(a):!isApp(a)))
    &&(skip==='ag'||!S.ag||a.g===S.ag)
    &&(skip==='need'||!S.need||a.k===S.need));
}

function logo(a,size=40){
  if(a.c)return `<img class="logo" src="${ROOT}${esc(a.c)}" alt="" width="${size}" height="${size}" loading="lazy" decoding="async">`;
  const ch=(a.n.match(/[ก-ฮA-Za-z0-9]/)||[a.n[0]])[0];
  return `<span class="mono" aria-hidden="true">${esc(ch.toUpperCase())}</span>`;
}
function hl(name){
  const tk=toks().filter(k=>k.length>1);
  for(const k of tk){
    const i=low(name).indexOf(k);
    if(i>=0)return esc(name.slice(0,i))+'<mark>'+esc(name.slice(i,i+k.length))+'</mark>'+esc(name.slice(i+k.length));
  }
  return esc(name);
}
function row(a){
  return `<a class="row" href="${ROOT}s/${a.i}/" data-id="${a.i}"${a.i===sel?' aria-current="true"':''}>${logo(a)}<span><b>${hl(a.n)}</b><span class="d">${esc(a.d)}</span></span><span class="sd"><span class="a">${esc(a.g)}</span><span class="p">${kind(a)}${a.s!=='A'?' ('+ST[a.s]+')':''}</span></span></a>`;
}
function btns(a){
  const b=[];
  if(a.a)b.push(ext(a.a,'เปิดใน App Store','btn pri'));
  if(a.p)b.push(ext(a.p,'เปิดใน Google Play','btn '+(a.a?'sec':'pri')));
  if(a.w)b.push(ext(a.w,'ไปที่เว็บไซต์','btn pri'));
  return b.join('');
}

/* ---------- answer box ---------- */
function answer(intent,res){
  const box=$('#answer');
  if(!S.q.trim()){box.innerHTML='';return}
  if(intent){
    const recs=intent.apps.map(s=>BY[s]).filter(Boolean);
    box.innerHTML=`<div class="answer" role="region" aria-label="คำแนะนำ"><p class="lb">แนะนำสำหรับคำถามนี้</p><h2>${esc(intent.q)}</h2><p>${esc(intent.a)}</p><div class="recs">${recs.map(a=>`<div class="rec">${logo(a)}<div><b><a href="${ROOT}s/${a.i}/">${esc(a.n)}</a></b><span>${esc(a.o)}</span></div><div class="acts">${btns(a)}</div></div>`).join('')}</div></div>`;
    return;
  }
  if(!res.length){
    const recs=['tang-rath','info-go-th','complaint-center-1111'].map(s=>BY[s]).filter(Boolean);
    box.innerHTML=`<div class="answer" role="region" aria-label="คำแนะนำ"><p class="lb">ยังไม่พบแอปที่ตรงกับคำนี้</p><h2>ลองเริ่มจากช่องทางกลางของรัฐ</h2><p>ทางรัฐรวมบริการของหลายหน่วยงานไว้ในแอปเดียว ถ้าไม่แน่ใจว่าต้องติดต่อที่ไหน ค้นคู่มือได้ที่ info.go.th หรือส่งเรื่องถึงศูนย์ 1111</p><div class="recs">${recs.map(a=>`<div class="rec">${logo(a)}<div><b><a href="${ROOT}s/${a.i}/">${esc(a.n)}</a></b><span>${esc(a.d)}</span></div><div class="acts">${btns(a)}</div></div>`).join('')}</div></div>`;
    return;
  }
  box.innerHTML='';
}

/* ---------- filters + list ---------- */
function renderFilters(){
  const it=intentFor(S.q);
  const cnt={};for(const [a] of base('need',it))cnt[a.k]=(cnt[a.k]||0)+1;
  const tot=Object.values(cnt).reduce((x,y)=>x+y,0);
  for(const el of document.querySelectorAll('#needs a,#chips a')){
    const k=el.dataset.need, c=k?cnt[k]||0:tot;
    el.querySelector('.c').textContent=c;
    k===S.need?el.setAttribute('aria-current','true'):el.removeAttribute('aria-current');
    el.classList.toggle('off',!c&&k!==S.need);
  }
  const ac={};for(const [a] of base('ag',it))ac[a.g]=(ac[a.g]||0)+1;
  const opts=`<option value="">ทุกหน่วยงาน</option>`+AGS.filter(g=>ac[g]||g===S.ag).map(g=>`<option value="${esc(g)}"${g===S.ag?' selected':''}>${esc(g)} (${ac[g]||0})</option>`).join('');
  $('#ag').innerHTML=opts;$('#ag2').innerHTML=opts;
  for(const b of document.querySelectorAll('#seg button'))b.setAttribute('aria-pressed',b.dataset.pf===S.pf);
  $('#pf2').value=S.pf;
  qx.hidden=!S.q;
  $('#clear').hidden=!(S.q||S.need||S.pf||S.ag);
}

function render(){
  renderFilters();
  const intent=intentFor(S.q);
  const res=base(null,intent);
  const tk=toks();
  answer(intent,res);
  const filtered=S.need||S.pf||S.ag;
  $('#rtitle').innerHTML=res.length?`${res.length} แอปและเว็บไซต์${S.q?` <small>ที่ตรงกับ “${esc(S.q.trim())}”</small>`:filtered?'':' <small>ทั้งหมด</small>'}`:'ไม่พบแอปหรือเว็บไซต์';
  if(!res.length){
    $('#list').innerHTML=`<div class="empty"><h3>${S.q?`ไม่พบแอปที่ตรงกับ “${esc(S.q.trim())}”`:'ไม่พบแอปตามตัวกรองนี้'}</h3><p>ลองใช้คำที่สั้นลง เช่น ภาษี หรือ ใบขับขี่ หรือดูงานบริการรัฐด้านล่าง</p><div class="acts"><button type="button" class="btn-t" data-clear>ล้างตัวกรองทั้งหมด</button></div></div>`;
    return res;
  }
  let html='';
  if((tk.length||intent)&&S.sort==='need'){
    res.sort((x,y)=>y[1]-x[1]||NORDER[x[0].k]-NORDER[y[0].k]||th(x[0].n,y[0].n));
    html=res.map(([a])=>row(a)).join('');
  }else if(S.sort==='name'){
    res.sort((x,y)=>th(x[0].n,y[0].n));html=res.map(([a])=>row(a)).join('');
  }else{
    const key=S.sort==='ag'?a=>a.g:a=>a.k;
    const g=new Map();
    for(const [a] of res){const k=key(a);if(!g.has(k))g.set(k,[]);g.get(k).push(a)}
    const ks=[...g.keys()].sort(S.sort==='ag'?th:(x,y)=>NORDER[x]-NORDER[y]);
    html=ks.map(k=>`<h3 class="ghead">${esc(S.sort==='ag'?k:NL[k].l)}<span class="c">${g.get(k).length}</span></h3>`+g.get(k).sort((x,y)=>th(x.n,y.n)).map(row).join('')).join('');
  }
  $('#list').innerHTML=html;
  return res;
}

/* ---------- e-services (lazy) ---------- */
function loadES(){
  if(ES)return Promise.resolve(ES);
  if(!esLoading)esLoading=fetch(ROOT+'assets/es.json').then(r=>r.json()).then(j=>{
    ES=j;ES.h=j.rows.map(r=>low(r[0]+' '+j.ags[r[1]]+' '+(r[5]||'')));return ES}).catch(()=>null);
  return esLoading;
}
function chHtml(r){
  const [,,,ch,url]=r;
  if(ch==='tangrath')return `<a href="${ROOT}s/tang-rath/">${CH[ch]}</a>`;
  if(ch==='bizportal')return ext(url||'https://bizportal.go.th/',CH[ch]);
  if(ch==='nsw')return ext(url||'https://www.thainsw.net/',CH[ch]);
  return url?ext(url,CH[ch]):'<span class="c">ติดต่อหน่วยงานโดยตรง</span>';
}
function esMatches(){
  const tk=toks(), it=intentFor(S.q);
  const kws=it?it.kw.map(low).filter(k=>k.length>=3):[];
  const out=[];
  ES.rows.forEach((r,i)=>{
    if(S.need&&r[2]!==S.need)return;
    if(S.ag&&ES.ags[r[1]]!==S.ag)return;
    const h=ES.h[i];let s=0;
    if(tk.length){
      let all=true,t=0;
      for(const k0 of tk){
        const k1=k0.replace(VERB,'');
        if(h.includes(k0))t+=k0.length;else if(k1.length>=2&&h.includes(k1))t+=k1.length*.9;else all=false;
      }
      if(all)s=t+20;else if(t>=3)s=t;
      for(const k of kws)if(h.includes(k))s=Math.max(s,k.length*.5);
      if(!s)return;
    }else if(!S.need&&!S.ag)return;
    else s=1;
    out.push([r,s]);
  });
  out.sort((x,y)=>y[1]-x[1]);
  return out;
}
async function renderES(){
  const box=$('#eslist'), more=$('#esmore'), title=$('#estitle'), note=$('#esnote');
  if(S.pf==='app'||(!S.q.trim()&&!S.need&&!S.ag)){
    box.innerHTML='';more.hidden=true;
    title.textContent=`งานบริการรัฐออนไลน์ ${D.esCount.toLocaleString('th-TH')} รายการ`;
    note.hidden=false;return;
  }
  note.hidden=true;
  const want=S.q+'|'+S.need+'|'+S.ag;
  const es=await loadES();
  if(!es){title.textContent='โหลดรายการงานบริการรัฐไม่สำเร็จ';box.innerHTML='';more.hidden=true;return}
  if(want!==S.q+'|'+S.need+'|'+S.ag)return;
  const m=esMatches();
  title.innerHTML=m.length?`งานบริการรัฐที่เกี่ยวข้อง <span class="c">${m.length.toLocaleString('th-TH')} รายการ</span>`:'ไม่พบงานบริการรัฐที่ตรงกับคำนี้';
  box.innerHTML=m.slice(0,esShown).map(([r])=>`<li><div><p class="n">${esc(r[0])}</p><p class="m"><a href="${ROOT}a/${encodeURIComponent(es.pages[r[1]])}/">${esc(es.ags[r[1]])}</a></p></div><div class="ch">${chHtml(r)}</div></li>`).join('');
  more.hidden=m.length<=esShown;
  more.textContent=`ดูเพิ่มอีก ${Math.min(20,m.length-esShown)} รายการ`;
}

/* ---------- detail (desktop) ---------- */
function renderDetail(){
  const a=BY[sel];if(!a)return;
  const facts=[['เรื่อง',`<a href="${ROOT}c/${a.k}/">${esc(NL[a.k].l)}</a>`],['หน่วยงาน',`<a href="${ROOT}a/${encodeURIComponent(a.gp)}/">${esc(a.g)}</a>`]];
  if(a.o!==a.g)facts.push(['ผู้ให้บริการ',esc(a.o)]);
  facts.push(['ช่องทาง',kind(a)],['สถานะ',ST[a.s]]);
  const rel=APPS.filter(x=>x.g===a.g&&x.i!==a.i).sort((x,y)=>th(x.n,y.n));
  $('#detail').innerHTML=`<div class="dh">${logo(a,56)}<div><h2>${esc(a.n)}</h2><p>${esc(a.o)}</p></div></div>
  <p class="ddesc">${esc(a.d)}</p><div class="acts">${btns(a)}</div>
  <dl class="facts">${facts.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
  <div class="dsec"><a class="btn-t" href="${ROOT}s/${a.i}/">ดูรายละเอียดเต็ม</a></div>
  ${rel.length?`<div class="dsec"><h3>บริการอื่นของ${esc(a.g)} (${rel.length})</h3><ul class="rel">${rel.slice(0,8).map(x=>`<li><a href="${ROOT}s/${x.i}/" data-id="${x.i}">${logo(x,28)}<span>${esc(x.n)}</span></a></li>`).join('')}</ul></div>`:''}
  <p class="note">เงื่อนไขและพื้นที่ที่รองรับขึ้นกับหน่วยงานผู้ให้บริการ</p>`;
  $('#detail').scrollTop=0;
}
function markSel(){for(const r of document.querySelectorAll('#list .row'))r.dataset.id===sel?r.setAttribute('aria-current','true'):r.removeAttribute('aria-current')}
function select(id){if(!BY[id])return;sel=id;renderDetail();markSel()}

/* ---------- state ---------- */
function syncURL(){
  const u=new URLSearchParams();
  if(S.q.trim())u.set('q',S.q.trim());
  if(S.need)u.set('need',S.need);
  const s=u.toString();
  history.replaceState(null,'',location.pathname+(s?'?'+s:''));
}
function update(keepSel){
  esShown=20;
  const res=render();
  renderES();
  syncURL();
  if(!mq.matches&&res.length&&!(keepSel&&res.some(([a])=>a.i===sel))){
    const first=document.querySelector('#list .row');
    if(first){sel=first.dataset.id;renderDetail();markSel()}
  }else markSel();
}

let tmr;
q.addEventListener('input',()=>{S.q=q.value;clearTimeout(tmr);tmr=setTimeout(()=>update(false),140)});
form.addEventListener('submit',ev=>{ev.preventDefault();S.q=q.value;update(false);q.blur();$('#answer').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})});
qx.addEventListener('click',()=>{S.q='';q.value='';update(false);q.focus()});
$('#esmore').addEventListener('click',()=>{esShown+=20;renderES()});
document.addEventListener('click',ev=>{
  const t=ev.target.closest('a,button');if(!t)return;
  const plain=!(ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey||ev.button);
  if(t.matches('#list .row,.rel a')&&plain&&!mq.matches){ev.preventDefault();select(t.dataset.id);return}
  if(t.dataset.q!==undefined&&t.closest('#quick')&&plain){ev.preventDefault();S.q=t.dataset.q;q.value=S.q;S.need='';S.ag='';S.pf='';update(false);return}
  if(t.dataset.need!==undefined&&t.closest('#needs,#chips')&&plain){ev.preventDefault();S.need=t.dataset.need;update(false);return}
  if(t.dataset.pf!==undefined){S.pf=t.dataset.pf;update(false);return}
  if(t.id==='clear'||t.hasAttribute('data-clear')){Object.assign(S,{q:'',need:'',pf:'',ag:''});q.value='';update(false);return}
});
for(const id of ['#ag','#ag2'])$(id).addEventListener('change',ev=>{S.ag=ev.target.value;update(false)});
$('#pf2').addEventListener('change',ev=>{S.pf=ev.target.value;update(false)});
$('#sort').addEventListener('change',ev=>{S.sort=ev.target.value;update(true)});

const P=new URLSearchParams(location.search);
S.q=P.get('q')||'';S.need=NL[P.get('need')]?P.get('need'):'';
if(S.q||S.need){q.value=S.q;update(false)}else{sel='tang-rath';markSel()}
})();
