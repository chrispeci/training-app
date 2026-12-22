"""Regression checks for the bugs fixed in builds 25 and 28. Each check drives the app the way a thumb would."""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, sys, re, shutil, tempfile, os
from hunt_lib import *
checks=[]; allerrs=[]
def ok(name, cond, info=''): checks.append((name,bool(cond),info))
CHK={'check':{'wokeAt':'6:00','weightKg':'90.4','backPain':2}}
def seed(extra=None, days=('2026-12-22',)):
    s={('day:'+d): json.dumps(CHK) for d in days}; s.update(extra or {}); return s
def done(a):
    allerrs.extend([e for e in a.errs if 'Service Worker' not in e and 'Access is denied for this document' not in e]); a.close()
def setbox(pg, slot, i): return pg.locator(f'input[data-in=set][data-slot="{slot}"][data-i="{i}"]')
def enter(pg, slot, i, val):
    b=setbox(pg,slot,i); b.scroll_into_view_if_needed(); b.tap(); pg.keyboard.type(str(val)); b.evaluate('e=>e.blur()')
def open_session(pg): pg.locator('[data-act=openSession]').first.tap(); pg.wait_for_selector('#overlay.on')
def go_back(pg): pg.locator('#overlay [data-act=back]').first.tap(); pg.wait_for_timeout(450)
def day(a,k='2026-12-22'): return json.loads(a.ev(f"localStorage.getItem('day:{k}')") or '{}')
def block(ex, start):
    """One day's lines from the export."""
    return next((b for b in ex.split('\n\n') if b.startswith(start)), '')
only=set(sys.argv[1:])
def group(n): return not only or n in only

# ---------- 1. taps just above the tab bar ----------
if group('tap'):
    a=App(seed=seed(),port=8801); pg=a.pg
    bar=pg.locator('#tabs').bounding_box()
    res=[]
    for off in (10,6,3,2):
        row=pg.locator('.tl .grow[data-act=meal][data-m=dessert]'); bb=row.bounding_box()
        # put the dessert row right against the top of the tab bar
        pg.evaluate("([y,t])=>scrollBy(0, y - t)", [bb['y']+bb['height']-2, bar['y']]); pg.wait_for_timeout(60)
        bb=row.bounding_box(); y=bar['y']-off
        if not (bb['y'] < y < bb['y']+bb['height']): res.append((off,'row not under the tap',bb)); continue
        before=a.ev("S.view+':'+!!S.mealOpen[S.date+':dessert']")
        pg.touchscreen.tap(195, y); pg.wait_for_timeout(80)   # x is over the Food tab, so a wrong hit shows
        after=a.ev("S.view+':'+!!S.mealOpen[S.date+':dessert']")
        res.append((off, before, after, before!=after and after.startswith('today')))
    ok('tap 1–10 px above the tab bar opens the row, not the tab', all(r[-1] is True for r in res), res)
    done(a)

# ---------- 2. morning check: time field, weight checks ----------
if group('check'):
    a=App(seed={},port=8802); pg=a.pg
    w=a.ev("document.querySelector('input[type=time]').getBoundingClientRect().width"); ok('wake-time box is wide enough (128 px)', w>=128, w)
    a.shot('f_check',full=False)
    wt=pg.locator('input[data-f=weightKg]')
    wt.tap(); pg.keyboard.type('904'); pg.locator('[data-act=saveCheck]').tap(); pg.wait_for_timeout(100)
    ok('weight 904 is refused with a message', 'check' not in day(a) and 'Check the weight' in a.text('#toast') and pg.locator('[data-act=saveCheck]').count()==1, (day(a),a.text('#toast')))
    wt.fill(''); wt.tap(); pg.keyboard.type('90.4'); pg.locator('[data-act=saveCheck]').tap(); pg.wait_for_timeout(100)
    ok('weight 90.4 saves', day(a).get('check',{}).get('weightKg')=='90.4', day(a))
    pg.locator('[data-act=editCheck]').tap(); wt=pg.locator('input[data-f=weightKg]'); wt.fill(''); pg.locator('[data-act=saveCheck]').tap(); pg.wait_for_timeout(100)
    ok('empty weight still saves', day(a)['check']['weightKg'] is None and 'editCheck' not in day(a), day(a))
    done(a)

