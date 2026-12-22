"""Every word the app can show, gathered from every screen, and checked for text Chris has thrown out.

Chris, 22 Dec 2026: no needless text. Notes that explain the plan or the app ("This week is shifted a day...",
"tap for...", "Preview. Logging opens on the day.") are gone and must not come back in any wording.
What stays: doses, effort, weights, safety limits, cooking steps.
The full text is also written to tests/out/all_text.txt so it can be read in one go.
"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, re
from hunt_lib import *
checks=[]
def ok(name, cond, info=''): checks.append((name,bool(cond),info))
BANNED=['shifted a day','fixed week','hops or jogs. The','starts Mon','Block 2 starts','tap for','Tap for','Tap to','Tap a picture','Tap any','No picture','Preview','opens on the day',
        'Plan for the day','Your log is kept','Everything you log','Approved exercises','at your check-in',"isn't checked against",'Two cooks a week','Every tub is the same','Calories only change',
        'inside those sessions','Bryce cleared the knee','before your first long sit','so there','heat makes it easy','The stretches take','Push off the wall and find','being redone','old meals',
        'in each of the last 2 weeks',"isn't in the plan",'Everything else stays','Paste it into the chat.','No added oil','bit in the rice pouches','tahini','glaze',
        # build 29: no credit lines anywhere (Chris: "REMOVE ALL CREDIT LINES ... IT IS NEEDLESS WORDS ON A SCREEN"), demo links carry no names
        'Stills:','CC BY','on YouTube','licence','Joseph Curran','Maximus','Bulletproof','Trevor Shan','@tobias','Kit Laughlin','Lance Goyke','Fitness Volt','Termar Lawton','Load ']
BROKEN=['undefined','NaN','[object','null','Invalid Date','${','</','&lt;','&amp;amp']
chk=json.dumps({'check':{'wokeAt':'6:00','weightKg':'90.4','backPain':7,'afterPlyos':True}})
flag=json.dumps({'check':{'wokeAt':'6:00','weightKg':'91','backPain':3,'kneeSwelling':True}})
seed={('day:2026-12-%02d'%n): chk for n in range(9,23)}; seed['day:2026-12-22']=flag
seed['settings']=json.dumps({'appts':'2027-02-02 | 9:00 am | Physio\nbad line'})
a=App(seed=seed,port=8950); pg=a.pg
texts={}
def grab(name, sel='body'):
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    t=pg.inner_text(sel); ph=pg.evaluate("[...document.querySelectorAll('[placeholder]')].filter(e=>e.offsetParent!==null).map(e=>e.placeholder).join(' | ')")
    texts[name]=t+('\n[placeholders] '+ph if ph else '')
def at(k, view='today'):
    a.ev("([k,v])=>{S.view=v; S.date=k; S.stack=[]; S.sheet=null; render();}",[k,view]); pg.wait_for_timeout(20)
# Today: a past day needing its check, today with a knee flag, a fast day ahead, each weekday of the fixed week, week 6, after the block
at('2026-12-08'); grab('today: past day, check form')
for k in ['2026-12-21','2026-12-22','2026-12-23','2026-12-27','2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01','2027-01-02','2027-01-03','2027-02-01','2027-02-10']:
    at(k)
    for m in pg.locator('#view [data-act=meal]').all(): m.evaluate('e=>e.click()')
    grab('today '+k)
    a.ev("()=>{S.stack=[{type:'session'}]; render();}"); grab('session '+k,'#overlay')
    if k in ('2026-12-22','2026-12-23'):
        a.ev("()=>{S.stack=[]; upd(S.date,d=>{d.swapMove=true}); render(); S.stack=[{type:'session'}]; render();}"); grab('session swapped to the morning '+k,'#overlay'); a.ev("()=>{S.stack=[]; upd(S.date,d=>{delete d.swapMove}); render();}")
at('2026-12-22'); a.ev("()=>{upd(S.date,d=>{d.editCheck=true}); render();}"); grab('today: editing the check'); a.ev("()=>{upd(S.date,d=>{delete d.editCheck}); render();}")
# every session through the Change sheet, logged and with pain marks
for sid in a.ev("Object.keys(P.sessions)"):
    at('2026-12-21'); a.ev("sid=>{upd(S.date,d=>{d.session=sid; d.pain={'1A':'amber','1B':'red'}; d.end={finished:true}}); S.stack=[{type:'session'}]; render();}",sid); grab('session '+sid,'#overlay')
a.ev("()=>{S.stack=[]; S.sheet={type:'change'}; render();}"); grab('sheet: change','#sheet')
a.ev("()=>{S.sheet={type:'block',b:'backRoutine'}; render();}"); grab('sheet: back routine','#sheet')
a.ev("()=>{S.sheet=null; S.stack=[{type:'library'}]; render();}"); grab('library','#overlay')
for ex in a.ev("Object.keys(P.exercises)"):
    a.ev("ex=>{S.stack=[{type:'howto',ex}]; render();}",ex); grab('howto '+ex,'#overlay')
for k in ('2026-12-22','2026-12-23','2026-12-25'):
    for pr in ('beef','chicken'):
        at(k,'food'); a.ev("pr=>{const s=settings(); s.protein=pr; s.proteinSince=P.food.protein.since; LS.set('settings',s); render();}",pr); grab(f'food {k} {pr}')
at('2026-12-22','body'); grab('body')
a.ev("()=>{S.sheet={type:'export'}; render();}"); grab('sheet: export','#sheet'); export=a.ev('exportText()')
a.ev("()=>{S.sheet={type:'restore'}; render();}"); grab('sheet: restore','#sheet')
# an empty phone
a.ev("()=>{localStorage.clear(); S.sheet=null; S.view='body'; S.date=today(); render();}"); grab('body: nothing logged yet')
errs=[e for e in a.errs if 'Service Worker' not in e]; a.close()

alltext='\n'.join(f'=== {k}\n{v}' for k,v in texts.items())
open(os.path.join(OUT,'all_text.txt'),'w',encoding='utf-8').write(alltext)
ok('gathered text from every screen', len(texts)>120, len(texts))
hits=[(b,k) for b in BANNED for k,v in texts.items() if b.lower() in v.lower() and not k.startswith('sheet: export')]
ok('no thrown-out text on any screen', not hits, hits[:8])
broken=[(b,k) for b in BROKEN for k,v in texts.items() if b in v and not (b=='null' and 'annull' in v)]
ok('no broken text (undefined, NaN, raw code) on any screen', not broken, broken[:8])
ok('no broken text in the copied log', not any(b in export for b in BROKEN), [b for b in BROKEN if b in export])
empty=[k for k,v in texts.items() if len(v.strip())<15]
ok('no blank screens', not empty, empty)
# the same sentence should not be printed twice in a row on one screen (a sign of a note shown in two places)
dups=[]
for k,v in texts.items():
    lines=[l.strip() for l in v.split('\n') if l.strip()]   # every line, so only a true back-to-back repeat counts
    for i in range(len(lines)-1):
        if lines[i]==lines[i+1] and len(lines[i])>25: dups.append((k,lines[i][:60]))
ok('no sentence printed twice in a row', not dups, dups[:5])
# the data files hold none of it either
raw=open(ROOT+'/data/program.json',encoding='utf-8').read()
d=json.loads(raw); d['meta']={}
left=[b for b in BANNED if b.lower() in json.dumps(d,ensure_ascii=False).lower()]
ok('thrown-out text is gone from the program data too', not left, left)
ok('no errors', not errs, errs[:5])
fails=[c for c in checks if not c[1]]
print(len(checks),'checks,',len(fails),'failed'); [print('FAIL',c) for c in fails]
print('words on screen in total:', len(alltext.split()), '| screens:', len(texts))
