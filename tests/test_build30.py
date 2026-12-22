"""Build 30: one check per bug the four testers found in build 29 (and a few that were older), so none comes back.
Each drives the app the way a thumb would.
    python3 tests/test_build30.py            # everything
    python3 tests/test_build30.py weights    # one group: weights, today, nav, words"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, sys, re
from hunt_lib import *
checks=[]; allerrs=[]
def ok(name, cond, info=''): checks.append((name,bool(cond),info))
CHK={'check':{'wokeAt':'6:00','weightKg':'90.4','backPain':2}}
T='2026-12-22'
def seed(extra=None, days=(T,), st=None):
    s={('day:'+d): json.dumps(CHK) for d in days}; s['settings']=json.dumps(st if st is not None else {'theme':'dark','loads':{'benchPress':'80'}}); s.update(extra or {}); return s
def done(a):
    allerrs.extend([e for e in a.errs if 'Service Worker' not in e and 'Access is denied for this document' not in e]); a.close()
def day(a,k=T): return json.loads(a.ev(f"localStorage.getItem('day:{k}')") or '{}')
def sett(a): return json.loads(a.ev("localStorage.getItem('settings')") or '{}')
def open_session(pg): pg.locator('[data-act=openSession]').first.tap(); pg.wait_for_selector('#overlay.on')
def go_back(pg): pg.locator('#overlay [data-act=back]').first.tap(); pg.wait_for_timeout(450)
SYNC="history.replaceState({n:layers()},'');"   # a shortcut that changes what is open without tapping has to tell the Back history, as a tap would
def goto(a,k,view='today'): a.ev("([k,v])=>{S.view=v; S.date=k; S.stack=[]; S.sheet=null; render();"+SYNC+"settling=false;}",[k,view]); a.pg.wait_for_timeout(40)
def kgs(pg,slot): return [b.input_value() for b in pg.locator(f'.lift[data-slot="{slot}"] input[data-in=load]').all()]
def kgbox(pg,slot,i): return pg.locator(f'.lift[data-slot="{slot}"] input[data-in=load]').nth(i)
def repbox(pg,slot,i): return pg.locator(f'.lift[data-slot="{slot}"] input[data-in=set]').nth(i)
def typ(pg,loc,val,leave=True):
    loc.scroll_into_view_if_needed(); loc.tap(); pg.wait_for_timeout(50); pg.keyboard.press('Control+A'); pg.keyboard.press('Backspace')
    if str(val)!='': pg.keyboard.type(str(val))
    pg.wait_for_timeout(40)
    if leave: loc.evaluate('e=>e.blur()'); pg.wait_for_timeout(40)
def block(ex,start): return next((b for b in ex.split('\n\n') if b.startswith(start)), '')
def line(a,name,k='Tue 22 Dec'): return [l.strip() for l in block(a.ev('exportText()'),k).split('\n') if name in l]
def redraw(a): a.ev("()=>{const ov=document.querySelector('#overlay'); S.stack[S.stack.length-1].scroll=ov.scrollTop; render();}"); a.pg.wait_for_timeout(60)
only=set(sys.argv[1:])
def group(n): return not only or n in only
def _report():
    fails=[c for c in checks if not c[1]]
    print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]; print('errors',allerrs[:10])
import atexit; atexit.register(_report)

# ---------- 1. weights ----------
if group('weights'):
    a=App(seed=seed(),port=8971,flow=True); pg=a.pg
    open_session(pg)
    # a card with no starting weight: what is typed on it must not become its own starting point
    typ(pg,kgbox(pg,'2B',0),20); ok('row: 20 typed, the other sets follow', kgs(pg,'2B')==['20','20','20'], kgs(pg,'2B'))
    typ(pg,kgbox(pg,'2B',0),''); ok('row: weight cleared, all three boxes empty', kgs(pg,'2B')==['','',''], kgs(pg,'2B'))
    redraw(a); ok('...and it stays cleared after the screen is redrawn (it used to come back)', kgs(pg,'2B')==['','',''], kgs(pg,'2B'))
    ok('...and the next session does not start from the weight he took back', 'chestSupportedRow' not in sett(a).get('loads',{}), sett(a).get('loads'))
    typ(pg,repbox(pg,'2B',0),10)
    ok('row: reps with no weight export with no weight', line(a,'Chest-supported row')==['2B Chest-supported row: 10 (target '+a.ev("document.querySelector('.lift[data-slot=\"2B\"]').dataset.tg")+')'], line(a,'Chest-supported row'))
    typ(pg,repbox(pg,'4A',0),12); typ(pg,kgbox(pg,'4A',1),25); typ(pg,repbox(pg,'4A',1),12)
    ok('pushdown: set 1 without a weight, set 2 at 25', kgs(pg,'4A')==['','25'] and line(a,'Triceps pushdown')[0].startswith('4A Triceps pushdown: 12, 25 kg × 12'), (kgs(pg,'4A'),line(a,'Triceps pushdown')))
    pg.locator('.lift[data-slot="4A"] .info').tap(); pg.wait_for_timeout(250); go_back(pg)
    ok('...and a trip to the how-to and back leaves set 1 without a weight (it used to turn into 25)', kgs(pg,'4A')==['','25'] and line(a,'Triceps pushdown')[0].startswith('4A Triceps pushdown: 12, 25 kg × 12'), (kgs(pg,'4A'),line(a,'Triceps pushdown')))
    # reps first, then the weight, two digits
    typ(pg,repbox(pg,'4B',0),12); typ(pg,repbox(pg,'4B',1),12)
    kgbox(pg,'4B',0).scroll_into_view_if_needed(); kgbox(pg,'4B',0).tap(); pg.wait_for_timeout(60); pg.keyboard.type('25'); pg.wait_for_timeout(60); kgbox(pg,'4B',0).evaluate('e=>e.blur()'); pg.wait_for_timeout(40)
    ok('rear delt: reps first, then 25: both sets at 25 (the second used to stick at 2)', kgs(pg,'4B')==['25','25'] and day(a)['setLoads']['4B']==['25',None], (kgs(pg,'4B'),day(a).get('setLoads',{}).get('4B')))
    ok('...exported as one weight, and the next session starts at 25', line(a,'Rear delt raise')[0].startswith('4B Rear delt raise @ 25 kg: 12, 12') and sett(a)['loads'].get('rearDeltRaise')=='25', (line(a,'Rear delt raise'),sett(a)['loads']))
    # done sets hold their weight; a set that stops being done lets go of it
    typ(pg,repbox(pg,'3B',1),8); typ(pg,kgbox(pg,'3B',0),7)
    ok('lateral raise: a rep in set 2, then 7 on set 1: set 2 holds 6', kgs(pg,'3B')==['7','6'] and day(a).get('setHeld',{}).get('3B')==[False,True], (kgs(pg,'3B'),day(a).get('setHeld')))
    typ(pg,repbox(pg,'3B',1),'')
    ok('...the rep deleted: set 2 follows set 1 again (it used to stay frozen at 6)', kgs(pg,'3B')==['7','7'] and '3B' not in day(a).get('setHeld',{}) and day(a)['setLoads']['3B']==['7',None], (kgs(pg,'3B'),day(a).get('setLoads',{}).get('3B'),day(a).get('setHeld')))
    # a weight typed and taken back does not become next session's start
    typ(pg,kgbox(pg,'1B',0),100); ok('bench: 100 typed is remembered', sett(a)['loads']['benchPress']=='100')
    typ(pg,kgbox(pg,'1B',0),''); ok('bench: cleared again, back to the 80 it started from, on the card and for next time', kgs(pg,'1B')==['80','80','80'] and sett(a)['loads']['benchPress']=='80', (kgs(pg,'1B'),sett(a)['loads']))
    # tidy numbers
    for typed,want in (('.5','0.5'),('00080','80'),('80.0','80'),('22,5','22.5'),('abc','80')):
        typ(pg,kgbox(pg,'1B',0),typed); got=kgs(pg,'1B')[0]
        ok(f'bench kg box: "{typed}" is kept as {want}', got==want, got)
    typ(pg,kgbox(pg,'1B',0),'')
    typ(pg,kgbox(pg,'1A',1),'12.5'); ok('pull-ups: added weight always carries its plus, typed or not', kgs(pg,'1A')==['+10','+12.5','+12.5'], kgs(pg,'1A'))
    typ(pg,kgbox(pg,'1A',1),'10'); typ(pg,repbox(pg,'1A',0),6); typ(pg,repbox(pg,'1A',1),6)
    ok('...so 10 typed on set 2 is the same weight as +10 on set 1', line(a,'Weighted pull-up')[0].startswith('1A Weighted pull-up @ +10 kg: 6, 6'), line(a,'Weighted pull-up'))
    # reps are whole numbers
    repbox(pg,'2A',0).scroll_into_view_if_needed(); repbox(pg,'2A',0).tap(); pg.keyboard.type('8.5'); pg.wait_for_timeout(60)
    ok('a reps box keeps whole numbers only', day(a)['sets']['2A'][0]=='8' and repbox(pg,'2A',0).input_value()=='8', (day(a)['sets'].get('2A'),repbox(pg,'2A',0).input_value()))
    # a card that was only touched has nothing to report
    p3=pg.locator('.lift[data-slot="3A"] .pain'); p3.scroll_into_view_if_needed(); p3.tap(); pg.wait_for_timeout(80); pg.locator('.lift[data-slot="3A"] .pain').tap(); pg.wait_for_timeout(80); pg.locator('.lift[data-slot="3A"] .pain').tap(); pg.wait_for_timeout(80)
    ok('pain tapped on and off again leaves no line in the export', line(a,'Incline')==[] and 'pain' not in day(a) or not day(a).get('pain'), (line(a,'Incline'),day(a).get('pain')))
    # the rest bar
    ok('the rest bar is running (sets were logged today)', a.ev('!!S.rest'))
    go_back(pg); pg.locator('#view [data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('#sheet [data-act=pickSession][data-id=boxing]').tap(); pg.wait_for_timeout(500)
    ok('changing the session clears a rest that was running for the old one', a.ev('S.rest')==None and a.ev('sessionIdFor(S.date)')=='boxing', a.ev('S.rest'))
    pg.locator('#view [data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('#sheet [data-act=pickSession][data-id=upperA]').tap(); pg.wait_for_timeout(500)
    open_session(pg); pg.locator('#overlay [data-act=finish]').scroll_into_view_if_needed(); pg.locator('#overlay [data-act=finish]').tap(); pg.wait_for_timeout(600)
    open_session(pg); a.ev('S.rest=null'); typ(pg,repbox(pg,'1B',0),9)
    ok('correcting a number in a finished session does not start the rest bar', a.ev('S.rest')==None and pg.locator('.rest').count()==0)
    done(a)
    # filling in an earlier day after a later one
    a=App(when='2026-12-31T14:10:00+11:00',seed=seed(days=('2026-12-28','2026-12-31')),port=8972,flow=True); pg=a.pg
    open_session(pg); card='.lift[data-ex="lateralRaise"]'
    lr=pg.locator(card+' input[data-in=load]').first; typ(pg,lr,8); typ(pg,pg.locator(card+' input[data-in=set]').first,12)
    ok('Thursday: lateral raise logged at 8', sett(a)['loads'].get('lateralRaise')=='8' and sett(a)['loadDates'].get('lateralRaise')=='2026-12-31')
    go_back(pg); goto(a,'2026-12-28'); open_session(pg)
    got=[b.input_value() for b in pg.locator(card+' input[data-in=load]').all()]
    ok("Monday, opened afterwards: its card starts from the program's 6, not from Thursday's 8", got==['6','6'], got)
    done(a)
    # narrow phone: the Pain button keeps its place
    a=App(seed=seed(),port=8973,w=360,h=740); pg=a.pg; open_session(pg)
    pb=pg.locator('.lift[data-slot="1B"] .pain'); pb.scroll_into_view_if_needed(); b0=pb.bounding_box(); pb.tap(); pg.wait_for_timeout(120); b1=pg.locator('.lift[data-slot="1B"] .pain').bounding_box()
    ok('360 px: "+ Pain" does not move or change size when it becomes "Pain 3–5"', abs(b0['y']-b1['y'])<1 and abs(b0['x']-b1['x'])<1 and abs(b0['width']-b1['width'])<1, (b0,b1))
    kb=kgbox(pg,'1B',0).bounding_box(); ok('kg boxes are 40 px high', kb['height']>=40, kb)
    done(a)

# ---------- 2. Today and Food ----------
if group('today'):
    a=App(when='2026-12-28T14:10:00+11:00',seed=seed(days=['2026-12-2%d'%i for i in range(2,9)],extra={'day:2026-12-21':json.dumps({'check':CHK['check'],'done':{'meal_lunch':True}}),'day:2026-12-17':json.dumps({'check':CHK['check'],'end':{'finished':True},'sets':{'A1':['5']}})},st={'theme':'dark'}),port=8974,flow=True); pg=a.pg
    TD='2026-12-28'
    # crossing a meal must not move its own box
    box=pg.locator('#view .tick[data-k=meal_lunch]'); box.scroll_into_view_if_needed(); y0=box.bounding_box()['y']
    box.tap(); pg.wait_for_timeout(80); pg.locator('#view .tick[data-k=meal_lunch]').tap(); pg.wait_for_timeout(120)
    y1=pg.locator('#view .tick[data-k=meal_lunch]').bounding_box()['y']
    ok('crossing lunch on Today leaves its box where it was (it used to drop 22 px)', abs(y1-y0)<1 and pg.locator('#view .tlx input.had').count()==1, (y0,y1))
    pg.locator('#view .tlx input.had').tap(); pg.keyboard.type('kebab'); pg.wait_for_timeout(60)
    ok('the line under it takes typing and does not open the portions', day(a,TD)['had']=={'lunch':'kebab'} and not a.ev("S.mealOpen['2026-12-28:lunch']"), day(a,TD).get('had'))
    pg.locator('#view .tl .grow[data-act=meal][data-m=lunch]').tap(); pg.wait_for_timeout(120)
    y2=pg.locator('#view .tick[data-k=meal_lunch]').bounding_box()['y']
    ok('opening the portions does not move the box either', abs(y2-y0)<1 and pg.locator('#view .tlx .meal .it').count()>0, (y0,y2))
    # export: ticked, crossed, unmarked
    pg.locator('#view .tick[data-k=meal_shake]').tap(); pg.wait_for_timeout(60); pg.locator('#view .tick[data-k=water]').tap(); pg.wait_for_timeout(60)
    ex=block(a.ev('exportText()'),'Mon 28 Dec')
    ok('export: the ticked shake, the unmarked meals by name, the crossed lunch on its own line', '· ate shake · not marked: dinner, dessert' in ex and 'Lunch: not the planned meal, had kebab' in ex, ex)
    ok('export: a ticked "water on waking" is there', '· water on waking' in ex, ex)
    ok('export: a day with nothing marked says so in one phrase', 'no meals marked' in block(a.ev('exportText()'),'Sun 27 Dec'), block(a.ev('exportText()'),'Sun 27 Dec'))
    # walk or ride belongs to the day
    goto(a,'2026-12-22'); pg.locator('#view .tick[data-k=walk]').tap(); pg.wait_for_timeout(60)
    ok('ticking the walk keeps "walk" with that day', day(a,'2026-12-22').get('move')=='walk')
    goto(a,'2026-12-26'); pg.locator('#view [data-act=move][data-val=ride]').tap(); pg.wait_for_timeout(60)
    ok('Ride picked on a past day stays on that day: the default for the days to come is untouched', day(a,'2026-12-26').get('move')=='ride' and 'move' not in sett(a), sett(a))
    goto(a,TD); pg.locator('#view [data-act=move][data-val=ride]').tap(); pg.wait_for_timeout(60)
    goto(a,'2026-12-22')
    ok('Ride picked today does not turn the 22nd into a ride', 'Morning walk' in a.text() and 'walk' in block(a.ev('exportText()'),'Tue 22 Dec').split('\n')[-1] and sett(a).get('move')=='ride', a.text()[:200])
    # beef or chicken belongs to the day
    ok('a lunch ticked before this build was given the pick of the time (chicken)', day(a,'2026-12-21').get('protein')=='chicken', day(a,'2026-12-21'))
    goto(a,'2026-12-30','food'); chip=pg.locator('#view [data-act=protein]')
    ok('Food on a day ahead: the beef/chicken chip is off', chip.is_disabled()); chip.tap(force=True); pg.wait_for_timeout(60)
    ok('...and tapping it changes nothing', 'protein' not in sett(a), sett(a))
    goto(a,TD,'food'); pg.locator('#view .tick[data-k=meal_dinner]').tap(); pg.wait_for_timeout(60)
    ok('dinner ticked today is kept with chicken', day(a,TD).get('protein')=='chicken' and 'ate shake, dinner (chicken)' in block(a.ev('exportText()'),'Mon 28 Dec'), block(a.ev('exportText()'),'Mon 28 Dec'))
    pg.locator('#view [data-act=protein]').tap(); pg.wait_for_timeout(80)
    ok('switched to beef today: the day on screen follows the switch', sett(a).get('protein')=='beef' and 'Beef week' in a.text() and day(a,TD).get('protein')=='beef' and 'eef' in a.text().split('Dinner')[1].split('Dessert')[0], a.text()[:200])
    goto(a,'2026-12-21','food'); t21=a.text()
    goto(a,'2026-12-29','food'); t29=a.text()
    ok('the lunch already eaten on the 21st still shows chicken; a day not yet eaten shows beef', 'hicken' in t21.split('Lunch')[1].split('Dinner')[0] and 'eef' in t29.split('Lunch')[1].split('Dinner')[0], t21[:300])
    # Saved goes back to Save when the section changes
    goto(a,TD); pg.locator('#view [data-act=saveSec][data-sec=today]').tap(); pg.wait_for_timeout(80)
    ok('Today saved', 'Saved' in pg.locator('#view [data-sec=today]').inner_text())
    pg.locator('#view [data-act=swapMove]').tap(); pg.wait_for_timeout(80)
    ok('"Swap with session" turns Saved back into Save', pg.locator('#view [data-sec=today]').inner_text()=='Save', pg.locator('#view [data-sec=today]').inner_text())
    pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(80); pg.locator('#view [data-act=saveSec][data-sec=food]').tap(); pg.wait_for_timeout(80)
    pg.locator('#tabs [data-v=today]').tap(); pg.wait_for_timeout(80); pg.locator('#view .tick[data-k=meal_dessert]').tap(); pg.wait_for_timeout(80)
    pg.locator('#tabs [data-v=food]').tap(); pg.wait_for_timeout(80)
    ok('a meal ticked on Today turns Food\'s Saved back into Save', pg.locator('#view [data-sec=food]').inner_text()=='Save', pg.locator('#view [data-sec=food]').inner_text())
    # nothing left behind by a box tapped back to blank
    goto(a,'2026-12-20','food')
    for _ in range(3): pg.locator('#view .tick[data-k=creatine]').tap(); pg.wait_for_timeout(50)
    pg.locator('#view [data-act=water][data-n^="-"]').tap(); pg.wait_for_timeout(60)
    d20=day(a,'2026-12-20'); ok('a box tapped back to blank and "−" on empty water leave nothing stored', not d20.get('done') and 'water' not in d20 and 'missed' not in d20, d20)
    # a past day with no morning check
    goto(a,'2026-12-19')
    ok('a past day with no morning check shows its list and "Add morning check", not the form', pg.locator('#view [data-act=saveCheck]').count()==0 and 'Add morning check' in a.text() and pg.locator('#view .tick').count()>3, a.text()[:160])
    ok('...and nothing is made up for it', 'check' not in day(a,'2026-12-19'))
    pg.locator('#view [data-act=editCheck]').tap(); pg.wait_for_timeout(80); w=pg.locator('#view input[data-f=weightKg]'); w.fill('090.4'); pg.locator('#view [data-act=saveCheck]').tap(); pg.wait_for_timeout(120)
    ok('the check can still be added, and 090.4 is saved as 90.4', day(a,'2026-12-19').get('check',{}).get('weightKg')=='90.4', day(a,'2026-12-19').get('check'))
    # a day from before this program
    goto(a,'2026-12-17')
    ok('a day from the older program says so and cannot be opened as today\'s session', 'Older program · done' in a.text() and pg.locator('#view [data-act=openSession]').count()==0, a.text()[:300])
    # the notes box grows
    goto(a,TD); nb=pg.locator('#view textarea[data-in=note]'); nb.scroll_into_view_if_needed(); h0=nb.bounding_box()['height']; nb.tap(); pg.keyboard.type('\n'.join('line %d of a long note'%i for i in range(14))); pg.wait_for_timeout(100)
    h1=pg.locator('#view textarea[data-in=note]').bounding_box()['height']; fits=a.ev("(()=>{const e=document.querySelector('#view textarea[data-in=note]'); return e.scrollHeight<=e.clientHeight+2})()")
    ok('the notes box grows to show a 14-line note', h1>h0+150 and fits, (h0,h1,fits))
    a.ev('render()'); pg.wait_for_timeout(60); h2=pg.locator('#view textarea[data-in=note]').bounding_box()['height']; ok('...and is that size again after a redraw', abs(h2-h1)<3, (h1,h2))
    done(a)
    # the line under a crossed meal fits a narrow phone
    a=App(seed=seed(extra={'day:'+T:json.dumps({'check':CHK['check'],'missed':{'meal_lunch':True}})}),port=8975,w=320,h=568); pg=a.pg
    wd=pg.locator('#view .tlx input.had').bounding_box()['width']; ok('320 px: the "What did you have?" line is wide enough for its prompt', wd>=180, wd)
    done(a)
    # a list left open overnight
    a=App(when='2026-12-22T21:00:00+11:00',seed=seed(days=('2026-12-21',T)),port=8976,flow=True); pg=a.pg
    pg.locator('#view [data-act=sheet][data-b=backRoutine]').tap(); pg.wait_for_selector('#sheet.on')
    pg.clock.set_system_time('2026-12-23T06:00:00+11:00'); a.ev("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(100)
    ok('a list left open overnight: still on its day while it is open', a.ev('S.date')==T and a.ev('!!S.sheet'))
    pg.locator('#sheet .back').tap(); pg.wait_for_timeout(500)
    ok('...and on the new day as soon as it is closed (it used to stay on yesterday for good)', a.ev('S.date')=='2026-12-23' and pg.locator('#view [data-act=saveCheck]').count()==1, a.ev('S.date'))
    done(a)

# ---------- 3. Back, double taps, the viewer, storage ----------
if group('nav'):
    a=App(seed=seed(),port=8977,flow=True); pg=a.pg
    def tap2(x,y,gap): pg.touchscreen.tap(x,y); pg.wait_for_timeout(gap); pg.touchscreen.tap(x,y); pg.wait_for_timeout(600)
    def centre(loc): b=loc.bounding_box(); return b['x']+b['width']/2, b['y']+b['height']/2
    for gap in (60,150,250):
        open_session(pg); pg.wait_for_timeout(350); pg.locator('.lift[data-slot="1B"] .info').tap(); pg.wait_for_timeout(450)
        x,y=centre(pg.locator('#overlay [data-act=back]').first); tap2(x,y,gap)
        ok(f'a double tap on ‹ ({gap} ms apart) closes the how-to only, not the session under it', a.ev("S.stack.map(x=>x.type).join('>')")=='session', a.ev("S.stack.map(x=>x.type).join('>')"))
        go_back(pg)
    # Change sheet: a double tap on a session must not press what is under it
    before=day(a)
    for sid in ('lowerA','lowerB','boxing','muscleUpDay'):
        pg.locator('#view [data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.wait_for_timeout(350)
        x,y=centre(pg.locator(f'#sheet [data-act=pickSession][data-id={sid}]')); tap2(x,y,180)
        d=day(a); st=(a.ev('!!S.sheet'), a.ev('Object.values(S.mealOpen).some(Boolean)'), d.get('swapMove'), d.get('done'), d.get('session'))
        ok(f'double tap on {sid} in the Change sheet: picked, and nothing behind the sheet was pressed', st==(False,False,None,None,sid), st)
    pg.locator('#view [data-act=sheet][data-s=change]').tap(); pg.wait_for_selector('#sheet.on'); pg.wait_for_timeout(350); pg.locator('#sheet [data-act=pickSession][data-id=upperA]').tap(); pg.wait_for_timeout(600)
    # the dimmed area above a list
    pg.locator('#view [data-act=sheet][data-b=backRoutine]').tap(); pg.wait_for_selector('#sheet.on'); pg.wait_for_timeout(350)
    tk=pg.locator('#view .tick[data-k=back]').bounding_box(); top=pg.locator('#sheet .panel').bounding_box()['y']
    tx,ty=tk['x']+tk['width']/2, tk['y']+tk['height']/2
    if ty<top-10:
        tap2(tx,ty,150); ok('a double tap on the dimmed area closes the list and does not tick the box behind it', not a.ev('!!S.sheet') and not day(a).get('done'), day(a).get('done'))
    else:
        tap2(350,max(40,top-60),150); ok('a double tap on the dimmed area closes the list and presses nothing behind it', not a.ev('!!S.sheet') and day(a).get('done')==before.get('done') and not a.ev('S.stack.length'), (day(a).get('done'),a.ev('S.stack.length')))
    # Back and a tap landing together: the app must never end up with a screen no button closes
    open_session(pg); pg.wait_for_timeout(350); pg.locator('.lift[data-slot="1B"] .info').tap(); pg.wait_for_timeout(450)
    a.ev("()=>{history.back(); document.querySelector('#overlay .photos figure').click();}"); pg.wait_for_timeout(900)
    st=a.ev("({open:layers(), at:(history.state||{}).n, photo:!!S.photo})")
    ok('Back and a tap together: what is open and the Back history agree afterwards', st['open']==st['at'], st)
    for _ in range(4):
        if not a.ev('layers()'): break
        (pg.locator('#viewer [data-act=back]') if a.ev('!!S.photo') else pg.locator('#overlay [data-act=back]').first).tap(); pg.wait_for_timeout(600)
    ok('...and everything can be closed with the buttons on screen', a.ev('layers()')==0 and not pg.locator('#overlay.on').count())
    # the history a step short (what build 29 could be left in): ‹ still closes
    a.ev("()=>{S.stack=[{type:'session'}]; render(); history.replaceState({n:0},''); settling=false;}"); pg.wait_for_timeout(80)
    pg.locator('#overlay [data-act=back]').first.tap(); pg.wait_for_timeout(450)
    ok('a session with no Back step behind it still closes from its ‹', a.ev('layers()')==0 and a.ev('location.href').startswith('http://127.0.0.1'))
    # the viewer: two fingers resting on the picture
    cdp=a.ctx.new_cdp_session(pg)
    def pts(l): return [{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(l)]
    open_session(pg); pg.wait_for_timeout(350); pg.locator('.lift[data-slot="1A"] .info').tap(); pg.wait_for_timeout(450); pg.locator('#overlay .photos figure').first.tap(); pg.wait_for_selector('#viewer.on')
    pg.wait_for_function("document.querySelector('#pvImg').complete && document.querySelector('#pvImg').naturalWidth>0")
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':pts([(120,400),(270,400)])})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':pts([(119,400),(271,400)])}); pg.wait_for_timeout(30)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':pts([(119,400)])}); pg.wait_for_timeout(30)     # fingers lift one after the other
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(300)
    ok('two fingers that drift 2 px do not leave the picture "zoomed"', a.ev('PV.s')==1 and not a.ev("document.querySelector('#viewer').classList.contains('zoomed')"), a.ev('PV.s'))
    n=a.ev('PV.list.length')
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':pts([(330,420)])})
    for i in range(1,9): cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':pts([(330-30*i,420)])}); pg.wait_for_timeout(16)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(300)
    ok('...and the next swipe changes picture as usual', a.ev('PV.i')==(1 if n>1 else 0), (a.ev('PV.i'),n))
    a.ev('history.back()'); pg.wait_for_timeout(450)
    # storage full: nothing may claim it was saved
    a.ev("()=>{S.stack=[{type:'session'}]; render(); "+SYNC+" settling=false; Storage.prototype.setItem=function(){ throw new DOMException('full','QuotaExceededError'); };}"); pg.wait_for_timeout(80)
    typ(pg,repbox(pg,'2A',1),7); t1=a.text('#toast')
    pg.locator('#overlay [data-act=finish]').scroll_into_view_if_needed(); pg.locator('#overlay [data-act=finish]').tap(); pg.wait_for_timeout(500)
    ok('storage full: typing says it could not be saved', 'Could not save' in t1, t1)
    ok('storage full: Finish does not say "Session saved" and does not close the session', 'Session saved' not in a.text('#toast') and a.ev("S.stack.length")==1 and not (day(a).get('end') or {}).get('finished'), a.text('#toast'))
    done(a)
    # storage blocked altogether: the app still opens
    a=App(seed=None,port=8978); pg=a.pg
    r=a.ev("""async()=>{ Object.defineProperty(window,'localStorage',{configurable:true,get(){ throw new DOMException('The operation is insecure.','SecurityError'); }});
        document.querySelector('#view').innerHTML=''; let err=null; try{ await boot(); }catch(e){ err=String(e); } return [err, document.querySelector('#view h1') ? document.querySelector('#view h1').textContent : null]; }""")
    ok('with storage blocked the app still opens on Today', r[0] is None and r[1]=='Today', r)
    a.errs=[e for e in a.errs if 'insecure' not in e]; done(a)

# ---------- 4. words and tap sizes ----------
if group('words'):
    src=open(ROOT+'/app.js').read()
    toasts=re.findall(r"toast\(([^;]*?)\)[;,\s]", src)
    banned=['Paste it into the chat','somewhere safe',"when you're back online",'Your log','tap for','Tap a picture']
    hits=[t for t in toasts for b in banned if b.lower() in t.lower()]
    ok('no pop-up message carries a line he threw out', not hits, hits)
    a=App(seed=seed(days=(T,)),port=8979,flow=True); pg=a.pg
    pg.locator('#tabs [data-v=body]').tap(); pg.wait_for_timeout(100); a.ev("document.querySelectorAll('#view details').forEach(d=>d.open=true)"); body=a.text()
    for gone in ('only lives on this phone','Hops: Wed','one per line','Needs 3 weigh-ins','Log your weight in the morning check'):
        ok(f'Body no longer says "{gone}"', gone.lower() not in body.lower())
    ok('Body: the stop list says it is about the knee', 'Knee: stop and get seen if it' in body)
    pg.locator('#view [data-act=sheet][data-s=export]').tap(); pg.wait_for_selector('#sheet.on'); pg.locator('#sheet [data-act=copyExport]').tap(); pg.wait_for_timeout(150)
    ok('the pop-up after Copy just says Copied', a.text('#toast').strip()=='Copied', a.text('#toast'))
    tb=pg.locator('#toast').bounding_box(); pg.locator('#sheet .back').tap(); pg.wait_for_timeout(500)
    a.ev("toast('No connection', 4000)"); pg.wait_for_timeout(100); tb=pg.locator('#toast').bounding_box()
    ok('a pop-up is one line, not squeezed into half the screen', tb['height']<45, tb)
    pg.locator('#tabs [data-v=today]').tap(); pg.wait_for_timeout(100); open_session(pg)
    ok('the Library row carries no explanation', pg.locator('#overlay [data-act=library]').inner_text().replace('›','').strip()=='Library', pg.locator('#overlay [data-act=library]').inner_text())
    ok('seconds are written "30 s" in the boxes too', repbox(pg,'handstandWall',0).get_attribute('placeholder')=='30 s', repbox(pg,'handstandWall',0).get_attribute('placeholder'))
    typ(pg,repbox(pg,'1B',0),8); pg.wait_for_timeout(200)
    db=pg.locator('.rest button').bounding_box(); bar=pg.locator('.rest').bounding_box()
    ok('the rest bar: the whole end of the bar dismisses it, not just the word', db['height']>=bar['height']-1 and db['width']>=80 and abs((db['x']+db['width'])-(bar['x']+bar['width']))<1, (db,bar))
    pg.touchscreen.tap(bar['x']+bar['width']-8, bar['y']+4); pg.wait_for_timeout(200)
    ok('...a tap in the corner of the bar dismisses it', pg.locator('.rest').count()==0)
    seg=[b.bounding_box()['width'] for b in pg.locator('#overlay .seg[data-save] button').all()]
    ok('the 1 to 4 buttons are at least 40 px wide', seg and min(seg)>=40, seg[:4])
    go_back(pg); pg.locator('#view [data-act=editCheck]').tap(); pg.wait_for_timeout(100)
    sl=pg.locator('#view input[type=range]').bounding_box(); ok('the back-pain slider is a thumb-sized strip', sl['height']>=40, sl)
    done(a)
    for theme in ('light',):
        import colorsys
        css=open(ROOT+'/app.css').read(); blk=css.split('[data-theme="light"] {')[1].split('}')[0]
        def lum(h):
            h=h.lstrip('#'); r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)]; f=lambda c: c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
            return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
        def cr(x,y): la,lb=lum(x),lum(y); return (max(la,lb)+0.05)/(min(la,lb)+0.05)
        var=dict(re.findall(r'--([\w-]+):\s*(#[0-9A-Fa-f]{6})',blk))
        low=[(n,round(cr(var[n],bg),2)) for n in ('warn','stop','ok') for bg in (var['card'],var['field']) if cr(var[n],bg)<4.5]
        ok('light theme: amber, red and green text reach 4.5 : 1 on white and on the grey boxes', not low, low)
