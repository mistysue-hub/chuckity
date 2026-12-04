"""Builds the standalone Chuckity.pro page from the Chuckity parts of the Family World page.
The maker, runner, helper and arcade code is lifted unchanged from the world page, so both stay the same program;
only the storage, sign-in and helper connection are written here."""
import re, sys
# use: python3 tools/build.py /path/to/family-world/index.html
import os
WORLD=sys.argv[1]   # path to the Family World page (its index.html)
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','')
src=open(WORLD,encoding='utf-8').read()
def between(a,b):
    i=src.index(a); j=src.index(b,i); return src[i:j]
css=between('<style>','</style>')[len('<style>'):]
html_arcade=between('<div id="arcade"','<div id="help"')
html_maker=between('<div id="maker"','<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js')
js_maker=between('/* ---------- game maker (Chuckity.pro) ---------- */','/* ---------- input ---------- */')
js_help=between('function pickFiles(src)','/* courses: copies of the GitHub pages')

def swap(text, old, new, count=1):
    assert text.count(old)==count, (text.count(old), old[:70]); return text.replace(old,new)
html_arcade=swap(html_arcade,'<h2>Our arcade</h2>','<h2>Our arcade</h2>')
html_arcade=swap(html_arcade,'Games added from Chuckity.pro show up here for everyone in the world.','Games added with "Add to arcade" show up here for everyone in the family.')
html_arcade=swap(html_arcade,'<button data-close>Back to world</button>','<button data-close>Back to Chuckity</button>')
html_maker=swap(html_maker,'<button data-close>Back to world</button>','<button id="mkArc">Arcade</button>\n    <span id="mkWho" class="who"></span><button id="mkOut" style="display:none">Sign out</button>')
js_maker=swap(js_maker,"hint('Projects are kept in the published world, for people whose changes can be saved.')","hint('Projects could not be reached just now.')")
js_maker=swap(js_maker,"toast('Projects are kept in the published world.')","toast('Projects could not be reached just now.')")
js_help=swap(js_help,"hint('The arcade works in the published world.')","hint('The arcade could not be reached just now.')")
js_help=swap(js_help,"toast('The arcade works in the published world.')","toast('The arcade could not be reached just now.')")
js_help=swap(js_help,"body.textContent = code==='not_granted' ?","body.textContent = (e&&e.msg) ? e.msg : code==='not_granted' ?")
js_help=swap(js_help,"hint('No games yet. Open Chuckity.pro and press \"Add to arcade\".')","hint('No games yet. Press \"Add to arcade\" on a game you have made.')")

