"""The Update button, against a server that behaves like GitHub Pages (10-minute browser cache), with the real offline helper running."""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import shutil, re, sys, os, subprocess, datetime
from hunt_lib import *
_tick=[0]
def touch_later(path):
    # web servers date files to the second; two edits inside one second look unchanged to "has this changed?" requests
    _tick[0]+=3; t=__import__('time').time()+_tick[0]; os.utime(path,(t,t))
def bump(tmp, sw=True, data=None):
    try: return _bump(tmp, sw, data)
    finally:
        for f in ('app.js','index.html','sw.js','data/program.json'): touch_later(tmp+'/'+f)
def _bump(tmp, sw=True, data=None):
    s=open(tmp+'/app.js').read(); cur=int(re.search(r'const VERSION = (\d+)',s).group(1)); open(tmp+'/app.js','w').write(s.replace(f'const VERSION = {cur};',f'const VERSION = {cur+1};'))
    s=open(tmp+'/index.html').read()
    if f'?v={cur}' in s: open(tmp+'/index.html','w').write(s.replace(f'?v={cur}',f'?v={cur+1}').replace(f'name="app-version" content="{cur}"',f'name="app-version" content="{cur+1}"'))
    if sw:
        s=open(tmp+'/sw.js').read(); v=int(re.search(r'training-v(\d+)',s).group(1)); open(tmp+'/sw.js','w').write(s.replace(f'training-v{v}',f'training-v{v+1}'))
    if data:
        s=open(tmp+'/data/program.json').read(); assert data[0] in s; open(tmp+'/data/program.json','w').write(s.replace(data[0],data[1],1))
    return cur+1
def version(a):
    a.pg.wait_for_selector('#view h1, #view .alert',timeout=15000)
    return a.ev("typeof VERSION==='undefined'?null:VERSION")
def press_update(a, expect_reload=True):
    pg=a.pg
    if a.ev("S.view")!='body': pg.locator('#tabs [data-v=body]').tap()
    a.ev("window.__old=1")
    pg.locator('[data-act=update]').tap()
    if expect_reload:
        pg.wait_for_function("!window.__old && typeof VERSION!=='undefined' && document.querySelector('#view h1')", timeout=30000)
