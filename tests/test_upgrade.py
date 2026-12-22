"""The real upgrade: a phone running an older published build (with its offline copy, pictures and log) meets the current build.
From build 29 (what was live before build 30) and build 28: the offline helper, sw.js, is the same file, so nothing new installs.
From build 24 (the last one before the offline copy was reworked): its helper is replaced.
Build 29 swapped the library photos for full-size files under new names, so a phone coming from build 28 or older has to fetch
those once, keep the stills it already had, and drop the old small copies.
    python3 tests/test_upgrade.py        # all five once
    python3 tests/test_upgrade.py 5      # the two build 29 runs five times over (the stall this guards against came and went)"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import shutil, re, sys, os, subprocess, datetime, threading, time
from hunt_lib import *
NEW=ROOT
STATE="Promise.all([navigator.serviceWorker.getRegistration().then(r=>r?[r.installing&&'installing',r.waiting&&'waiting',r.active&&('active:'+r.active.state)].filter(Boolean).join(' + '):'none'), caches.keys()]).then(x=>x[0]+' | '+x[1].sort().join(','))"
def run(label, port, how, commit='72ec2d4', old=29, res=None):
    tmp=f'/tmp/upg_{port}'; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp)
    subprocess.run(f'cd {NEW} && git archive {commit} | tar -x -C {tmp}',shell=True,check=True)      # the old build, as it was published
    same_helper=subprocess.run(f'cd {NEW} && git diff --quiet {commit} -- sw.js',shell=True).returncode==0
    log=f'/tmp/upg_{port}.log'; open(log,'w').close()
    today=datetime.date.today().isoformat(); tomorrow=(datetime.date.today()+datetime.timedelta(days=1)).isoformat()
    a=App(when=None,seed={'day:'+today:json.dumps({'check':{'wokeAt':'6:00','backPain':1},'notes':'keep me','sets':{'1B':['8']}}),
              'day:'+tomorrow:json.dumps({'notes':'typed on a future day','session':'boxing','swapMove':True,'move':'ride'})},   # what builds up to 27 let you do on a day ahead
          sw='allow',port=port,root=tmp,cmd=[sys.executable,os.path.join(HERE,'serve_like_pages.py'),str(port),tmp,log]); pg=a.pg
    out=[]
    def report(done=True):
        print(f'--- {label}'); [print('  ','ok  ' if o[1] else 'FAIL', o[0], '' if o[1] else o[2:]) for o in out]
        if not done: print('   STOPPED HERE: the page never came back')
        sys.stdout.flush()
        if res is not None: res.append(done and all(o[1] for o in out))
    pg.wait_for_function("navigator.serviceWorker.controller", timeout=20000)
    out.append((f'starts on build {old}', a.ev('VERSION')==old, a.ev('VERSION')))
    total=len(os.listdir(tmp+'/photos')); had=set(os.listdir(tmp+'/photos'))
    def pics(): return a.ev("(async()=>{let m=0; for (const k of await caches.keys()) m=Math.max(m,(await (await caches.open(k)).keys()).filter(r=>r.url.includes('/photos/')).length); return m})()")
    def saved(): return set(a.ev("(async()=>{const o=new Set(); for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) if (r.url.includes('/photos/')) o.add(decodeURIComponent(r.url.split('/photos/')[1])); return [...o]})()"))
    for _ in range(60):
        if pics()>=total: break
        pg.wait_for_timeout(500)
    out.append((f'build {old} has all {total} pictures saved', pics()>=total, pics()))
    # publish the current build
    subprocess.run(f"cd {NEW} && tar -c --exclude=.git . | tar -x -C {tmp}",shell=True,check=True); open(log,'w').close()
    for f in ('app.js','index.html','sw.js','app.css','data/program.json','data/howto.json'): t=time.time()+5; os.utime(tmp+'/'+f,(t,t))
    if how=='reopen':
        pg.reload()
    else:
        pg.locator('#tabs [data-v=body]').tap(); a.ev("window.__old=1"); pg.locator('[data-act=update]').tap()
        pg.wait_for_function("!window.__old && typeof VERSION!=='undefined' && document.querySelector('#view h1')", timeout=30000)
    pg.wait_for_selector('#view h1'); out.append((f'shows build {VER} straight away', a.ev('VERSION')==VER, a.ev('VERSION')))
    if how!='reopen' and old>=25: pg.wait_for_timeout(150); out.append(('says it is up to date', f'Up to date · version {VER}' in a.text('#toast'), a.text('#toast')))   # build 24's Update had no such message to hand over
    if same_helper:
        # Same sw.js, so the helper that is already running carries on. A new one taking over while the app is open is what
        # stalled the next reopen (build 27 phone, sw.js changed, Update, reopen within the minute: blank screen, in Chrome).
        pg.wait_for_timeout(1200); st=a.ev(STATE)
        out.append(('the offline helper is left alone: nothing new installs', st==f'active:activated | training-photos-1,{CACHE_NAME}', st))
        t0=time.time()
        try: pg.reload(timeout=15000); pg.wait_for_selector('#view h1',timeout=5000)
        except Exception: out.append(('reopened straight after: opens', False, 'no page after 15 s')); a.srv.terminate(); return report(False)
        out.append(('reopened straight after: opens at once', a.ev('VERSION')==VER and time.time()-t0<3, f'{time.time()-t0:.1f} s'))
    pg.wait_for_function("navigator.serviceWorker.controller && caches.keys().then(k=>k.includes('%s') && k.filter(x=>x.startsWith('training-v')).length===1)"%CACHE_NAME, timeout=30000)
    pg.wait_for_timeout(6000)   # the background picture download starts 5 s after opening
    want={f for h in json.load(open(NEW+'/data/howto.json'))['exercises'].values() for f,*_ in h.get('img',[])}
    for _ in range(180):
        if saved()==want: break
        pg.wait_for_timeout(500)
    got=saved()
    out.append((f'build {VER} has all {len(want)} of its pictures saved, and none it no longer uses', got==want, (len(got), sorted(want-got)[:3], sorted(got-want)[:3])))
    asked=[l.split('/photos/')[1].split()[0] for l in open(log) if '/photos/' in l]
    again=sorted({f for f in asked if __import__('urllib.parse').parse.unquote(f) in had})
    if how=='reopen' or old>=25: out.append(('pictures it already had are kept, not downloaded again', not again, again[:4]))
    else: out.append(('pictures are all back (the build 24 Update wipes them, so they download once more)', True, len(asked)))
    fresh={__import__('urllib.parse').parse.unquote(f) for f in asked}-had
    out.append(('each new picture is fetched once', len([f for f in asked if __import__('urllib.parse').parse.unquote(f) not in had])==len(fresh) and fresh==want-had, (len(asked), len(fresh), len(want-had))))
    fut=json.loads(a.ev(f"localStorage.getItem('day:{tomorrow}')") or 'null')
    out.append(('tomorrow is back on the plan, its note kept', fut=={'notes':'typed on a future day'}, fut))
    out.append(('log kept', 'keep me' in a.ev(f"localStorage.getItem('day:{today}')")))
    a.ctx.set_offline(True)
    try: pg.reload(timeout=15000); pg.wait_for_selector('#view h1',timeout=5000)
    except Exception: out.append(('offline: opens', False, 'no page after 15 s')); a.srv.terminate(); return report(False)
    out.append((f'offline: opens on build {VER}', a.ev('VERSION')==VER))
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
    bad=[]
    for ex in a.ev("[...new Set([...document.querySelectorAll('#overlay [data-act=howto]')].map(b=>b.dataset.ex))]"):
        a.ev("ex=>{S.stack.push({type:'howto',ex}); render();}",ex); pg.wait_for_timeout(200)
        b=a.ev("[...document.querySelectorAll('#overlay .photos img')].filter(i=>!(i.complete&&i.naturalWidth)).map(i=>i.src.split('/').pop())")
        if b: bad.append((ex,b))
        a.ev("()=>{S.stack.pop(); render();}")
    out.append(('offline: every picture in the session shows', not bad, bad[:3]))
    ex=a.ev('exportText()'); row=[l for l in ex.split('\n') if l.strip().startswith('1B ')]   # which exercise 1B is depends on the weekday the test runs on
    out.append((f'a set logged in build {old} still exports', len(row)==1 and ': 8' in row[0], row))
    a.ctx.set_offline(False)
    errs=[e for e in a.errs if 'fonts' not in e and 'ERR_INTERNET_DISCONNECTED' not in e and '403' not in e]
    out.append(('no errors on the way', not errs, errs[:4]))
    a.close(); report()
def guarded(*args, **kw):
    """A stalled page can hang the browser driver itself, so each run gets its own thread and a time limit."""
    res=[]; th=threading.Thread(target=run,args=args,kwargs=dict(kw,res=res),daemon=True); th.start(); th.join(170)
    if th.is_alive() and not res: print(f'--- {args[0]}\n   FAIL: still stuck after 170 s'); sys.stdout.flush(); return False
    return bool(res and res[0])
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else 0
    r=[]
    if n:
        for i in range(n):
            r.append(guarded(f'build 29 phone, Update button pressed (run {i+1})', 8880+2*i, 'button'))
            r.append(guarded(f'build 29 phone, app simply reopened (run {i+1})', 8881+2*i, 'reopen'))
    else:
        r=[guarded('build 29 phone, app simply reopened', 8873, 'reopen'),
           guarded('build 29 phone, Update button pressed', 8874, 'button'),
           guarded('build 28 phone, Update button pressed', 8875, 'button', 'c432d08', 28),
           guarded('build 24 phone, app simply reopened', 8871, 'reopen', '4009aaf', 24),
           guarded('build 24 phone, Update button pressed', 8872, 'button', '4009aaf', 24)]
    print('ALL OK' if all(r) else 'SOME FAILED'); sys.stdout.flush()
    os._exit(0 if all(r) else 1)