EXTRA_CSS='''
  /* ---- standalone Chuckity.pro ---- */
  body{background:#f6efff}
  #gate{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;background:linear-gradient(#b9c8ff,#ffd6ec);z-index:30}
  #gate .card{padding:28px 30px;max-width:min(430px,90vw);text-align:center}
  #gate h1{margin:0 0 6px;font-size:30px} #gate p{margin:8px 0;line-height:1.45}
  #gate button{margin:8px 4px 0;padding:10px 16px;font-size:15px}
  #gate .go{background:var(--purple);color:#fff;border-color:var(--deep)}
  .who{font-size:12.5px;font-weight:700;opacity:.75;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  #banner{display:none;padding:6px 12px;background:#fff7d6;border-bottom:2px solid #f1dd8c;font-weight:700;font-size:13px}
'''
SHIM=r'''
'use strict';
const $ = id => document.getElementById(id);
const CFG = window.CHUCKITY_CONFIG || {};
const hooks={asset(){},maker(){}};
const slug=t=>String(t).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,60)||'x';
let toastT=null;
function toast(msg){ const t=$('toast'); t.textContent=msg; t.style.display='block'; clearTimeout(toastT); toastT=setTimeout(()=>{ t.style.display='none'; },3600); }
const okId=id=>typeof id==='string' && /^[\w.\-:\/]{1,200}$/.test(id) && !id.includes('..');
function debounce(fn,ms){ let t=null; return ()=>{ clearTimeout(t); t=setTimeout(fn,ms); }; }
/* the same names the Family World page uses, so the Chuckity code below runs unchanged */
const cloud={db:null,user:null,sample:null,uid:null,viewOnly:false,canEdit:false,games:[],proj:null,diag:null};
const keys={}, makerStation={}, arcadeStation={};
function actOpen(){} function setHash(){}
function closeAll(){ $('arcade').style.display='none'; $('player').style.display='none'; stopFrame('plFrame'); }
let store=null;
const assetCache=new Map();
function fetchAsset(id){
  if(!assetCache.has(id)) assetCache.set(id, store.get('assets/'+id).then(d=>{ if(!d||typeof d.data!=='string') throw new Error('missing'); return d.data; }));
  return assetCache.get(id);
}
'''
BOOT=r'''
/* ================= standalone part: where things are kept, who is signed in, and the helper ================= */
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>{ closeAll(); $('maker').style.display='flex'; }));
$('mkArc').onclick=()=>{ closeAll(); $('maker').style.display='none'; $('arcade').style.display='block'; renderArcade(); };

/* kept in this browser only (used when nobody is signed in) */
const localStore={ _w:[],
  _ping(p){ this._w.forEach(w=>{ if(p.startsWith(w[0]+'/')) w[1](); }); },
  async get(p){ try{ const v=localStorage.getItem('chk:'+p); return v?JSON.parse(v):null; }catch(e){ return null; } },
  async set(p,d){ localStorage.setItem('chk:'+p, JSON.stringify(d)); this._ping(p); },
  async del(p){ localStorage.removeItem('chk:'+p); this._ping(p); },
  async list(c){ const out=[], pre='chk:'+c+'/'; for(let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); if(k.startsWith(pre) && !k.slice(pre.length).includes('/')){ try{ out.push({id:k.slice(pre.length), data:JSON.parse(localStorage.getItem(k))}); }catch(e){} } } return out; },
  watch(c,cb){ const f=()=>this.list(c).then(cb); this._w.push([c,f]); f(); } };

const dayKey=()=>{ const d=new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); };
const newPid=()=>'p'+Date.now().toString(36)+Math.floor(Math.random()*1e6).toString(36);
let started=false;

/* pictures and sounds are kept as small documents, so big ones are shrunk first */
const ASSET_MAX=880000;
function shrinkImage(dataUrl){ return new Promise(res=>{ const im=new Image(); im.onload=()=>{ let m=1024, q=0.88, out=dataUrl;
    for(let i=0;i<6 && out.length>ASSET_MAX;i++){ const s=Math.min(1,m/Math.max(im.width,im.height)), c=document.createElement('canvas'); c.width=Math.max(1,Math.round(im.width*s)); c.height=Math.max(1,Math.round(im.height*s));
      c.getContext('2d').drawImage(im,0,0,c.width,c.height); out=c.toDataURL('image/webp',q); if(!/^data:image\/webp/.test(out)) out=c.toDataURL('image/png'); m=Math.round(m*0.75); q-=0.08; }
    res(out); }; im.onerror=()=>res(dataUrl); im.src=dataUrl; }); }

function start(who){
  if(started) return; started=true;
  const uid=who.uid, base='users/'+uid+'/';
  cloud.uid=uid; cloud.canEdit=!!who.admin;
  cloud.db={doc:p=>({set:d=>store.set(p,d), delete:()=>store.del(p)})};
  cloud.user={profiles:async ids=>{ const o={}; await Promise.all(ids.map(async id=>{ let d=null; try{ d=await store.get('users/'+id); }catch(e){} o[id]={name:(d&&d.name)||''}; })); return o; }};
  store.set('users/'+uid,{name:who.name||'Someone', t:Date.now()}).catch(()=>{});
  store.watch('arcade', rows=>{ cloud.games=rows.map(r=>{ const v=r.data||{}; return {id:r.id, name:String(v.name||'Game').slice(0,30), lang:okLang(v.lang), pid:okId(v.pid)?v.pid:'', by:typeof v.by==='string'?v.by:null, t:Number(v.t)||0,
      files:(v.files&&typeof v.files==='object')?v.files:{}, assets:Array.isArray(v.assets)?v.assets:[]}; }).sort((a,b)=>b.t-a.t);
    if($('arcade').style.display==='block') renderArcade(); });

  /* projects: the same saving rules as in the world */
  let mLoaded=false, lastM='', mq=Promise.resolve();
  const saveNow=()=>{ if(!mLoaded||!mk.pid) return mq; const d=makerData(), j=JSON.stringify(d); if(j===lastM) return mq;
    if(j.length>230000){ toast('This project is too big to save. Remove old versions or shrink the code.'); return mq; }
    lastM=j; const pid=mk.pid; d.t=Date.now(); mq=mq.then(()=>store.set(base+'projects/'+pid, d)).catch(()=>toast('Could not save just now.')); return mq; };
  const saveM=debounce(saveNow,1500);
  const point=()=>{ const pid=mk.pid; mq=mq.then(()=>store.set(base+'state/maker',{pid})).catch(()=>{}); };
  hooks.maker=()=>{ if(mLoaded) saveM(); };
  cloud.diag=d=>{ store.set(base+'state/diag', d).catch(()=>{}); };
  store.get(base+'state/maker').then(async d=>{
    if(d&&okId(d.pid)){ mk.pid=d.pid; try{ const p=await store.get(base+'projects/'+d.pid); if(p) loadMaker(p); }catch(e){} mLoaded=true; lastM=JSON.stringify(makerData()); }
    else { mk.pid=newPid(); mLoaded=true; lastM=''; point(); }
  }).catch(()=>{ mk.pid=mk.pid||newPid(); mLoaded=true; });
  const listProj=async()=>({docs:(await store.list(base+'projects')).map(r=>({id:r.id, data:()=>r.data}))});
  cloud.proj={
    save:()=>saveNow(), list:listProj, del:id=>store.del(base+'projects/'+id),
    open:async id=>{ await saveNow(); const p=await store.get(base+'projects/'+id); if(!p) return false; resetMaker(); loadMaker(p); mk.pid=id; lastM=JSON.stringify(makerData()); point(); return true; },
    fresh:async()=>{ await saveNow(); resetMaker(); mk.pid=newPid(); lastM=''; point(); await saveNow(); },
    adopt:async g=>{ await saveNow(); if(okId(g.pid)){ try{ const p=await store.get(base+'projects/'+g.pid); if(p){ resetMaker(); loadMaker(p); mk.pid=g.pid; lastM=JSON.stringify(makerData()); point(); return; } }catch(e){} }
      resetMaker(); loadMaker({name:g.name, lang:g.lang, files:g.files, assets:g.assets, versions:[]}); mk.pid=newPid(); lastM=''; point(); await saveNow(); }
  };

  /* art and sounds */
  hooks.asset=async(name,file)=>{ try{
      let data=mk.assets[name]; if(typeof data!=='string') return;
      if(data.length>ASSET_MAX && mk.kinds[name]==='image'){ data=await shrinkImage(data); if(name in mk.assets){ mk.assets[name]=data; mkAssetList(); } }
      if(data.length>ASSET_MAX){ $('mkAsMsg').textContent=name+' is too big to keep (the limit is about 600 KB), so it lasts only until this page is closed.'; return; }
      const id=uid+'_'+Date.now().toString(36)+Math.floor(Math.random()*1e6).toString(36);
      await store.set('assets/'+id,{owner:uid, name:String(name).slice(0,80), kind:mk.kinds[name]==='sound'?'sound':'image', data, t:Date.now()});
      if(!(name in mk.assets)) return; assetCache.set(id, Promise.resolve(data)); mk.ids[name]=id; hooks.maker();
    }catch(e){ $('mkAsMsg').textContent='Could not store '+name+', so it lasts only until this page is closed.'; } };

  /* time spent here, one small record a day (for the family activity summary later) */
  const act={day:dayKey(), s:0, runs:0, helper:0, dirty:false, loaded:false};
  store.get(base+'days/'+act.day).then(d=>{ if(d){ act.s=Number(d.s)||0; act.runs=Number(d.runs)||0; act.helper=Number(d.helper)||0; } act.loaded=true; }).catch(()=>{ act.loaded=true; });
  const flush=()=>{ if(!act.dirty||!act.loaded) return; act.dirty=false; store.set(base+'days/'+act.day,{d:act.day, name:who.name||'', s:Math.round(act.s), runs:act.runs, helper:act.helper, t:Date.now()}).catch(()=>{}); };
  let lastTick=Date.now();
  setInterval(()=>{ const now=Date.now(), dt=(now-lastTick)/1000; lastTick=now; if(dayKey()!==act.day){ flush(); act.day=dayKey(); act.s=0; act.runs=0; act.helper=0; }
    if(document.visibilityState==='visible' && document.hasFocus() && dt<30){ act.s+=dt; act.dirty=true; } },5000);
  setInterval(flush,60000); addEventListener('pagehide',flush);
  $('mkRun').addEventListener('click',()=>{ act.runs++; act.dirty=true; });

  /* the helper */
  const perDay=Number(CFG.helperPerDay)||80;
  if(who.ai){ cloud.sample=async(input,opts)=>{
      if(act.helper>=perDay) throw {code:'limit', msg:'That is all the helper questions for today ('+perDay+'). You can keep coding and pressing Run, and the helper is back tomorrow.'};
      const sys=String(input[0].content), turns=input.slice(2), last=turns[turns.length-1]; let history=turns.slice(0,-1).map(m=>({role:m.role==='assistant'?'model':'user', text:String(m.content)}));
      while(history.length && history[0].role!=='user') history.shift();
      const text=await who.ai(sys, history, String(last.content), t=>{ if(opts&&opts.onText) opts.onText({text:t}); });
      act.helper++; act.dirty=true; return {text, truncated:false}; }; }
  setupHelper();
  if(!who.ai) $('mkHello').textContent=who.local?'The helper needs you to be signed in. Everything else here works: write code, press Run, and your projects are kept in this browser.':'The helper is not switched on yet. Everything else here works.';
  openMaker();
}

/* ---- who is here ---- */
const gate=$('gate'), gMsg=$('gMsg'), gIn=$('gIn'), gLocal=$('gLocal'), gOut=$('gOut');
function useLocal(){ store=localStore; gate.style.display='none'; $('banner').style.display='block'; $('banner').textContent='Not signed in: projects are kept in this browser only, and the helper is off.'; start({uid:'local', name:'Me', local:true}); }
gLocal.onclick=useLocal;
const hasFirebase=!!(CFG.firebase && CFG.firebase.apiKey);
if(!hasFirebase){ gMsg.textContent='Sign-in is not set up yet. You can still write and run games; they are kept in this browser.'; gIn.style.display='none'; }
else {
  gMsg.textContent='Connecting…'; gIn.disabled=true;
  const fail=setTimeout(()=>{ if(!window.FB){ gMsg.textContent='Could not reach the sign-in service. Check the internet connection and reload, or carry on without signing in.'; } },12000);
  addEventListener('chuckity-fb',()=>{ clearTimeout(fail); const FB=window.FB;
    if(FB.error){ gMsg.textContent='Sign-in could not start ('+FB.error+'). You can carry on without signing in.'; return; }
    gIn.disabled=false; gMsg.textContent='Sign in with the Google account your family set up for this.';
    gIn.onclick=()=>{ gMsg.textContent='Opening Google sign-in…'; FB.signIn().catch(e=>{ gMsg.textContent='Sign-in did not finish ('+String(e&&e.code||e&&e.message||e).slice(0,80)+'). Try again.'; }); };
    gOut.onclick=()=>FB.signOut(); $('mkOut').onclick=()=>FB.signOut().then(()=>location.reload());
    FB.onUser(async u=>{
      if(!u){ if(started){ location.reload(); return; } gOut.style.display='none'; gIn.style.display=''; gMsg.textContent='Sign in with the Google account your family set up for this.'; return; }
      gIn.style.display='none'; gMsg.textContent='Checking '+u.email+'…';
      let entry=null, err='';
      try{ entry=await FB.store.get('allowed/'+String(u.email||'').toLowerCase()); }catch(e){ err=String(e&&e.code||e); }
      if(!entry){ gOut.style.display=''; gMsg.textContent=u.email+' is not on the list for Chuckity.pro'+(err&&!/permission/i.test(err)?' ('+err+')':'')+'. Ask a parent to add it, or sign out and use another account.'; return; }
      store=FB.store; gate.style.display='none'; $('mkOut').style.display=''; $('mkWho').textContent=u.name||u.email;
      start({uid:u.uid, name:String(u.name||u.email||'Someone').trim().split(/\s+/)[0].slice(0,14), admin:entry.admin===true,
        ai:FB.ai?async(sys,history,text,onText)=>{ try{ return await FB.ai(sys,history,text,onText); }catch(e){ const m=String(e&&e.message||e); console.error('helper',e);
            const busy=/429|quota|rate.?limit|exhaust/i.test(m);
            throw {code:busy?'rate_limited':'error', msg:busy?'The helper has used up its free allowance for now. Try again in a little while.':/app.?check|recaptcha/i.test(m)?'The helper is blocked by the App Check step of the setup. A parent needs to finish it.':/permission|403|api.?key|not enabled|not been used/i.test(m)?'The helper is not switched on for this project yet. A parent needs to finish the setup.':''}; } }:null});
    });
  });
}
'''
GATE_HTML='''<div id="gate"><div class="card">
  <h1>Chuckity.pro</h1>
  <p>Make games, one small piece at a time.</p>
  <p id="gMsg" class="hint"></p>
  <button id="gIn" class="go">Sign in with Google</button>
  <button id="gOut" style="display:none">Sign out</button>
  <button id="gLocal">Carry on without signing in</button>
</div></div>
<div id="banner"></div>
'''
page='''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Chuckity.pro</title>
<style>'''+css+EXTRA_CSS+'''</style>
</head>
<body>
<div id="toast" class="card"></div>
'''+GATE_HTML+html_arcade+html_maker+'''
<script src="config.js"></script>
<script type="module" src="fb.js"></script>
<script>
(function(){'''+SHIM+js_maker+js_help+BOOT+'''
})();
</script>
</body>
</html>
'''
open(OUT+'index.html','w',encoding='utf-8').write(page)
print('index.html', len(page.encode()))
