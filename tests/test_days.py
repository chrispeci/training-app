"""Days that haven't come yet are view-only. Also: coming back to the app, a reload mid-session, and whose rest timer it is.

The view-only checks work three ways, because build 27 said future days were locked and they weren't:
1. nothing on screen that changes a day is there to press or type into,
2. fake controls and typed text are thrown at the app as if a screen had forgotten to lock them,
3. what's stored for that day (and the settings) is compared before and after, byte for byte.
"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
import json, sys
from hunt_lib import *
checks=[]; allerrs=[]
def ok(name, cond, info=''): checks.append((name,bool(cond),info))
CHK={'check':{'wokeAt':'6:00','weightKg':'90.4','backPain':2}}
def done(a):
    allerrs.extend([e for e in a.errs if 'Service Worker' not in e and 'Access is denied for this document' not in e]); a.close()
only=set(sys.argv[1:])
def group(n): return not only or n in only
TODAY='2026-12-22'

# controls on screen that would change a day, and fields that can be typed into
WRITERS="""sel=>[...document.querySelectorAll(sel+' [data-act]')].filter(e=>e.offsetParent!==null && !e.disabled && changesDay(e)).map(e=>e.dataset.act+':'+(e.dataset.k||e.dataset.s||e.dataset.val||e.dataset.sec||''))"""
FIELDS="""sel=>[...document.querySelectorAll(sel+' input,'+sel+' textarea,'+sel+' select')].filter(e=>e.offsetParent!==null && !e.disabled && !e.readOnly).map(e=>e.dataset.in||e.dataset.f||e.type)"""
# as if a screen forgot to lock something: press every kind of day-changing control and type into every kind of field
FORCE="""nav=>{
  const mk=h=>{const d=document.createElement('div'); d.innerHTML=h; document.body.appendChild(d); return d.firstElementChild;};
  ['<button data-act="tick" data-k="water"></button>','<button data-act="tick" data-k="meal_lunch"></button>','<button data-act="water" data-n="500"></button>',
   '<button data-act="move" data-val="ride"></button>','<button data-act="swapMove"></button>','<button data-act="pain" data-slot="1A"></button>',
   '<button data-act="swap" data-slot="1A"></button>','<button data-act="finish"></button>','<button data-act="saveSec" data-sec="today"></button>',
   '<button data-act="saveSec" data-sec="food"></button>','<button data-act="editCheck"></button>','<button data-act="cancelEdit"></button>','<button data-act="saveCheck"></button>',
   '<button data-act="pickSession" data-id="boxing"></button>','<button data-act="loc" data-val="home"></button>','<button data-act="sheet" data-s="change"></button>'
  ].filter(h=>nav!==false || !/finish|pickSession|data-act="sheet"/.test(h)).forEach(h=>{const e=mk(h); e.click(); e.parentElement.remove();});
  const seg=mk('<div class="seg" data-save="end.soreness"><button data-act="seg" data-val="3"></button></div>'); seg.firstElementChild.click(); seg.parentElement.remove();
  for (const [attrs,val] of [['data-in="note"','typed on a locked day'],['data-in="set" data-slot="1A" data-i="0" data-rest="60"','9'],['data-in="load" data-slot="1A" data-ex="benchPress" data-i="1"','99'],['data-in="had" data-m="lunch"','typed on a locked day']]) {
    const e=mk(`<input ${attrs}>`); e.value=val; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); e.parentElement.remove(); }
  upd(S.date, d=>{ d.forced=true; });
}"""
STORE="k=>{const s=JSON.parse(localStorage.getItem('settings')||'{}'); delete s.pruned; return JSON.stringify([localStorage.getItem('day:'+k), JSON.stringify(s)])}"   # 'pruned' is the picture clean-up's own once-per-build mark, nothing to do with a day"

# ---------- 1. future days are view-only ----------
if group('lock'):
    seedd={'day:'+TODAY:json.dumps(CHK), 'day:2026-12-24':json.dumps({'notes':'typed before the lock\nsecond line <b>x</b>','move':'ride'}),
           'settings':json.dumps({'theme':'dark','loads':{'benchPress':'80'}})}
    a=App(seed=seedd,port=8921); pg=a.pg
    for k,what in (('2026-12-23','fast day, tomorrow'),('2026-12-24','has an old note'),('2026-12-26','Lower B'),('2027-01-02','muscle-up day'),('2027-01-03','boxing'),('2027-02-01','week 6'),('2027-03-15','after the block')):
        a.ev("k=>{S.view='today'; S.date=k; S.stack=[]; S.sheet=null; render();}",k); pg.wait_for_timeout(30)
        s0=a.ev(STORE,k); t=a.text()
        ok(f'{k} ({what}): marked View only, no check form', 'View only' in t and 'Woke at' not in t, t[:120])
        w=a.ev(WRITERS,'#view'); f=a.ev(FIELDS,'#view')
        ok(f'{k}: Today has nothing to press or type that changes the day', w==[] and f==[], (w,f))
        ok(f'{k}: no notes box, no Save, no Change, no Walk/Ride picker, no Swap', pg.locator('#view textarea').count()==0 and pg.locator('#view [data-act=saveSec]').count()==0 and pg.locator('#view [data-act=sheet][data-s=change]').count()==0 and pg.locator('#view [data-act=move]').count()==0 and pg.locator('#view [data-act=swapMove]').count()==0)
        if k=='2026-12-24':
            ok('an old note on a future day shows as plain text, safely', 'typed before the lock' in t and 'second line <b>x</b>' in t and 'Morning walk' in t, [l for l in t.split('\n') if 'typed' in l or 'second' in l])
            a.shot('v_future_note')
        else: ok(f'{k}: no empty notes section', 'ADDITIONAL NOTES' not in t.upper())
        # what should still work: looking
        pg.locator('#view [data-act=meal]').first.tap(); pg.wait_for_timeout(40); ok(f'{k}: meal rows still open', pg.locator('#view .meal .it').count()>=3)
        pg.locator('#view [data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
        pg.evaluate("document.querySelectorAll('#overlay details').forEach(d=>d.open=true)"); o=a.text('#overlay')
        w=a.ev(WRITERS,'#overlay'); f=a.ev(FIELDS,'#overlay')
        ok(f'{k}: session has nothing to press or type that changes the day', w==[] and f==[] and 'view only' in o and 'Finish session' not in o and 'How was it' not in o, (w,f))
        if pg.locator('#overlay .lift [data-act=howto]').count():
            pg.locator('#overlay [data-act=howto]').first.tap(); pg.wait_for_timeout(60); ok(f'{k}: how-to still opens from a view-only session', a.ev("S.stack.length")==2); pg.locator('#overlay [data-act=back]').tap(); pg.wait_for_timeout(450)
        if k=='2026-12-26': a.shot('v_future_session')
        pg.locator('#overlay [data-act=back]').tap(); pg.wait_for_timeout(450)
        pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(40); ft=a.text()
        w=a.ev(WRITERS,'#view'); f=a.ev(FIELDS,'#view')
        ok(f'{k}: Food has nothing to press or type that changes the day', w==[] and f==[] and 'View only' in ft and pg.locator('#view [data-act=saveSec]').count()==0, (w,f))
        # brute force, on all three screens
        for v in ('today','food'):
            a.ev("v=>{S.view=v; render();}",v); a.ev(FORCE); pg.wait_for_timeout(30)
        a.ev("()=>{S.view='today'; S.stack=[{type:'session'}]; render();}"); a.ev(FORCE); pg.wait_for_timeout(30)
        s1=a.ev(STORE,k)
        ok(f'{k}: nothing was saved, whatever was pressed or typed', s1==s0 and a.ev('S.sheet')==None and a.ev('S.rest')==None and a.ev('S.stack.length')==1 and a.ev('sessionIdFor(S.date)')==a.ev('planFor(S.date).session'), (s0,s1,a.ev('S.sheet')))
        a.ev("()=>{S.stack=[]; render();}")
    # the arrows, the Tomorrow row and Back to today still work
    a.ev("k=>{S.view='today'; S.date=k; render();}",'2026-12-25'); pg.locator('.arrow[data-n="1"]').tap(); pg.wait_for_timeout(30); ok('next-day arrow works on a view-only day', a.ev('S.date')=='2026-12-26')
    pg.locator('#view [data-act=toToday]').tap(); pg.wait_for_timeout(30); ok('Back to today works', a.ev('S.date')==TODAY and 'View only' not in a.text())
    # the same fake presses on TODAY do save, so the checks above prove the lock and not a broken test
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); a.ev(FORCE,False); pg.wait_for_timeout(100); d=json.loads(a.ev("localStorage.getItem('day:%s')"%TODAY))
    ok('the same presses on today are saved (the lock is by date)', d.get('forced') and d.get('notes')=='typed on a locked day' and d.get('water')==500 and d.get('move')=='ride' and d.get('done',{}).get('water') and d.get('sets',{}).get('1A')==['9'] and d.get('pain',{}).get('1A')=='amber' and d.get('swapMove') and d.get('end',{}).get('soreness')==3, d)
    pg.locator('#overlay [data-act=back]').tap(); pg.wait_for_timeout(450)
    # yesterday can still be filled in after the fact
    a.ev("()=>{S.stack=[]; S.sheet=null; S.rest=null; S.date='2026-12-21'; render();}"); pg.wait_for_timeout(40)
    ok('a past day is not view-only, and shows its list without making up a morning check', 'View only' not in a.text() and pg.locator('[data-act=editCheck]').count()==1 and pg.locator('#view .tick:not([disabled])').count()>3 and 'check' not in json.loads(a.ev("localStorage.getItem('day:2026-12-21')") or '{}'), a.text()[:120])
    done(a)
    # light theme and a small phone: the view-only screens read properly
    a=App(seed=dict(seedd,settings=json.dumps({'theme':'light'})),port=8922,w=320); a.ev("()=>{S.date='2026-12-24'; render();}"); a.shot('v_future_light_320')
    ok('view-only day fits a 320 px screen', not a.ev('document.documentElement.scrollWidth>innerWidth')); done(a)

# ---------- 2. coming back to the app ----------
if group('return'):
    VIS="()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange')); Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'));}"
    days={('day:2026-12-%02d'%n): json.dumps(CHK) for n in (20,21,22)}
    a=App(seed=days,port=8923); pg=a.pg
    pg.locator('.arrow[data-n="-1"]').tap(); pg.wait_for_timeout(40); a.ev(VIS); pg.wait_for_timeout(40)
    ok('looking at yesterday, switching apps and back keeps you on yesterday', a.ev('S.date')=='2026-12-21', a.ev('S.date'))
    pg.clock.set_fixed_time('2026-12-23T00:10:00+11:00'); a.ev(VIS); pg.wait_for_timeout(40)
    ok('...also after midnight (you were not on today)', a.ev('S.date')=='2026-12-21', a.ev('S.date')); done(a)
    a=App(seed=days,port=8924); pg=a.pg
    pg.clock.set_fixed_time('2026-12-23T06:00:00+11:00'); a.ev(VIS); pg.wait_for_timeout(40)
    ok('on today, the app rolls over to the new day after midnight', a.ev('S.date')=='2026-12-23' and 'Woke at' in a.text() and a.text().startswith('Today'), a.text()[:60]); done(a)
    a=App(seed=days,port=8925); pg=a.pg
    pg.locator('.arrow[data-n="1"]').tap(); pg.wait_for_timeout(40); ok('tomorrow is view-only tonight', 'View only' in a.text())
    pg.clock.set_fixed_time('2026-12-23T06:00:00+11:00'); a.ev(VIS); pg.wait_for_timeout(40)
    ok('...and opens up when it becomes today', a.ev('S.date')=='2026-12-23' and 'View only' not in a.text() and 'Woke at' in a.text(), a.text()[:80]); done(a)
    a=App(seed=days,port=8926); pg=a.pg
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); pg.clock.set_fixed_time('2026-12-23T00:10:00+11:00'); a.ev(VIS); pg.wait_for_timeout(40)
    b=pg.locator('input[data-in=set][data-slot="1A"][data-i="0"]'); b.tap(); pg.keyboard.type('6'); b.evaluate('e=>e.blur()')
    ok('a session still open past midnight stays on its own day and still logs', a.ev('S.date')=='2026-12-22' and pg.locator('#overlay.on').count()==1 and json.loads(a.ev("localStorage.getItem('day:2026-12-22')")).get('sets',{}).get('1A')==['6'])
    done(a)

# ---------- 3. the rest timer belongs to the session you're doing ----------
if group('rest'):
    days={('day:2026-12-%02d'%n): json.dumps(CHK) for n in (21,22)}
    a=App(seed=days,port=8927,flow=True); pg=a.pg
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
    b=pg.locator('input[data-in=set][data-slot="1A"][data-i="0"]'); b.tap(); pg.keyboard.type('6'); b.evaluate('e=>e.blur()'); pg.wait_for_timeout(80)
    ok('rest bar shows in today\'s session', pg.locator('.rest').count()==1)
    a.ev("()=>{S.stack=[]; S.date='2026-12-23'; S.stack=[{type:'session'}]; render();}"); pg.wait_for_timeout(80)
    ok('...but not in tomorrow\'s view-only session', pg.locator('.rest').count()==0)
    a.ev("()=>{S.stack=[]; S.date='2026-12-22'; S.stack=[{type:'session'}]; render();}"); pg.wait_for_timeout(80)
    ok('...and is still running back in today\'s', pg.locator('.rest').count()==1 and a.ev('S.rest')!=None)
    a.ev("()=>{S.rest=null; S.stack=[]; S.date='2026-12-21'; S.stack=[{type:'session'}]; render();}"); pg.wait_for_timeout(60)
    b=pg.locator('input[data-in=set][data-slot="1A"][data-i="0"]'); b.tap(); pg.keyboard.type('7'); b.evaluate('e=>e.blur()'); pg.wait_for_timeout(80)
    ok('filling in yesterday\'s numbers saves them without starting a rest timer', pg.locator('.rest').count()==0 and a.ev('S.rest')==None and json.loads(a.ev("localStorage.getItem('day:2026-12-21')")).get('sets',{}).get('1A')==['7'])
    done(a)

# ---------- 4. the phone reloads the app mid-session ----------
if group('reload'):
    def fresh(port, extra=None, when=None):
        s={'day:'+TODAY:json.dumps(dict(CHK,**(extra or {})))}
        a=App(seed=s,port=port,flow=True,when=when or '2026-12-22T16:10:00+11:00'); a.pg.goto('about:blank'); a.pg.goto(a.url); a.pg.wait_for_selector('#view h1'); return a
    def state(a): return 'LEFT' if '127.0.0.1' not in a.pg.url else a.ev("S.stack.map(x=>x.type).join('>')+'|'+(S.sheet?S.sheet.type:'')")
    a=fresh(8928); pg=a.pg
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
    pg.locator('#overlay summary',has_text='Warm-up').tap(); pg.wait_for_timeout(60)
    b=pg.locator('input[data-in=set][data-slot="2A"][data-i="0"]'); b.scroll_into_view_if_needed(); b.tap(); pg.keyboard.type('8'); b.evaluate('e=>e.blur()'); pg.wait_for_timeout(120)
    a.ev("document.querySelector('#overlay').scrollTop=780"); pg.wait_for_timeout(60)
    y0=pg.locator('input[data-in=set][data-slot="2A"][data-i="0"]').bounding_box()['y']; sc0=a.ev("document.querySelector('#overlay').scrollTop")
    pg.reload(); pg.wait_for_selector('#view h1'); pg.wait_for_timeout(200)
    y1=pg.locator('input[data-in=set][data-slot="2A"][data-i="0"]').bounding_box()['y'] if pg.locator('#overlay.on').count() else None
    ok('after a reload the session is open again', state(a)=='session|', state(a))
    ok('...at the same place on the page', y1 is not None and abs(y1-y0)<1.5, (sc0,y0,y1))
    ok('...with the same dropdown open and the number still there', pg.locator('#overlay details[open] summary',has_text='Warm-up').count()==1 and pg.locator('input[data-in=set][data-slot="2A"][data-i="0"]').input_value()=='8')
    ok('...and the rest timer still running', pg.locator('.rest').count()==1 and 'Rest' in a.text('#restbox'), a.text('#restbox') if pg.locator('#restbox').count() else '')
    a.shot('v_after_reload',full=False)
    pg.locator('#overlay [data-act=back]').tap(); pg.wait_for_timeout(450)
    ok('Back closes it and stays in the app', state(a)=='|', state(a))
    pg.reload(); pg.wait_for_selector('#view h1'); pg.wait_for_timeout(150); ok('a reload from Today opens on Today', state(a)=='|', state(a))
    # with a how-to open on top: the session comes back, at its own place
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); a.ev("document.querySelector('#overlay').scrollTop=500"); pg.wait_for_timeout(40)
    pg.locator('#overlay .lift [data-act=howto]').nth(2).evaluate('e=>e.click()'); pg.wait_for_timeout(100); pg.reload(); pg.wait_for_selector('#view h1'); pg.wait_for_timeout(200)
    ok('reload with a how-to open: back in the session where it was', state(a)=='session|' and abs(a.ev("document.querySelector('#overlay').scrollTop")-500)<70, (state(a), a.ev("document.querySelector('#overlay').scrollTop")))
    pg.locator('#overlay [data-act=back]').tap(); pg.wait_for_timeout(450); pg.wait_for_timeout(700); a.ev('back()'); pg.wait_for_timeout(450); ok('...and Back never leaves the app', state(a)=='|', state(a))
    # worst case on some phone: pressing Back makes the page load again instead of just closing the screen. It must not land back in the session.
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); a.ev("()=>{ leaving=true; }"); pg.reload(); pg.wait_for_selector('#view h1'); pg.wait_for_timeout(150)
    ok('if Back ever reloads the page, it opens on Today (no loop back into the session)', state(a)=='|' and a.ev("localStorage.getItem('ui')")==None, state(a))
    # a finished session isn't reopened
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); pg.locator('[data-act=finish]').evaluate('e=>e.click()'); pg.wait_for_timeout(350)
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); pg.reload(); pg.wait_for_selector('#view h1'); pg.wait_for_timeout(150)
    ok('a finished session is not reopened by a reload', state(a)=='|' and 'Upper A · done' in a.text(), state(a)); done(a)
    # opened from the home screen (a brand-new page, not a reload): same thing, and Back still closes it
    a=fresh(8929); pg=a.pg
    pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on'); a.ev("document.querySelector('#overlay').scrollTop=400"); pg.wait_for_timeout(40)
    a.ev("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'));}")
    saved=a.ev("localStorage.getItem('ui')"); p2=a.ctx.new_page(); pg.close(); a.pg=p2; p2.on('pageerror',lambda e: a.errs.append('pageerror:'+str(e)))
    p2.clock.install(time='2026-12-22T16:40:00+11:00'); p2.goto(a.url); p2.wait_for_selector('#view h1'); p2.wait_for_timeout(200)
    ok('reopened from the home screen 30 min later: session open where it was', saved and state(a)=='session|' and abs(a.ev("document.querySelector('#overlay').scrollTop")-400)<2, (state(a),saved))
    p2.locator('#overlay [data-act=back]').tap(); p2.wait_for_timeout(450); ok('...Back closes it and stays in the app', state(a)=='|', state(a)); done(a)
    # too old, or a different day: opens on Today as normal
    for label,when in (('three hours later','2026-12-22T19:30:00+11:00'),('the next morning','2026-12-23T06:05:00+11:00')):
        a=fresh(8930); pg=a.pg
        pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
        a.ev("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'));}")
        p2=a.ctx.new_page(); pg.close(); a.pg=p2; p2.clock.install(time=when); p2.goto(a.url); p2.wait_for_selector('#view h1'); p2.wait_for_timeout(150)
        ok(f'{label}: opens on Today, not in the old session', state(a)=='|' and a.ev("localStorage.getItem('ui')")==None, state(a)); done(a)
    # the saved place is not part of a backup
    a=fresh(8931); pg=a.pg; pg.locator('[data-act=openSession]').tap(); pg.wait_for_selector('#overlay.on')
    a.ev("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'));}")
    a.ev("ACT.backup()"); pg.wait_for_timeout(200); clip=json.loads(a.ev('navigator.clipboard.readText()'))
    ok('the remembered place stays out of backups', 'ui' not in clip and 'day:'+TODAY in clip, list(clip)); done(a)

# ---------- 5. the one-off reset of future days when build 28 first opens ----------
if group('tidy'):
    chk=CHK
    seedt={'day:'+TODAY:json.dumps(chk),
     'day:2026-12-23':json.dumps({'notes':'test note','saved':{'today':False},'move':'ride','swapMove':True,'session':'boxing'}),   # what build 27 allowed on a future day
     'day:2026-12-24':json.dumps({'move':'ride','session':'easy'}),
     'day:2026-12-25':json.dumps({'notes':'   '}),
     'day:2026-12-26':json.dumps(dict(chk,sets={'1A':['5']},session='upperA',notes='a real log: the phone date moved')),
     'day:2026-12-21':json.dumps(dict(chk,session='boxing',swapMove=True,notes='yesterday')),
     'settings':json.dumps({'theme':'dark','move':'ride'})}
    a=App(seed=seedt,port=8932); pg=a.pg
    g=lambda k: json.loads(a.ev(f"localStorage.getItem('day:{k}')") or 'null')
    ok('future day: changes made while looking ahead are reset, the note is kept', g('2026-12-23')=={'notes':'test note'}, g('2026-12-23'))
    ok('future days with nothing worth keeping are cleared', g('2026-12-24') is None and g('2026-12-25') is None)
    ok('a "future" day holding a real log is left alone', g('2026-12-26')==json.loads(seedt['day:2026-12-26']), g('2026-12-26'))
    ok('past days are left alone', g('2026-12-21')==json.loads(seedt['day:2026-12-21']))
    ok('tomorrow is back on the plan', [l for l in a.text().split('\n') if l.startswith('·')]==['· Lower A · Gym · fast day'], [l for l in a.text().split('\n') if l.startswith('·')])
    a.ev("localStorage.setItem('day:2026-12-27', JSON.stringify({session:'boxing'}))"); pg.reload(); pg.wait_for_selector('#view h1')
    ok('it only runs once', g('2026-12-27')=={'session':'boxing'}); done(a)

fails=[c for c in checks if not c[1]]
print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]; print('errors',allerrs[:10])
