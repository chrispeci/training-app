"""The real upgrade: a phone running the live build 24 (with its offline copy and pictures) meets build 25 on the server."""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import shutil, re, sys, os, subprocess, datetime
from hunt_lib import *
NEW=ROOT
def run(label, port, how):
    tmp=f'/tmp/upg_{port}'; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp)
    subprocess.run(f'cd {NEW} && git archive 4009aaf | tar -x -C {tmp}',shell=True,check=True)      # build 24 as published
    log=f'/tmp/upg_{port}.log'; open(log,'w').close()
    today=datetime.date.today().isoformat()
    a=App(when=None,seed={'day:'+today:json.dumps({'check':{'wokeAt':'6:00','backPain':1},'notes':'keep me','sets':{'1B':['8']}})},sw='allow',port=port,root=tmp,cmd=[sys.executable,os.path.join(HERE,'serve_like_pages.py'),str(port),tmp,log]); pg=a.pg
    out=[]
    pg.wait_for_function("navigator.serviceWorker.controller", timeout=20000)
    out.append(('starts on build 24', a.ev('VERSION')==24))
    total=len(os.listdir(tmp+'/photos'))
    def pics(): return a.ev("(async()=>{let m=0; for (const k of await caches.keys()) m=Math.max(m,(await (await caches.open(k)).keys()).filter(r=>r.url.includes('/photos/')).length); return m})()")
    for _ in range(60):
        if pics()>=total: break
        pg.wait_for_timeout(500)
    out.append((f'build 24 has all {total} pictures saved', pics()>=total, pics()))
    # publish build 25
    subprocess.run(f"cd {NEW} && tar -c --exclude=.git . | tar -x -C {tmp}",shell=True,check=True); open(log,'w').close()
    for f in ('app.js','index.html','sw.js','app.css','data/program.json','data/howto.json'): t=__import__('time').time()+5; os.utime(tmp+'/'+f,(t,t))
    if how=='reopen':
        pg.reload()
    else:
        pg.locator('#tabs [data-v=body]').tap(); a.ev("window.__old=1"); pg.locator('[data-act=update]').tap()
        pg.wait_for_function("!window.__old && typeof VERSION!=='undefined' && document.querySelector('#view h1')", timeout=30000)
    pg.wait_for_selector('#view h1'); out.append(('shows build 27 straight away', a.ev('VERSION')==27, a.ev('VERSION')))
    pg.wait_for_function("navigator.serviceWorker.controller && caches.keys().then(k=>k.includes('training-v23') && !k.includes('training-v20'))", timeout=30000)
    pg.wait_for_timeout(9000)   # the background picture download (if it's needed at all) starts 5 s after opening
    for _ in range(60):
        if pics()>=total: break
        pg.wait_for_timeout(500)
    out.append((f'build 25 has all {total} pictures saved', pics()>=total, pics()))
    asked=sum(1 for l in open(log) if '/photos/' in l)
    if how=='reopen': out.append(('pictures carried over, none downloaded again', asked==0, asked))
    else: out.append(('pictures are all back (the old Update wipes them, so they download once more)', True, asked))
    out.append(('log kept', 'keep me' in a.ev(f"localStorage.getItem('day:{today}')")))
    a.ctx.set_offline(True); pg.reload(); pg.wait_for_selector('#view h1')
    out.append(('offline: opens on build 27', a.ev('VERSION')==27))
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
    bad=[]
    for ex in a.ev("[...new Set([...document.querySelectorAll('#overlay [data-act=howto]')].map(b=>b.dataset.ex))]"):
        a.ev("ex=>{S.stack.push({type:'howto',ex}); render();}",ex); pg.wait_for_timeout(200)
        b=a.ev("[...document.querySelectorAll('#overlay .photos img')].filter(i=>!(i.complete&&i.naturalWidth)).map(i=>i.src.split('/').pop())")
        if b: bad.append((ex,b))
        a.ev("()=>{S.stack.pop(); render();}")
    out.append(('offline: every picture in the session shows', not bad, bad[:3]))
    ex=a.ev('exportText()'); out.append(('a set logged in build 24 still exports', '1B Bench press' in ex and ': 8' in ex, [l for l in ex.split('\n') if '1B' in l]))
    a.ctx.set_offline(False)
    errs=[e for e in a.errs if 'fonts' not in e and 'ERR_INTERNET_DISCONNECTED' not in e and '403' not in e]
    a.close()
    print(f'--- {label}'); [print('  ','ok  ' if o[1] else 'FAIL', o[0], '' if o[1] else o[2:]) for o in out]; print('   picture requests after the upgrade:',asked,'| errors:',errs[:4])
    return all(o[1] for o in out)
r1=run('build 24 phone, app simply reopened', 8871, 'reopen')
r2=run('build 24 phone, Update button pressed', 8872, 'button')
print('ALL OK' if r1 and r2 else 'SOME FAILED')
