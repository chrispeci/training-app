import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, subprocess, time, sys, re as _re
from playwright.sync_api import sync_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8765','--bind','127.0.0.1'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
errs=[]; checks=[]
def ok(name,cond,info=''):
    checks.append((name,bool(cond),info))
SEED={'settings':json.dumps({'loads':{'legPress':'30','trapBarDeadlift':'80','benchPress':'80','weightedPullUp':'10'},'loc':{'upperA':'gym'},'rungs':{'handstandWallBalance':{'r':6,'base':5}},'plyoFreq':'daily','runStage':'a','theme':'dark'}),
      'day:2026-12-16':json.dumps({'session':'skillCore','check':{'wokeAt':'6:00','backPain':4},'done':{'plyo':True,'walk':True},'sets':{'A1':['5','5']},'notes':'old day','foodExtra':'pizza'}),
      'day:2026-12-14':json.dumps({'check':{'wokeAt':'9:30','weightKg':'91','backPain':4},'sets':{'A1':['5','5','5','5']},'loads':{'A1':'10'},'end':{'finished':True}})}
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,service_workers='block')
    pg=ctx.new_page()
    pg.on('console',lambda m: errs.append('console:'+m.text) if m.type=='error' else None); pg.on('pageerror',lambda e: errs.append('pageerror:'+str(e)))
    pg.on('requestfailed',lambda r: errs.append('reqfail:'+r.url) if '127.0.0.1' in r.url else None)
    pg.on('response',lambda r: errs.append('http%d:%s'%(r.status,r.url)) if r.status>=400 and '127.0.0.1' in r.url else None)
    pg.clock.set_fixed_time('2026-12-22T10:50:00+11:00')
    pg.add_init_script("for (const [k,v] of Object.entries(%s)) if (!localStorage.getItem('seeded')) localStorage.setItem(k,v); localStorage.setItem('seeded','1');"%json.dumps(SEED))
    pg.goto('http://127.0.0.1:8765/'); pg.wait_for_selector('#view h1')
    SMALL="[...document.querySelectorAll('input:not([type=range]):not([type=checkbox]):not([type=radio]),textarea,select')].filter(e=>e.offsetParent!==null&&parseFloat(getComputedStyle(e).fontSize)<16).map(e=>(e.dataset.in||e.type||e.tagName)+':'+getComputedStyle(e).fontSize)"
    small=[]; fields=[0]
    def fcheck(where):
        r=pg.evaluate(SMALL); fields[0]+=pg.evaluate("document.querySelectorAll('input,textarea,select').length")
        if r: small.append((where,r[:4]))
    vp=pg.get_attribute('meta[name=viewport]','content'); ok('viewport blocks zoom','maximum-scale=1' in vp and 'user-scalable=no' in vp, vp)
    ta=pg.evaluate("[getComputedStyle(document.documentElement).touchAction,getComputedStyle(document.body).touchAction,getComputedStyle(document.querySelector('#view')).touchAction]"); ok('pinch and double-tap zoom off',all(x=='pan-x pan-y' for x in ta),ta)
    ok('pinch gesture blocked', pg.evaluate("(()=>{const e=new Event('gesturestart',{cancelable:true}); document.dispatchEvent(e); return e.defaultPrevented})()"))
    fcheck('morning check')
    st=json.loads(pg.evaluate("localStorage.getItem('settings')"))
    ok('migration cleared old leg loads', 'legPress' not in st['loads'] and 'trapBarDeadlift' not in st['loads'] and st['loads'].get('benchPress')=='80' and 'loc' not in st)
    ok('today is 22 Dec', '22 Dec' in pg.inner_text('#view'))
    pg.click('[data-act=saveCheck]'); pg.wait_for_selector('.sess')
    t=pg.inner_text('#view'); ok('today shows Upper A, walk, swap', all(x in t for x in ['Upper A','Morning walk','Swap with session']), t[:300])
    pg.screenshot(path=OUT+'/shot_today.png')
    # walk/ride + swap
    pg.click('[data-act=move][data-val=ride]'); ok('ride picked','Morning ride' in pg.inner_text('#view'))
    pg.click('[data-act=swapMove]'); t=pg.inner_text('#view'); ok('swap puts ride in the afternoon','Afternoon ride' in t and t.index('Upper A')<t.index('Afternoon ride'))
    pg.click('[data-act=swapMove]'); pg.click('[data-act=move][data-val=walk]'); t=pg.inner_text('#view'); ok('swap back','Morning walk' in t and t.index('Morning walk')<t.index('Upper A'))
    # Lower A swapped to the morning shows the trap-bar warning (done on today: days ahead are view-only)
    pg.click('[data-act=sheet][data-s=change]'); pg.click('[data-act=pickSession][data-id=lowerA]'); pg.wait_for_selector('#sheet:not(.on)',state='attached'); pg.wait_for_timeout(450); pg.click('[data-act=swapMove]')
    ok('leg day morning warning','wait 1–2 hours' in pg.inner_text('#view')); pg.click('[data-act=swapMove]')
    pg.click('[data-act=sheet][data-s=change]'); pg.click('[data-act=pickSession][data-id=upperA]'); pg.wait_for_selector('#sheet:not(.on)',state='attached'); pg.wait_for_timeout(450)
    expected={'2026-12-22':'Upper A','2026-12-23':'Lower A','2026-12-24':'L-sit day','2026-12-25':'Upper B','2026-12-26':'Lower B','2026-12-27':'Easy day','2026-12-28':'Upper A','2026-12-29':'Lower A','2026-12-30':'L-sit day','2026-12-31':'Upper B','2027-01-01':'Lower B','2027-01-02':'Muscle-up day','2027-01-03':'Boxing'}
    seen_ex=set(); imgs_bad=[]; stills_seen=set(); STILLS={'pikePushUpRaised','lSitTuck','seatedLegLift','scapPressDown','elephantWalk','copenhagenPlank','archerPushUp','muscleUpNegative','suitcaseCarry','neckCurl','boxSitToStand'}
    for i,(k,name) in enumerate(expected.items()):
        pg.evaluate("k=>{S.date=k; S.stack=[]; S.sheet=null; render();}",k)
        t=pg.inner_text('#view'); ok(f'{k} is {name}', name in t, t[:120])
        pg.click('[data-act=openSession]'); pg.wait_for_selector('#overlay.on')
        pg.evaluate("document.querySelectorAll('#overlay details').forEach(d=>d.open=true)")
        o=pg.inner_text('#overlay'); fcheck('session '+k)
        if k=='2026-12-24': ok('24 Dec has no hops or jog', 'Hops' not in o and 'Jog' not in o and 'Tucked L-sit' in o)
        if k=='2026-12-30': ok('30 Dec has hops and jog stage a', 'Hops' in o and 'Stage a: Jog 1 min, walk 1 min × 6' in o, o[:200])
        if k=='2026-12-22':
            ok('Upper A content', all(x.lower() in o.lower() for x in ['Superset 1 · Heavy','Superset 4 · Pump','Weighted pull-up','Bench press','Feet-raised pike push-up','Incline dumbbell curl','Triceps pushdown','rest 90 s','Wall handstand','1A','4B']), o[-400:])
            ok('bench: a kg box over each of the 3 sets, all prefilled 80', [b.input_value() for b in pg.locator('input[data-in=load][data-ex=benchPress]').all()]==['80','80','80'])
            pg.screenshot(path=OUT+'/shot_upperA.png')
            pg.fill('input[data-in=set][data-slot="1B"][data-i="0"]','8'); pg.dispatch_event('input[data-in=set][data-slot="1B"][data-i="0"]','change')
            r=pg.inner_text('#restbox'); ok('rest timer 1:30 after bench', '1:30' in r or '1:29' in r, r)
            pg.click('[data-act=stopRest]')
        if k=='2026-12-23': ok('Lower A loads from program', pg.locator('input[data-in=load][data-ex=trapBarDeadlift]').first.input_value()=='60' and pg.locator('input[data-in=load][data-ex=legPress]').first.input_value()=='65' and 'Sauna + stretches' in o and 'Neck: ear to shoulder' in o)
        ids=pg.evaluate("[...new Set([...document.querySelectorAll('#overlay [data-act=howto]')].map(b=>b.dataset.ex))]")
        for ex in ids:
            pg.evaluate("ex=>{S.stack.push({type:'howto',ex}); render(); history.replaceState({n:layers()},''); settling=false;}",ex)
            h=pg.inner_text('#overlay'); ok(f'howto {ex}', 'SET-UP' in h.upper() and 'WATCH OUT' in h.upper(), h[:80])
            if ex not in seen_ex:
                seen_ex.add(ex)
                pg.wait_for_function("[...document.querySelectorAll('#overlay .photos img')].every(i=>i.complete)")
                bad=pg.evaluate("[...document.querySelectorAll('#overlay .photos img')].filter(i=>!i.naturalWidth).map(i=>i.src)")
                if bad: imgs_bad+=bad
                if ex in STILLS:
                    info=pg.evaluate("()=>({still:!!document.querySelector('#overlay .photos.still'),n:document.querySelectorAll('#overlay .photos img').length,minw:Math.min(...[...document.querySelectorAll('#overlay .photos img')].map(i=>i.naturalWidth)),credit:document.querySelectorAll('#overlay .credit, #overlay .photos ~ p a').length,svg:[...document.querySelectorAll('#overlay .photos img')].some(i=>i.src.endsWith('.svg'))})")
                    ok(f'real stills {ex}', info['still'] and info['n']>=1 and info['minw']>=600 and info['credit']==0 and not info['svg'] and 'diagram' not in h.lower(), info)
                    stills_seen.add(ex); pg.screenshot(path=OUT+f'/shot_{ex}.png', full_page=False)
                    if ex=='muscleUpNegative':
                        pg.click('#overlay .photos figure'); pg.wait_for_selector('#viewer.on'); pg.wait_for_function("document.querySelector('#pvImg').complete && document.querySelector('#pvImg').naturalWidth>0")
                        r=pg.evaluate("(()=>{const i=document.querySelector('#pvImg').getBoundingClientRect(); const n=document.querySelector('#pvImg'); return [i.width,i.height,n.naturalWidth,n.naturalHeight,innerWidth,innerHeight]})()")
                        ok('tap opens the still full screen, whole', abs(r[0]-r[4])<1 and abs(r[0]/r[1]-r[2]/r[3])<0.02 and r[1]<=r[5], r)
                        pg.evaluate("history.back()"); pg.wait_for_function("!document.querySelector('#viewer').classList.contains('on')")
                        ok('Back closes the picture, the how-to stays', pg.evaluate("S.stack[S.stack.length-1].type")=='howto' and pg.locator('#overlay .photos figure').count()>=1)
                if ex=='benchPress': pg.screenshot(path=OUT+f'/shot_{ex}.png')
            ov=pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth || document.querySelector('#overlay').scrollWidth>document.querySelector('#overlay').clientWidth")
            ok(f'no sideways overflow {ex}', not ov)
            pg.evaluate("()=>{S.stack.pop(); render(); history.replaceState({n:layers()},''); settling=false;}")
    ok('all 11 have real stills', stills_seen==STILLS, STILLS-stills_seen); ok('no diagram files left', not pg.evaluate("Object.values(H.exercises).some(e=>e.kind==='diagram'||(e.img||[]).some(([f])=>f.endsWith('.svg')))"))
    ok('all pictures load', not imgs_bad, imgs_bad[:5]); ok('how-tos opened', len(seen_ex)>=55, len(seen_ex))
    # back routine + morning flow + library + food + body + export
    pg.evaluate("()=>{S.date='2026-12-22'; S.stack=[]; S.sheet={type:'block',b:'backRoutine'}; render();}"); ok('back routine sheet','Cat-camel' in pg.inner_text('#sheet'))
    pg.evaluate("()=>{S.sheet=null; S.stack=[{type:'howto',ex:'morningFlow'}]; render();}"); ok('morning flow list','50 tiny hops' in pg.inner_text('#overlay'))
    pg.evaluate("()=>{S.stack=[{type:'library'}]; render();}"); ok('library','Pigeon raise' in pg.inner_text('#overlay') and 'Frog' not in pg.inner_text('#overlay'))
    pg.evaluate("()=>{S.stack=[]; S.view='food'; render();}"); pg.evaluate("document.querySelectorAll('#view details').forEach(d=>d.open=true)"); ft=pg.inner_text('#view'); ok('food tab','Shopping list' in ft and 'Chicken tub' in ft and 'BBQ chicken' in ft and 'Marry' not in ft and 'Pasta' not in ft); ok('no notes box on food',pg.locator('#view textarea').count()==0); pg.screenshot(path=OUT+'/shot_food.png',full_page=True)
    pg.click('[data-act=protein]'); ft=pg.inner_text('#view'); ok('beef week','Beef mince tub' in ft and 'Chicken breast' not in ft); pg.click('[data-act=protein]')
    od=json.loads(pg.evaluate("localStorage.getItem('day:2026-12-16')")); ok('old food note moved',od['notes']=='old day\nFood: pizza' and 'foodExtra' not in od,od)
    pg.evaluate("()=>{S.view='today';S.date='2026-12-22';render();}"); ok('one notes box on today',pg.locator('#view textarea').count()==1 and 'ADDITIONAL NOTES' in pg.inner_text('#view').upper()); pg.fill('[data-in=note]','one box test'); ok('note exported','Notes: one box test' in pg.evaluate("exportText()")); fcheck('food')
    _v=str(pg.evaluate('VERSION')); pg.evaluate("()=>{S.view='body'; render();}"); bt=pg.inner_text('#view'); fcheck('body'); ok('body tab','Hops + jogs' in bt and ('Version '+_v) in bt and 'Plyos' not in bt)
    _ix=open(ROOT+'/index.html').read(); _sw=open(ROOT+'/sw.js').read(); _v=str(pg.evaluate('VERSION'))
    ok('build number is the same everywhere', _re.search(r'name="app-version" content="(\d+)"',_ix).group(1)==_v and _re.findall(r'app\.(?:css|js)\?v=(\d+)',_ix)==[_v,_v], (_v,_re.findall(r'\?v=(\d+)',_ix)))
    import hashlib as _hl
    # sw.js is left exactly as it is from build to build (see README: "The offline helper"). Any change to it, even a comment,
    # makes every phone install a new helper while the app is open, and that swap is the one thing that has stalled a reload.
    ok('sw.js untouched since build 27', _hl.sha256(_sw.encode()).hexdigest()=='0fda488ddb91978b3c33e5df4a4c866b29d5b0bfd14298be836adfe72068f32c', 'read README "The offline helper" before changing it')
    ex=pg.evaluate("exportText()"); ok('export runs with old days','Upper A' in ex and 'jog stage a' in ex and 'week before block 2' in ex, ex[:200]); open(OUT+'/export.txt','w').write(ex)
    pg.evaluate("()=>{S.view='today'; S.date='2026-12-22'; S.sheet={type:'change'}; render();}"); ok('change session lists easy day','Easy day' in pg.inner_text('#sheet') and 'Boxing' in pg.inner_text('#sheet'))
    # light theme renders
    pg.evaluate("()=>{S.sheet=null; setSetting('theme','light'); applyTheme(); S.stack=[{type:'howto',ex:'copenhagenPlank'}]; render();}"); pg.screenshot(path=OUT+'/shot_light.png')
    # knee stop: hops and jog hidden
    pg.clock.set_fixed_time('2026-12-30T10:00:00+11:00')   # a hops and jog day has to be "today" for this: days ahead are view-only
    pg.evaluate("()=>{S.stack=[]; S.date='2026-12-30'; upd(S.date,d=>{d.check={kneeSwelling:true,backPain:0}}); S.stack=[{type:'session'}]; render();}"); o=pg.inner_text('#overlay'); ok('knee stop hides hops and jog','Hops: skipped' in o and 'Jog: skipped' in o)
    pg.clock.set_fixed_time('2026-12-22T10:50:00+11:00')
    pg.evaluate("()=>{S.stack=[]; S.sheet=null; S.view='today'; S.date='2026-12-22'; render();}"); fcheck('today'); pg.evaluate("()=>{S.stack=[{type:'session'}]; render(); document.querySelectorAll('#overlay details').forEach(d=>d.open=true)}"); fcheck('session end'); ok('no field under 16px anywhere', not small and fields[0]>50, (small[:3],fields[0]))
    b.close()
finally:
    srv.terminate()
fails=[c for c in checks if not c[1]]
print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]; print('errors',errs[:10])