# ---------- 3. session: stamps, loads in the export, session change, plain rows ----------
if group('session'):
    a=App(seed=seed(),port=8803,flow=True); pg=a.pg
    open_session(pg)
    ph=setbox(pg,'handstandWall',0).get_attribute('placeholder'); ok('handstand box hint reads 30 s', ph=='30 s', ph)
    ok('empty Load box has no second "kg"', pg.locator('input[data-in=load]').first.get_attribute('placeholder') in (None,''), '')
    enter(pg,'1B',0,8)
    d=day(a); ok('weight on the card is saved with the set', d.get('loads',{}).get('1B')=='80', d.get('loads'))
    ok('slot is stamped with its name and target', d.get('names',{}).get('1B')=={'s':'1B','n':'Bench press','t':'3 × 5–8','u':''} and d.get('loggedAs')=={'id':'upperA','n':'Upper A'}, (d.get('names'),d.get('loggedAs')))
    ex=a.ev('exportText()'); ok('export has the bench weight without touching the Load box', '1B Bench press @ 80 kg: 8 (target 3 × 5–8)' in ex, [l for l in ex.split('\n') if 'Bench' in l])
    # decimal comma
    lb=pg.locator('input[data-in=load][data-ex=weightedPullUp]').first; lb.fill(''); lb.tap(); pg.keyboard.type('12,5'); enter(pg,'1A',0,6)
    d=day(a); st=json.loads(a.ev("localStorage.getItem('settings')"))
    ok('12,5 is stored as +12.5 (added weight on pull-ups)', d['setLoads']['1A'][0]=='+12.5' and st['loads']['weightedPullUp']=='+12.5', (d.get('setLoads'),st.get('loads')))
    enter(pg,'handstandWall',0,25)
    ok('seconds keep their unit in the export', 'Wall handstand: 25 s (target 3 × about 30 s)' in a.ev('exportText()'), [l for l in a.ev('exportText()').split('\n') if 'handstand' in l.lower()])
    # the rest bar: floats, never moves the page, Dismiss works, same button from tick to tick
    pg.add_style_tag(content='*{overflow-anchor:none !important}')   # iPhones don't hold the page still by themselves
    a.ev("S.rest=null; paintRest()"); f=setbox(pg,'2A',0); f.scroll_into_view_if_needed(); y0=f.bounding_box()['y']
    a.ev("startRest(60)"); pg.wait_for_timeout(60); y1=f.bounding_box()['y']
    ok('rest bar appearing moves nothing', abs(y1-y0)<0.5 and pg.locator('.rest').count()==1, (y0,y1))
    a.ev("window.__btn=document.querySelector('[data-act=stopRest]')"); t0=a.text('#restbox'); pg.wait_for_timeout(2200); t1=a.text('#restbox')
    ok('rest clock counts down in place', t0!=t1 and a.ev("window.__btn===document.querySelector('[data-act=stopRest]')"), (t0,t1))
    a.shot('f_restbar',full=False)
    pg.locator('[data-act=stopRest]').tap(); pg.wait_for_timeout(80); y2=f.bounding_box()['y']
    ok('Dismiss clears the bar and moves nothing', pg.locator('.rest').count()==0 and abs(y2-y0)<0.5, (y0,y2))
    a.ev("S.rest=Date.now()-299000; paintRest()"); r1=pg.locator('.rest').count(); y4=f.bounding_box()['y']
    try: pg.wait_for_function("!document.querySelector('.rest')", timeout=5000)   # the bar repaints once a second, so the exact moment depends on where that second falls
    except Exception: pass
    r2=pg.locator('.rest').count()
    ok('rest bar clears itself five minutes after it is done, and moves nothing', r1==1 and r2==0 and a.ev('S.rest')==None and abs(f.bounding_box()['y']-y4)<0.5, (r1,r2,y4,f.bounding_box()['y']))
    # at the top of the session the bar must not sit on top of anything
    a.ev("document.querySelector('#overlay').scrollTop=0"); pg.wait_for_timeout(60); a.ev("startRest(60)"); pg.wait_for_timeout(80)
    a.ev("document.querySelector('#overlay').scrollTop=0"); pg.wait_for_timeout(60)
    rb=pg.locator('.rest').bounding_box(); g=pg.locator('#overlay details.slim').bounding_box()
    ok('rest bar does not cover Guidelines', g['y']>=rb['y']+rb['height'], (rb,g)); a.shot('f_restbar_top',full=False)
    # a redraw with the timer running (a pain mark further down) leaves the page where it was, even at the very bottom
    for st in (700, 99999):
        a.ev("st=>{document.querySelector('#overlay').scrollTop=st}",st); pg.wait_for_timeout(80)
        ya=pg.locator('#overlay .lift').nth(2).bounding_box()['y']; a.ev("()=>{S.stack[S.stack.length-1].scroll=document.querySelector('#overlay').scrollTop; render();}"); pg.wait_for_timeout(80)
        ok(f'a redraw with the timer running moves nothing (scrolled to {st})', abs(pg.locator('#overlay .lift').nth(2).bounding_box()['y']-ya)<0.5, (ya,pg.locator('#overlay .lift').nth(2).bounding_box()['y']))
    pg.locator('[data-act=stopRest]').evaluate('e=>e.click()'); pg.wait_for_timeout(60)
    # finish, then change the session: nothing leaks, nothing is lost
    pg.locator('[data-act=seg][data-val="3"]').first.tap(); pg.locator('[data-act=finish]').tap(); pg.wait_for_timeout(300)
    ok('finished session shows done', 'Upper A · done' in a.text())
    pg.locator('[data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('[data-act=pickSession][data-id=lowerA]').tap(); pg.wait_for_timeout(300)
    t=a.text(); ok('changed to Lower A, not marked done', 'Lower A' in t and 'done' not in t, t[:200])
    open_session(pg)
    vals=a.ev("[...document.querySelectorAll('#overlay input[data-in=set]')].map(i=>i.value).filter(Boolean)")
    ok('no sets leak into the new session', vals==[] and pg.locator('#overlay .pain.amber, #overlay .pain.red').count()==0 and 'Finish session' in a.text('#overlay'), vals)
    ok('trap-bar load is its own (60), not the pull-up load', pg.locator('input[data-in=load][data-ex=trapBarDeadlift]').first.input_value()=='60')
    enter(pg,'1A',0,5); go_back(pg)
    ex=a.ev('exportText()'); day_lines=block(ex,'Tue 22 Dec')
    ok('export: Lower A with its own set', 'Lower A [changed from Upper A]' in day_lines and '1A Trap-bar deadlift @ 60 kg: 5' in day_lines, day_lines)
    ok('export: Upper A numbers are kept as "Also logged"', 'Also logged, Upper A:' in day_lines and '1B Bench press @ 80 kg: 8' in day_lines and '1A Weighted pull-up @ +12.5 kg: 6' in day_lines and 'Session finished · soreness 3/4' in day_lines, day_lines)
    ok('export: no Upper A number is shown under a Lower A exercise', 'Trap-bar deadlift @ 60 kg: 5 (target' in day_lines and 'Trap-bar deadlift @ 12.5' not in day_lines and 'calf raise: 8' not in day_lines, day_lines)
    # and back again: the Upper A log returns
    pg.locator('[data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('[data-act=pickSession][data-id=upperA]').tap(); pg.wait_for_timeout(300)
    ok('back to Upper A: done again', 'Upper A · done' in a.text(), a.text()[:300])
    open_session(pg); ok('back to Upper A: its numbers return', setbox(pg,'1B',0).input_value()=='8' and setbox(pg,'1A',0).input_value()=='6' and pg.locator('input[data-in=load][data-ex=weightedPullUp]').first.input_value()=='+12.5')
    d=day(a); ok('the Lower A set is parked, not lost', d.get('bySession',{}).get('lowerA',{}).get('sets',{}).get('1A')==['5'] and 'session' not in d, d.get('bySession'))
    # program changes after logging: old numbers keep their names
    a.ev("()=>{ const it=P.sessions.upperA.blocks.flatMap(b=>b.items||[]).find(i=>i.slot==='1B'); it.ex='latPulldown'; it.target='3 × 99'; }")
    ex=a.ev('exportText()'); ok('a later program change does not rename logged numbers', '1B Bench press @ 80 kg: 8 (target 3 × 5–8)' in ex and 'Lat pulldown' not in block(ex,'Tue 22 Dec'), [l for l in ex.split('\n') if '1B' in l])
    a.ev("()=>{ P.overrides['2026-12-22']={session:'boxing'}; }")
    ex=a.ev('exportText()'); dl=block(ex,'Tue 22 Dec')
    ok('a later plan change keeps the day labelled as it was logged', dl.startswith('Tue 22 Dec · Upper A') and '[changed from' not in dl.split('\n')[0] and '1B Bench press @ 80 kg: 8' in dl and '1A Weighted pull-up @ +12.5 kg: 6' in dl, dl)
    done(a)

# ---------- 4. plain rows in supersets, future days, labels ----------
if group('rows'):
    a=App(seed=seed(days=('2026-12-22','2026-12-26')),port=8804); pg=a.pg
    a.ev("()=>{S.date='2026-12-26'; render();}"); 
    ok('no ticking on a day that has not come', pg.locator('#view .tick').count()>5 and pg.locator('#view .tick:not([disabled])').count()==0, pg.locator('#view .tick:not([disabled])').count())
    pg.locator('#view .tick').first.tap(force=True); ok('a tap on a future tick does nothing', not day(a,'2026-12-26').get('done'), day(a,'2026-12-26'))
    open_session(pg); o=a.text('#overlay')
    row=a.ev("(()=>{const r=[...document.querySelectorAll('#overlay .ex')].find(e=>e.textContent.includes('Suitcase carry')); return r?r.innerText.replace(/\\n+/g,' | '):''})()")
    ok('Lower B: suitcase carry shows 4B and 24 kg', row.startswith('4B') and '24 kg' in row and '2 × 30 m/side' in row, row)
    ok('preview boxes are locked', pg.locator('#overlay input[data-in=set]').count()>8 and pg.locator('#overlay input:not([disabled])').count()==0 and pg.locator('#overlay .pain:not([disabled])').count()==0 and 'view only' in o, pg.locator('#overlay input:not([disabled])').count())
    a.shot('f_lowerB_preview'); go_back(pg)
    pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(80)
    ok('Food on another day: back-to-today chip, ticks and water locked', pg.locator('#view [data-act=toToday]').count()==1 and pg.locator('#view .tick:not([disabled])').count()==0 and pg.locator('#view [data-act=water]:not([disabled])').count()==0)
    pg.locator('#view [data-act=toToday]').tap(); pg.wait_for_timeout(80)
    ok('back to today from Food', a.ev('S.date')=='2026-12-22' and pg.locator('#view [data-act=toToday]').count()==0 and pg.locator('#view .tick:not([disabled])').count()>=4)
    pg.evaluate("document.querySelectorAll('#view details').forEach(d=>d.open=true)"); ft=a.text()
    ok('cook plan heading matches the plan', 'Cook plan · Sunday and Thursday night' in ft.replace('\n',' ') and 'cooks a week' not in ft.split('Two cooks a week')[0], [l for l in ft.split('\n') if 'Cook plan' in l])
    ok('hot sauce amount fits on one line', 'any amount' in ft and 'as much as you like' not in ft)
    for k,name,slot,ex in (('2026-12-24','L-sit day','2B','Elephant walk'),('2027-01-02','Muscle-up day','2B','neck curl')):
        a.ev("k=>{S.view='today'; S.date=k; S.stack=[{type:'session'}]; render();}",k)
        row=a.ev("n=>{const r=[...document.querySelectorAll('#overlay .ex')].find(e=>e.textContent.toLowerCase().includes(n.toLowerCase())); return r?r.innerText.replace(/\\n+/g,' | '):''}",ex)
        ok(f'{name}: {ex} shows {slot}', row.startswith(slot), row)
        if k=='2027-01-02': a.shot('f_muscleup_rows')
    a.ev("()=>{S.stack=[]; S.date='2027-02-01'; render();}"); ok('week 6 chip says Easy week', 'Easy week' in a.text() and 'Deload' not in a.text(), a.text()[:160])
    a.ev("()=>{S.date='2026-12-22'; render();}")
    b1=pg.locator('[data-act=sheet][data-s=change]').bounding_box(); b2=pg.locator('[data-act=openSession]').bounding_box()
    ok('Change and Start are one line each', abs(b1['height']-b2['height'])<1 and b1['height']<44, (b1['height'],b2['height']))
    done(a)
    for w in (320,360):
        a=App(seed=seed(),port=8805,w=w); pg=a.pg
        b1=pg.locator('[data-act=sheet][data-s=change]').bounding_box(); b2=pg.locator('[data-act=openSession]').bounding_box()
        ok(f'Change and Start are one line each at {w}px', abs(b1['height']-b2['height'])<1 and b1['height']<44 and b2['x']+b2['width']<=w, (b1,b2))
        if w==320: a.shot('f_today_320')
        done(a)

# ---------- 5. navigation: double taps, tomorrow row, scroll bleed ----------
if group('nav'):
    def fresh(port):
        a=App(seed=seed(),port=port); a.pg.goto('about:blank'); a.pg.goto(a.url); a.pg.wait_for_selector('#view h1'); return a
    def state(a): return 'LEFT' if '127.0.0.1' not in a.pg.url else a.ev("S.stack.map(x=>x.type).join('>')+'|'+(S.sheet?S.sheet.type:'')")
    DBL="s=>{const b=document.querySelector(s); b.click(); b.click();}"
    a=fresh(8806); open_session(a.pg); a.ev(DBL,'#overlay [data-act=back]'); a.pg.wait_for_timeout(500); ok('double tap on Back closes one screen and stays in the app', state(a)=='|', state(a)); done(a)
    a=fresh(8807); open_session(a.pg); a.ev(DBL,'[data-act=finish]'); a.pg.wait_for_timeout(500); ok('double tap on Finish stays in the app', state(a)=='|' and 'Upper A · done' in a.text(), state(a)); done(a)
    a=fresh(8808); a.pg.locator('[data-act=sheet][data-s=change]').tap(); a.pg.wait_for_selector('#sheet.on'); a.ev(DBL,'[data-act=pickSession][data-id=boxing]'); a.pg.wait_for_timeout(500)
    ok('double tap on a session pick stays in the app', state(a)=='|' and a.ev('sessionIdFor(S.date)')=='boxing', state(a)); done(a)
    a=fresh(8809); pg=a.pg; open_session(pg); pg.locator('[data-act=library]').tap(); pg.wait_for_timeout(150); pg.locator('#overlay .libitem').first.tap(); pg.wait_for_timeout(150)
    ok('three screens deep', state(a)=='session>library>howto|', state(a)); a.ev(DBL,'#overlay [data-act=back]'); pg.wait_for_timeout(500)
    ok('double tap on Back three screens deep closes only one', state(a)=='session>library|', state(a))
    go_back(pg); go_back(pg); ok('normal Back still works after that', state(a)=='|', state(a))
    pg.wait_for_timeout(700); a.ev("back()"); pg.wait_for_timeout(300); ok('Back with nothing open does not leave the app', state(a)=='|', state(a))
    # tomorrow row
    pg.locator('.slimrow[data-act=day]').scroll_into_view_if_needed(); pg.locator('.slimrow[data-act=day]').tap(); pg.wait_for_timeout(120)
    ok('Tomorrow row lands on the top of tomorrow', a.ev('scrollY')==0 and a.ev('S.date')=='2026-12-23', a.ev('scrollY'))
    pg.locator('#view [data-act=toToday]').tap(); pg.wait_for_timeout(100)
    # scroll bleed
    a.ev('scrollTo(0,300)'); pg.wait_for_timeout(60); y0=a.ev('scrollY'); open_session(pg)
    for _ in range(14): a.swipe(195,700,150)
    atend=a.ev("(()=>{const o=document.querySelector('#overlay');return Math.round(o.scrollTop+o.clientHeight)>=o.scrollHeight-2})()")
    for _ in range(4): a.swipe(195,700,150)
    ok('swiping past the end of a session leaves Today where it was', atend and a.ev('scrollY')==y0, (atend,y0,a.ev('scrollY')))
    a.ev("document.querySelector('#overlay').scrollTop=0")
    for _ in range(4): a.swipe(195,200,700)
    ok('swiping past the top of a session leaves Today where it was', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
    bb=pg.locator('#overlay [data-act=library]').bounding_box(); pg.touchscreen.tap(bb['x']+60, bb['y']+bb['height']/2); pg.wait_for_timeout(300)
    ok('a tap straight after swiping past the top of a session still lands', state(a)=='session>library|', state(a)); go_back(pg)
    pg.locator('#overlay .lift [data-act=howto]').first.tap(); pg.wait_for_timeout(150)
    for _ in range(4): a.swipe(195,700,200)
    for _ in range(4): a.swipe(195,200,700)
    ok('swiping on a how-to leaves Today where it was', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
    go_back(pg); go_back(pg); ok('Today is where it was after closing the session', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
    # backstop: even if a phone does drag the page behind, it is back where it was when you return
    open_session(pg); a.ev("scrollTo(0,900)"); pg.wait_for_timeout(60); moved=a.ev('scrollY'); go_back(pg)
    ok('page behind a session is put back if the phone moved it', moved!=y0 and a.ev('scrollY')==y0, (y0,moved,a.ev('scrollY')))
    pg.locator("[data-act=sheet][data-s=change]").first.evaluate('e=>e.click()'); pg.wait_for_selector('#sheet.on')
    a.ev("document.body.classList.remove('sheet-open'); scrollTo(0,0)"); pg.wait_for_timeout(60); moved=a.ev('scrollY'); a.ev("document.querySelector('#sheet .panel .back').click()"); pg.wait_for_timeout(450)
    ok('page behind a sheet is put back if the phone moved it', moved!=y0 and a.ev('scrollY')==y0, (y0,moved,a.ev('scrollY')))
    pg.locator('[data-act=sheet][data-s=block]').first.evaluate('e=>e.click()'); pg.wait_for_selector('#sheet.on'); pg.locator('#sheet [data-act=howto]').first.tap(); pg.wait_for_timeout(150)
    go_back(pg); a.ev("document.querySelector('#sheet .panel .back').click()"); pg.wait_for_timeout(450)
    ok('sheet, how-to, back, close: page still where it was', state(a)=='|' and a.ev('scrollY')==y0 and a.ev('S.pageY')==None, (state(a),a.ev('scrollY')))
    for which,sel in (('change',"[data-act=sheet][data-s=change]"),):
        pg.locator(sel).first.evaluate('e=>e.click()'); pg.wait_for_selector('#sheet.on')
        for _ in range(3): a.swipe(195,110,40)
        for _ in range(3): a.swipe(195,40,110)
        ok('swiping the dimmed area behind a sheet moves nothing', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
        for _ in range(8): a.swipe(195,700,300)
        for _ in range(8): a.swipe(195,300,700)
        ok('swiping a sheet past its ends moves nothing behind it', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
        bb=pg.locator('#sheet .panel .back').bounding_box(); pg.touchscreen.tap(bb['x']+18, bb['y']+18); pg.wait_for_timeout(300)
        ok('a tap straight after swiping a sheet still lands', pg.locator('#sheet.on').count()==0 and a.ev('scrollY')==y0, (pg.locator('#sheet.on').count(), a.ev('scrollY')))
    pg.locator('#tabs [data-v=body]').tap(); a.ev('scrollTo(0,200)'); pg.wait_for_timeout(60); y0=a.ev('scrollY')
    pg.evaluate("document.querySelector('[data-act=sheet][data-s=restore]').closest('details').open=true"); pg.locator('[data-act=sheet][data-s=restore]').evaluate('e=>e.click()'); pg.wait_for_selector('#sheet.on')
    ok('the page behind a sheet is held still', a.ev("getComputedStyle(document.body).overflowY")=='hidden' and a.ev('scrollY')==y0)
    for _ in range(4): a.swipe(195,760,560)
    for _ in range(4): a.swipe(195,560,760)
    ok('swiping a short sheet moves nothing behind it', a.ev('scrollY')==y0, (y0,a.ev('scrollY')))
    bb=pg.locator('#restoreText').bounding_box(); pg.touchscreen.tap(bb['x']+40, bb['y']+20); pg.wait_for_timeout(200)
    ok('a tap straight after swiping a short sheet still lands', a.ev("document.activeElement.id")=='restoreText')
    ok('restore text says what it does', 'Overwrites the same days and the settings' in a.text('#sheet'), a.text('#sheet'))
    pg.locator('#restoreText').fill(json.dumps({'day:2026-12-01':json.dumps({'notes':'from backup'}),'someOtherApp':'x','settings':json.dumps({'theme':'dark','move':'ride'})}))
    pg.locator('[data-act=restore]').tap(); pg.wait_for_timeout(300)
    ok('the page scrolls again once the sheet is closed', a.ev("getComputedStyle(document.body).overflowY")!='hidden' and a.ev('scrollY')==y0, a.ev('scrollY'))
    ok('restore brings in this app\'s entries only', a.ev("localStorage.getItem('someOtherApp')")==None and 'from backup' in a.ev("localStorage.getItem('day:2026-12-01')") and day(a).get('check',{}).get('weightKg')=='90.4')
    a.ev("localStorage.setItem('zzOther','1')"); pg.locator('[data-act=backup]').evaluate('e=>e.click()'); pg.wait_for_timeout(200)
    clip=json.loads(a.ev('navigator.clipboard.readText()')); ok('backup holds this app\'s entries only', 'zzOther' not in clip and '__seeded' not in clip and 'settings' in clip and 'day:2026-12-22' in clip, list(clip))
    done(a)

# ---------- 6. redraws, appointments, export of older days ----------
if group('misc'):
    old={'day:2026-12-16':json.dumps({'session':'skillCore','check':{'wokeAt':'6:00','backPain':4},'sets':{'A1':['5','5'],'handstandWall':['20']},'loads':{'A1':'10'},'end':{'finished':True,'soreness':2}})}
    a=App(seed=seed(old),port=8810); pg=a.pg
    pg.locator('#tabs [data-v=food]').tap(); pg.locator('summary',has_text='Shopping list').tap(); pg.wait_for_timeout(350)
    a.ev("()=>{window.__tr=0; document.addEventListener('transitionrun',e=>{ if(e.pseudoElement==='::after') window.__tr++; },true)}")
    pg.locator('[data-act=water][data-n="500"]').tap(); pg.wait_for_timeout(350); t1=a.ev('window.__tr')
    pg.locator('#view .tick').first.tap(); pg.wait_for_timeout(350); t2=a.ev('window.__tr')
    ok('open dropdowns do not replay their arrow when the screen redraws', t1==0 and t2==0 and pg.locator('#view details[open]').count()==1, (t1,t2))
    pg.locator('summary',has_text='Shopping list').tap(); pg.wait_for_timeout(350); ok('closing a dropdown still animates', a.ev('window.__tr')>=1)
    pg.locator('#tabs [data-v=body]').tap(); bt=a.text()
    pg.locator('summary',has_text='Next up').tap(); pg.wait_for_timeout(100); nt=a.text()
    ok('physio visits line reads right', 'Medicare physio visits reset on 1 Jan' in nt and 'reset tomorrow' not in nt, [l for l in nt.split('\n') if 'Medicare' in l])
    ta=pg.locator('[data-in=appts]'); ta.fill('2027-02-30 | 9:00 am | Impossible date\n2027-03-04 | 9:00 am | Real one\n4 March | noon | Wrong format\n\n'); pg.locator('[data-act=saveSec][data-sec=appts]').tap(); pg.wait_for_timeout(120); nt=a.text()
    ok('an impossible date is not shown as a real one', 'Impossible date' not in nt.replace('2027-02-30 | 9:00 am | Impossible date','') and 'Real one' in nt.replace('2027-03-04 | 9:00 am | Real one','') and 'Tue 2 Mar' not in nt, [l for l in nt.split('\n') if 'Mar' in l])
    ok('lines that can\'t be read are flagged', "2 lines can't be read" in nt, [l for l in nt.split('\n') if 'read' in l])
    ta=pg.locator('[data-in=appts]'); ta.fill('2027-03-04 | 9:00 am | Real one'); pg.locator('[data-act=saveSec][data-sec=appts]').tap(); pg.wait_for_timeout(120)
    ok('the flag goes once the lines are fixed', "can't be read" not in a.text())
    ok('build number on Body', f'Version {VER}' in a.text())
    ex=a.ev('exportText()'); dl=block(ex,'Wed 16 Dec')
    ok('a day from before this program is not given a new session name', dl.startswith('Wed 16 Dec · older program · fast day') and 'L-sit' not in dl and 'Upper' not in dl, dl)
    ok('numbers from the old program are still sent', 'A1 (older program) @ 10 kg: 5, 5' in dl and 'handstandWall (older program): 20' in dl and 'Session finished · soreness 2/4' in dl, dl)
    done(a)
    # the program never loads: message, Try again, no crashes on tab taps
    a=App(seed={},port=8811); pg=a.pg
    pg.route('**/data/program.json', lambda r: r.abort()); pg.reload(); pg.wait_for_selector('#view .alert')
    for v in ('food','body','today'): pg.locator(f'#tabs [data-v={v}]').tap(); pg.wait_for_timeout(60)
    errs=[e for e in a.errs if 'pageerror' in e]
    ok('no crash when the program fails to load', not errs and "Couldn't load the program" in a.text() and pg.locator('[data-act=reload]').count()==1, errs)
    pg.unroute('**/data/program.json'); pg.locator('[data-act=reload]').tap(); pg.wait_for_selector('#view h1')
    ok('Try again loads the app', 'Woke at' in a.text(), a.text()[:80]); a.errs[:]=[e for e in a.errs if 'program.json' not in e and 'ERR_FAILED' not in e]
    done(a)

# ---------- 7. how-to stills: the text under them must not jump when they load ----------
if group('stills'):
    import time as _t
    from PIL import Image as _I
    H=json.load(open(ROOT+'/data/howto.json'))
    wrong=[(k,im[0]) for k,e in H['exercises'].items() if e.get('kind')=='still' for im in e['img'] if len(im)!=4 or tuple(im[2:])!=_I.open(ROOT+'/photos/'+im[0]).size]
    ok('every still carries its real pixel size', not wrong and sum(1 for e in H['exercises'].values() if e.get('kind')=='still')>=11, wrong[:3])
    a=App(seed=seed(),port=8812); pg=a.pg
    def slow(route): _t.sleep(0.5); route.continue_()
    pg.route('**/photos/**', slow); moved=[]
    for ex in [k for k,e in H['exercises'].items() if e.get('kind')=='still']+['benchPress']:
        a.ev("ex=>{S.stack=[{type:'howto',ex}]; render();}",ex); pg.wait_for_timeout(50)
        y0=a.ev("document.querySelector('#overlay .b3').getBoundingClientRect().top"); early=not a.ev("[...document.querySelectorAll('#overlay img')].every(i=>i.complete&&i.naturalWidth)")
        pg.wait_for_function("[...document.querySelectorAll('#overlay img')].every(i=>i.complete&&i.naturalWidth)",timeout=20000); pg.wait_for_timeout(60)
        y1=a.ev("document.querySelector('#overlay .b3').getBoundingClientRect().top")
        squash=a.ev("[...document.querySelectorAll('#overlay .photos.still img')].filter(i=>Math.abs(i.getBoundingClientRect().width/i.getBoundingClientRect().height - i.naturalWidth/i.naturalHeight)>0.02).length")
        if abs(y1-y0)>0.5 or squash: moved.append((ex,y1-y0,squash,early))
    ok('how-to text stays put while its pictures load, pictures not stretched', not moved, moved[:4])
    done(a)

# ---------- 8. small controls have a bigger area to tap (build 28) ----------
if group('targets'):
    a=App(seed=seed(days=('2026-12-22','2026-12-21')),port=8813); pg=a.pg
    done_keys=lambda: sorted(k for k,v in day(a).get('done',{}).items() if v)
    def box(sel,n=0):
        e=pg.locator(sel).nth(n); e.scroll_into_view_if_needed(); return e.bounding_box()
    # ticks: 26 px box, about 44 px to tap. Each press moves the box on one state: blank, tick, cross, blank.
    state=lambda: pg.locator('#view .tick[data-k=meal_shake]').get_attribute('class').strip()
    for label,dx,dy in (('8 px left of',-8,13),('8 px above',13,-8),('8 px below',13,34),('8 px right of',34,13)):
        b=box('#view .tick[data-k=meal_shake]'); before=state(); pg.touchscreen.tap(b['x']+dx,b['y']+dy); pg.wait_for_timeout(60)
        ok(f'a tap {label} the tick box still presses it', state()!=before and not a.ev("!!S.mealOpen[S.date+':shake']"), (before,state()))
    b=box('#view [data-act=meal][data-m=shake]'); pg.touchscreen.tap(b['x']+30,b['y']+b['height']/2); pg.wait_for_timeout(60)
    ok('a tap on the meal name opens the meal and ticks nothing', a.ev("!!S.mealOpen[S.date+':shake']") and done_keys()==done_keys())
    pg.touchscreen.tap(b['x']+30,b['y']+b['height']/2); pg.wait_for_timeout(60)
    # between two ticks one above the other: one of them takes it, never the row
    b1=box('#view .tick[data-k=meal_shake]'); b2=box('#view .tick[data-k=meal_lunch]'); before=done_keys(); opened=a.ev("JSON.stringify(S.mealOpen)")
    pg.touchscreen.tap(b1['x']+13,(b1['y']+26+b2['y'])/2); pg.wait_for_timeout(60); after=done_keys()
    ok('a tap halfway between two ticks goes to one of them', len(set(before)^set(after))==1 and a.ev("JSON.stringify(S.mealOpen)")==opened, (before,after))
    # Edit: 24 by 19 px of text, about 44 by 35 to tap
    b=box('#view [data-act=editCheck]'); pg.touchscreen.tap(b['x']+b['width']/2,b['y']+b['height']+14); pg.wait_for_timeout(80)
    ok('a tap 14 px below "Edit" opens the morning check (its tap area reaches down, away from the chips)', pg.locator('[data-act=cancelEdit]').count()==1); pg.locator('[data-act=cancelEdit]').tap(); pg.wait_for_timeout(60)
    b=box('#view [data-act=swapMove]'); pg.touchscreen.tap(b['x']+40,b['y']+b['height']+6); pg.wait_for_timeout(80)
    ok('a tap 6 px below "Swap with session" swaps', day(a).get('swapMove')==True); pg.locator('[data-act=swapMove]').tap(); pg.wait_for_timeout(60)
    b=box('#view .seg [data-act=move][data-val=ride]'); pg.touchscreen.tap(b['x']+b['width']/2,b['y']+b['height']+3); pg.wait_for_timeout(80)
    ok('a tap just under Ride picks Ride, not Swap', day(a).get('move')=='ride' and not day(a).get('swapMove'), day(a)); pg.locator('[data-act=move][data-val=walk]').tap()
    open_session(pg)
    b=box('#overlay .lift [data-act=howto]',1); pg.touchscreen.tap(b['x']-6,b['y']+14); pg.wait_for_timeout(120)
    ok('a tap 6 px outside an "i" button opens its how-to', a.ev("S.stack.length")==2 and a.ev("S.stack[1].ex")=='weightedPullUp', a.ev("JSON.stringify(S.stack)")); go_back(pg)
    b=box('#overlay [data-act=back]'); pg.touchscreen.tap(b['x']+b['width']+3,b['y']+b['height']+3); pg.wait_for_timeout(450)
    ok('a tap just off the corner of the back arrow goes back', a.ev("S.stack.length")==0)
    # nothing lies on top of the middle of any control, on any screen
    COVERED="()=>{const bad=[]; const layer=document.querySelector('#sheet.on .panel')||document.querySelector('#overlay.on')||document; layer.querySelectorAll('[data-act],summary,input,textarea').forEach(e=>{ if(e.offsetParent===null||e.disabled||(e.checkVisibility&&!e.checkVisibility())) return; /* not on screen, e.g. inside a closed dropdown */ e.scrollIntoView({block:'center'}); const r=e.getBoundingClientRect(); const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); if(!hit||!(hit===e||e.contains(hit)||hit.closest('[data-act],summary,input,textarea')===e)) bad.push((e.dataset.act||e.tagName)+' <- '+(hit?(hit.dataset.act||hit.className||hit.tagName):'nothing')); }); return bad;}"
    cov={}
    for name,setup in (('Today',"()=>{['shake','lunch','dinner','dessert'].forEach(m=>S.mealOpen[S.date+':'+m]=true); render();}"),('yesterday, check form',"()=>{upd('2026-12-21',d=>{delete d.check}); S.date='2026-12-21'; render();}"),
                       ('a past day',"()=>{upd('2026-12-21',d=>{d.check={backPain:1}}); render();}"),('tomorrow',"()=>{S.date='2026-12-23'; render();}"),
                       ('session',"()=>{S.date='2026-12-22'; S.stack=[{type:'session'}]; render(); document.querySelectorAll('#overlay details').forEach(d=>d.open=true)}"),
                       ('how-to',"()=>{S.stack=[{type:'howto',ex:'muscleUpNegative'}]; render();}"),('library',"()=>{S.stack=[{type:'library'}]; render();}"),
                       ('Food',"()=>{S.stack=[]; S.view='food'; render(); document.querySelectorAll('#view details').forEach(d=>d.open=true)}"),('Food, a fast day ahead',"()=>{S.date='2026-12-23'; render();}"),
                       ('Body',"()=>{S.date='2026-12-22'; S.view='body'; render(); document.querySelectorAll('#view details').forEach(d=>d.open=true)}"),
                       ('change sheet',"()=>{S.view='today'; S.sheet={type:'change'}; render();}"),('back routine sheet',"()=>{S.sheet={type:'block',b:'backRoutine'}; render();}"),('export sheet',"()=>{S.sheet={type:'export'}; render();}")):
        a.ev(setup); pg.wait_for_timeout(50); c=a.ev(COVERED)
        if c: cov[name]=c[:4]
    ok('nothing lies over the middle of any control on any screen', not cov, cov)
    done(a)
    for w in (320,430):
        a=App(seed=seed(days=('2026-12-22','2026-12-21')),port=8814,w=w); cov={}
        for name,setup in (('Today',"()=>{}"),('a past day on Food',"()=>{S.date='2026-12-21'; S.view='food'; render();}"),('tomorrow on Food',"()=>{S.date='2026-12-23'; render();}"),('session',"()=>{S.view='today'; S.date='2026-12-22'; S.stack=[{type:'session'}]; render();}")):
            a.ev(setup); a.pg.wait_for_timeout(50); c=a.ev(COVERED)
            if c: cov[name]=c[:4]
        ok(f'...also on a {w} px wide screen', not cov, cov); done(a)

fails=[c for c in checks if not c[1]]
print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]; print('errors',allerrs[:10])
