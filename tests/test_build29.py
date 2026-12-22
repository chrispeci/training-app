"""Build 29: a weight for every set, tick / cross boxes, the "what did you have" line under a crossed meal,
the full-screen photo viewer, and no credit lines. Each check drives the app the way a thumb would.
    python3 tests/test_build29.py            # everything
    python3 tests/test_build29.py viewer     # one group: weights, ticks, meals, viewer, photos"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, sys, re, glob
from hunt_lib import *
checks=[]; allerrs=[]
def ok(name, cond, info=''): checks.append((name,bool(cond),info))
CHK={'check':{'wokeAt':'6:00','weightKg':'90.4','backPain':2}}
T='2026-12-22'
def seed(extra=None, days=(T,)):
    s={('day:'+d): json.dumps(CHK) for d in days}; s['settings']=json.dumps({'theme':'dark','loads':{'benchPress':'80'}}); s.update(extra or {}); return s
def done(a):
    allerrs.extend([e for e in a.errs if 'Service Worker' not in e and 'Access is denied for this document' not in e]); a.close()
def day(a,k=T): return json.loads(a.ev(f"localStorage.getItem('day:{k}')") or '{}')
def sett(a): return json.loads(a.ev("localStorage.getItem('settings')") or '{}')
def open_session(pg): pg.locator('[data-act=openSession]').first.tap(); pg.wait_for_selector('#overlay.on')
def go_back(pg): pg.locator('#overlay [data-act=back]').first.tap(); pg.wait_for_timeout(450)
SYNC="history.replaceState({n:layers()},'');"   # a shortcut that changes what is open without tapping has to tell the Back history, as a tap would
def goto(a,k,view='today'): a.ev("([k,v])=>{S.view=v; S.date=k; S.stack=[]; S.sheet=null; render();"+SYNC+"}",[k,view]); a.pg.wait_for_timeout(40)
def kgs(pg,slot): return [b.input_value() for b in pg.locator(f'.lift[data-slot="{slot}"] input[data-in=load]').all()]
def kgbox(pg,slot,i): return pg.locator(f'.lift[data-slot="{slot}"] input[data-in=load]').nth(i)
def repbox(pg,slot,i): return pg.locator(f'.lift[data-slot="{slot}"] input[data-in=set]').nth(i)
def typ(pg,loc,val,leave=True):
    """Tap a box, replace what's in it, and (by default) leave the box."""
    loc.scroll_into_view_if_needed(); loc.tap(); pg.wait_for_timeout(50); pg.keyboard.press('Control+A'); pg.keyboard.press('Backspace')
    if str(val)!='': pg.keyboard.type(str(val))
    pg.wait_for_timeout(40)
    if leave: loc.evaluate('e=>e.blur()'); pg.wait_for_timeout(40)
def block(ex,start): return next((b for b in ex.split('\n\n') if b.startswith(start)), '')
def line(a,name,k='Tue 22 Dec'): return [l.strip() for l in block(a.ev('exportText()'),k).split('\n') if name in l]
only=set(sys.argv[1:])
def group(n): return not only or n in only
def _report():   # runs even if a step blows up, so the checks made up to there are not lost
    fails=[c for c in checks if not c[1]]
    print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]; print('errors',allerrs[:10])
import atexit; atexit.register(_report)

