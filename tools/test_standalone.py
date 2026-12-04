"""Chuckity.pro end-to-end check: (A) not signed in, kept in this browser; (B) signed in through a stand-in for Firebase.
Needs: pip install playwright, Google Chrome at /usr/bin/google-chrome, and a local copy of p5 (npm i p5), its path in P5_JS.
Run from anywhere:  P5_JS=/path/to/node_modules/p5/lib/p5.min.js python3 tools/test_standalone.py
It does not touch the real Firebase project: config.js and fb.js are swapped for stand-ins inside the test browser."""
import asyncio, json, http.server, threading, functools, os
from playwright.async_api import async_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); SHOTS=os.environ.get('SHOTS','/tmp/chuckity-test'); os.makedirs(SHOTS,exist_ok=True)
p5 = open(os.environ.get('P5_JS','node_modules/p5/lib/p5.min.js')).read()
ARGS=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--no-sandbox','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-site-isolation-trials','--disable-features=IsolateSandboxedIframes']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8765), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL='http://127.0.0.1:8765/'
GAME="function setup(){ createCanvas(300,200); }\nfunction draw(){ background(40,80,200); circle(frameCount%300,100,30); }\n"
FAKE_CFG="window.CHUCKITY_CONFIG={firebase:{apiKey:'x',projectId:'t'},models:['m1'],helperPerDay:3};"
FAKE_FB="""
const S = window.__S = window.__S || JSON.parse(sessionStorage.getItem('S')||'{"allowed/kid@example.com":{},"allowed/mom@example.com":{"admin":true}}');
const keep=()=>sessionStorage.setItem('S',JSON.stringify(S)); const W=[];
const list=c=>Object.keys(S).filter(k=>k.startsWith(c+'/')&&!k.slice(c.length+1).includes('/')).map(k=>({id:k.slice(c.length+1),data:S[k]}));
const ping=p=>W.forEach(w=>{ if(p.startsWith(w[0]+'/')) w[1](list(w[0])); });
let cb=null, user=JSON.parse(sessionStorage.getItem('U')||'null'); window.__asks=[];
window.FB={ store:{ get:async p=>{ if(p.startsWith('allowed/')&&!(p in S)) throw {code:'permission-denied'}; return S[p]||null; }, set:async(p,d)=>{ S[p]=JSON.parse(JSON.stringify(d)); keep(); ping(p); }, del:async p=>{ delete S[p]; keep(); ping(p); },
    list:async c=>list(c), watch:(c,f)=>{ W.push([c,f]); f(list(c)); } },
  ai: async(sys,history,text,onText)=>{ window.__asks.push({sys:sys.length,history,text}); if(/boom/.test(text)) throw new Error('429 quota exhausted'); onText('Here is the first'); await new Promise(r=>setTimeout(r,80));
     const out='Here is the first piece. It makes the sky.\\n```script.js\\nbackground(0,0,50);\\n```\\nPut it inside draw.'; onText(out); return out; },
  signIn: async()=>{ user=window.__next||{uid:'U1',email:'Kid@Example.com',name:'Chuck K'}; sessionStorage.setItem('U',JSON.stringify(user)); cb(user); },
  signOut: async()=>{ user=null; sessionStorage.removeItem('U'); cb(null); },
  onUser: f=>{ cb=f; setTimeout(()=>f(user),20); } };
dispatchEvent(new Event('chuckity-fb'));
"""
async def game_frame(pg):
    for f in pg.frames:
        try:
            if f!=pg.main_frame and await f.evaluate("!!document.querySelector('canvas') && typeof draw==='function'"): return f
        except Exception: pass
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        async def lib(r): await r.fulfill(body=p5, content_type='application/javascript')
        # ---------- A: not signed in ----------
        ctx = await b.new_context(viewport={'width':1280,'height':760}); await ctx.route('**/p5.min.js', lib)
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type=='error' and errs.append('console: '+m.text[:200]))
        ev=pg.evaluate
        await pg.goto(URL); await pg.wait_for_timeout(800)
        print('A gate:', json.dumps(await ev("({msg:gMsg.textContent, signIn:getComputedStyle(gIn).display, maker:getComputedStyle(maker).display, gate:getComputedStyle(gate).display})")))
        await pg.screenshot(path=SHOTS+'/a_gate.png')
        await pg.click('#gLocal'); await pg.wait_for_timeout(2500)
        print('A open:', json.dumps(await ev("({gate:getComputedStyle(gate).display, banner:banner.textContent, hello:mkHello.textContent, lang:mkLang.value, name:mkName.value, inDisabled:mkIn.disabled})")))
        g=await game_frame(pg); print('A starter game runs:', bool(g), '| frameCount', (await g.evaluate('frameCount')) if g else None)
        await pg.fill('#mkName','Blue Ball'); await pg.click('#mkEd'); await pg.fill('#mkEd', GAME); await pg.click('#mkRun'); await pg.wait_for_timeout(1800)
        g=await game_frame(pg); print('A my game runs:', bool(g), '| size', (await g.evaluate('[width,height]')) if g else None, '| error bar', await ev("getComputedStyle(mkErr).display"))
        await pg.screenshot(path=SHOTS+'/a_maker.png')
        await pg.wait_for_timeout(2200)
        keys=await ev("Object.keys(localStorage).filter(k=>k.startsWith('chk:'))"); print('A kept in browser:', keys)
        await pg.click('#mkPub'); await pg.wait_for_timeout(400); print('A toast:', await ev("toast.textContent"))
        await pg.click('#mkArc'); await pg.wait_for_timeout(600); print('A arcade:', await ev("arList.innerText.replace(/\\n+/g,' | ').slice(0,200)"))
        await pg.screenshot(path=SHOTS+'/a_arcade.png')
        btn=await pg.query_selector('#arList button'); 
        if btn: await btn.click(); await pg.wait_for_timeout(1800); print('A arcade play: player', await ev("getComputedStyle(player).display"), '| game', bool(await game_frame(pg)))
        await pg.click('#player [data-close]') if await ev("getComputedStyle(player).display!=='none'") else None
        await pg.wait_for_timeout(200); print('A back: maker', await ev("getComputedStyle(maker).display"), '| arcade', await ev("getComputedStyle(arcade).display"), '| player', await ev("getComputedStyle(player).display"))
        await pg.reload(); await pg.wait_for_timeout(600); await pg.click('#gLocal'); await pg.wait_for_timeout(1800)
        print('A after reload:', json.dumps(await ev("({name:mkName.value, code:mkEd.value.slice(0,40)})")))
        # projects list, new project
        await pg.click('#mkProj'); await pg.wait_for_timeout(500); print('A projects:', await ev("mkPrList.innerText.replace(/\\n+/g,' | ').slice(0,160)"))
        await pg.click('#mkNew'); await pg.wait_for_timeout(700); print('A new project name:', await ev("mkName.value"), '| stored projects', await ev("Object.keys(localStorage).filter(k=>k.includes('/projects/')).length"))
        print('A errors:', errs); await ctx.close()

        # ---------- B: signed in (stand-in Firebase) ----------
        ctx = await b.new_context(viewport={'width':1280,'height':760}); await ctx.route('**/p5.min.js', lib)
        async def rcfg(r): await r.fulfill(body=FAKE_CFG, content_type='application/javascript')
        async def rfb(r): await r.fulfill(body=FAKE_FB, content_type='application/javascript')
        await ctx.route('**/config.js', rcfg); await ctx.route('**/fb.js', rfb)
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type=='error' and errs.append('console: '+m.text[:200]))
        ev=pg.evaluate
        await pg.goto(URL); await pg.wait_for_timeout(700)
        print('B gate:', await ev("gMsg.textContent"), '| button', await ev("gIn.disabled"))
        # a stranger
        await ev("window.__next={uid:'U9',email:'stranger@example.com',name:'Stranger'}"); await pg.click('#gIn'); await pg.wait_for_timeout(500)
        print('B stranger:', await ev("gMsg.textContent"), '| gate', await ev("getComputedStyle(gate).display"), '| sign out btn', await ev("getComputedStyle(gOut).display"))
        await pg.click('#gOut'); await pg.wait_for_timeout(300); print('B after sign out:', await ev("gMsg.textContent"), '| sign in btn', await ev("getComputedStyle(gIn).display"))
        await ev("window.__next=null"); await pg.click('#gIn'); await pg.wait_for_timeout(2500)
        print('B in:', json.dumps(await ev("({gate:getComputedStyle(gate).display, who:mkWho.textContent, hello:mkHello.textContent.slice(0,60), inDisabled:mkIn.disabled, banner:getComputedStyle(banner).display})")))
        await pg.fill('#mkName','Sky Game'); await pg.fill('#mkEd', GAME); await pg.click('#mkRun'); await pg.wait_for_timeout(1500)
        # helper
        await pg.fill('#mkIn','I want a game about the sky'); await pg.click('#mkSend'); await pg.wait_for_timeout(600)
        print('B helper:', await ev("mkMsgs.innerText.replace(/\\n+/g,' | ').slice(-230)"))
        print('B helper buttons:', await ev("Array.from(mkMsgs.querySelectorAll('button')).map(b=>b.textContent)"), '| ask:', json.dumps(await ev("(a=>({sys:a.sys>500, history:a.history.length, text:a.text}))(__asks[0])")))
        await pg.click('#mkEd'); await ev("mkEd.setSelectionRange(mkEd.value.indexOf('background'), mkEd.value.indexOf('background'))")
        await pg.click("#mkMsgs button:has-text('Insert at my cursor')"); await pg.wait_for_timeout(300); print('B inserted:', json.dumps(await ev("mkEd.value.split('\\n')[1]")), json.dumps(await ev("mkEd.value.split('\\n')[2]")))
        await pg.fill('#mkIn','next piece please'); await pg.click('#mkSend'); await pg.wait_for_timeout(500)
        print('B second ask history:', json.dumps(await ev("__asks[1].history.map(h=>h.role)")))
        await pg.fill('#mkIn','boom'); await pg.click('#mkSend'); await pg.wait_for_timeout(400); print('B busy message:', await ev("mkMsgs.lastElementChild.innerText.replace(/\\n+/g,' | ')"))
        await pg.fill('#mkIn','one more'); await pg.click('#mkSend'); await pg.wait_for_timeout(500)
        await pg.fill('#mkIn','over the limit'); await pg.click('#mkSend'); await pg.wait_for_timeout(400); print('B daily limit:', await ev("mkMsgs.lastElementChild.innerText.replace(/\\n+/g,' | ')"))
        await pg.screenshot(path=SHOTS+'/b_maker.png')
        # picture upload
        png='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
        import base64; open(SHOTS+'/dot.png','wb').write(base64.b64decode(png.split(',')[1]))
        await pg.click('#mkAsBtn'); await pg.set_input_files('#mkFile',SHOTS+'/dot.png'); await pg.wait_for_timeout(900)
        print('B asset:', await ev("mkAsList.innerText.replace(/\\n+/g,' | ').slice(0,120)"), '| stored', await ev("Object.keys(__S).filter(k=>k.startsWith('assets/')).length"), '| msg', await ev("mkAsMsg.textContent"))
        await pg.click('#mkPub'); await pg.wait_for_timeout(2300)
        print('B stored:', await ev("Object.keys(__S).map(k=>k.replace(/p[a-z0-9]{8,}/,'<pid>').replace(/U1_[a-z0-9]+/,'<asset>'))"))
        print('B day record:', json.dumps(await ev("(k=>__S[k])(Object.keys(__S).find(k=>k.includes('/days/')))")), '(written each minute)')
        print('B arcade entry:', json.dumps(await ev("(k=>({name:__S[k].name,by:__S[k].by,lang:__S[k].lang,files:Object.keys(__S[k].files),assets:__S[k].assets}))(Object.keys(__S).find(k=>k.startsWith('arcade/')))")))
        await pg.click('#mkArc'); await pg.wait_for_timeout(500); print('B arcade:', await ev("arList.innerText.replace(/\\n+/g,' | ').slice(0,200)"))
        # reload keeps the sign-in and the project
        await pg.reload(); await pg.wait_for_timeout(2500)
        print('B after reload:', json.dumps(await ev("({gate:getComputedStyle(gate).display, name:mkName.value, code:mkEd.value.split('\\n')[2]})")))
        # mom (admin) sees the game and can remove it; sign out returns to the gate
        await pg.click('#mkOut'); await pg.wait_for_timeout(1500); print('B signed out: gate', await ev("getComputedStyle(gate).display"), '|', await ev("gMsg.textContent"))
        await ev("window.__next={uid:'U2',email:'mom@example.com',name:'Susie'}"); await pg.click('#gIn'); await pg.wait_for_timeout(2200)
        await pg.click('#mkArc'); await pg.wait_for_timeout(500); print('B mom arcade:', await ev("arList.innerText.replace(/\\n+/g,' | ').slice(0,200)"), '| can remove', await ev("!!arList.querySelector('button[title]')"), '| mom project is her own:', await ev("mkName.value"))
        print('B errors:', errs); await b.close()
asyncio.run(main())
