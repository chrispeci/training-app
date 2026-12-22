"""Random use: thousands of taps, typed values and Back presses in no sensible order, checking after every one that
nothing has broken. This is the "press everything" pass that a tidy walk-through misses.

After every step:
- no script errors
- nothing reads "undefined", "NaN" or shows raw code
- nothing sticks out sideways
- what's open on screen matches what the app thinks is open (session, how-to, sheet, tab bar)
- still inside the app (Back never leaves it)
- no day that hasn't come yet has had anything saved to it

Run with a number to change how long it goes: python3 tests/test_monkey.py 600
"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
import json, sys, random
from hunt_lib import *
STEPS=int(sys.argv[1]) if len(sys.argv)>1 else 350
SEEDS=[int(x) for x in sys.argv[2:]] or [1,2,3,4]
TODAY='2026-12-22'
TYPED=['5','8','12','0','-3','7.5','22,5','999999','abc','','1e9',' 6 ','<b>x</b>','"quoted" & <i>tags</i>','line one\nline two','😀','0008','.5']
PICK="""()=>{
  // what a thumb could reach: the sheet if one is up, else the session or how-to, else the page and the tab bar
  const layer=document.querySelector('#sheet.on')||document.querySelector('#overlay.on');
  const roots=layer?[layer]:[document.querySelector('#view'),document.querySelector('#tabs')];
  const vis=e=>e.offsetParent!==null && !e.disabled && (!e.checkVisibility || e.checkVisibility());   // on screen: not inside a closed dropdown
  const acts=[], fields=[], sums=[];
  roots.forEach(r=>{ r.querySelectorAll('[data-act]').forEach(e=>{ if(vis(e) && !['update','reload'].includes(e.dataset.act)) acts.push(e); });
                     r.querySelectorAll('input,textarea').forEach(e=>{ if(vis(e) && !e.readOnly) fields.push(e); });
                     r.querySelectorAll('summary').forEach(e=>{ if(vis(e)) sums.push(e); }); });
  window.__acts=acts; window.__fields=fields; window.__sums=sums;
  return [acts.length, fields.length, sums.length];
}"""
CHECK="""()=>{
  const bad=[];
  const top=S.stack[S.stack.length-1], ov=document.querySelector('#overlay'), sh=document.querySelector('#sheet');
  if (ov.classList.contains('on')!==!!top) bad.push('overlay shown='+ov.classList.contains('on')+' but stack='+S.stack.length);
  const sheetShould=!!S.sheet && !(top&&top.fromSheet);
  if (sh.classList.contains('on')!==sheetShould) bad.push('sheet shown='+sh.classList.contains('on')+' but S.sheet='+JSON.stringify(S.sheet));
  if (document.body.classList.contains('ov-open')!==!!top) bad.push('tab bar state wrong');
  if (document.body.classList.contains('sheet-open')!==sh.classList.contains('on')) bad.push('page lock state wrong');
  if (document.documentElement.scrollWidth>innerWidth+1) bad.push('sideways overflow '+document.documentElement.scrollWidth);
  if (ov.scrollWidth>ov.clientWidth+1) bad.push('sideways overflow in the session');
  const txt=document.body.innerText;
  for (const b of ['undefined','NaN','[object','Invalid Date','${']) if (txt.includes(b)) bad.push('text shows '+b);
  if (!document.querySelector('#view').innerText.trim()) bad.push('blank page');
  const t=today(); const fut={};
  for (let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); if(k.startsWith('day:') && k.slice(4)>t) fut[k]=localStorage.getItem(k); }
  return {bad, fut:JSON.stringify(fut), where:S.view+' '+S.date+' ['+S.stack.map(x=>x.type).join('>')+'] sheet='+(S.sheet?S.sheet.type:'-')};
}"""
def run(seed_no, port):
    rnd=random.Random(seed_no)
    chk=lambda: json.dumps({'check':{'wokeAt':'6:00','weightKg':str(round(90+rnd.random()*2,1)),'backPain':rnd.randint(0,10),'kneeSwelling':rnd.random()<.15}})
    seed={('day:2026-12-%02d'%n): chk() for n in range(12,23) if rnd.random()<.8}
    seed['day:'+TODAY]=chk()
    seed['day:2026-12-24']=json.dumps({'notes':'left over from before the lock','move':'ride'})   # a future day with something on it
    seed['settings']=json.dumps({'theme':rnd.choice(['dark','light','auto']),'appts':'2027-01-20 | 9 am | Test'})
    a=App(seed=seed,port=port,w=rnd.choice([320,375,390,430])); pg=a.pg
    pg.goto('about:blank'); pg.goto(a.url); pg.wait_for_selector('#view h1')
    log=[]; problems=[]; fut0=None; counts={}
    for step in range(STEPS):
        n_acts,n_fields,n_sums=a.ev(PICK)
        r=rnd.random()
        try:
            if r<0.62 and n_acts:
                i=rnd.randrange(n_acts); what=a.ev("i=>{const e=window.__acts[i]; const d=e.dataset; const s=d.act+(d.v?':'+d.v:'')+(d.s?':'+d.s:'')+(d.k?':'+d.k:'')+(d.val?':'+d.val:'')+(d.id?':'+d.id:'')+(d.n?':'+d.n:''); e.click(); return s;}",i)
            elif r<0.80 and n_fields:
                i=rnd.randrange(n_fields); v=rnd.choice(TYPED)
                what=a.ev("([i,v])=>{const e=window.__fields[i]; if(e.type==='time') v=['06:00','05:45','','23:59','00:00'][v.length%5]; if(e.type==='range') v=String(v.length%11); e.focus(); e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); e.blur(); return 'type '+(e.dataset.in||e.dataset.f||e.id||e.type)+'='+JSON.stringify(v);}",[i,v])
            elif r<0.86 and n_sums:
                i=rnd.randrange(n_sums); what=a.ev("i=>{const e=window.__sums[i]; e.click(); return 'dropdown '+e.textContent.trim().slice(0,20);}",i)
            elif r<0.94:
                # the phone's own back gesture. Only with something open: with nothing open it leaves any web page, by design.
                what='back (phone gesture)' if a.ev("()=>{ if(S.stack.length||S.sheet){ history.back(); return true } return false }") else 'back gesture skipped, nothing open'
            elif r<0.97:
                what='app to background and back'; a.ev("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange')); Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'));}")
            else:
                what='double tap';
                if n_acts: i=rnd.randrange(n_acts); what+=' '+a.ev("i=>{const e=window.__acts[i]; e.click(); if(e.isConnected) e.click(); return e.dataset.act;}",i)
        except Exception as e:
            what='(step raised) '+str(e)[:80]
        pg.wait_for_timeout(160 if any(x in what for x in ('back','pickSession','finish','restore')) else 25)   # a real thumb can't follow a closing screen faster than this
        log.append(what); counts[what.split(':')[0].split(' ')[0]]=counts.get(what.split(':')[0].split(' ')[0],0)+1
        if '127.0.0.1' not in pg.url:
            problems.append((step,'LEFT THE APP after: '+' → '.join(log[-4:]))); break
        try: c=a.ev(CHECK)
        except Exception as e:
            problems.append((step,'check failed: '+str(e)[:100]+' after '+' → '.join(log[-4:]))); break
        if fut0 is None: fut0=c['fut']
        if c['fut']!=fut0: problems.append((step,'a future day was written to after: '+' → '.join(log[-4:]),c['fut'][:200])); fut0=c['fut']
        if c['bad']: problems.append((step,c['bad'],c['where'],' → '.join(log[-4:])))
        errs=[e for e in a.errs if 'Service Worker' not in e and 'Access is denied' not in e and 'clipboard' not in e.lower() and 'Document is not focused' not in e
              and 'cannot be parsed' not in e and 'does not conform' not in e]   # the test forcing text into a number box, which a phone keypad can't do
        if errs: problems.append((step,'script error: '+errs[0][:160],' → '.join(log[-4:]))); a.errs.clear()
        if len(problems)>6: break
    # and afterwards the app still works normally
    if '127.0.0.1' in pg.url:
        for _ in range(6):
            a.ev("back()"); pg.wait_for_timeout(700)      # the app's own Back button, pressed until nothing is left open, and then some
            if '127.0.0.1' not in pg.url: problems.append(('end','LEFT THE APP on the Back button with nothing open')); break
        else:
            a.ev("()=>{S.stack=[]; S.sheet=null; S.view='today'; S.date=today(); render();}")
            t=a.text()
            if not (t.startswith('Today') and '22 Dec' in t): problems.append(('end','Today does not render',t[:80]))
            try: a.ev("exportText()")
            except Exception as e: problems.append(('end','the copied log fails: '+str(e)[:120]))
    a.close()
    return problems, counts
if __name__=='__main__':
    total=0; allp=[]
    for i,sd in enumerate(SEEDS):
        p,c=run(sd,8960+i); total+=sum(c.values()); allp+=[(sd,)+x for x in p]
        print(f'run {sd}: {sum(c.values())} random steps, {len(p)} problems', dict(sorted(c.items(),key=lambda x:-x[1])[:8]))
    print(total,'steps,',len(allp),'problems'); [print('PROBLEM',x) for x in allp[:12]]