# ---------- 1. a weight for every set ----------
if group('weights'):
    old={'check':CHK['check'],'sets':{'1B':['8','8','8']},'loads':{'1B':'75'},'loggedAs':{'id':'upperA','n':'Upper A'},'names':{'1B':{'s':'1B','n':'Bench press','t':'3 × 5–8','u':''}},'end':{'finished':True}}
    a=App(seed=seed({'day:2026-12-21':json.dumps(old)}),port=8961,flow=True); pg=a.pg
    open_session(pg)
    ok('bench: a kg box over each set, all starting from the remembered 80', kgs(pg,'1B')==['80','80','80'], kgs(pg,'1B'))
    ok('pull-up: the program weight in every box', kgs(pg,'1A')==['+10','+10','+10'], kgs(pg,'1A'))
    ok('no kg boxes on bodyweight and timed exercises', kgs(pg,'2A')==[] and kgs(pg,'handstandWall')==[] and pg.locator('.lift[data-slot="2A"] .rl').count()==0)
    ok('row labels say kg and reps', a.text('.lift[data-slot="1B"] .rl').split()==['kg','reps'], a.text('.lift[data-slot="1B"] .rl'))
    ok('the old single Load box is gone', pg.locator('#overlay .load').count()==0 and 'Load' not in a.text('.lift[data-slot="1B"]'))
    # the day he described: a lighter set to find the weight, then up
    kgbox(pg,'1B',0).tap(); pg.wait_for_timeout(80)
    sel=a.ev("(()=>{const e=document.activeElement; return [e.dataset.in, e.selectionStart, e.selectionEnd, e.value.length]})()")
    ok('tapping a kg box selects what is in it, so typing replaces it', sel[0]=='load' and sel[1]==0 and sel[2]==sel[3]==2, sel)
    pg.keyboard.type('60'); pg.wait_for_timeout(50)
    ok('60 typed straight over the old weight; sets 2 and 3 follow while typing', kgs(pg,'1B')==['60','60','60'], kgs(pg,'1B'))
    ok('typing a weight does not start the rest timer', a.ev('S.rest')==None and pg.locator('.rest').count()==0)
    typ(pg,repbox(pg,'1B',0),10)
    ok('logging the reps starts the rest timer', a.ev('!!S.rest') and pg.locator('.rest').count()==1)
    typ(pg,kgbox(pg,'1B',1),70); ok('70 on set 2: set 3 follows, set 1 keeps 60', kgs(pg,'1B')==['60','70','70'], kgs(pg,'1B'))
    typ(pg,repbox(pg,'1B',1),8); typ(pg,kgbox(pg,'1B',2),'82,5'); typ(pg,repbox(pg,'1B',2),6)
    ok('a comma weight shows with a point once you leave the box', kgs(pg,'1B')==['60','70','82.5'], kgs(pg,'1B'))
    d=day(a); ok('saved per set, with the base weight the card started from', d.get('setLoads',{}).get('1B')==['60','70','82.5'] and d['sets']['1B']==['10','8','6'] and d['loads']['1B']=='80', (d.get('setLoads'),d.get('sets'),d.get('loads')))
    ok('export lists every set with its weight', line(a,'Bench')==['1B Bench press: 60 kg × 10, 70 kg × 8, 82.5 kg × 6 (target 3 × 5–8)'], line(a,'Bench'))
    s=sett(a); ok('next time starts from the last set done (82.5)', s['loads']['benchPress']=='82.5' and s['loadDates']['benchPress']==T, (s.get('loads'),s.get('loadDates')))
    # one weight on every set: the short form
    for i,r in enumerate((6,6,5)): typ(pg,repbox(pg,'1A',i),r)
    ok('same weight every set: short export line', line(a,'Weighted pull-up')==['1A Weighted pull-up @ +10 kg: 6, 6, 5 (target 3 × 5–8)'], line(a,'Weighted pull-up'))
    # correcting an earlier set after the later ones are logged: the later ones keep the weight they were done at
    typ(pg,kgbox(pg,'1A',0),'7.5')
    ok('correcting set 1 after all three are logged leaves sets 2 and 3 alone', kgs(pg,'1A')==['+7.5','+10','+10'] and day(a)['setLoads']['1A']==['+7.5','+10','+10'], (kgs(pg,'1A'),day(a)['setLoads'].get('1A')))
    ok('...and the export shows it', line(a,'Weighted pull-up')==['1A Weighted pull-up: +7.5 kg × 6, +10 kg × 6, +10 kg × 5 (target 3 × 5–8)'], line(a,'Weighted pull-up'))
    # emptying a box: it follows the set before again
    typ(pg,kgbox(pg,'1B',1),'')
    ok('an emptied kg box goes back to the weight of the set before', kgs(pg,'1B')==['60','60','82.5'] and day(a)['setLoads']['1B']==['60',None,'82.5'], (kgs(pg,'1B'),day(a)['setLoads']['1B']))
    typ(pg,kgbox(pg,'1B',1),70)
    # junk never gets saved as a weight
    for typed,want in (('80kg','80'),('12.','12'),('abc',None),('  22,5 ','22.5')):
        b=kgbox(pg,'2B',0); b.evaluate("(e,v)=>{e.focus(); e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); e.blur();}",typed)
        got=(day(a).get('setLoads',{}).get('2B') or [None])[0]
        ok(f'"{typed.strip()}" in a kg box is saved as {want}', got==want and kgbox(pg,'2B',0).input_value()==(want or ''), (got,kgbox(pg,'2B',0).input_value()))
    ok('an exercise with no starting weight: empty boxes until one is typed, then the rest follow', kgs(pg,'2B')==['22.5','22.5','22.5'], kgs(pg,'2B'))
    # redraw, leave and come back: nothing moves
    a.ev('render()'); ok('a redraw changes nothing', kgs(pg,'1B')==['60','70','82.5'] and repbox(pg,'1B',2).input_value()=='6', kgs(pg,'1B'))
    a.shot('b29_weights',full=False)
    # no field small enough to make an iPhone zoom, nothing wider than the screen
    small=a.ev("[...document.querySelectorAll('#overlay input')].filter(e=>parseFloat(getComputedStyle(e).fontSize)<16).length")
    wide=a.ev("document.querySelector('#overlay').scrollWidth>document.querySelector('#overlay').clientWidth")
    ok('every box is 16 px text or bigger (no zoom) and nothing overflows sideways', small==0 and not wide, (small,wide))
    go_back(pg)
    # the next Upper A (Mon 28 Dec is ahead: view only, but it shows where he'll start)
    goto(a,'2026-12-28'); open_session(pg)
    ok('the next Upper A starts every bench box at 82.5, locked because the day is ahead', kgs(pg,'1B')==['82.5','82.5','82.5'] and pg.locator('#overlay input[data-in=load]:not([disabled])').count()==0, kgs(pg,'1B'))
    go_back(pg)
    # a day logged before this build: one weight for the whole exercise
    goto(a,'2026-12-21'); open_session(pg)
    ok('a day logged before build 29 shows its one weight on every set', kgs(pg,'1B')==['75','75','75'], kgs(pg,'1B'))
    ok('...and exports the same as before', line(a,'Bench','Mon 21 Dec')==['1B Bench press @ 75 kg: 8, 8, 8 (target 3 × 5–8)'], line(a,'Bench','Mon 21 Dec'))
    typ(pg,kgbox(pg,'1B',0),60)
    ok('fixing one set on that old day keeps the others at 75', kgs(pg,'1B')==['60','75','75'] and line(a,'Bench','Mon 21 Dec')==['1B Bench press: 60 kg × 8, 75 kg × 8, 75 kg × 8 (target 3 × 5–8)'], (kgs(pg,'1B'),line(a,'Bench','Mon 21 Dec')))
    ok('filling in an earlier day does not move where the next session starts', sett(a)['loads']['benchPress']=='82.5', sett(a)['loads'])
    ok('...and starts no rest timer', pg.locator('.rest').count()==0)
    go_back(pg)
    # changing the session: the per-set weights go with the session they were logged in
    goto(a,T); pg.locator('[data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('[data-act=pickSession][data-id=lowerA]').tap(); pg.wait_for_timeout(350)
    open_session(pg)
    ok('after changing to Lower A its cards start clean (trap-bar 60, 60, 60)', kgs(pg,'1A')==['60','60','60'] and kgs(pg,'2A')==['65','65','65'], (kgs(pg,'1A'),kgs(pg,'2A')))
    d=day(a); ok('the Upper A weights are parked with Upper A', d.get('bySession',{}).get('upperA',{}).get('setLoads',{}).get('1B')==['60','70','82.5'] and 'setLoads' not in d, (d.get('bySession',{}).get('upperA',{}).get('setLoads'), d.get('setLoads')))
    ok('export keeps them under "Also logged"', 'Also logged, Upper A:' in block(a.ev('exportText()'),'Tue 22 Dec') and '1B Bench press: 60 kg × 10, 70 kg × 8, 82.5 kg × 6' in block(a.ev('exportText()'),'Tue 22 Dec'))
    go_back(pg); pg.locator('[data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('[data-act=pickSession][data-id=upperA]').tap(); pg.wait_for_timeout(350); open_session(pg)
    ok('back to Upper A: every weight returns', kgs(pg,'1B')==['60','70','82.5'] and kgs(pg,'1A')==['+7.5','+10','+10'], (kgs(pg,'1B'),kgs(pg,'1A')))
    done(a)
    for w in (320,430):
        a=App(seed=seed(),port=8962,w=w,flow=True); open_session(a.pg)
        over=a.ev("[...document.querySelectorAll('#overlay .lift')].filter(c=>[...c.querySelectorAll('input,button')].some(e=>{const r=e.getBoundingClientRect(), k=c.getBoundingClientRect(); return r.left<k.left-0.5||r.right>k.right+0.5})).map(c=>c.dataset.slot)")
        ok(f'{w} px wide: every box and button sits inside its card', over==[] and not a.ev("document.querySelector('#overlay').scrollWidth>document.querySelector('#overlay').clientWidth"), over)
        a.shot(f'b29_weights_{w}',full=False); done(a)

# ---------- 2. tick and cross boxes ----------
if group('ticks'):
    a=App(seed=seed({'day:2026-12-21':json.dumps({'check':CHK['check'],'done':{'water':False,'back':True}})}),port=8963,flow=True); pg=a.pg
    cls=lambda k,scope='#view': pg.locator(f'{scope} .tick[data-k="{k}"]').get_attribute('class').split()
    def tap(k,scope='#view'): pg.locator(f'{scope} .tick[data-k="{k}"]').tap(); pg.wait_for_timeout(60)
    keys=a.ev("[...document.querySelectorAll('#view .tick')].map(t=>t.dataset.k)")
    ok('today has a box for water, the flow, the back routine, the walk and each meal', all(k in keys for k in ('water','ex_morningFlow','back','walk','meal_shake','meal_lunch','meal_dinner','meal_dessert')), keys)
    for k in keys:
        tap(k); s1=(cls(k), day(a).get('done',{}).get(k), (day(a).get('missed') or {}).get(k))
        tap(k); s2=(cls(k), day(a).get('done',{}).get(k), (day(a).get('missed') or {}).get(k))
        tap(k); s3=(cls(k), day(a).get('done',{}).get(k), (day(a).get('missed') or {}).get(k))
        ok(f'{k}: one tap ticks, two cross, three clear', s1==(['tick','on'],True,None) and s2==(['tick','no'],None,True) and s3==(['tick'],None,None), (s1,s2,s3))
    ok('clearing the last cross leaves no empty leftovers', 'missed' not in day(a), day(a))
    tap('water'); tap('back'); tap('back'); tap('walk'); tap('walk')
    cols=a.ev("[getComputedStyle(document.querySelector('#view .tick[data-k=water]')).backgroundColor, getComputedStyle(document.querySelector('#view .tick[data-k=back]')).backgroundColor]")
    ok('tick is the soft green, cross the soft red, neither is the blue', cols==['rgb(111, 207, 151)','rgb(242, 139, 130)'], cols)
    marks=a.ev("[document.querySelector('#view .tick[data-k=water] svg path').getAttribute('d'), document.querySelector('#view .tick[data-k=back] svg path').getAttribute('d'), document.querySelectorAll('#view .tick[data-k=meal_shake] svg').length]")
    ok('a tick mark in the ticked box, an X in the crossed one, nothing in a blank one', marks[0].startswith('M5.5') and marks[1].startswith('M7 7') and marks[2]==0, marks)
    rows=a.ev("['water','back'].map(k=>{const r=document.querySelector('#view .tick[data-k='+k+']').closest('.tl'); return [r.className.trim(), getComputedStyle(r.querySelector('.name')).textDecorationLine]})")
    ok('a ticked row is struck through, a crossed row is only dimmed', rows==[['tl done','line-through'],['tl missed','none']], rows)
    a.shot('b29_ticks')
    ex=block(a.ev('exportText()'),'Tue 22 Dec')
    ok('export: crossed boxes are listed as crossed off, and not as done', 'crossed off: back routine, walk' in ex and 'back routine' not in ex.split('crossed off:')[0].split('\n')[-1], ex)
    # a quick double tap is two taps
    pg.locator('#view .tick[data-k=meal_shake]').tap(); pg.locator('#view .tick[data-k=meal_shake]').tap(); pg.wait_for_timeout(80)
    ok('two quick taps land on the cross', cls('meal_shake')==['tick','no'], cls('meal_shake'))
    # Food shows the same boxes, plus creatine
    pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(100)
    ok('Food shows the same states', cls('meal_shake')==['tick','no'] and cls('meal_lunch')==['tick'], (cls('meal_shake'),cls('meal_lunch')))
    for want in (['tick','on'],['tick','no'],['tick']):
        tap('creatine'); ok(f'creatine box: {want[-1] if len(want)>1 else "blank"}', cls('creatine')==want, cls('creatine'))
    tap('creatine'); tap('creatine'); ok('export: crossed creatine', 'crossed off: creatine, back routine, walk' in block(a.ev('exportText()'),'Tue 22 Dec'), block(a.ev('exportText()'),'Tue 22 Dec'))
    # light theme has its own soft pair
    a.ev("()=>{setSetting('theme','light'); applyTheme(); render();}"); pg.wait_for_timeout(60)
    lc=a.ev("[getComputedStyle(document.querySelector('#view .tick[data-k=creatine]')).backgroundColor, getComputedStyle(document.querySelector('#view .tick[data-k=meal_shake]')).backgroundColor]")
    ok('light theme: cross soft red too', lc==['rgb(228, 117, 106)','rgb(228, 117, 106)'], lc)
    a.ev("()=>{setSetting('theme','dark'); applyTheme(); render();}")
    # data from before this build: done:false means blank
    goto(a,'2026-12-21'); ok('an old "not done" entry shows blank, an old "done" shows ticked', cls('water')==['tick'] and cls('back')==['tick','on'], (cls('water'),cls('back')))
    # a day ahead: nothing to tap
    goto(a,'2026-12-24'); before=a.ev("localStorage.getItem('day:2026-12-24')")
    n=pg.locator('#view .tick:not([disabled])').count(); pg.locator('#view .tick').first.tap(force=True); pg.wait_for_timeout(60)
    ok('boxes on a day ahead are locked', n==0 and a.ev("localStorage.getItem('day:2026-12-24')")==before, n)
    done(a)

# ---------- 3. a crossed meal: what did you have ----------
if group('meals'):
    a=App(seed=seed(days=(T,'2026-12-21','2026-12-23')),port=8964,flow=True); pg=a.pg
    def tap(k): pg.locator(f'#view .tick[data-k="{k}"]').tap(); pg.wait_for_timeout(60)
    had=lambda: pg.locator('#view input.had')
    ok('no line to start with', had().count()==0)
    tap('meal_lunch'); ok('ticked lunch: still no line', had().count()==0)
    tap('meal_lunch'); ok('crossed lunch: one line under it, empty, not focused (no keyboard popping up mid-taps)', had().count()==1 and had().input_value()=='' and a.ev("document.activeElement===document.body || document.activeElement.tagName==='BUTTON'"), a.ev("document.activeElement.tagName"))
    ok('the line asks what he had', had().get_attribute('placeholder')=='What did you have?')
    had().tap(); pg.wait_for_timeout(120)
    ok('tapping the line puts the cursor in it and does not open the portions', a.ev("document.activeElement.dataset.in")=='had' and a.ev("JSON.stringify(S.mealOpen)")=='{}' and pg.locator('#view .meal').count()==0, a.ev("JSON.stringify(S.mealOpen)"))
    txt='Maccas: large Big Mac meal, Coke Zero & 6 nuggets'
    pg.keyboard.type(txt, delay=8); pg.wait_for_timeout(60)
    ok('every character arrives and is saved as typed', had().input_value()==txt and day(a).get('had',{}).get('lunch')==txt, (had().input_value(), day(a).get('had')))
    pg.keyboard.press('Enter'); pg.wait_for_timeout(60); ok('Done on the keyboard leaves the box', a.ev("document.activeElement.dataset.in")!='had')
    ok('the Save button went back to "Save" after typing', pg.locator('#view [data-act=saveSec]').inner_text()=='Save')
    pg.locator('#view [data-act=saveSec]').tap(); pg.wait_for_timeout(80); ok('...and Save confirms it', 'Saved' in pg.locator('#view [data-act=saveSec]').inner_text() and had().input_value()==txt)
    ex=block(a.ev('exportText()'),'Tue 22 Dec')
    ok('export: not the planned meal, and what he had', f'Lunch: not the planned meal, had {txt}' in ex and 'ate lunch' not in ex, ex)
    # opening the portions still works, and the line survives it
    pg.locator('#view [data-act=meal][data-m=lunch] .name').tap(); pg.wait_for_timeout(80)
    ok('the row still opens its portions, with the line kept', pg.locator('#view .meal .it').count()>=3 and had().input_value()==txt)
    a.shot('b29_meal_today')
    # a second crossed meal with nothing written
    tap('meal_dinner'); tap('meal_dinner')
    ok('two crossed meals, two lines', had().count()==2)
    ex=block(a.ev('exportText()'),'Tue 22 Dec'); ok('export: crossed with nothing written says so', 'Dinner: not the planned meal, nothing written' in ex, ex)
    # Food shows and edits the same text
    pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(100)
    f=pg.locator('#view .card.meal input.had[data-m=lunch]')
    ok('Food shows the same line and text under the crossed meal', f.count()==1 and f.input_value()==txt and 'missed' in pg.locator('#view .card.meal').nth(1).get_attribute('class'))
    f.tap(); pg.keyboard.press('End'); pg.keyboard.type(' x'); pg.wait_for_timeout(60); a.shot('b29_meal_food')
    pg.locator('#tabs [data-v=today]').tap(); pg.wait_for_timeout(100)
    ok('an edit on Food shows on Today', pg.locator('#view input.had[data-m=lunch]').input_value()==txt+' x')
    # awkward text
    nasty='<b>bold</b> "quotes" & a\'s <img src=x onerror=alert(1)>'
    typ(pg,pg.locator('#view input.had[data-m=lunch]'),nasty); a.ev('render()'); pg.wait_for_timeout(50)
    ok('awkward characters come back exactly, as text', pg.locator('#view input.had[data-m=lunch]').input_value()==nasty and pg.locator('#view b, #view img').count()==0 and nasty in a.ev('exportText()'), pg.locator('#view input.had[data-m=lunch]').input_value())
    typ(pg,pg.locator('#view input.had[data-m=lunch]'),'y'*260); ok('long text stops at 200 characters', len(pg.locator('#view input.had[data-m=lunch]').input_value())==200)
    typ(pg,pg.locator('#view input.had[data-m=lunch]'),'pizza')
    # uncrossing hides the line; crossing again brings the text back
    tap('meal_lunch'); ok('clearing the cross hides the line and drops it from the export', pg.locator('#view input.had[data-m=lunch]').count()==0 and 'Lunch:' not in block(a.ev('exportText()'),'Tue 22 Dec'))
    tap('meal_lunch'); tap('meal_lunch'); ok('crossing it again brings the text back', pg.locator('#view input.had[data-m=lunch]').input_value()=='pizza')
    typ(pg,pg.locator('#view input.had[data-m=lunch]'),''); ok('emptying the line leaves nothing behind', 'lunch' not in (day(a).get('had') or {}), day(a).get('had'))
    # a fast day in the past, and yesterday
    goto(a,'2026-12-21'); tap('meal_shake'); tap('meal_shake'); typ(pg,pg.locator('#view input.had[data-m=shake]'),'toast')
    ok('works on a past day', day(a,'2026-12-21').get('had')=={'shake':'toast'} and 'Shake: not the planned meal, had toast' in block(a.ev('exportText()'),'Mon 21 Dec'))
    # a day ahead: no cross, so no line; and a stray typed event is refused
    a.ev("()=>{localStorage.setItem('day:2026-12-24', JSON.stringify({missed:{meal_lunch:true},had:{lunch:'old'}}));}"); goto(a,'2026-12-24')
    ok('a day ahead never shows the line', pg.locator('#view input.had').count()==0)
    done(a)

# ---------- 4. the full-screen photo viewer ----------
if group('viewer'):
    a=App(seed=seed(),port=8965,flow=True); pg=a.pg
    cdp=a.ctx.new_cdp_session(pg)
    def touch(seq):
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(seq[0])]})
        for pts in seq[1:]:
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(pts)]}); pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(280)
    def drag(x0,y0,x1,y1,n=8): touch([[(x0+(x1-x0)*i/n, y0+(y1-y0)*i/n)] for i in range(n+1)])
    def pinch(cx,cy,d0,d1,n=10): touch([[(cx-(d0+(d1-d0)*i/n)/2,cy),(cx+(d0+(d1-d0)*i/n)/2,cy)] for i in range(n+1)])
    pv=lambda: a.ev("({on:document.querySelector('#viewer').classList.contains('on'), photo:!!S.photo, s:PV.s, x:PV.x, y:PV.y, i:PV.i, n:PV.list.length})")
    rect=lambda: a.ev("(()=>{const e=document.querySelector('#pvImg'); const r=e.getBoundingClientRect(); return {l:r.left,t:r.top,w:r.width,h:r.height,nw:e.naturalWidth,nh:e.naturalHeight}})()")
    def howto(ex): a.ev("ex=>{S.view='today'; S.date='2026-12-22'; S.stack=[{type:'session'},{type:'howto',ex}]; render();"+SYNC+"settling=false;}",ex); pg.wait_for_timeout(120)
    def loaded(): pg.wait_for_function("document.querySelector('#pvImg') && document.querySelector('#pvImg').complete && document.querySelector('#pvImg').naturalWidth>0")
    # get there the way he does: session, the "i", then a picture
    open_session(pg); pg.locator('.lift[data-slot="1B"] .info').tap(); pg.wait_for_timeout(200)
    figs=pg.locator('#overlay .photos figure')
    sq=a.ev("[...document.querySelectorAll('#overlay .photos img')].map(i=>{const r=i.getBoundingClientRect(); return Math.abs(r.width-r.height)<1})")
    ok('library photos are still squares on the how-to', figs.count()==2 and all(sq), sq)
    ok('no credit line, no hint text under the pictures', pg.locator('#overlay .credit').count()==0 and 'CC BY' not in a.text('#overlay') and 'YouTube' not in a.text('#overlay') and 'Tap a picture' not in a.text('#overlay'))
    top0=a.ev("document.querySelector('#overlay').scrollTop")
    figs.nth(1).tap(); pg.wait_for_selector('#viewer.on'); loaded(); p=pv(); r=rect()
    ok('tapping the second picture opens it full screen as "2 / 2"', p['on'] and p['photo'] and p['i']==1 and p['n']==2 and '2 / 2' in a.text('#viewer'), (p,a.text('#viewer')))
    ok('the whole picture shows, uncropped, as wide as the screen', abs(r['w']-390)<1 and abs(r['w']/r['h']-r['nw']/r['nh'])<0.02 and r['t']>=0 and r['t']+r['h']<=844.5, r)
    ok('the picture is a full-size one, not a thumbnail', r['nw']>=700, r['nw'])
    ok('the only words are the caption and the counter', a.text('#viewer').replace('×','').replace('‹','').replace('›','').split()==['End','2','/','2'], a.text('#viewer'))
    a.shot('b29_viewer',full=False)
    # double-tap in, double-tap out
    pg.touchscreen.tap(300,400); pg.touchscreen.tap(300,400); pg.wait_for_timeout(300); p=pv(); r2=rect()
    ok('double-tap zooms in to 2.5×', abs(p['s']-2.5)<0.01 and abs(r2['w']-r['w']*2.5)<2, p)
    ok('...around the spot that was tapped', abs((300-r2['l'])/r2['w'] - (300-r['l'])/r['w'])<0.02 or r2['l']>-1 or r2['l']+r2['w']<391, (r,r2))
    ok('arrows and caption get out of the way while zoomed', a.ev("getComputedStyle(document.querySelector('.pv-cap')).opacity")=='0')
    # drag around: the picture never leaves a gap at an edge it covers
    drag(200,400,380,700); e1=rect(); drag(200,400,-300,-300); drag(200,400,-300,-300); e2=rect()
    ok('dragging moves it, and it stops at its edges', e1['l']<=0.5 and e1['l']+e1['w']>=389.5 and e2['l']<=0.5 and e2['l']+e2['w']>=389.5 and abs(e2['l']+e2['w']-390)<1 and e1['l']>e2['l'], (e1,e2))
    a.shot('b29_viewer_zoom',full=False)
    pg.touchscreen.tap(200,420); pg.touchscreen.tap(200,420); pg.wait_for_timeout(300); p=pv()
    ok('double-tap again goes back to the whole picture', p['s']==1 and p['x']==0 and p['y']==0, p)
    # pinch
    pinch(195,420,80,300); p=pv(); ok('pinching out zooms in', 2<p['s']<=4, p)
    pinch(195,420,60,900); p=pv(); ok('zoom stops at 4×', abs(p['s']-4)<0.01, p)
    vv=a.ev("[window.visualViewport ? visualViewport.scale : 1, document.documentElement.clientWidth, document.querySelector('meta[name=viewport]').content]")
    ok('the page itself never zoomed', vv[0]==1 and vv[1]==390 and 'user-scalable=no' in vv[2] and 'maximum-scale=1' in vv[2], vv)
    pinch(195,420,300,40); p=pv(); ok('pinching in goes back to the whole picture, not smaller', p['s']==1 and p['x']==0 and p['y']==0, p)
    # swipe between pictures
    drag(120,420,340,420); pv1=pv(); ok('swipe right: previous picture', pv1['i']==0 and '1 / 2' in a.text('#viewer'), pv1)
    drag(120,420,340,420); ok('swiping past the first one stays put and snaps back', pv()['i']==0 and pv()['x']==0 and pv()['on'])
    drag(340,420,100,420); ok('swipe left: next picture', pv()['i']==1)
    drag(340,420,100,420); ok('swiping past the last one stays put', pv()['i']==1 and pv()['on'])
    drag(200,400,215,410); ok('a small wobble does nothing', pv()['i']==1 and pv()['on'] and pv()['s']==1)
    ok('on a phone no arrow buttons sit on the picture', pg.locator('.pv-prev').is_hidden() and pg.locator('.pv-next').is_hidden())
    drag(384,420,150,420); drag(8,420,250,420); ok('a swipe that starts at the very edge of the screen works too', pv()['i']==0 and pv()['on'], pv())
    ok('the page behind did not move', a.ev("document.querySelector('#overlay').scrollTop")==top0 and a.ev('scrollY')==0)
    # closing: Back, the ×, a swipe down
    a.ev('history.back()'); pg.wait_for_timeout(450); st=a.ev("[document.querySelector('#viewer').classList.contains('on'), !!S.photo, S.stack.map(x=>x.type).join('>'), document.querySelector('#viewer').innerHTML.length, document.body.classList.contains('pv-open')]")
    ok('Back closes the picture and nothing else', st==[False,False,'session>howto',0,False], st)
    figs.first.tap(); pg.wait_for_selector('#viewer.on'); pg.locator('.pv-x').tap(); pg.wait_for_timeout(350)
    ok('the × closes it', not pv()['on'] and a.ev("S.stack.length")==2)
    figs.first.tap(); pg.wait_for_selector('#viewer.on'); loaded(); drag(195,300,200,520); pg.wait_for_timeout(200)
    ok('a swipe down closes it', not pv()['on'] and a.ev("S.stack.length")==2)
    figs.first.tap(); pg.wait_for_selector('#viewer.on'); loaded(); drag(195,500,195,250); ok('a swipe up does not', pv()['on'] and pv()['y']==0)
    pg.touchscreen.tap(195,420); pg.wait_for_timeout(400); ok('a single tap does nothing', pv()['on'] and pv()['s']==1)
    a.ev('history.back()'); pg.wait_for_timeout(450)
    # open and close a lot: Back still walks out one screen at a time
    for i in range(6):
        figs.nth(i%2).tap(); pg.wait_for_selector('#viewer.on'); a.ev('history.back()'); pg.wait_for_timeout(450)
    go_back(pg); s1=a.ev("S.stack.map(x=>x.type).join('>')"); go_back(pg); s2=a.ev("S.stack.length")
    ok('after six open-and-closes, Back still goes how-to, then session, then Today', s1=='session' and s2==0, (s1,s2))
    # stills: several pictures, their own shape; one-picture how-tos have no counter or arrows
    multi=a.ev("Object.entries(H.exercises).filter(([k,h])=>h.kind==='still' && h.img.length>=3).map(([k])=>k)[0]"); one=a.ev("Object.entries(H.exercises).filter(([k,h])=>(h.img||[]).length===1).map(([k])=>k)[0]")
    howto(multi); n=pg.locator('#overlay .photos figure').count(); pg.locator('#overlay .photos figure').nth(2).tap(); pg.wait_for_selector('#viewer.on'); loaded(); r=rect()
    ok(f'a still ({multi}): the third picture opens as "3 / {n}", whole', pv()['i']==2 and f'3 / {n}' in a.text('#viewer') and abs(r['w']/r['h']-r['nw']/r['nh'])<0.02 and r['w']<=390.5 and r['h']<=844.5, (pv(),r))
    # turn the phone: it still fits
    pg.set_viewport_size({'width':844,'height':390}); pg.wait_for_timeout(200); r=rect()
    ok('sideways: the picture still fits the screen', r['w']<=844.5 and r['h']<=390.5 and r['t']>=-0.5 and r['l']>=-0.5 and abs(r['w']/r['h']-r['nw']/r['nh'])<0.02, r)
    pg.set_viewport_size({'width':390,'height':844}); pg.wait_for_timeout(450); a.ev('history.back()'); pg.wait_for_timeout(450)
    if one:
        howto(one); pg.locator('#overlay .photos figure').first.tap(); pg.wait_for_selector('#viewer.on')
        ok(f'a one-picture how-to ({one}): no counter', a.ev("document.querySelector('#pvN').textContent")=='')
        drag(340,420,100,420); ok('...and a swipe does nothing', pv()['on'] and pv()['i']==0); a.ev('history.back()'); pg.wait_for_timeout(450)
    # a how-to opened from the back-routine sheet
    a.ev("()=>{S.stack=[]; S.sheet=null; render();"+SYNC+"settling=false;}"); pg.locator('#view [data-act=sheet][data-b=backRoutine]').tap(); pg.wait_for_selector('#sheet.on')
    pg.locator('#sheet .info').first.tap(); pg.wait_for_timeout(200)
    if pg.locator('#overlay .photos figure').count():
        pg.locator('#overlay .photos figure').first.tap(); pg.wait_for_selector('#viewer.on'); a.ev('history.back()'); pg.wait_for_timeout(450)
        ok('from the back routine list: picture closes back to the how-to, then the list', not pv()['on'] and a.ev("S.stack.length")==1 and a.ev("!!S.sheet"))
    # every how-to: each picture opens the right one
    a.ev("()=>{S.stack=[]; S.sheet=null; render();"+SYNC+"}"); bad=[]
    for ex in a.ev("Object.entries(H.exercises).filter(([k,h])=>(h.img||[]).length).map(([k])=>k)"):
        howto(ex)
        for i in range(pg.locator('#overlay .photos figure').count()):
            pg.locator('#overlay .photos figure').nth(i).evaluate('e=>e.click()'); pg.wait_for_function("!!S.photo")
            g=a.ev("i=>[PV.i, document.querySelector('#pvImg').getAttribute('src'), document.querySelectorAll('#overlay .photos img')[i].getAttribute('src')]",i)
            if g[0]!=i or g[1]!=g[2]: bad.append((ex,i,g))
            a.ev('history.back()'); pg.wait_for_function("!S.photo"); a.ev('settling=false')   # skip the short pause after a screen closes
    ok('on every how-to, every picture opens itself', not bad, bad[:3])
    done(a)
    # a mouse on a computer
    a=App(seed=seed(),port=8966,flow=True,mobile=False,w=1100,h=800,dpr=1); pg=a.pg
    a.ev("()=>{S.stack=[{type:'session'},{type:'howto',ex:'benchPress'}]; render();"+SYNC+"settling=false;}"); pg.wait_for_timeout(100)
    pg.locator('#overlay .photos figure').first.click(); pg.wait_for_selector('#viewer.on')
    ok('with a mouse there is an arrow button for the next picture, none for "previous" on the first', pg.locator('.pv-next').is_visible() and pg.locator('.pv-prev').is_hidden())
    pg.locator('.pv-next').click(); pg.wait_for_timeout(80); i0=a.ev('PV.i')
    ok('the arrow button steps to the next picture and swaps sides', i0==1 and pg.locator('.pv-prev').is_visible() and pg.locator('.pv-next').is_hidden(), i0)
    pg.mouse.move(550,400); pg.mouse.wheel(0,-300); pg.wait_for_timeout(80); s1=a.ev('PV.s'); pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(60); i1=a.ev('PV.i'); pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    ok('with a mouse: wheel zooms, arrow keys step, Esc closes', s1>1 and i1==0 and not a.ev("document.querySelector('#viewer').classList.contains('on')"), (s1,i1))
    done(a)