def run(src, label, port, sw='allow'):
    tmp=f'/tmp/appcopy_{port}'; shutil.rmtree(tmp,ignore_errors=True); shutil.copytree(src,tmp,ignore=shutil.ignore_patterns('.git'))
    log=f'/tmp/srv_{port}.log'; open(log,'w').close()
    today=datetime.date.today().isoformat()
    a=App(when=None,seed={'day:'+today:json.dumps({'check':{'wokeAt':'6:00','backPain':1},'notes':'keep me'})},sw=sw,port=port,root=tmp,cmd=[sys.executable,os.path.join(HERE,'serve_like_pages.py'),str(port),tmp,log]); pg=a.pg
    out=[]; base=version(a)
    if sw=='allow':
        pg.wait_for_function("navigator.serviceWorker.controller", timeout=20000); pg.wait_for_timeout(800)
        # no signal: Update must say so and leave everything as it was
        a.ctx.set_offline(True); press_update(a, expect_reload=False); pg.wait_for_timeout(1200)
        out.append(('offline: says no connection, app untouched', 'No connection' in a.text('#toast') and version(a)==base and len(a.ev("caches.keys()"))>=1 and a.ev("navigator.serviceWorker.getRegistrations().then(r=>r.length)")==1, a.text('#toast')))
        pg.reload(); out.append(('offline: app still opens', version(a)==base and 'keep me' in a.ev(f"localStorage.getItem('day:{today}')")))
        a.ctx.set_offline(False)
    # three updates one straight after another, each a different kind of change
    v=bump(tmp, sw=False); press_update(a); got=version(a); out.append((f'1st update (script only): shows {v}', got==v, got))
    pg.wait_for_timeout(150); out.append(('says it is up to date', f'Up to date · version {v}' in a.text('#toast'), a.text('#toast')))
    v=bump(tmp, sw=True); press_update(a); got=version(a); out.append((f'2nd update straight after (script + offline helper): shows {v}', got==v, got))
    nm=a.ev("P.sessions[sessionIdFor(today())].name")   # today's session, whichever weekday the test runs on
    v=bump(tmp, sw=False, data=(f'"name": "{nm}"',f'"name": "{nm} changed"')); press_update(a); got=version(a)
    pg.locator('#tabs [data-v=today]').tap(); pg.wait_for_timeout(100)
    out.append((f'3rd update straight after (script + program): shows {v} and the new program', got==v and f'{nm} changed' in a.text(), (got, nm, f'{nm} changed' in a.text())))
    out.append(('log is kept through updates', 'keep me' in a.ev(f"localStorage.getItem('day:{today}')")))
    # plain reopen after a change: picks it up without pressing anything
    v=bump(tmp, sw=False); pg.reload(); got=version(a); out.append((f'reopening the app picks up a new version by itself: {v}', got==v, got))
    if sw=='allow':
        pg.wait_for_timeout(1500)
        ks=sorted(a.ev("caches.keys()")); out.append(('one app copy and one picture copy, helper still registered', len(ks)==2 and ks[0]=='training-photos-1' and ks[1].startswith('training-v') and a.ev("navigator.serviceWorker.getRegistrations().then(r=>r.length)")==1, ks))
        urls=a.ev("(async()=>{const o={}; for (const k of await caches.keys()) o[k]=(await (await caches.open(k)).keys()).map(r=>r.url.replace(location.origin,'')); return o})()")
        app=[u for k,v in urls.items() if k.startswith('training-v') for u in v]; pics=urls.get('training-photos-1',[])
        out.append(('app copy holds one entry per file, nothing with ?v= or ?fresh=', sorted(app)==sorted(['/','/index.html','/app.css','/app.js','/manifest.webmanifest','/data/program.json','/data/howto.json','/icons/icon-192.png']), sorted(app)))
        out.append(('picture copy holds only pictures, icons and fonts', all(('/photos/' in u or '/icons/' in u or 'fonts.g' in u) for u in pics), [u for u in pics if not ('/photos/' in u or '/icons/' in u or 'fonts.g' in u)][:3]))
        total=len(os.listdir(tmp+'/photos'))
        def pics(): return a.ev("(async()=>{const c=await caches.open('training-photos-1'); return (await c.keys()).filter(r=>r.url.includes('/photos/')).length})()")
        for _ in range(40):
            if pics()>=total: break
            pg.wait_for_timeout(500)
        seen={}
        for l in open(log):
            if '/photos/' in l: seen[l.split(' ')[0]]=seen.get(l.split(' ')[0],0)+1
        out.append((f'all {total} pictures saved, each downloaded once across four updates', pics()>=total and len(seen)==total and max(seen.values())==1, (pics(),len(seen),max(seen.values() or [0]))))
        a.ctx.set_offline(True); pg.reload(); got=version(a); out.append(('offline after all that: opens on the newest version', got==v, got)); a.ctx.set_offline(False)
    errs=[e for e in a.errs if 'fonts' not in e and 'ERR_INTERNET_DISCONNECTED' not in e and '403' not in e and 'Service Worker registration blocked' not in e]
    fresh=sum(1 for l in open(log) if 'fresh=' in l)
    a.close()
    print(f'--- {label}'); [print('  ','ok  ' if o[1] else 'FAIL', o[0], '' if o[1] else o[2:]) for o in out]; print('   requests marked fresh that reached the server:',fresh,'| errors:',errs[:4])
    return all(o[1] for o in out)
if __name__=='__main__':
    which=sys.argv[1] if len(sys.argv)>1 else 'new'
    if which=='old':
        old='/tmp/app_build24'; shutil.rmtree(old,ignore_errors=True); os.makedirs(old)
        subprocess.run(f'cd {ROOT} && git archive 4009aaf | tar -x -C {old}',shell=True,check=True)
        run(old,'build 24 (before the fix), offline helper on',8861)
    else:
        r1=run(ROOT,f'build {VER}, offline helper on',8862)
        r2=run(ROOT,f'build {VER}, offline helper off',8863,sw='block')
        print('ALL OK' if r1 and r2 else 'SOME FAILED')