# ---------- 5. the pictures themselves, and credits ----------
# Exercises that are fine without a picture: riding a bike and jogging need no showing.
NO_PICTURE_OK={'bike','zone2Ride','jogWalk'}
if group('photos'):
    from PIL import Image as _I
    Hd=json.load(open(ROOT+'/data/howto.json')); X=Hd['exercises']; Pd=json.load(open(ROOT+'/data/program.json'))
    used={im[0] for h in X.values() for im in (h.get('img') or [])}; have={os.path.basename(f) for f in glob.glob(ROOT+'/photos/*')}
    ok('every picture the how-tos name is in photos/', used<=have, sorted(used-have)[:5])
    ok('no picture in photos/ that nothing uses', have<=used, sorted(have-used)[:5])
    # library photos are 850 px; a still is as big as its video allowed (a few come from small or upright videos)
    small=[(f,_I.open(ROOT+'/photos/'+f).size) for f in sorted(used) if max(_I.open(ROOT+'/photos/'+f).size)<(600 if f.startswith('L_') else 500)]
    ok('every picture is big enough to zoom into (library 600 px, stills 500 px on the long side)', not small, small[:5])
    big=[(f,os.path.getsize(ROOT+'/photos/'+f)//1024) for f in sorted(used) if os.path.getsize(ROOT+'/photos/'+f)>260*1024]
    ok('no picture over 260 KB', not big, big[:5])
    wrong=[(k,im[0]) for k,h in X.items() if h.get('kind')=='still' for im in h['img'] if len(im)!=4 or tuple(im[2:])!=_I.open(ROOT+'/photos/'+im[0]).size]
    ok('every still carries its real size', not wrong, wrong[:5])
    ok('no credit text in the how-to data that the app could show', not [k for k,h in X.items() if 'credit' in h])
    readme=open(ROOT+'/README.md').read()
    srcs=[u for h in X.values() if h.get('source') for u in ([h['source'][1]] if isinstance(h['source'][1],str) else [s[1] for s in h['source']])]
    nosrc=[k for k,h in X.items() if h.get('kind')=='still' and not h.get('source')]
    ok('every still still has its source on record, and the README lists every one', not nosrc and all(u in readme for u in srcs), (nosrc,[u for u in srcs if u not in readme][:3]))
    labels={h['demo']['label'] for h in X.values() if h.get('demo')}
    ok('demo links carry no names', labels<={'Demo','Cartwheel bail demo'}, labels)
    live={i['ex'] for s in Pd['sessions'].values() for b in s['blocks'] for i in b.get('items',[])} | {i['ex'] for b in Pd['blocks'].values() for i in b.get('items',[])} | {t['ex'] for d in Pd['week'].values() for t in d['timeline'] if t.get('ex')} | {i['ex'] for i in Pd['library']['items']}
    nopic=sorted(k for k in live if not (X.get(k) or {}).get('img'))
    ok('every exercise he does has pictures, bar the ones that need none', set(nopic)<=NO_PICTURE_OK, sorted(set(nopic)-NO_PICTURE_OK))
    # on screen: no credit anywhere, demo links plain
    a=App(seed=seed(),port=8967,flow=True); pg=a.pg; txt=[]
    for ex in X:
        a.ev("ex=>{S.stack=[{type:'howto',ex}]; render();}",ex); txt.append(a.text('#overlay'))
    alltext='\n'.join(txt)
    hits=[w for w in ('CC BY','licence','on YouTube','Stills:','@','Joseph Curran','Maximus','Bulletproof','Trevor Shan','Kit Laughlin','Lance Goyke','Fitness Volt') if w in alltext]
    ok('no credit, name or licence wording on any how-to', not hits, hits)
    done(a)
    # old saved pictures are dropped from the phone once the new ones are all saved
    a=App(when=None,seed={},port=8968,sw='allow'); pg=a.pg
    pg.wait_for_function("navigator.serviceWorker.controller", timeout=20000)
    a.ev("async()=>{const c=await caches.open('training-photos-1'); await c.put(new URL('photos/Band_Pull_Apart__0.jpg',location.href).href, new Response('old')); await c.put(new URL('icons/keep-me.png',location.href).href, new Response('icon')); const s=JSON.parse(localStorage.getItem('settings')||'{}'); delete s.pruned; localStorage.setItem('settings',JSON.stringify(s));}")
    pg.reload(); pg.wait_for_selector('#view h1, #view .alert')
    try:
        pg.wait_for_function("JSON.parse(localStorage.getItem('settings')||'{}').pruned===VERSION", timeout=40000)
        # the helper finishes saving each picture a moment after the app has asked for it
        pg.wait_for_function("n=>caches.open('training-photos-1').then(c=>c.keys()).then(k=>k.filter(r=>r.url.includes('/photos/')).length>=n)", arg=len(used), timeout=40000)
    except Exception: pass
    st=a.ev("(async()=>{const c=await caches.open('training-photos-1'); const k=(await c.keys()).map(r=>new URL(r.url).pathname); return {old:k.some(u=>u.endsWith('/photos/Band_Pull_Apart__0.jpg')), icon:k.some(u=>u.endsWith('/icons/keep-me.png')), pics:k.filter(u=>u.includes('/photos/')).length, mark:JSON.parse(localStorage.getItem('settings')||'{}').pruned}})()")
    ok('a saved picture the app no longer uses is dropped; current pictures and icons are kept', st['old'] is False and st['icon'] is True and st['pics']==len(used) and st['mark']==VER, (st,len(used)))
    done(a)

