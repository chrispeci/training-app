'use strict';
/* Training app. All program content comes from data/program.json and data/howto.json.
   Everything you log is saved on this phone only (localStorage). */

let P = null, H = null;
const DOW = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
const DAYNAME = { sun: 'Sunday', mon: 'Monday', tue: 'Tuesday', wed: 'Wednesday', thu: 'Thursday', fri: 'Friday', sat: 'Saturday' };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const REST_SECONDS = 60;
const VERSION = 30; // shown at the bottom of Body, so you can tell which version the phone is running

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---------- dates ---------- */
const pad = n => String(n).padStart(2, '0');
const keyOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parse = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d); };
const addDays = (k, n) => { const d = parse(k); d.setDate(d.getDate() + n); return keyOf(d); };
const today = () => keyOf(new Date());
/* A day that hasn't come yet is view-only: its plan shows, but nothing on it can be ticked, typed, logged or changed.
   upd() below refuses to save to one, so no screen can get this wrong (build 27 still let you type notes, pick
   walk or ride, swap and change the session on a future day). */
const ahead = k => k > today();
const dowOf = k => DOW[parse(k).getDay()];
const daysBetween = (a, b) => Math.round((parse(b) - parse(a)) / 86400000);
const short = k => { const d = parse(k); return `${DAYNAME[dowOf(k)].slice(0, 3)} ${d.getDate()} ${MON[d.getMonth()]}`; };
const weekOf = k => Math.floor(daysBetween(P.block.start, k) / 7) + 1;
const blockOver = k => weekOf(k) > P.block.weeks;
const blockLabel = k => blockOver(k) ? `Block ${P.block.number} finished` : weekOf(k) < 1 ? '' : `Block ${P.block.number}, week ${weekOf(k)}`;

/* ---------- storage ---------- */
const LS = {
  get(k, def) { try { const v = localStorage.getItem(k); return v == null ? def : JSON.parse(v); } catch (e) { return def; } },
  // returns false when the phone refused to store it (storage full or blocked), so nothing can claim it was saved
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { toast('Could not save. Storage is full.', 3000); return false; } }
};
const day = k => LS.get('day:' + k, {});
const upd = (k, fn) => { if (ahead(k)) return false; const d = day(k); fn(d); return LS.set('day:' + k, d); };
const settings = () => LS.get('settings', {});
const setSetting = (n, v) => { const s = settings(); s[n] = v; LS.set('settings', s); };
function setPath(obj, path, val) {
  const parts = path.split('.'); let o = obj;
  parts.slice(0, -1).forEach(p => { o[p] = o[p] && typeof o[p] === 'object' ? o[p] : {}; o = o[p]; });
  o[parts[parts.length - 1]] = val;
}
const getPath = (obj, path) => path.split('.').reduce((o, p) => (o == null ? undefined : o[p]), obj);

/* ---------- program logic ---------- */
const exName = id => (P.exercises[id] && P.exercises[id].name) || id;
/* The fixed week, plus one-off dated changes from the program (P.overrides). */
const planFor = k => ({ ...P.week[dowOf(k)], ...((P.overrides || {})[k] || {}) });
const sessionIdFor = k => { const id = day(k).session; return id && P.sessions[id] ? id : planFor(k).session; };

function locFor(sid, k) {
  const s = P.sessions[sid];
  if (!s.location || s.location.sameBothPlaces) return null;
  const d = day(k);
  return (d.loc && d.loc[sid]) || (settings().loc || {})[sid] || s.location.default;
}

function resolveItems(items, loc, wk) {
  return (items || []).map(it => {
    let r = { ...it };
    if (loc && it.alt && it.alt[loc]) {
      const a = it.alt[loc];
      r = { ...r, ...a, _alt: true };
      // an alternate-week option belongs to the main exercise, not to its home/gym replacement
      if (a.ex && a.ex !== it.ex && !('orInstead' in a)) delete r.orInstead;
    }
    else if (it.targetByWeek) {
      // past the last listed week, keep the last listed target (it used to drop back to the week-4 one)
      const w = Object.keys(it.targetByWeek).map(Number).filter(n => n <= wk).sort((a, b) => b - a)[0];
      if (w != null) r.target = it.targetByWeek[w];
    }
    delete r.alt;
    return r;
  });
}

function sessionBlocks(sid, k) {
  const s = P.sessions[sid], loc = locFor(sid, k), wk = weekOf(k);
  // Each item gets a storage key: its slot (A1, B2…), or slot + exercise when two items share a slot, or the exercise id.
  const slotCount = {};
  s.blocks.forEach(b => (b.items || []).forEach(i => { if (i.slot) slotCount[i.slot] = (slotCount[i.slot] || 0) + 1; }));
  const keyOf = i => i.slot ? (slotCount[i.slot] > 1 ? i.slot + '-' + i.ex : i.slot) : i.ex;
  const withKeys = items => (items || []).map(i => ({ ...i, _key: keyOf(i) }));
  const stage = items => items.map(i => i.runStage ? { ...i, target: `Stage ${runStage()}: ${P.run.stages[runStage()].session}` } : i);
  return s.blocks
    .filter(b => !b.onlyAt || !loc || b.onlyAt === loc)
    .filter(b => !b.startsOn || k >= b.startsOn)   // a block can switch on from a date (hops and jogs start with block 2)
    .map(b => {
      if (b.useBlock) { const ub = P.blocks[b.useBlock]; return { ...b, note: ub.note, items: resolveItems(withKeys(ub.items), loc, wk) }; }
      return { ...b, items: stage(resolveItems(withKeys(b.items), loc, wk)) };
    });
}

/* Ladders (the handstand balance ladder): current rung lives on the phone, starting at the program's rung. */
const rungOf = id => {
  const e = P.exercises[id] || {}, s = (settings().rungs || {})[id];
  if (s == null) return e.rung;
  const saved = typeof s === 'number' ? { r: s, base: 5 } : s;  // build 14 saved a bare number while the program's rung was 5
  return saved.base === e.rung ? saved.r : e.rung;                // the program moved the rung at a check-in: the program wins
};
function ladderLine(id) {
  const e = P.exercises[id];
  if (!e || !e.ladder) return '';
  const r = rungOf(id), step = e.ladder.find(x => x.n === r) || e.ladder[0];
  return `<button class="rungline" data-act="howto" data-ex="${esc(id)}">Rung ${step.n}: ${esc(step.name)} · ${esc(step.target)} <span class="muted">›</span></button>`;
}
const altOf = item => ({ ...item, load: null, loadNote: undefined, warmUpSets: undefined, note: undefined, ...item.orInstead });
const loadValue = l => ((String(l ?? '').match(/^(\+?[\d.]+)\s*kg/) || [])[1] || '');
const kneeFlags = c => c ? [['kneeSwelling', 'swelling'], ['kneeStraightensLess', 'straightens less'], ['kneePainfulClicking', 'painful clicking']].filter(([f]) => c[f]).map(([, l]) => l) : [];
const kneeStop = k => kneeFlags(day(k).check).length > 0;
const runStage = () => settings().runStage || P.run.current;
const hadImpact = k => sessionBlocks(sessionIdFor(k), k).some(b => b.skipOnKneeStop);   // hops or a jog in that day's session
const moveKind = d => d.move || settings().move || (P.move || {}).default || 'walk';
const isSaunaDay = k => sessionBlocks(sessionIdFor(k), k).some(b => /sauna/i.test(b.name));
const waterTarget = k => (isSaunaDay(k) ? P.food.water.saunaDayLitres : P.food.water.targetLitres) * 1000;
/* Beef or chicken week: your switch wins, until the program moves its 'since' date. Then the program's pick applies again. */
const protein = () => { const s = settings(), fp = P.food.protein; return (s.protein && s.proteinSince === fp.since ? s.protein : null) || fp.current; };
const MEALS = ['shake', 'lunch', 'dinner', 'dessert'];
/* A day keeps the protein it was eaten with (stamped when a meal is ticked or crossed), so switching the week later
   doesn't turn last Monday's chicken into beef. */
const proteinOf = d => (d && d.protein) || protein();
const mealItems = (m, pr) => m.items || m[pr || protein()] || [];
const mealNote = (m, pr) => typeof m.note === 'string' ? m.note : (m.note && m.note[pr || protein()]) || '';
const painClass = v => v == null ? '' : v >= 6 ? 'red' : v >= 3 ? 'amber' : '';

/* Checklist boxes have three states. Tap: blank → tick (done) → cross (missed) → blank.
   Done is kept in d.done and missed in d.missed, so everything that reads d.done still means "done". */
const TICK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 12.5l4.5 4.5 8.5-9.5"/></svg>';
const CROSS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg>';
const tickState = (d, key) => (d.done && d.done[key]) ? 'on' : (d.missed && d.missed[key]) ? 'no' : '';
const rowState = st => st === 'on' ? 'done' : st === 'no' ? 'missed' : '';
const tickBox = (d, key, label, off, safe) => {   // safe: the label is already escaped
  const st = tickState(d, key);
  return `<button class="tick ${st}" data-act="tick" data-k="${esc(key)}" aria-label="${safe ? label : esc(label)}: ${st === 'on' ? 'ticked' : st === 'no' ? 'crossed' : 'not marked'}"${off || ''}>${st === 'on' ? TICK : st === 'no' ? CROSS : ''}</button>`;
};
/* A crossed meal means "I didn't eat the planned one". It opens one short line for what was eaten instead. */
const hadLine = (d, m) => !(d.missed && d.missed['meal_' + m]) ? '' :
  `<input class="field had" data-in="had" data-m="${esc(m)}" value="${esc((d.had || {})[m] || '')}" placeholder="What did you have?" aria-label="What you had instead" maxlength="200" autocomplete="off" enterkeyhint="done">`;

/* Weights. Every set has its own kg box. What you type is kept per set (d.setLoads[slot][i]). A set with nothing typed
   follows the set before it, and the first set starts from the day's base weight (d.loads[slot], stamped the moment
   anything on the card is logged) or, before that, from where you finished last time (settings.loads) or the program. */
const typedLoads = (x, slot) => (x.setLoads && x.setLoads[slot]) || [];
const filled = v => v != null && v !== '';
function effLoads(x, slot, n, base) {
  const typed = typedLoads(x, slot), out = []; let cur = base ?? '';
  for (let i = 0; i < n; i++) { if (filled(typed[i])) cur = typed[i]; out.push(cur); }
  return out;
}

/* ---------- UI state ---------- */
const S = { view: 'today', date: today(), stack: [], sheet: null, photo: null, rest: null, restDate: null, mealOpen: {}, lastTop: null, pageY: null };

/* Remember which dropdowns are open, so re-drawing the screen never closes them. */
const OPEN = new Set();
function dkey(d) {
  const top = S.stack[S.stack.length - 1];
  const scope = d.closest('#overlay') ? 'ov:' + (top ? top.type : '') : d.closest('#sheet') ? 'sheet' : 'view:' + S.view;
  const sum = d.querySelector('summary');
  return scope + ':' + (sum && sum.childNodes[0] ? sum.childNodes[0].textContent.trim() : '');
}
document.addEventListener('toggle', e => {
  const d = e.target;
  if (!d || d.tagName !== 'DETAILS' || !d.isConnected) return;
  if (d.open) OPEN.add(dkey(d)); else OPEN.delete(dkey(d));
}, true);
/* Save buttons. Everything is stored the moment you enter it; the button confirms it,
   and flips back to "Save" as soon as that section changes again. */
const isSaved = (sec, k) => sec === 'appts' ? !!settings().apptsSaved : !!((day(k || S.date).saved || {})[sec]);
const saveBtn = sec => { const ok = isSaved(sec); return `<button class="btn mt ${ok ? 'saved' : ''}" data-act="saveSec" data-sec="${sec}">${ok ? 'Saved ✓' : 'Save'}</button>`; };
function markDirty(sec) {
  if (sec === 'appts') { if (settings().apptsSaved) setSetting('apptsSaved', false); }
  else if (isSaved(sec)) upd(S.date, d => { d.saved[sec] = false; });
  const finished = !!(day(S.date).end || {}).finished;
  document.querySelectorAll(`[data-sec="${sec}"]`).forEach(b => {
    b.classList.remove('saved');
    b.textContent = sec !== 'session' ? 'Save' : finished ? 'Save changes' : 'Finish session';
  });
}
function restoreOpen() { document.querySelectorAll('details').forEach(d => { if (OPEN.has(dkey(d))) d.open = true; }); }

function toast(msg, ms) {
  const t = $('#toast'); t.textContent = msg; t.classList.add('on');
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('on'), ms || 1600);
}

function applyTheme() {
  const pref = settings().theme || P.appearance.default;
  const dark = pref === 'dark' || (pref === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.querySelector('meta[name=theme-color]').content = dark ? '#0C0E13' : '#F3F5F9';
}

/* ---------- render ---------- */
function render() {
  if (!P) return;   // the program never loaded: leave the "couldn't load" message up instead of crashing on a tab tap
  // Read the scroll position before anything is redrawn. Reading it halfway through made every open dropdown replay its arrow animation.
  const ov = $('#overlay'), prevScroll = ov.scrollTop;
  // a list keeps its place too (open the last "i" of the back routine and come back: it used to be back at the top)
  const panel = document.querySelector('#sheet .panel'); if (panel && S.sheet) S.sheet.scroll = panel.scrollTop;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.v === S.view));
  $('#view').innerHTML = S.view === 'food' ? viewFood() : S.view === 'body' ? viewBody() : viewToday();
  const top = S.stack[S.stack.length - 1];
  if (top) {
    ov.innerHTML = `<div class="ov-body">${top.type === 'howto' ? viewHowTo(top.ex) : top.type === 'library' ? viewLibrary() : viewSession()}</div>`;
    ov.classList.add('on'); document.body.classList.add('ov-open');
    restoreOpen(); // before restoring the scroll, so the page is its full height again
    paintRest();   // same reason: the rest bar is part of that height
    if (top.scroll != null) { ov.scrollTop = top.scroll; top.scroll = null; }
    else if (top === S.lastTop) ov.scrollTop = prevScroll;
  } else { ov.classList.remove('on'); ov.innerHTML = ''; document.body.classList.remove('ov-open'); }
  const sh = $('#sheet');
  if (S.sheet && !(top && top.fromSheet)) { sh.innerHTML = `<div class="scrim" data-act="back"></div><div class="panel"><button class="back" data-act="back" aria-label="Close" style="float:right;margin-left:10px">×</button>${viewSheet()}</div>`; sh.classList.add('on'); if (S.sheet.scroll) sh.querySelector('.panel').scrollTop = S.sheet.scroll; }
  else { sh.classList.remove('on'); sh.innerHTML = ''; }
  S.lastTop = top || null;
  restoreOpen();
  paintRest();
  makeTappable();
  growNote($('#view textarea[data-in=note]'));
  // The page behind a session or a sheet has to be exactly where you left it when you come back. app.css stops a swipe
  // from dragging it; this is the backstop for a phone that drags it anyway.
  const covered = !!top || sh.classList.contains('on');
  if (covered && S.pageY == null) S.pageY = scrollY;
  document.body.classList.toggle('sheet-open', sh.classList.contains('on'));   // holds the page behind a sheet still
  if (!covered && S.pageY != null) { if (Math.abs(scrollY - S.pageY) > 1) scrollTo(0, S.pageY); S.pageY = null; }
}

/* Rows and pictures that are tappable but aren't real buttons (meal rows, the back routine row, how-to pictures,
   the dimmed area behind a sheet). Phones only trust a tap on something that listens for taps itself: without this,
   a tap just above the tab bar went to the tab instead, and iPhones can ignore the tap completely. */
const noTap = () => { };
function makeTappable() {
  document.querySelectorAll('[data-act]:not(button):not(a)').forEach(el => { if (!el._tap) { el._tap = true; el.addEventListener('click', noTap); } });
}

/* ----- Today ----- */
function viewToday() {
  const k = S.date, d = day(k), plan = planFor(k), wk = weekOf(k), isToday = k === today();
  const head = `<div class="top">
      <div style="flex:1"><h1>${isToday ? 'Today' : esc(DAYNAME[dowOf(k)])}</h1><div class="sub">${esc([short(k), blockLabel(k)].filter(Boolean).join(' · '))}</div></div>
      <button class="arrow" data-act="day" data-n="-1" aria-label="Previous day">‹</button>
      <button class="arrow" data-act="day" data-n="1" aria-label="Next day">›</button></div>
    <div class="chips">${plan.fastDay ? '<span class="chip acc">Fast day</span>' : ''}
      ${ahead(k) ? '<span class="chip">View only</span>' : ''}
      ${!isToday ? '<button class="chip" data-act="toToday">Back to today</button>' : ''}
      ${wk === P.block.weeks ? '<span class="chip">Easy week</span>' : ''}</div>`;
  // Today starts with the morning check. A past day that never had one shows its list straight away (the form used to be
  // the only thing on it, and saving it untouched invented "woke 6:00, back 0, knee clear"). A future day skips it too.
  if (!ahead(k) && ((isToday && !d.check) || d.editCheck)) return head + viewCheck(k, d);
  return head + viewDay(k, d);
}

function viewCheck(k, d) {
  const c = d.check || {};
  const y = addDays(k, -1);
  const showAfter = hadImpact(y);
  let groupDone = false;
  const rows = P.morningCheck.fields.map(f => {
    if (f.id === 'afterPlyos' && !showAfter) return '';
    if (f.type === 'time') {
      const v = c[f.id] || f.default;
      const [h, m] = v.split(':');
      return `<div class="row"><div class="grow">${esc(f.label)}</div><input class="field small" type="time" data-f="${f.id}" value="${pad(+h)}:${m}"></div>`;
    }
    if (f.type === 'number') return `<div class="row"><div class="grow">${esc(f.label)}</div><input class="field small" type="number" inputmode="decimal" step="0.1" data-f="${f.id}" value="${esc(c[f.id] ?? '')}" placeholder="${esc(f.unit)}"></div>`;
    if (f.type === 'slider') {
      const v = c[f.id] ?? 0;
      return `<div class="row" style="flex-wrap:wrap"><div class="grow">${esc(f.label)} <span class="sub">0–10</span></div><span class="pain-val ${painClass(v)}" id="pv">${v}</span>
        <input type="range" min="${f.min}" max="${f.max}" step="1" value="${v}" data-f="${f.id}" data-in="painSlider"></div>`;
    }
    if (f.type === 'yesNo') {
      const v = !!c[f.id];
      let g = '';
      if (f.group && !groupDone) { g = `<div class="lbl" style="margin:14px 0 2px">${esc(f.group)}</div>`; groupDone = true; }
      return `${g}<div class="row"><div class="grow">${esc(f.label)}</div><div class="seg danger" data-f="${f.id}">
        <button data-act="seg" data-val="false" class="${v ? '' : 'on'}">No</button><button data-act="seg" data-val="true" class="${v ? 'on' : ''}">Yes</button></div></div>`;
    }
    return '';
  }).join('');
  return `<div class="card">${rows}</div>
    <button class="btn mt" data-act="saveCheck">Save</button>
    ${d.editCheck ? '<button class="btn ghost mt" data-act="cancelEdit">Cancel</button>' : ''}`;
}

function viewDay(k, d) {
  const lock = ahead(k);                         // looking ahead: the plan shows, nothing can be changed
  const c = (!lock && d.check) || {}, plan = planFor(k), flags = kneeFlags(c), stop = flags.length > 0;
  const off = lock ? ' disabled' : '';
  const sid = sessionIdFor(k), s = P.sessions[sid], loc = locFor(sid, k);
  const parts = [];
  if (c.weightKg) parts.push(`${c.weightKg} kg`);
  parts.push(`<span class="${painClass(c.backPain)}">Back ${c.backPain ?? 0}</span>`);
  parts.push(stop ? `<span class="red">Knee: ${esc(flags.join(', '))}</span>` : 'Knee clear');
  let html = lock ? '' : !d.check ? `<div class="sub" style="margin:-6px 0 12px"><button class="link" data-act="editCheck">Add morning check</button></div>`
    : `<div class="sub" style="margin:-6px 0 12px">${parts.join(' · ')} · <button class="link" data-act="editCheck">Edit</button></div>`;
  if (stop) html += `<div class="alert"><b>Knee stop signal.</b> No leg session, hops or jog today. Get it seen.</div>`;
  if (c.afterPlyos) html += `<div class="alert warn">${esc(P.run.nextMorningRule)}</div>`;
  if (c.backPain >= 6) html += `<div class="alert warn">Back pain ${c.backPain}/10. Back rules apply.</div>`;

  // Default: walk or ride in the morning, session in the afternoon. The swap button trades their places for this day only.
  const swapped = !!d.swapMove, sessT = plan.timeline.find(t => t.kind === 'session'), moveT = plan.timeline.find(t => t.kind === 'move');
  const timeline = plan.timeline.map(t => !swapped || !sessT || !moveT ? t : t.kind === 'move' ? { ...sessT, time: t.time } : t.kind === 'session' ? { ...moveT, time: t.time } : t);
  const rows = timeline.map(t => {
    // a row that opens something shows a small arrow after its name (it used to say "tap for...")
    // What opens under a row (a meal's portions, the "what did you have" line) goes below it, not inside it: inside,
    // the row grew and its box slid down from under the thumb between two taps.
    const tick = (key, label, sub, act, extra, open, below) => `<div class="tl ${rowState(tickState(d, key))}${below ? ' hasx' : ''}"><div class="t">${esc(t.time)}</div>
      <div class="grow${act ? ' tap' : ''}" ${act || ''}><div class="name">${label}${act ? `<span class="go${open ? ' open' : ''}">›</span>` : ''}</div>${sub ? `<div class="sub">${sub}</div>` : ''}${extra || ''}</div>
      ${tickBox(d, key, label.replace(/<[^>]*>/g, ''), off, true)}</div>${below ? `<div class="tlx">${below}</div>` : ''}`;
    switch (t.kind) {
      case 'water': return tick('water', 'Water on waking', `${P.food.water.onWakingMl} ml`);
      case 'back': return tick('back', 'Back routine', `${esc(P.blocks.backRoutine.minutes)} min`, 'data-act="sheet" data-s="block" data-b="backRoutine"');
      case 'session': {
        const fin = !!(d.end && d.end.finished);
        // a day from before this program: its session was a different one, and it can't be opened as today's
        if (!d.loggedAs && P.meta.planFrom && k < P.meta.planFrom) return `<div class="tl"><div class="t">${esc(t.time)}</div><div class="grow"><div class="sess ${fin ? 'done' : ''}"><div class="name">Older program${fin ? ' · done' : ''}</div></div></div></div>`;
        const where = loc ? (loc === 'home' ? 'Home' : 'Gym') : s.where;
        return `<div class="tl"><div class="t">${esc(t.time)}</div><div class="grow"><div class="sess ${fin ? 'done' : ''}">
          <div class="name">${esc(s.name)}${fin ? ' · done' : ''}</div><div class="sub">${s.minutes} min · ${esc(where || '')}</div>
          ${t.sub ? `<div class="note" style="margin-top:2px">${esc(t.sub)}</div>` : ''}
          ${stop && s.legs ? '<div class="note red">Knee stop signal: skip this one today.</div>' : ''}
          ${swapped && s.morningNote ? `<div class="note amber">${esc(s.morningNote)}</div>` : ''}
          <div class="acts">${lock ? '' : '<button class="btn ghost sm" data-act="sheet" data-s="change">Change</button>'}
          <button class="btn sm" data-act="openSession">${lock ? 'View' : fin ? 'Open' : 'Start'}</button></div></div></div></div>`;
      }
      case 'meal': {
        const m = (plan.fastDay ? P.food.meals.fast : P.food.meals.normal)[t.meal];
        if (!m) return '';  // this kind of day doesn't have that meal (no dessert on a fast day)
        const mk = 'meal_' + t.meal;
        const open = !!S.mealOpen[k + ':' + t.meal];
        const items = mealItems(m, proteinOf(d)), mn = mealNote(m, proteinOf(d));
        const list = open ? `<div class="meal" data-act="meal" data-m="${t.meal}"><div class="items">${items.map(([n, a]) => `<div class="it"><span>${esc(n)}</span><span>${esc(a)}</span></div>`).join('')}</div>${mn ? `<div class="note">${esc(mn)}</div>` : ''}</div>` : '';
        return tick(mk, esc(m.name), '', `data-act="meal" data-m="${t.meal}"`, '', open, (lock ? '' : hadLine(d, t.meal)) + list);
      }
      case 'move': {
        const mv = moveKind(d), M = P.move || {};
        return `<div class="tl ${rowState(tickState(d, 'walk'))}"><div class="t">${esc(t.time)}</div><div class="grow">
          <div class="name">${swapped ? 'Afternoon' : 'Morning'} ${mv === 'ride' ? 'ride' : 'walk'}</div><div class="sub">${M.minutes || 30} min · ${esc(M.note || '')}</div>
          ${lock ? '' : `<div class="moverow"><div class="seg">${(M.options || ['walk', 'ride']).map(o => `<button data-act="move" data-val="${o}" class="${mv === o ? 'on' : ''}">${o === 'ride' ? 'Ride' : 'Walk'}</button>`).join('')}</div>
          <button class="link" data-act="swapMove">${swapped ? '↺ Back to normal' : '⇅ Swap with session'}</button></div>`}</div>
          ${tickBox(d, 'walk', mv === 'ride' ? 'Ride' : 'Walk', off)}</div>`;
      }
      case 'ex':
        return tick('ex_' + t.ex, esc(t.title || exName(t.ex)), t.sub ? esc(t.sub) : '',
          `data-act="howto" data-ex="${esc(t.ex)}"`, stop && t.kneeOffNote ? `<div class="note red" style="margin-top:2px">${esc(t.kneeOffNote)}</div>` : '');
      default: return '';
    }
  }).join('');
  html += `<div class="card">${rows}</div>`;
  if (k === today()) {
    const t = addDays(k, 1), ts = P.sessions[sessionIdFor(t)], tl = locFor(sessionIdFor(t), t), tst = '';
    html += `<button class="slimrow" data-act="day" data-n="1">Tomorrow <span class="sub">· ${esc(ts.name)}${tst ? ' · ' + esc(tst) : ''} · ${esc(tl ? (tl === 'home' ? 'Home' : 'Gym') : (ts.where || ''))}${planFor(t).fastDay ? ' · fast day' : ''}</span><span class="chev">›</span></button>`;
  }
  // The one notes box. On a day that hasn't come yet there's nothing to type into: a note already on it shows as plain text.
  if (!lock) html += `<div class="lbl">Additional notes</div><textarea class="field" data-in="note" aria-label="Additional notes">${esc(d.notes || '')}</textarea>${saveBtn('today')}`;
  else if (d.notes) html += `<div class="lbl">Additional notes</div><div class="card ro">${esc(d.notes)}</div>`;
  return html;
}

/* ----- Session ----- */
function viewSession() {
  const k = S.date, d = day(k), sid = sessionIdFor(k), s = P.sessions[sid], loc = locFor(sid, k);
  const blocks = sessionBlocks(sid, k), lock = ahead(k), stop = !lock && kneeStop(k), off = lock ? ' disabled' : '';
  let html = `<div class="ov-top"><button class="back" data-act="back" aria-label="Back">‹</button>
    <div style="flex:1"><h1>${esc(s.name)}</h1><div class="sub">${esc(short(k))} · ${s.minutes} min${lock ? ' · view only' : ''}</div></div>
    ${loc ? `<div class="seg"><button data-act="loc" data-val="home" class="${loc === 'home' ? 'on' : ''}"${off}>Home</button><button data-act="loc" data-val="gym" class="${loc === 'gym' ? 'on' : ''}"${off}>Gym</button></div>` : ''}</div>`;
  html += `<div id="restbox"></div>`;
  if (stop && s.legs) html += `<div class="alert"><b>Knee stop signal.</b> No leg session today.</div>`;
  if (d.swapMove && s.morningNote) html += `<div class="alert warn">${esc(s.morningNote)}</div>`;
  html += guidelinesBox();
  if (P.library && P.library.items && P.library.items.length) html += `<button class="slimrow" data-act="library">Library<span class="chev">›</span></button>`;
  const wk = weekOf(k);
  const wkNote = P.block.weekNotes[wk] || (blockOver(k) ? P.block.afterNote : '');
  if (wkNote) html += `<div class="note" style="margin:-2px 2px 10px">${esc(wkNote)}</div>`;

  blocks.forEach((b, bi) => {
    if (stop && b.skipOnKneeStop) { html += `<p class="note red" style="margin:0 2px 10px">${esc(b.name)}: skipped, knee stop signal.</p>`; return; }
    const logged = b.items.some(i => i.log);
    if (logged) {
      html += `<div class="lbl">${esc(b.name)} <span style="text-transform:none;letter-spacing:0;font-weight:400">· ${b.minutes} min</span></div>`;
      if (b.note) html += `<p class="note" style="margin:-4px 2px 8px">${esc(b.note)}</p>`;
      let plain = [];
      const flush = () => { if (plain.length) html += `<div class="card" style="padding:2px 14px">${plain.join('')}</div>`; plain = []; };
      b.items.forEach(it => { if (it.log) { flush(); html += liftCard(k, d, it, lock); } else plain.push(exRow(it, { k, d, lock })); });
      flush();
      return;
    }
    const list = b.items.length ? b.items.map(it => exRow(it, { k, d, lock })).join('') : '';
    html += `<details><summary>${esc(b.name)} <span class="sub">· ${b.minutes} min</span></summary><div class="dd">
      ${b.note ? `<p class="note" style="margin-top:0">${esc(b.note)}</p>` : ''}${list}</div></details>`;
  });

  if (lock) return html;  // looking ahead: nothing to finish yet
  const end = d.end || {};
  const sauna = blocks.some(b => /sauna/i.test(b.name));
  const scale = (f) => `<div class="row"><div class="grow">${esc(f.label)} <span class="sub">${f.min}–${f.max}</span></div><div class="seg" data-save="end.${f.id}">
    ${Array.from({ length: f.max - f.min + 1 }, (_, i) => f.min + i).map(v => `<button data-act="seg" data-val="${v}" class="${end[f.id] === v ? 'on' : ''}">${v}</button>`).join('')}</div></div>`;
  const yn = (f) => `<div class="row"><div class="grow">${esc(f.label)}</div><div class="seg" data-save="end.${f.id}">
    <button data-act="seg" data-val="false" class="${end[f.id] === false ? 'on' : ''}">No</button><button data-act="seg" data-val="true" class="${end[f.id] === true ? 'on' : ''}">Yes</button></div></div>`;
  const endRows = P.sessionEnd.fields.map(f => f.type === 'scale' ? scale(f) : (f.id === 'sauna' && !sauna) ? '' : yn(f)).join('');
  html += `<div class="lbl">How was it?</div><div class="card">${endRows}</div>
    <button class="btn ${isSaved('session') ? 'saved' : ''}" data-act="finish" data-sec="session">${!(d.end && d.end.finished) ? 'Finish session' : isSaved('session') ? 'Saved ✓' : 'Save changes'}</button>`;
  return html;
}

function guidelinesBox() {
  // each exercise's own limits sit on its row; stop signs and daily rules live on Body
  const g = P.guidelines;
  const list = sec => `<h3>${esc(sec.title)}</h3><ul class="plain">${sec.items.map(i => `<li>${esc(i)}</li>`).join('')}</ul>`;
  return `<details class="slim"><summary>Guidelines</summary><div class="dd">${list(g.back)}${list(g.kneeRules)}</div></details>`;
}

const limitText = id => { const l = (P.exercises[id] || {}).limit; return !l ? '' : typeof l === 'string' ? l : Object.values(l).join(' '); };
const limitLine = id => { const l = limitText(id); return l ? `<div class="lim">${esc(l)}</div>` : ''; };

function exRow(item, ctx) {
  const key = item._key || item.ex;
  const swapped = !!(ctx && item.orInstead && ctx.d.swap && ctx.d.swap[key]);
  const it = swapped ? altOf(item) : item;
  return `<div class="ex">${item.slot ? `<span class="slot">${esc(item.slot)}</span>` : ''}<div class="grow"><div class="name">${esc(exName(it.ex))}</div>
    <div class="sub">${esc([it.target, it.load, it.note].filter(Boolean).join(' · '))}${it.alternateDays ? ' · Other days: ' + esc(it.alternateDays) : ''}</div>
    ${limitLine(it.ex)}${ctx ? ladderLine(it.ex) : ''}
    ${ctx && item.orInstead ? `<button class="swap" data-act="swap" data-slot="${esc(key)}"${ctx.lock ? ' disabled' : ''}>${swapped ? '↺ Back to ' + esc(exName(item.ex)) : 'Or instead: ' + esc(exName(item.orInstead.ex)) + ' ' + esc(item.orInstead.target)}</button>` : ''}</div>
    <button class="info" data-act="howto" data-ex="${esc(it.ex)}" aria-label="How to">i</button></div>`;
}

function liftCard(k, d, item, locked) {
  const slot = item._key || item.slot || item.ex;
  const swapped = item.orInstead && d.swap && d.swap[slot];
  const it = swapped ? altOf(item) : item;
  const sets = (d.sets && d.sets[slot]) || [];
  const st = settings(), ld = st.loadDates || {};
  // where he finished last time. A weight remembered from a later day says nothing about this one (filling in Monday on Thursday).
  const last = ld[it.ex] && ld[it.ex] > k ? undefined : (st.loads || {})[it.ex];
  const unit = it.log === 'seconds' ? 's' : '';
  const ph = (String(it.target).match(/×\s*(?:about\s*)?(\d+)/) || [])[1] || '';
  const off = locked ? ' disabled' : '';
  const n = it.sets || 3;
  const pain = d.pain && d.pain[slot];
  const usesLoad = !!('load' in it || filled(last) || (d.loads && d.loads[slot] != null) || typedLoads(d, slot).some(filled));
  // The weight the first set starts from: this day's own once anything on the card was logged (it is pinned then, even
  // when it is "none", so typing on the card can't move its own starting point), else where you finished last time, else the program's.
  const base = usesLoad ? ((d.loads && d.loads[slot]) ?? last ?? loadValue(it.load)) : '';
  const plus = /^\s*\+/.test(String(it.load ?? '')) || /^\+/.test(String(base));   // added weight (pull-ups, dips): always written +10
  const kg = effLoads(d, slot, n, base);
  const rep = i => `<input class="field" type="number" inputmode="numeric" data-in="set" data-slot="${esc(slot)}" data-i="${i}" data-rest="${it.rest || ''}" value="${esc(sets[i] ?? '')}" placeholder="${esc(ph ? ph + (unit ? ' ' + unit : '') : '–')}" aria-label="Set ${i + 1}"${off}>`;
  const cols = Array.from({ length: n }, (_, i) => !usesLoad ? rep(i) :
    `<div class="sc"><input class="field kg" inputmode="decimal" data-in="load" data-slot="${esc(slot)}" data-ex="${esc(it.ex)}" data-i="${i}" value="${esc(kg[i])}" aria-label="Set ${i + 1} weight in kg" autocomplete="off" maxlength="7"${off}>${rep(i)}</div>`).join('');
  // what this card is goes on the card itself, so it can be stamped onto the numbers as they're typed (see stamp)
  return `<div class="lift" data-slot="${esc(slot)}" data-sl="${esc(item.slot || '')}" data-nm="${esc(exName(it.ex))}" data-tg="${esc(it.target)}" data-un="${unit}" data-ex="${esc(it.ex)}" data-n="${n}"${usesLoad ? ` data-base="${esc(base)}"` : ''}${plus ? ' data-plus="1"' : ''}><div class="head">${item.slot ? `<span class="slot">${esc(item.slot)}</span>` : ''}
      <div style="flex:1;min-width:0"><div class="name">${esc(exName(it.ex))}</div><div class="sub">${esc(it.target)}${it.rest ? ` · rest ${it.rest} s` : ''}</div>${it.note ? `<div class="note">${esc(it.note)}</div>` : ''}${limitLine(it.ex)}${ladderLine(it.ex)}</div>
      <button class="info" data-act="howto" data-ex="${esc(it.ex)}" aria-label="How to">i</button></div>
    ${it.warmUpSets ? `<div class="note">Warm up ${esc(it.warmUpSets)}</div>` : ''}
    ${it.loadNote && !filled(last) ? `<div class="note">${esc(it.loadNote)}</div>` : ''}
    <div class="sets${usesLoad ? ' wl' : ''}">${usesLoad ? `<div class="rl"><span>kg</span><span>${unit ? 'sec' : 'reps'}</span></div>` : ''}${cols}<button class="pain ${pain || ''}" data-act="pain" data-slot="${esc(slot)}"${off}>${pain === 'amber' ? 'Pain 3–5' : pain === 'red' ? 'Pain 6+' : '+ Pain'}</button></div>
    ${pain ? `<div class="note ${pain === 'red' ? 'red' : 'amber'}">${esc(P.sessionEnd.painButton[pain])}</div>` : ''}
    ${item.orInstead ? `<button class="swap" data-act="swap" data-slot="${esc(slot)}"${off}>${swapped ? '↺ Back to ' + esc(exName(item.ex)) : 'Or instead: ' + esc(exName(item.orInstead.ex)) + ' ' + esc(item.orInstead.target)}</button>` : ''}
  </div>`;
}

/* ----- How-to ----- */
function viewHowTo(id) {
  const h = H.exercises[id] || {}, lim = limitText(id);
  let html = `<div class="ov-top"><button class="back" data-act="back" aria-label="Back">‹</button><h1>${esc(exName(id))}</h1></div>`;
  if (h.img && h.img.length) {
    const still = h.kind === 'still';
    // Every picture opens full screen when tapped (see the photo viewer). Library photos stay as squares here.
    html += `<div class="photos n${h.img.length} ${still ? 'still c' + (h.cols || 1) : ''}">${h.img.map(([f, cap, w, ht], i) => `<figure data-act="photo" data-i="${i}"><img src="photos/${encodeURIComponent(f)}" alt="${esc(cap)}" loading="lazy"${still && w && ht ? ` width="${+w}" height="${+ht}" style="aspect-ratio:${+w}/${+ht}"` : h.pos ? ` style="object-position:${esc(h.pos)}"` : ''}><figcaption>${esc(cap)}</figcaption></figure>`).join('')}</div>`;   // a still's size is known up front, so the text below doesn't jump when it loads
    if (h.imgNote) html += `<p class="note" style="margin:0 0 10px">${esc(h.imgNote)}</p>`;
  }
  const b = h.b || [], lbl = ['Set-up', 'Move', 'Watch out'];
  if (b.length) html += `<div class="card b3">${b.map((x, n) => `<div><b>${lbl[n] || ''}</b>${esc(x)}</div>`).join('')}</div>`;
  if (h.seq) html += `<div class="card"><ol class="plain" style="margin:0">${h.seq.map(x => `<li>${esc(x)}</li>`).join('')}</ol></div>`;
  if (lim) html += `<div class="card"><div class="limit" style="margin:0">${esc(lim)}</div></div>`;
  if (h.demo) html += `<a class="link" href="${esc(h.demo.url)}" target="_blank" rel="noopener">${esc(h.demo.label || 'Demo')} ↗</a>`;
  return html;
}

function ladderCard(id) {
  const L = P.exercises[id].ladder, r = rungOf(id), first = L[0].n, last = L[L.length - 1].n;
  return `<div class="lbl">Your ladder</div><div class="card">
    <div class="ladder-ctl"><button class="btn ghost sm" data-act="rung" data-ex="${esc(id)}" data-n="-1" ${r <= first ? 'disabled' : ''}>▼ Down</button>
      <div style="flex:1;text-align:center"><div class="num" style="font-size:24px;font-weight:700">Rung ${r}</div><div class="sub">saved on this phone</div></div>
      <button class="btn sm" data-act="rung" data-ex="${esc(id)}" data-n="1" ${r >= last ? 'disabled' : ''}>Up ▲</button></div>
    ${L.map(x => `<div class="rung ${x.n === r ? 'on' : x.n < r ? 'done' : ''}"><span class="n">${x.n}</span><div style="flex:1;min-width:0"><div class="name">${esc(x.name)}</div><div class="sub">${esc(x.target)}</div></div>${x.n < r ? '<span class="okc">✓</span>' : ''}</div>`).join('')}
  </div>`;
}

/* ----- Library (read-only: swaps are made by Claude in the program files) ----- */
function libraryDose(it) {
  const fmt = (t, l) => (t || '') + (l ? ' · ' + l : '');
  if (it.target) return fmt(it.target, it.load);
  for (const s of Object.values(P.sessions)) for (const b of s.blocks) for (const i of (b.items || [])) {
    if (i.ex === it.ex) return fmt(i.target, i.load);
    if (i.orInstead && i.orInstead.ex === it.ex) return fmt(i.orInstead.target, i.orInstead.load);
  }
  return '';
}
function viewLibrary() {
  const items = (P.library && P.library.items) || [];
  const row = it => `<button class="libitem" data-act="howto" data-ex="${esc(it.ex)}"><div style="flex:1;min-width:0">
      <div class="name">${esc(exName(it.ex))}</div>
      <div class="sub">${esc(libraryDose(it))}</div>
      <div class="sub"><b>Where:</b> ${esc(it.where || '')}</div>
      <div class="sub">${(it.swapsWith || []).length ? '<b>Swaps with:</b> ' + it.swapsWith.map(x => esc(exName(x))).join(' or ') : it.optionalAddOn ? 'Add-on' : ''}</div>
      ${it.needs ? `<div class="sub"><b>Needs:</b> ${esc(it.needs)}</div>` : ''}
    </div><span class="info">i</span></button>`;
  const bench = items.filter(i => i.status !== 'live'), live = items.filter(i => i.status === 'live');
  return `<div class="ov-top"><button class="back" data-act="back" aria-label="Back">‹</button><h1>Library</h1></div>
    ${bench.length ? `<div class="lbl">Ready to swap in</div>${bench.map(row).join('')}` : ''}
    ${live.length ? `<div class="lbl">Already in the program</div>${live.map(row).join('')}` : ''}`;
}

/* ----- Food ----- */
function viewFood() {
  const k = S.date, d = day(k), plan = planFor(k), fast = plan.fastDay, pr = protein(), dpr = proteinOf(d);   // pr: this week's pick. dpr: what this day was eaten with
  const meals = fast ? P.food.meals.fast : P.food.meals.normal;
  const water = d.water || 0, target = waterTarget(k);
  const lock = ahead(k), off = lock ? ' disabled' : '';
  let html = `<div class="top"><div style="flex:1"><h1>Food</h1><div class="sub">${esc(short(k))}</div></div>
    <button class="arrow" data-act="day" data-n="-1" aria-label="Previous day">‹</button><button class="arrow" data-act="day" data-n="1" aria-label="Next day">›</button></div>
    <div class="chips"><span class="chip ${fast ? 'acc' : ''}">${fast ? 'Fast day' : 'Normal day'}</span>
    <button class="chip" data-act="protein"${off}>${pr === 'beef' ? 'Beef week' : 'Chicken week'} ⇄</button>
    ${lock ? '<span class="chip">View only</span>' : ''}
    ${k !== today() ? '<button class="chip" data-act="toToday">Back to today</button>' : ''}</div>`;
  if (fast) html += `<div class="alert warn" style="color:var(--text2)">${esc(P.food.fastDayRule)}</div>`;
  html += `<div class="card"><div class="water"><div class="grow" style="flex:1"><div class="sub">Water</div><span class="num">${(water / 1000).toFixed(1)} L</span> <span class="muted">/ ${(target / 1000).toFixed(1)} L</span></div>
    <button class="btn ghost sm" data-act="water" data-n="-${P.food.water.tapMl}" aria-label="Undo"${off}>−</button>
    <button class="btn sm" data-act="water" data-n="${P.food.water.tapMl}"${off}>+ ${P.food.water.tapMl} ml</button></div>
    <div class="wbar"><i style="width:${Math.min(100, water / target * 100)}%"></i></div></div>`;
  MEALS.filter(m => meals[m]).forEach(m => {
    const meal = meals[m], items = mealItems(meal, dpr), mn = mealNote(meal, dpr);
    const key = 'meal_' + m;
    html += `<div class="card meal ${rowState(tickState(d, key))}"><div style="display:flex;align-items:center;gap:10px"><div style="flex:1"><h2>${esc(meal.name)}</h2><div class="sub">${esc(meal.time)}</div></div>
      ${tickBox(d, key, meal.name, off)}</div>${lock ? '' : hadLine(d, m)}
      <div class="items">${items.map(([n, a]) => `<div class="it"><span>${esc(n)}</span><span>${esc(a)}</span></div>`).join('')}</div>${mn ? `<div class="note">${esc(mn)}</div>` : ''}</div>`;
  });
  html += `<div class="card"><div style="display:flex;align-items:center;gap:10px"><div style="flex:1"><b>Creatine</b> <span class="muted">${esc(P.food.creatine)}</span></div>
    ${tickBox(d, 'creatine', 'Creatine', off)}</div></div>`;
  const total = fast ? meals.dayTotal : meals.dayTotal[dpr];
  html += `<p class="note" style="margin:0 2px 4px">Day: ${esc(total)}</p>`;
  if (!lock) html += saveBtn('food');

  const sh = P.food.shopping, ck = P.food.cook;
  html += `<div class="lbl">This week · ${pr === 'beef' ? 'Beef' : 'Chicken'}</div>`;
  if (!sh.lists || !ck) return html + `<p class="note" style="margin:0 2px">The plan saved on this phone is an older one. Go to Body and tap Update app.</p>`;
  const forWeek = x => !x.when || x.when === pr;
  const pick = x => typeof x === 'string' ? x : (x && x[pr]) || '';   // a step can be the same both weeks, or differ by week
  const li = arr => (arr || []).map(pick).filter(Boolean).map(x => `<li>${esc(x)}</li>`).join('');
  const shopRow = x => Array.isArray(x) ? `<div class="it"><span>${esc(x[0])}</span><span>${esc(x[1] || '')}</span></div>` : `<div class="it"><span>${esc(x)}</span></div>`;
  html += `<details><summary>Shopping list</summary><div class="dd">
      ${sh.lists.filter(forWeek).map(l => `<h3>${esc(l.title)}</h3><div class="rows">${l.items.map(shopRow).join('')}</div>`).join('')}</div></details>
    <details><summary>Cook plan ${ck.summary ? `<span class="sub">· ${esc(ck.summary)}</span>` : ''}</summary><div class="dd">
      ${ck.intro ? `<p class="note" style="margin-top:0">${esc(ck.intro)}</p>` : ''}
      ${ck.sessions.map(c => `<h3>${esc(c.title)} <span class="sub">· ${esc(c.sub)}</span></h3><ol class="plain">${li(c.steps)}</ol>`).join('')}
      <h3>Every night</h3><p class="note" style="margin-top:2px">${esc(ck.nightly)}</p></div></details>`;
  const rc = ck.recipes[pr];
  if (rc) html += `<details><summary>Recipe <span class="sub">· ${esc(rc.name)}</span></summary><div class="dd">
      <table class="rec"><thead><tr><th></th>${rc.cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead>
      <tbody>${rc.ingredients.map(r => `<tr>${r.map((c, i) => i ? `<td>${esc(c)}</td>` : `<th>${esc(c)}</th>`).join('')}</tr>`).join('')}</tbody></table>
      <ol class="plain">${li(rc.steps)}</ol></div></details>`;
  const sauces = (ck.sauces || []).filter(forWeek);
  if (sauces.length) html += `<details><summary>Sauces <span class="sub">· ${sauces.length}</span></summary><div class="dd">
      ${sauces.map(x => `<div class="sauce"><div class="name">${esc(x.name)}</div><div class="sub">${esc(x.use)}</div><div>${esc(x.text)}</div></div>`).join('')}</div></details>`;
  return html;
}

/* ----- Body ----- */
function viewBody() {
  const k = today(), c = day(k).check || {};
  const g = P.guidelines;
  const appts = upcomingAppts();
  const next = appts[0];
  let html = `<div class="top"><h1>Body</h1></div>
    <button class="btn" data-act="sheet" data-s="export">Copy week for Claude</button><div style="height:14px"></div>`;
  html += `<details><summary>Next up ${next ? `<span class="chip acc" style="margin-left:4px">${esc(next.label)}</span>` : ''}</summary><div class="dd">
    ${appts.length ? appts.map(a => `<div class="ex"><div class="grow"><div class="name">${esc(a.what)}</div><div class="sub">${esc(a.label)}${a.time ? ' · ' + esc(a.time) : ''}${a.note ? '<br>' + esc(a.note) : ''}</div></div></div>`).join('') : '<p class="note">Nothing yet.</p>'}
    <div class="lbl" style="margin-top:12px">Add your own</div>
    <textarea class="field" data-in="appts" placeholder="2027-01-13 | 2:00 pm | Dentist">${esc(settings().appts || '')}</textarea>
    ${badApptLines() ? `<p class="note red">${badApptLines() === 1 ? "1 line can't be read" : badApptLines() + " lines can't be read"}. Start each with the date like 2027-01-13, then | time | what.</p>` : ''}${saveBtn('appts')}
    </div></details>`;
  const list = items => `<ul class="plain">${items.map(i => `<li>${esc(i)}</li>`).join('')}</ul>`;
  html += `<details class="stop"><summary>${esc(g.kneeStop.title || 'Knee: stop and get seen if it')}</summary><div class="dd" style="color:var(--text)">${list(g.kneeStop.items)}<p class="note">${esc(g.kneeStop.note)}</p></div></details>`;
  html += `<details><summary>Knee rules</summary><div class="dd">${list(g.kneeRules.items)}</div></details>`;
  const st = runStage();
  html += `<details><summary>Hops + jogs</summary><div class="dd">
    <div class="row"><div class="grow">Jog stage</div><div class="seg">${Object.keys(P.run.stages).map(s => `<button data-act="runStage" data-val="${s}" class="${st === s ? 'on' : ''}">${s}</button>`).join('')}</div></div>
    <p class="note"><b>Stage ${st}:</b> ${esc(P.run.stages[st].session)}. ${esc(P.run.note)}</p>
    <p class="note">Move on when: ${esc(P.run.stages[st].moveOn)}</p>
    <p class="note">${esc(P.run.nextMorningRule)}</p></div></details>`;
  const bp = c.backPain;
  html += `<details><summary>Lower back ${bp != null ? `<span class="sub ${painClass(bp)}">· ${bp}/10 today</span>` : ''}</summary><div class="dd">${list(g.back.items)}</div></details>`;
  html += `<details><summary>Daily rules</summary><div class="dd">${list(g.daily.items)}</div></details>`;
  html += `<div class="lbl">Trends · last ${P.trends.days} days</div>${trends()}`;
  const th = settings().theme || P.appearance.default;
  html += `<div class="lbl">Appearance</div><div class="card"><div class="seg" style="display:flex">${P.appearance.options.map(o => `<button style="flex:1" data-act="theme" data-val="${o}" class="${th === o ? 'on' : ''}">${o[0].toUpperCase() + o.slice(1)}</button>`).join('')}</div></div>`;
  html += `<details><summary>Backup</summary><div class="dd">
    <div style="display:flex;gap:8px;margin-top:4px"><button class="btn ghost sm" data-act="backup">Copy backup</button><button class="btn ghost sm" data-act="sheet" data-s="restore">Restore</button></div></div></details>`;
  html += `<div class="card" style="display:flex;align-items:center;gap:10px"><div style="flex:1"><b>Version ${VERSION}</b></div><button class="btn ghost sm" data-act="update">Update app</button></div>`;
  return html;
}

const realDate = x => /^\d{4}-\d{2}-\d{2}$/.test(x) && keyOf(parse(x)) === x;   // 2027-02-30 used to show up as 2 March
const apptLines = () => (settings().appts || '').split('\n').map(l => l.split('|').map(x => x.trim())).filter(p => p.join(''));
const badApptLines = () => apptLines().filter(p => !realDate(p[0])).length;
function upcomingAppts() {
  const t = today();
  const fromData = (P.appointments || []).map(a => ({ date: a.date, time: a.time || '', what: a.what, note: a.note || '' }));
  const extra = apptLines().filter(p => realDate(p[0]))
    .map(([date, time, what]) => ({ date, time: time || '', what: what || '' }));
  return fromData.concat(extra).map(a => ({ ...a, label: short(a.date) })).filter(a => a.date >= t).sort((a, b) => a.date.localeCompare(b.date));
}

function trends() {
  const n = P.trends.days, keys = Array.from({ length: n }, (_, i) => addDays(today(), i - n + 1));
  const checks = keys.map(k => day(k).check);
  // weight: daily weigh-ins (grey rings) + 7-day rolling average (blue line)
  const w = checks.map(c => { const v = c ? parseFloat(String(c.weightKg ?? '').replace(',', '.')) : NaN; return Number.isFinite(v) && v > 0 ? v : null; });
  const avg = w.map((_, i) => { const win = w.slice(Math.max(0, i - 6), i + 1).filter(v => v != null); return win.length ? win.reduce((a, b) => a + b, 0) / win.length : null; });
  const pts = avg.map((v, i) => v == null ? null : [i, v]).filter(Boolean);
  let spark = '';
  if (pts.length) {
    // scale from weigh-ins AND the average (so no ring falls off the chart), at least 2 kg tall so 0.1 kg doesn't look like a cliff
    const all = [...w.filter(v => v != null), ...pts.map(p => p[1])];
    let lo = Math.min(...all), hi = Math.max(...all);
    const pad = Math.max(0, 2 - (hi - lo)) / 2 + 0.2; lo -= pad; hi += pad;
    const X = i => 6 + i * (288 / (n - 1)), Y = v => 74 - (v - lo) / (hi - lo) * 68;
    const xy = p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`;
    const line = pts.length > 1 ? `<polyline fill="none" stroke="var(--acc)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="${pts.map(xy).join(' ')}"/>` : '';
    const rings = w.map((v, i) => v == null ? '' : `<circle cx="${X(i).toFixed(1)}" cy="${Y(v).toFixed(1)}" r="3" fill="var(--card)" stroke="var(--faint)" stroke-width="1.5"/>`).join('');
    const solo = pts.length === 1 ? `<circle cx="${X(pts[0][0]).toFixed(1)}" cy="${Y(pts[0][1]).toFixed(1)}" r="2.25" fill="var(--acc)"/>` : '';  // one weigh-in: average = weigh-in, fill the ring blue
    const last = w.filter(v => v != null).pop();
    spark = `<svg class="spark" viewBox="0 0 300 80">${line}${rings}${solo}</svg>
      <div class="wlegend"><span><i class="wl-ring"></i>Weigh-in <b class="num">${last.toFixed(1)} kg</b></span><span><i class="wl-line"></i>7-day avg <b class="num">${pts[pts.length - 1][1].toFixed(1)} kg</b></span></div>`;
  }
  const bars = checks.map(c => c ? `<i class="${painClass(c.backPain) || ''}" style="height:${Math.max(5, (c.backPain || 0) * 10)}%"></i>` : '<i class="none"></i>').join('');
  const logged = checks.filter(Boolean), clear = logged.filter(c => !kneeFlags(c).length).length;
  const dots = checks.map(c => `<i class="${c ? (kneeFlags(c).length ? 'bad' : 'ok') : ''}"></i>`).join('');
  return `<div class="card"><div class="sub">Weight</div>${spark}${weekLine()}</div>
    <div class="card"><div class="sub" style="margin-bottom:6px">Morning back pain</div><div class="bars">${bars}</div></div>
    <div class="card"><div class="sub" style="margin-bottom:6px">Knee checks clear · ${clear} of ${logged.length} logged</div><div class="dots">${dots}</div></div>`;
}

/* Weekly weight line: this week's average weigh-in against last week's, next to the target loss. */
function weekLine() {
  const band = (P.trends || {}).weeklyLossKg;
  if (!band) return '';
  const avgOf = (from, to) => {
    const v = [];
    for (let i = from; i <= to; i++) { const c = day(addDays(today(), -i)).check; const x = c ? parseFloat(String(c.weightKg ?? '').replace(',', '.')) : NaN; if (Number.isFinite(x) && x > 0) v.push(x); }
    return v.length >= 3 ? v.reduce((a, b) => a + b, 0) / v.length : null;
  };
  const now = avgOf(0, 6), prev = avgOf(7, 13);
  const target = `Target: lose ${band[0]}–${band[1]} kg a week.`;
  if (now == null || prev == null) return `<div class="weekline"><div class="sub">${esc(target)}</div></div>`;
  const loss = prev - now;
  const [cls, word] = loss > band[1] ? ['amber', 'faster than target'] : loss >= band[0] ? ['ok', 'on track'] : loss >= 0 ? ['amber', 'slower than target'] : ['amber', 'gaining'];
  const change = Math.abs(loss) < 0.005 ? '0.00 kg' : loss > 0 ? `−${loss.toFixed(2)} kg` : `+${(-loss).toFixed(2)} kg`;   // no "−0.00"
  return `<div class="weekline"><div><b class="num">${change}</b> <span class="sub">this week vs last</span> <span class="tag ${cls}">${word}</span></div>
    <div class="sub">${esc([target, band[2]].filter(Boolean).join(' '))}</div></div>`;
}

/* ----- Sheets ----- */
function viewSheet() {
  const sh = S.sheet;
  if (sh.type === 'block') {
    const b = P.blocks[sh.b];
    return `<h2>${esc(b.name)}</h2><div class="sub">${esc(b.minutes)} min</div>${b.note ? `<p class="note">${esc(b.note)}</p>` : ''}
      <div class="mt">${b.items.map(it => exRow(it)).join('')}</div>`;
  }
  if (sh.type === 'change') {
    const k = S.date, cur = sessionIdFor(k), sched = planFor(k).session;
    const warn = threeHardWarning(k);
    return `<h2>Change session</h2><div class="sub">${esc(short(k))}</div>${warn ? `<div class="alert warn mt">${warn}</div>` : ''}
      ${Object.entries(P.sessions).map(([id, s]) => `<button class="pick ${id === cur ? 'on' : ''}" data-act="pickSession" data-id="${id}">
        <div class="grow"><b>${esc(s.name)}</b><div class="sub">${s.minutes} min · ${esc(s.where || '')}${id === sched ? ' · scheduled' : ''}${s.hard ? ' · hard' : ''}</div></div></button>`).join('')}`;
  }
  if (sh.type === 'export') {
    return `<h2>Copy week for Claude</h2><div class="sub">Last 7 days</div><pre class="export" id="exportText">${esc(exportText())}</pre>
      <button class="btn" data-act="copyExport">Copy</button>`;
  }
  if (sh.type === 'restore') {
    return `<h2>Restore</h2><p class="note">Overwrites the same days and the settings on this phone.</p><textarea class="field mt" id="restoreText" placeholder="Paste a backup" aria-label="Backup text"></textarea>
      <button class="btn mt" data-act="restore">Restore</button>`;
  }
  return '';
}

function threeHardWarning(k) {
  const hard = kk => { const s = P.sessions[sessionIdFor(kk)]; return s && s.hard; };
  if (!P.sessionEnd.warnIfThreeHardDaysInARow) return '';
  if (hard(addDays(k, -1)) && hard(addDays(k, -2))) return 'Third hard day in a row. Pick an easier one if you can.';
  return '';
}

/* ----- Export ----- */
/* The lifts and the "how was it" line for one logged session. x holds its sets, loads, pain, swap, names and end.
   Names and targets come from the stamp made when the numbers went in (see stamp), so changing the program later
   can't put a different exercise's name on old numbers. Numbers under a slot the program no longer has are still sent. */
function loggedLines(x, sid, k, useProgram) {
  const out = [], seen = new Set(), names = x.names || {};
  const line = (slot, label, nm, tg, secs) => {
    const raw = (x.sets || {})[slot] || [], typed = typedLoads(x, slot), base = (x.loads || {})[slot], pain = (x.pain || {})[slot];
    const kg = effLoads(x, slot, Math.max(raw.length, typed.length, 1), base);
    const done = raw.map((v, i) => [v, kg[i]]).filter(([v]) => filled(v));
    if (!done.length && !pain && !typed.some(filled)) return;   // a card that was only touched (pain on and off, a rep typed and deleted) has nothing to report
    const u = secs ? ' s' : '', weights = [...new Set(done.map(([, w]) => w || ''))];
    // one weight for every set: "@ 80 kg: 8, 8, 8". Different weights: "60 kg × 10, 70 kg × 8, 80 kg × 6".
    const body = !done.length ? `${filled(kg[kg.length - 1]) ? ' @ ' + kg[kg.length - 1] + ' kg' : ''}: no sets`
      : weights.length === 1 ? `${weights[0] ? ' @ ' + weights[0] + ' kg' : ''}: ${done.map(([v]) => v).join(', ')}${u}`
      : ': ' + done.map(([v, w]) => `${w ? w + ' kg × ' : ''}${v}${u}`).join(', ');
    out.push(`  ${label ? label + ' ' : ''}${nm}${body}${tg ? ` (target ${tg})` : ''}${pain ? ' · pain ' + (pain === 'red' ? '6+' : '3–5') : ''}`);
  };
  if (useProgram) {
    const alts = [];
    sessionBlocks(sid, k).forEach(b => b.items.forEach(item => {
      const slot = item._key || item.slot || item.ex;
      const swapped = item.orInstead && x.swap && x.swap[slot];
      if (swapped) alts.push(`${exName(item.orInstead.ex)} (for ${exName(item.ex)})`);
      if (!item.log) return;
      seen.add(slot);
      const it = swapped ? altOf(item) : item, nm = names[slot];
      line(slot, item.slot || '', nm ? nm.n : exName(it.ex), nm ? nm.t : it.target, nm ? nm.u === 's' : it.log === 'seconds');
    }));
    if (alts.length) out.push('  Alternates: ' + alts.join(', '));
  }
  [...new Set([...Object.keys(x.sets || {}), ...Object.keys(x.loads || {}), ...Object.keys(x.setLoads || {}), ...Object.keys(x.pain || {})])].filter(slot => !seen.has(slot)).sort().forEach(slot => {
    const nm = names[slot];
    if (nm) line(slot, nm.s || '', nm.n, nm.t, nm.u === 's'); else line(slot, '', slot + ' (older program)', '', false);
  });
  if (x.end) {
    const e = x.end;
    out.push(`  Session ${e.finished ? 'finished' : 'not finished'}${e.soreness ? ' · soreness ' + e.soreness + '/4' : ''}${e.performance ? ' · performance ' + e.performance + '/4' : ''}${e.sauna != null ? ' · sauna ' + (e.sauna ? 'yes' : 'no') : ''}`);
  }
  return out;
}

/* Called whenever something is logged in a session. Stamps the day with the session it was, and the card with what
   the slot was (name, target), and puts the weight the card started from into the log even if no kg box was touched
   (d.loads[slot], the base that sets without a typed weight follow). Before build 25 the weight only reached the
   export if you had typed in the box that day. */
function stamp(d, el) {
  const sid = sessionIdFor(S.date);
  d.loggedAs = { id: sid, n: P.sessions[sid].name };
  const card = el && el.closest('.lift');
  if (!card) return;
  const slot = card.dataset.slot;
  d.names = d.names || {};
  d.names[slot] = { s: card.dataset.sl || '', n: card.dataset.nm, t: card.dataset.tg, u: card.dataset.un || '' };
  // Pinned the first time anything on the card is logged, an empty one too. Left unpinned, a card with no starting
  // weight took its base from the weight being typed on it: a cleared weight came back, and sets changed weight on a redraw.
  const base = card.dataset.base;
  if (base != null && (d.loads || {})[slot] == null) { d.loads = d.loads || {}; d.loads[slot] = cleanLoad(base); }
}
/* Where the next session of this exercise starts: the weight on the last set done (or, if no set is logged yet,
   on the last box). A later day's session is never overwritten by filling in an earlier day. */
function rememberLoad(ex, slot, n) {
  if (!ex) return;
  const d = day(S.date), reps = (d.sets && d.sets[slot]) || [], kg = effLoads(d, slot, n, (d.loads || {})[slot]);
  let last = -1; for (let j = 0; j < n; j++) if (filled(reps[j])) last = j;
  const v = kg[last >= 0 ? last : n - 1];
  const s = settings(); s.loads = s.loads || {}; s.loadDates = s.loadDates || {}; s.loadPrev = s.loadPrev || {};
  if (s.loadDates[ex] && s.loadDates[ex] > S.date) return;
  if (!filled(v)) {
    // Nothing left on the card (a weight typed, then cleared): go back to what was remembered before today.
    if (s.loadDates[ex] !== S.date) return;
    const was = s.loadPrev[ex];
    if (was && filled(was.v)) { s.loads[ex] = was.v; if (was.d) s.loadDates[ex] = was.d; else delete s.loadDates[ex]; }
    else { delete s.loads[ex]; delete s.loadDates[ex]; }
    delete s.loadPrev[ex]; LS.set('settings', s);
    return;
  }
  if (s.loadDates[ex] !== S.date) { if (filled(s.loads[ex])) s.loadPrev[ex] = { v: s.loads[ex], d: s.loadDates[ex] || '' }; else delete s.loadPrev[ex]; }
  s.loads[ex] = v; s.loadDates[ex] = S.date; LS.set('settings', s);
}
const cleanLoad = v => String(v).trim().replace(',', '.');   // 22,5 and 22.5 are the same weight
/* What is saved from a kg box: a plain number. "12." → 12, ".5" → 0.5, "080.0" → 80, "80kg" → 80, letters → nothing.
   On pull-ups and dips (plus) the weight is added weight and always carries its +, typed or not: a phone's number
   pad has no + key, and "+10" and "10" were being logged as two different weights. */
function tidyKg(v, plus) {
  const m = cleanLoad(v).match(/^(\+?)(\d*\.?\d*)/);
  if (!m || !/\d/.test(m[2])) return '';
  const num = parseFloat(m[2].startsWith('.') ? '0' + m[2] : m[2]);
  if (!Number.isFinite(num)) return '';
  return (m[1] || plus ? '+' : '') + String(Math.min(999, Math.round(num * 100) / 100));
}
/* The weights on a card as they stood when a kg box was tapped into. Sets already done are held to these while he
   types, not to the half-typed number (typing 25 used to leave the other done sets at 2). */
let KGEDIT = null;
/* One set's weight was typed. Sets after it with nothing typed follow it. Sets already done keep the weight they were done at. */
function saveLoad(t) {
  const slot = t.dataset.slot, i = +t.dataset.i || 0, card = t.closest('.lift'), n = +(card && card.dataset.n) || 3;
  const v = tidyKg(t.value, !!(card && card.dataset.plus));
  let kg = [];
  upd(S.date, d => {
    stamp(d, t);
    const base = (d.loads || {})[slot], reps = (d.sets && d.sets[slot]) || [];
    const before = KGEDIT && KGEDIT.el === t ? KGEDIT.before : effLoads(d, slot, n, base);
    const a = Array.from({ length: n }, (_, j) => { const cur = typedLoads(d, slot)[j]; return filled(cur) ? cur : null; });
    // held[j]: set j's weight was put there to hold a done set, not typed. It lets go again if that set's reps are deleted.
    const held = Array.from({ length: n }, (_, j) => !!((d.setHeld || {})[slot] || [])[j]);
    for (let j = 0; j < n; j++) if (j !== i && filled(reps[j]) && a[j] == null && filled(before[j])) { a[j] = before[j]; held[j] = true; }
    a[i] = v === '' ? null : v; held[i] = false;
    d.setLoads = d.setLoads || {}; d.setLoads[slot] = a;
    if (held.some(Boolean)) { d.setHeld = d.setHeld || {}; d.setHeld[slot] = held; }
    else if (d.setHeld) { delete d.setHeld[slot]; if (!Object.keys(d.setHeld).length) delete d.setHeld; }
    kg = effLoads(d, slot, n, base);
  });
  if (card) card.querySelectorAll('[data-in=load]').forEach(b => { if (b !== t) b.value = kg[+b.dataset.i] ?? ''; });
  rememberLoad(t.dataset.ex, slot, n);
  markDirty('session');
}

function exportText() {
  const end = today(), start = addDays(end, -6);
  const lines = [`Training log ${short(start)} – ${short(end)} (${blockOver(end) ? `block ${P.block.number} finished, week ${weekOf(end)} since its start` : weekOf(end) < 1 ? `week before block ${P.block.number}` : `block ${P.block.number}, week ${weekOf(end)}`})`,
    `Settings: jog stage ${runStage()}, ${protein()} week`, ''];
  for (let i = 0; i < 7; i++) {
    const k = addDays(start, i), d = day(k), plan = planFor(k), sid = sessionIdFor(k), s = P.sessions[sid], loc = locFor(sid, k);
    // Nothing logged: no entry, or only leftovers (a box tapped back to blank, water back at zero, a walk/ride pick).
    const some = v => v == null || v === '' || v === false || v === 0 ? false : typeof v === 'object' ? Object.values(v).some(some) : true;
    const has = ['check', 'sets', 'setLoads', 'pain', 'end', 'done', 'missed', 'had', 'water', 'notes', 'bySession', 'foodExtra'].some(f => some(d[f]));
    const as = d.loggedAs;                                   // the session this day was logged as
    const moved = !!(as && as.id !== sid);                   // the plan for this day has changed since it was logged
    const older = !as && !!P.meta.planFrom && k < P.meta.planFrom;   // from before this program: today's session names don't apply
    lines.push(`${short(k)} · ${older ? 'older program' : as ? as.n : s.name}${loc && !moved && !older ? ' (' + loc + ')' : ''}${!moved && !older && sid !== plan.session ? ' [changed from ' + P.sessions[plan.session].name + ']' : ''}${d.swapMove ? ' [session in the morning]' : ''}${plan.fastDay ? ' · fast day' : ''}`);
    if (!has) { lines.push('  Nothing logged', ''); continue; }
    const c = d.check;
    if (c) {
      const f = kneeFlags(c);
      lines.push(`  Morning: woke ${c.wokeAt || '?'}${c.weightKg ? ' · ' + c.weightKg + ' kg' : ''} · back ${c.backPain ?? '?'}/10 · knee ${f.length ? 'FLAG: ' + f.join(', ') : 'clear'}${c.afterPlyos != null ? ' · after hops or jog: ' + (c.afterPlyos ? 'swelling or pain up' : 'fine') : ''}`);
    }
    lines.push(...loggedLines(d, sid, k, !moved && !older));
    // anything logged under another session that day (the session was changed after logging) is kept and sent too
    Object.entries(d.bySession || {}).forEach(([psid, x]) => {
      const pl = loggedLines(x, psid, k, !!P.sessions[psid] && (!x.loggedAs || x.loggedAs.id === psid));
      if (pl.length) lines.push(`  Also logged, ${x.loggedAs ? x.loggedAs.n : P.sessions[psid] ? P.sessions[psid].name : psid}:`, ...pl.map(l => '  ' + l));
    });
    const dn = d.done || {};
    const bits = [];
    bits.push(`water ${((d.water || 0) / 1000).toFixed(1)}/${(waterTarget(k) / 1000).toFixed(1)} L`);
    // meals: ticked = ate the planned one, crossed = didn't (its own line below), neither = not marked
    const ms = d.missed || {}, todays = MEALS.filter(m => (plan.fastDay ? P.food.meals.fast : P.food.meals.normal)[m]);
    const ate = todays.filter(m => dn['meal_' + m]), unmarked = todays.filter(m => !dn['meal_' + m] && !ms['meal_' + m]);
    if (unmarked.length === todays.length) bits.push('no meals marked');
    else {
      // beef or chicken is named when a meal that has it was eaten (lunch or dinner on a normal day)
      if (ate.length) bits.push('ate ' + ate.join(', ') + (d.protein && !plan.fastDay && ate.some(m => m === 'lunch' || m === 'dinner') ? ` (${d.protein})` : ''));
      if (unmarked.length) bits.push('not marked: ' + unmarked.join(', '));
    }
    if (dn.water) bits.push('water on waking');
    if (dn.creatine) bits.push('creatine');
    plan.timeline.filter(t => t.kind === 'ex' && dn['ex_' + t.ex]).forEach(t => bits.push((t.title || exName(t.ex)).toLowerCase()));
    if (dn.back) bits.push('back routine');
    if (dn.walk) bits.push(moveKind(d) + (d.swapMove ? ' (afternoon)' : ''));
    // crossed boxes: things he marked as not done
    const crossed = [];
    if (ms.water) crossed.push('water on waking');
    if (ms.creatine) crossed.push('creatine');
    plan.timeline.filter(t => t.kind === 'ex' && ms['ex_' + t.ex]).forEach(t => crossed.push((t.title || exName(t.ex)).toLowerCase()));
    if (ms.back) crossed.push('back routine');
    if (ms.walk) crossed.push(moveKind(d));
    if (crossed.length) bits.push('crossed off: ' + crossed.join(', '));
    lines.push('  ' + bits.join(' · '));
    // a crossed meal: he didn't eat the planned one. What he wrote that he had instead goes with it.
    todays.filter(m => ms['meal_' + m]).forEach(m => {
      const had = String((d.had || {})[m] || '').replace(/\s+/g, ' ').trim();
      lines.push(`  ${m[0].toUpperCase() + m.slice(1)}: not the planned meal, ${had ? 'had ' + had : 'nothing written'}`);
    });
    if (d.foodExtra) lines.push('  Other food: ' + d.foodExtra.replace(/\s+/g, ' '));
    if (d.notes) lines.push('  Notes: ' + d.notes.replace(/\s+/g, ' '));
    lines.push('');
  }
  return lines.join('\n').trim();
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (e) {
    const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (_) { } ta.remove(); return ok;
  }
}

/* ---------- rest timer ---------- */
/* The rest bar sits above the exercises. Showing or hiding it used to shove everything down or up by its height,
   right as you reached for the next box (iPhones don't hold the page still by themselves). This runs a change to
   the bar and then scrolls by exactly the amount things moved, so what you're looking at stays where it is. */
function holdStill(change) {
  const ov = $('#overlay'), box = document.getElementById('restbox'), ref = box && box.nextElementSibling;
  if (!ref) return change();
  const y = ref.getBoundingClientRect().top;
  change();
  const moved = ref.getBoundingClientRect().top - y;
  if (moved) ov.scrollTop += moved;
}
function startRest(sec) { holdStill(() => { S.rest = Date.now() + (sec || REST_SECONDS) * 1000; S.restDate = S.date; paintRest(); }); }
function paintRest() {
  const box = document.getElementById('restbox');
  if (!box) return;
  const left = S.rest ? Math.round((S.rest - Date.now()) / 1000) : 0;
  if (S.rest && left < -300) { S.rest = null; S.restBuzzed = false; }   // five minutes past done: clear it, nobody's waiting on it
  // the bar belongs to the day it was started on: it used to show up in tomorrow's session too if you looked ahead mid-rest
  if (!S.rest || S.restDate !== S.date) { if (box.firstChild) box.innerHTML = ''; return; }
  const over = left <= 0, a = Math.abs(left);
  // Built once, then only the words and the clock change. It used to be rebuilt every second, and a tap on Dismiss
  // that landed during a rebuild was lost.
  if (!box.firstChild) {
    box.innerHTML = '<div class="rest"><span class="what"></span><span class="num"></span><button data-act="stopRest">Dismiss</button></div>';
    const next = box.nextElementSibling; if (next) S.barH = Math.round(next.getBoundingClientRect().top - box.getBoundingClientRect().top);
  }
  const bar = box.firstChild;
  bar.classList.toggle('over', over);
  bar.querySelector('.what').textContent = over ? 'Rest done' : 'Rest';
  bar.querySelector('.num').textContent = `${over ? '+' : ''}${Math.floor(a / 60)}:${pad(a % 60)}`;
  if (over && !S.restBuzzed) { S.restBuzzed = true; if (navigator.vibrate) navigator.vibrate([200, 100, 200]); }
}
setInterval(() => { if (S.rest) holdStill(paintRest); }, 1000);

/* ---------- photo viewer ---------- */
/* Tap a how-to picture and it opens full screen, uncropped. Pinch or double-tap to get closer, drag to move around,
   swipe sideways for the next picture, swipe down, × or Back to close. This is the only place in the app that zooms,
   and it is the picture that scales, not the page (the page itself never zooms: see the no-zoom rules in app.css). */
const PV = { list: [], i: 0, s: 1, x: 0, y: 0, g: null };
const PV_MAX = 4;
function pvApply(anim) {
  const img = $('#pvImg'); if (!img) return;
  img.style.transition = anim ? 'transform .18s ease-out' : 'none';
  img.style.transform = `translate3d(${PV.x.toFixed(1)}px,${PV.y.toFixed(1)}px,0) scale(${PV.s.toFixed(3)})`;
  $('#viewer').classList.toggle('zoomed', PV.s > 1.01);
}
function pvClamp() {   // the picture can't be dragged off the screen
  const img = $('#pvImg'); if (!img) return;
  const st = img.parentElement, mx = Math.max(0, (img.offsetWidth * PV.s - st.clientWidth) / 2), my = Math.max(0, (img.offsetHeight * PV.s - st.clientHeight) / 2);
  PV.x = Math.min(mx, Math.max(-mx, PV.x)); PV.y = Math.min(my, Math.max(-my, PV.y));
}
function pvZoomAt(px, py, s1, anim) {   // change the scale and keep the spot under the finger where it is
  const img = $('#pvImg'); if (!img) return;
  const r = img.parentElement.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  s1 = Math.min(PV_MAX, Math.max(1, s1));
  const k = s1 / PV.s;
  PV.x = px - cx - k * (px - cx - PV.x); PV.y = py - cy - k * (py - cy - PV.y); PV.s = s1;
  if (s1 <= 1.001) { PV.s = 1; PV.x = 0; PV.y = 0; }
  pvClamp(); pvApply(anim);
}
/* Size the picture to fill the screen, whole. Small pictures are enlarged to fit as well (sideways phones, tablets and
   computers used to show them at their file size with room to spare). */
function pvFit() {
  const img = $('#pvImg'); if (!img || !img.naturalWidth) return;
  const st = img.parentElement, k = Math.min(st.clientWidth / img.naturalWidth, st.clientHeight / img.naturalHeight);
  img.style.width = Math.round(img.naturalWidth * k) + 'px'; img.style.height = Math.round(img.naturalHeight * k) + 'px';
}
function pvShow(i) {
  PV.i = i; PV.s = 1; PV.x = 0; PV.y = 0; PV.g = null;
  const [f, cap] = PV.list[i], img = $('#pvImg'), v = $('#viewer');
  img.style.width = ''; img.style.height = ''; img.onload = pvFit;
  img.src = 'photos/' + encodeURIComponent(f); img.alt = cap || '';
  $('#pvCap').textContent = cap || '';
  $('#pvN').textContent = PV.list.length > 1 ? `${i + 1} / ${PV.list.length}` : '';
  v.querySelector('.pv-prev').hidden = i === 0;
  v.querySelector('.pv-next').hidden = i >= PV.list.length - 1;
  pvApply(false);
}
function openPhoto(ex, i) {
  const h = H.exercises[ex] || {};
  if (S.photo || !h.img || !h.img.length) return;
  PV.list = h.img; S.photo = { ex };
  const v = $('#viewer');
  v.innerHTML = `<div class="pv-stage"><img id="pvImg" alt="" draggable="false"></div>
    <button class="pv-x" data-act="back" aria-label="Close">×</button>
    <button class="pv-nav pv-prev" data-act="photoStep" data-n="-1" aria-label="Previous picture">‹</button>
    <button class="pv-nav pv-next" data-act="photoStep" data-n="1" aria-label="Next picture">›</button>
    <div class="pv-cap"><span id="pvCap"></span><span id="pvN"></span></div>`;
  v.classList.add('on'); document.body.classList.add('pv-open');
  history.pushState({ n: layers() }, '');
  pvShow(Math.min(h.img.length - 1, Math.max(0, i || 0)));
}
function closePhoto() {
  S.photo = null; PV.g = null;
  const v = $('#viewer'); v.classList.remove('on', 'zoomed'); v.innerHTML = '';
  document.body.classList.remove('pv-open');
}
(function pvGestures() {
  const v = $('#viewer'); if (!v) return;
  let lastTap = 0, lastX = 0, lastY = 0, md = null;
  const dist = (a, b) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
  const one = t => ({ type: PV.s > 1.01 ? 'pan' : 'swipe', sx: t.clientX, sy: t.clientY, x0: PV.x, y0: PV.y, dx: 0, dy: 0, moved: false });
  v.addEventListener('touchstart', e => {
    if (!S.photo || e.target.closest('.pv-x')) return;   // the close button is just a button
    // A swipe may start on an arrow button (they sit at the edges, where a thumb starts a swipe): follow it as a swipe,
    // but leave the touch alone so a plain tap still presses the button.
    const btn = !!e.target.closest('button'), t = e.touches;
    if (t.length >= 2) PV.g = { type: 'pinch', d0: Math.max(1, dist(t[0], t[1])), s0: PV.s, mx: (t[0].clientX + t[1].clientX) / 2, my: (t[0].clientY + t[1].clientY) / 2, x0: PV.x, y0: PV.y };
    else { PV.g = one(t[0]); PV.g.btn = btn; }
    if (!btn) e.preventDefault();
  }, { passive: false });
  v.addEventListener('touchmove', e => {
    const g = PV.g; if (!S.photo || !g) return;
    e.preventDefault();
    const t = e.touches;
    if (g.type === 'pinch') {
      if (t.length < 2) return;
      const r = $('#pvImg').parentElement.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const mx = (t[0].clientX + t[1].clientX) / 2, my = (t[0].clientY + t[1].clientY) / 2;
      const s1 = Math.min(PV_MAX, Math.max(1, g.s0 * dist(t[0], t[1]) / g.d0)), k = s1 / g.s0;
      PV.s = s1; PV.x = mx - cx - k * (g.mx - cx - g.x0); PV.y = my - cy - k * (g.my - cy - g.y0);
      pvClamp(); pvApply(false);
      return;
    }
    g.dx = t[0].clientX - g.sx; g.dy = t[0].clientY - g.sy;
    // a finger slips a few px during a tap; past that it is a drag, and a swipe keeps the direction it started in
    const far = Math.hypot(g.dx, g.dy) > 10;
    if (!g.moved && far) g.moved = true;
    if (!g.moved) return;
    if (g.side == null && far) g.side = Math.abs(g.dx) > Math.abs(g.dy);
    if (g.type === 'pan') { PV.x = g.x0 + g.dx; PV.y = g.y0 + g.dy; pvClamp(); }
    else { PV.x = g.side === true ? g.dx : 0; PV.y = g.side === false && g.dy > 0 ? g.dy : 0; }   // not zoomed: the picture follows the finger
    pvApply(false);
  }, { passive: false });
  const end = e => {
    const g = PV.g; if (!S.photo || !g) return;
    // A pinch that ends within a whisker of the fitted size snaps back to it. Fingers lift one after the other, so this
    // has to happen on the first lift: it used to be skipped, and two fingers resting on the picture left it "zoomed"
    // at 1.01×, where swipes moved it 2 px instead of changing picture or closing.
    if (g.type === 'pinch' && PV.s < 1.05) { PV.s = 1; PV.x = 0; PV.y = 0; pvApply(true); }
    if (e.touches.length) { PV.g = one(e.touches[0]); PV.g.moved = true; return; }   // one finger still down after a pinch: carry on as a drag
    PV.g = null;
    if (g.type === 'pinch') { pvClamp(); pvApply(true); return; }
    if (g.type === 'pan' && g.moved) return;   // a drag while zoomed in: it stays where it was put
    if (g.moved) {
      PV.x = 0; PV.y = 0;
      const side = g.side != null ? g.side : Math.abs(g.dx) > Math.abs(g.dy);
      if (side && Math.abs(g.dx) > 60) { const n = PV.i + (g.dx < 0 ? 1 : -1); if (n >= 0 && n < PV.list.length) { pvShow(n); return; } }
      else if (!side && g.dy > 110) { pvApply(false); back(); return; }
      pvApply(true);
      return;
    }
    if (g.btn) return;   // a tap on an arrow button: the button handles it
    // a tap. Two taps close together: zoom in on that spot, or back out.
    const now = Date.now(), c = e.changedTouches[0];
    if (now - lastTap < 330 && Math.hypot(c.clientX - lastX, c.clientY - lastY) < 44) { lastTap = 0; pvZoomAt(c.clientX, c.clientY, PV.s > 1.01 ? 1 : 2.5, true); }
    else { lastTap = now; lastX = c.clientX; lastY = c.clientY; }
  };
  v.addEventListener('touchend', end);
  v.addEventListener('touchcancel', end);
  // a mouse or trackpad (a computer): wheel to zoom, drag to move, double-click to zoom, arrow keys and Esc
  v.addEventListener('wheel', e => { if (!S.photo) return; e.preventDefault(); pvZoomAt(e.clientX, e.clientY, PV.s * (e.deltaY < 0 ? 1.2 : 1 / 1.2), false); }, { passive: false });
  v.addEventListener('dblclick', e => { if (S.photo && !e.target.closest('button')) pvZoomAt(e.clientX, e.clientY, PV.s > 1.01 ? 1 : 2.5, true); });
  v.addEventListener('mousedown', e => { if (S.photo && PV.s > 1.01 && !e.target.closest('button')) { md = { sx: e.clientX, sy: e.clientY, x0: PV.x, y0: PV.y }; e.preventDefault(); } });
  window.addEventListener('mousemove', e => { if (md && S.photo) { PV.x = md.x0 + e.clientX - md.sx; PV.y = md.y0 + e.clientY - md.sy; pvClamp(); pvApply(false); } });
  window.addEventListener('mouseup', () => { md = null; });
  window.addEventListener('resize', () => { if (S.photo) { pvFit(); pvClamp(); pvApply(false); } });
  document.addEventListener('keydown', e => {
    if (!S.photo) return;
    if (e.key === 'Escape') back();
    else if (e.key === 'ArrowRight') ACT.photoStep({ dataset: { n: 1 } });
    else if (e.key === 'ArrowLeft') ACT.photoStep({ dataset: { n: -1 } });
  });
})();

/* ---------- navigation ---------- */
/* Everything that opens on top of a tab (the session, a how-to, the library, a sheet, the picture viewer) is one step in
   the phone's Back history, and each step is numbered with how many things are open at it. When Back lands on a step,
   the app closes things until that many are open. Counting, instead of closing one thing per Back, keeps the two in
   step even when the phone's Back and a tap arrive together (before build 30 that could leave a session that no
   button would close). */
const layers = () => S.stack.length + (S.sheet ? 1 : 0) + (S.photo ? 1 : 0);
function closeTop() {
  if (S.photo) { closePhoto(); return; }   // the picture viewer sits on top of everything
  const top = S.stack[S.stack.length - 1];
  if (top && top.fromSheet) S.stack.pop();
  else if (S.sheet) S.sheet = null;
  else if (S.stack.length) S.stack.pop();
}
function pushOverlay(entry) {
  const ov = $('#overlay'), top = S.stack[S.stack.length - 1];
  if (top) top.scroll = ov.scrollTop;
  S.stack.push(entry); history.pushState({ n: layers() }, ''); render(); ov.scrollTop = 0;
}
function openSheet(sheet) { S.sheet = sheet; history.pushState({ n: layers() }, ''); render(); }
/* When a screen closes, whatever was under it is suddenly under the thumb. For a moment after, taps are ignored: the
   second tap of a double tap on a session in the Change sheet used to press "Swap with session" or open a meal behind it. */
let settling = false, settleT = 0;
window.addEventListener('popstate', e => {
  leaving = false; clearTimeout(backT);
  settling = true; clearTimeout(settleT); settleT = setTimeout(() => { settling = false; }, 280);
  const n = e.state && typeof e.state.n === 'number' ? e.state.n : null;
  if (n == null) closeTop();   // a step made by an older build (the app was updated with something open): one thing per Back, as it was
  else for (let i = 0; i < 9 && layers() > n; i++) closeTop();
  render();
  if (!layers()) newDayCheck();   // a session or sheet left open overnight: roll over to today once it is closed
});
/* A quick second tap on Back, Finish or a session pick used to go back twice: it closed two screens, or left the app.
   Now the second tap is ignored until the first has landed, and Back does nothing when nothing is open. */
let leaving = false, backT = 0;
const closeHere = () => { leaving = false; closeTop(); render(); if (!layers()) newDayCheck(); };
const back = () => {
  if (leaving || !layers()) return;
  // The phone's history is a step short of what's open (see above): there is nothing to go back to, so close it here.
  const at = history.state && typeof history.state.n === 'number' ? history.state.n : null;
  if (at != null && at < layers()) { closeHere(); return; }
  leaving = true;
  clearTimeout(backT); backT = setTimeout(() => { if (leaving) closeHere(); }, 450);   // and if the phone never answers, don't leave it open
  history.back();
};

/* ---------- actions ---------- */
const isOurs = k => k === 'settings' || k.startsWith('day:');   // the entries this app keeps on the phone
const ACT = {
  tab(t) { S.view = t.dataset.v; render(); scrollTo(0, 0); },
  day(t) { S.date = addDays(S.date, +t.dataset.n); render(); scrollTo(0, 0); },   // the Tomorrow row sits at the bottom: land on the top of the new day
  toToday() { S.date = today(); render(); scrollTo(0, 0); },
  reload() { location.reload(); },
  back,
  seg(t) {
    const g = t.parentElement;
    g.querySelectorAll('button').forEach(b => b.classList.toggle('on', b === t));
    const raw = t.dataset.val, val = raw === 'true' ? true : raw === 'false' ? false : isNaN(+raw) ? raw : +raw;
    if (g.dataset.save) { upd(S.date, d => { stamp(d); setPath(d, g.dataset.save, val); }); markDirty('session'); }
  },
  saveCheck() {
    const c = {};
    let bad = null;
    document.querySelectorAll('#view [data-f]').forEach(el => {
      const f = el.dataset.f;
      if (el.classList.contains('seg')) c[f] = el.querySelector('.on').dataset.val === 'true';
      else if (el.type === 'range') c[f] = +el.value;
      else if (el.type === 'time') { const [h, m] = el.value.split(':'); c[f] = el.value ? `${+h}:${m}` : ''; }
      else {
        // a number that can't be right (90..4, or 904 for 90.4) used to be dropped or saved without a word
        const def = P.morningCheck.fields.find(x => x.id === f) || {}, v = parseFloat(el.value);
        if ((el.validity && el.validity.badInput) || (el.value !== '' && (!Number.isFinite(v) || (def.min != null && v < def.min) || (def.max != null && v > def.max)))) bad = bad || [el, def];
        c[f] = el.value === '' ? null : Number.isFinite(v) ? String(v) : el.value;   // 090.4 is 90.4
      }
    });
    if (bad) { toast(`Check the ${(bad[1].label || 'number').toLowerCase()}`, 2500); bad[0].focus(); return; }
    upd(S.date, d => { d.check = c; delete d.editCheck; });
    render(); scrollTo(0, 0);
  },
  editCheck() { upd(S.date, d => { d.editCheck = true; }); render(); },
  cancelEdit() { upd(S.date, d => { delete d.editCheck; }); render(); },
  tick(t) {
    const key = t.dataset.k;
    upd(S.date, d => {
      d.done = d.done || {}; const m = d.missed || {};
      if (d.done[key]) { delete d.done[key]; m[key] = true; }   // tick → cross
      else if (m[key]) delete m[key];                            // cross → blank
      else d.done[key] = true;                                   // blank → tick
      if (Object.keys(m).length) d.missed = m; else delete d.missed;
      if (!Object.keys(d.done).length) delete d.done;
      // What the box was about is kept with the day, so a later change of the default can't rewrite it:
      // walk or ride (picking Ride today used to turn every earlier walk into a ride), and beef or chicken.
      if (key === 'walk') d.move = moveKind(d);
      if (key.startsWith('meal_')) d.protein = proteinOf(d);
    });
    // a meal's box is on Today and on Food: both Save buttons go back to "Save"
    if (key.startsWith('meal_')) { markDirty('today'); markDirty('food'); } else markDirty(S.view === 'food' ? 'food' : 'today');
    render();
  },
  saveSec(t) {
    const sec = t.dataset.sec;
    if (sec === 'appts') setSetting('apptsSaved', true);
    else upd(S.date, d => { d.saved = d.saved || {}; d.saved[sec] = true; });
    render();   // the button itself turns into "Saved ✓"; a pop-up saying the same sat on top of it
  },
  openSession() { pushOverlay({ type: 'session' }); },
  library() { pushOverlay({ type: 'library' }); },
  rung(t) {
    const id = t.dataset.ex, L = P.exercises[id].ladder;
    const r = Math.min(L[L.length - 1].n, Math.max(L[0].n, rungOf(id) + +t.dataset.n));
    const all = settings().rungs || {}; all[id] = { r, base: P.exercises[id].rung }; setSetting('rungs', all);
    toast(`Rung ${r} saved`); render();
  },
  photo(t) { const top = S.stack[S.stack.length - 1]; if (top && top.type === 'howto') openPhoto(top.ex, +t.dataset.i); },
  photoStep(t) { const n = PV.i + +t.dataset.n; if (S.photo && n >= 0 && n < PV.list.length) pvShow(n); },
  howto(t) { pushOverlay({ type: 'howto', ex: t.dataset.ex, fromSheet: !!S.sheet }); },
  meal(t) { const key = S.date + ':' + t.dataset.m; S.mealOpen[key] = !S.mealOpen[key]; render(); },
  video() { S.stack[S.stack.length - 1].video = true; const ov = $('#overlay'); S.stack[S.stack.length - 1].scroll = ov.scrollTop; render(); },
  sheet(t) { openSheet({ type: t.dataset.s, b: t.dataset.b }); },
  pickSession(t) {
    const id = t.dataset.id, k = S.date, old = sessionIdFor(k);
    if (id !== old) upd(k, d => {
      // What you logged belongs to the session you logged it in. Park it under that session and bring back anything
      // logged earlier under the new one. Before build 25 the numbers stayed put and showed up under the new session's exercises.
      const mine = ['sets', 'loads', 'setLoads', 'setHeld', 'pain', 'swap', 'end', 'names', 'loggedAs'], park = {};
      mine.forEach(f => { if (d[f] != null) { park[f] = d[f]; delete d[f]; } });
      if (d.saved && d.saved.session != null) { park.saved = d.saved.session; delete d.saved.session; }
      d.bySession = d.bySession || {};
      if (Object.keys(park).length) d.bySession[old] = park; else delete d.bySession[old];
      const mineNow = d.bySession[id];
      if (mineNow) {
        mine.forEach(f => { if (mineNow[f] != null) d[f] = mineNow[f]; });
        if (mineNow.saved != null) { d.saved = d.saved || {}; d.saved.session = mineNow.saved; }
        delete d.bySession[id];
      }
      if (!Object.keys(d.bySession).length) delete d.bySession;
      if (id === planFor(k).session) delete d.session; else d.session = id;
    });
    if (id !== old) { markDirty('today'); S.rest = null; S.restBuzzed = false; }   // a rest running for the old session has no place in the new one
    back();
  },
  loc(t) {
    const sid = sessionIdFor(S.date), v = t.dataset.val;
    upd(S.date, d => { d.loc = d.loc || {}; d.loc[sid] = v; });
    const s = settings(); s.loc = s.loc || {}; s.loc[sid] = v; LS.set('settings', s);
    const ov = $('#overlay'); S.stack[S.stack.length - 1].scroll = ov.scrollTop; render();
  },
  pain(t) {
    const slot = t.dataset.slot;
    upd(S.date, d => { stamp(d, t); d.pain = d.pain || {}; const c = d.pain[slot]; d.pain[slot] = !c ? 'amber' : c === 'amber' ? 'red' : null; if (!d.pain[slot]) delete d.pain[slot]; });
    markDirty('session');
    const ov = $('#overlay'); S.stack[S.stack.length - 1].scroll = ov.scrollTop; render();
  },
  swap(t) {
    upd(S.date, d => { d.swap = d.swap || {}; d.swap[t.dataset.slot] = !d.swap[t.dataset.slot]; });
    markDirty('session');
    const ov = $('#overlay'); S.stack[S.stack.length - 1].scroll = ov.scrollTop; render();
  },
  finish() {
    // only says "saved" if the phone took it (with its storage full it used to say so and close with nothing stored)
    if (!upd(S.date, d => { stamp(d); d.end = d.end || {}; d.end.finished = true; d.saved = d.saved || {}; d.saved.session = true; })) return;
    S.rest = null; toast('Session saved'); back();
  },
  stopRest() { holdStill(() => { S.rest = null; S.restBuzzed = false; paintRest(); }); },
  water(t) { upd(S.date, d => { d.water = Math.max(0, (d.water || 0) + +t.dataset.n); if (!d.water) delete d.water; }); markDirty('food'); render(); },
  protein() {
    const s = settings(), v = protein() === 'beef' ? 'chicken' : 'beef';
    s.protein = v; s.proteinSince = P.food.protein.since; LS.set('settings', s);
    upd(S.date, d => { if (d.protein) d.protein = v; });   // the day on screen follows the switch; every other day keeps what it was eaten with
    render();
  },
  // the pick is this day's. It only becomes the default for the days to come when it is made today.
  move(t) { const v = t.dataset.val; upd(S.date, d => { d.move = v; }); if (S.date === today()) setSetting('move', v); markDirty('today'); render(); },
  swapMove() { upd(S.date, d => { d.swapMove = !d.swapMove; if (!d.swapMove) delete d.swapMove; }); markDirty('today'); render(); },
  runStage(t) { setSetting('runStage', t.dataset.val); render(); },
  theme(t) { setSetting('theme', t.dataset.val); applyTheme(); render(); },
  async update() {
    if (ACT.update.busy) return;   // a second tap while it's working would start a second update
    ACT.update.busy = true; setTimeout(() => { ACT.update.busy = false; }, 15000);
    toast('Updating…', 12000);
    try {
      if (navigator.onLine === false) throw new Error('offline');
      // Fetch every app file straight from the server. The ?fresh mark makes the request skip the offline copy and the
      // browser's own short-term cache. The new files go into the offline copy, then the app reloads from it.
      // Nothing is thrown away first, so an update that fails leaves the app exactly as it was.
      // (Before build 25 this dropped the offline copy and reloaded without it, and a second Update within about
      // ten minutes could bring back the older script.)
      const mark = '?fresh=' + Date.now();
      const files = ['./', 'index.html', 'app.css', 'app.js', 'data/program.json', 'data/howto.json'];
      const got = await Promise.all(files.map(async u => {
        const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 10000);
        try {
          const res = await fetch(u + mark, { cache: 'reload', signal: ctl.signal });
          if (!res.ok) throw new Error('http ' + res.status);
          return [new URL(u, location.href).href, res];
        } finally { clearTimeout(timer); }
      }));
      if (window.caches) {
        for (const name of (await caches.keys()).filter(x => x.startsWith('training-v'))) {
          const cache = await caches.open(name);
          await Promise.all(got.map(([url, res]) => cache.put(url, res.clone())));
        }
      }
      // refresh the browser's own copies too (matters only if the offline helper isn't running yet), then pick up a new helper if there is one
      await Promise.all(files.map(u => fetch(u, { cache: 'reload' }).catch(() => { })));
      if ('serviceWorker' in navigator) { const regs = await navigator.serviceWorker.getRegistrations(); await Promise.all(regs.map(r => r.update().catch(() => { }))); }
    } catch (e) { ACT.update.busy = false; toast('No connection', 2500); return; }
    try { sessionStorage.setItem('justUpdated', '1'); } catch (e) { }
    location.reload();
  },
  async copyExport() { toast(await copyText(exportText()) ? 'Copied' : 'Select the text and copy it'); },
  async backup() {
    const all = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (isOurs(k)) all[k] = localStorage.getItem(k); }
    toast(await copyText(JSON.stringify(all)) ? 'Backup copied' : 'Copy failed');
  },
  restore() {
    let all;
    try {
      all = JSON.parse($('#restoreText').value);
      // a real backup is an object of saved entries; valid-looking junk (a number, a list, {}) used to say "Restored"
      if (!all || typeof all !== 'object' || Array.isArray(all) || !Object.keys(all).some(isOurs)) throw new Error('not a backup');
    } catch (e) { toast("That doesn't look like a backup"); return; }
    // a good backup that the phone has no room for is a different problem from a bad backup
    try { Object.entries(all).filter(([k]) => isOurs(k)).forEach(([k, v]) => localStorage.setItem(k, typeof v === 'string' ? v : JSON.stringify(v))); }
    catch (e) { toast('Could not save. Storage is full.', 3000); return; }
    tidyOldDays();   // a backup from an older build: bring its days up to date now, not at the next start
    toast('Restored'); back(); applyTheme();
  }
};

// No zooming: block the iPhone pinch gesture and any two-finger move. (Double-tap zoom is off in app.css.)
['gesturestart', 'gesturechange', 'gestureend'].forEach(t => document.addEventListener(t, e => e.preventDefault(), { passive: false }));
document.addEventListener('touchmove', e => { if (e.touches.length > 1) e.preventDefault(); }, { passive: false });

/* Everything that changes a day. None of it runs on a day that hasn't come yet, whatever the screen shows. */
const DAY_ACTS = ['tick', 'saveCheck', 'editCheck', 'cancelEdit', 'pickSession', 'loc', 'pain', 'swap', 'finish', 'water', 'move', 'swapMove', 'protein'];
const changesDay = t => { const a = t.dataset.act; return DAY_ACTS.includes(a) || (a === 'seg' && !!t.parentElement.dataset.save) || (a === 'saveSec' && t.dataset.sec !== 'appts') || (a === 'sheet' && t.dataset.s === 'change'); };
document.addEventListener('click', e => {
  if (e.target.matches('input, textarea, select')) return;   // a tap in a text box is never a tap on the row around it
  const t = e.target.closest('[data-act]');
  if (!t || !ACT[t.dataset.act]) return;
  e.preventDefault();
  if (settling || leaving) return;   // a screen has just closed under the thumb, or is closing (see popstate)
  if (t.disabled || (ahead(S.date) && changesDay(t))) return;
  ACT[t.dataset.act](t, e);
});

document.addEventListener('input', e => {
  const t = e.target, kind = t.dataset.in;
  if (!kind) return;
  if (ahead(S.date) && kind !== 'appts') return;   // view-only day
  if (kind === 'painSlider') { const pv = $('#pv'); pv.textContent = t.value; pv.className = 'pain-val ' + painClass(+t.value); }
  if (kind === 'note') { upd(S.date, d => { d.notes = t.value; if (!d.notes) delete d.notes; }); markDirty('today'); growNote(t); }
  if (kind === 'appts') { setSetting('appts', t.value); markDirty('appts'); }
  if (kind === 'had') {
    const m = t.dataset.m;
    upd(S.date, d => { d.had = d.had || {}; if (t.value) d.had[m] = t.value; else delete d.had[m]; if (!Object.keys(d.had).length) delete d.had; });
    markDirty('today'); markDirty('food');   // the line shows on both tabs
  }
  if (kind === 'load') saveLoad(t);
  if (kind === 'set') {
    const slot = t.dataset.slot, card = t.closest('.lift'), i = +t.dataset.i, n = +(card && card.dataset.n) || 3;
    // reps and seconds are whole numbers: anything else that gets in (a paste, a keyboard with a minus key) is tidied on the spot
    let val = t.value;
    if (/\D/.test(val)) { const num = parseFloat(val); val = Number.isFinite(num) && num >= 0 ? String(Math.floor(num)) : ''; }
    if (val.length > 4) val = val.slice(0, 4);
    if (val !== t.value) t.value = val;
    let freed = false;
    upd(S.date, d => {
      d.sets = d.sets || {}; const a = d.sets[slot] = d.sets[slot] || []; a[i] = val; stamp(d, t);
      // a set that isn't done any more lets go of a weight it was only holding because it was done (see saveLoad)
      const held = (d.setHeld || {})[slot];
      if (val === '' && held && held[i]) {
        held[i] = false; if (d.setLoads && d.setLoads[slot]) d.setLoads[slot][i] = null; freed = true;
        if (!held.some(Boolean)) { delete d.setHeld[slot]; if (!Object.keys(d.setHeld).length) delete d.setHeld; }
      }
    });
    if (freed && card) { const dd = day(S.date), kg = effLoads(dd, slot, n, (dd.loads || {})[slot]); card.querySelectorAll('[data-in=load]').forEach(b => { b.value = kg[+b.dataset.i] ?? ''; }); }
    if (card && card.dataset.base != null) rememberLoad(card.dataset.ex, slot, n);
    markDirty('session');
  }
});
document.addEventListener('change', e => {
  const t = e.target;
  // the rest timer is for the session you're doing now, not for filling in yesterday's numbers or correcting a finished one
  if (t.dataset.in === 'set' && t.value !== '' && S.date === today() && !(day(S.date).end || {}).finished) { S.restBuzzed = false; startRest(+t.dataset.rest); }
  // Leaving a kg box: show the weight as it was saved (22,5 becomes 22.5). A box left empty goes back to following
  // the set before it, so it shows that weight again.
  if (t.dataset.in === 'load' && !ahead(S.date)) {
    const card = t.closest('.lift'), d = day(S.date), slot = t.dataset.slot;
    if (card) t.value = effLoads(d, slot, +card.dataset.n || 3, (d.loads || {})[slot] ?? card.dataset.base)[+t.dataset.i || 0] ?? '';
  }
});
// Tapping a kg box selects what's in it, so typing replaces the old weight instead of adding digits to it.
// It also notes the card's weights as they stand, for saveLoad to hold the done sets to.
document.addEventListener('focusin', e => {
  const t = e.target;
  if (!t.dataset || t.dataset.in !== 'load') return;
  const card = t.closest('.lift'), d = day(S.date), slot = t.dataset.slot;
  KGEDIT = { el: t, before: effLoads(d, slot, +(card && card.dataset.n) || 3, (d.loads || {})[slot] ?? (card ? card.dataset.base : '')) };
  setTimeout(() => { try { t.setSelectionRange(0, t.value.length); } catch (err) { } }, 0);
});
document.addEventListener('focusout', e => { if (KGEDIT && KGEDIT.el === e.target) KGEDIT = null; });
/* The notes box grows with what's in it (it used to show three lines of a long note and scroll the rest inside itself). */
function growNote(el) { if (!el) return; el.style.height = 'auto'; el.style.height = Math.min(Math.max(84, el.scrollHeight + 2), Math.round(innerHeight * 0.6)) + 'px'; }
// "Done" on the keyboard closes it on the one-line "what did you have" box
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset && e.target.dataset.in === 'had') e.target.blur(); });

/* ---------- coming back to the app ---------- */
/* Roll over to the new day when the app comes back to the front after midnight, but only if you were on "today".
   (Before build 28 this ran on every return and threw you off any past day you were looking at.) */
let seenToday = today();
function newDayCheck() {
  const t = today();
  if (t === seenToday) return;
  // Something is open (a session past midnight, a sheet): stay on its day for now. This runs again when it closes.
  // (It used to note the new day here and never look again, which left the app on yesterday for good.)
  if (S.stack.length || S.sheet || S.photo) return;
  const wasOnToday = S.date === seenToday;
  seenToday = t;
  if (wasOnToday) S.date = t;
  render();
}

/* iPhones reload a home-screen app that has sat in the background for a while. If that happens mid-session,
   reopen the session where it was (same scroll position, same open dropdowns, rest timer still running)
   instead of dropping back to Today. Only for today's unfinished session, and only within two hours. */
const UI_KEY = 'ui';
function saveUi() {
  try {
    const first = S.stack[0];
    // "leaving" is set while Back is closing a screen: if the page is going away because of that, don't remember the session as open
    if (leaving || !first || first.type !== 'session' || S.date !== today()) { localStorage.removeItem(UI_KEY); return; }
    const scroll = S.stack.length === 1 ? $('#overlay').scrollTop : (first.scroll || 0);
    // bar: how far the rest bar pushes the session down, if it is showing (see restoreUi)
    localStorage.setItem(UI_KEY, JSON.stringify({ t: Date.now(), date: S.date, sid: sessionIdFor(S.date), scroll, open: [...OPEN], rest: S.rest, restDate: S.restDate, bar: S.rest && S.restDate === S.date ? (S.barH || 0) : 0 }));
  } catch (e) { }
}
function restoreUi() {
  try {
    const u = JSON.parse(localStorage.getItem(UI_KEY) || 'null');
    localStorage.removeItem(UI_KEY);
    const k = today(), d = day(k);
    if (!u || u.date !== k || Date.now() - u.t > 2 * 3600e3 || Date.now() < u.t || u.sid !== sessionIdFor(k) || !d.check || d.editCheck || (d.end && d.end.finished)) return;
    (u.open || []).forEach(x => OPEN.add(x));
    const restBack = !!(u.rest && u.restDate === k && u.rest > Date.now() - 300000);
    // the rest bar was showing when the app was put away and has run out since: everything sits that much higher now
    S.stack = [{ type: 'session', scroll: Math.max(0, (u.scroll || 0) - (restBack ? 0 : (u.bar || 0))) }];
    // Whatever this page's history entry was before the reload, it is Today now, and the session goes on top of it
    // as a fresh entry. That way Back closes the session exactly as usual, on any phone.
    history.replaceState({ n: 0 }, '');
    history.pushState({ n: 1 }, '');
    if (restBack) { S.rest = u.rest; S.restDate = k; S.restBuzzed = u.rest <= Date.now(); }
  } catch (e) { }
}

/* ---------- start ---------- */
async function boot() {
  try {
    // no-cache: always check with the server (the offline helper answers with the saved copy when there's no signal)
    const [p, h] = await Promise.all(['data/program.json', 'data/howto.json'].map(u => fetch(u, { cache: 'no-cache' }).then(r => r.json())));
    P = p; H = h;
  } catch (e) {
    $('#view').innerHTML = '<div class="alert">Couldn\'t load the program. Check your connection.</div><button class="btn" data-act="reload">Try again</button>';
    return;
  }
  // The one-off tidy-ups below read the phone's storage directly. If the browser blocks storage altogether that
  // throws, and it used to leave a blank screen: the app still has to open.
  try {
    // One-off tidy for the new program (data 12): old starting weights and home/gym picks no longer apply.
    const st0 = settings();
    if ((st0.dataSeen || 0) < 12) { if (st0.loads) { delete st0.loads.legPress; delete st0.loads.trapBarDeadlift; } delete st0.loc; delete st0.rungs; st0.dataSeen = 12; LS.set('settings', st0); }
    tidyOldDays();
    // Build 28, once: days that haven't come yet go back to the plan. Before this build you could still pick walk or ride,
    // swap, change the session and type notes on them. A note typed there is kept. A day that somehow holds a real log
    // (a morning check, sets, ticks) is left alone: that means the phone's date moved, not that someone was looking ahead.
    const st1 = settings();
    if (!st1.futureTidy) {
      Object.keys(localStorage).filter(x => x.startsWith('day:') && ahead(x.slice(4))).forEach(x => {
        const od = LS.get(x);
        if (!od || od.check || od.sets || od.loads || od.end || od.done || od.water || od.loggedAs || od.bySession) return;
        if (od.notes && String(od.notes).trim()) LS.set(x, { notes: od.notes }); else localStorage.removeItem(x);
      });
      st1.futureTidy = 28; LS.set('settings', st1);
    }
  } catch (e) { }
  applyTheme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme);
  try { history.replaceState({ n: 0 }, ''); } catch (e) { }   // the step the app starts on: nothing open
  restoreUi();
  document.addEventListener('visibilitychange', () => { if (document.hidden) saveUi(); else newDayCheck(); });
  window.addEventListener('pagehide', saveUi);
  render();
  try { if (sessionStorage.getItem('justUpdated')) { sessionStorage.removeItem('justUpdated'); toast(`Up to date · version ${VERSION}`, 2500); } } catch (e) { }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').then(r => r.update()).catch(() => { });
  // Save every exercise picture on the phone in the background, so they show at the gym without signal.
  setTimeout(savePhotos, 5000);
}
/* Brings days written by older builds up to date. Runs at every start and after a Restore (a restored backup can be old).
   - Build 24: one notes box. Anything typed in the old food box moves into that day's notes.
   - Build 30: a day keeps its own walk-or-ride and its own beef-or-chicken once the walk or a meal is marked. Days marked
     before that had neither, and followed whatever the setting was at the time of looking. They are given the current
     pick once, which is what they show now, and stop changing after that. */
function tidyOldDays() {
  const first = !settings().kept30;
  Object.keys(localStorage).filter(x => x.startsWith('day:')).forEach(x => {
    const od = LS.get(x); if (!od) return;
    let ch = false;
    if (od.foodExtra) { od.notes = [od.notes, 'Food: ' + od.foodExtra].filter(Boolean).join('\n'); delete od.foodExtra; ch = true; }
    if (first && !ahead(x.slice(4))) {
      const marks = { ...(od.done || {}), ...(od.missed || {}) };
      if (marks.walk && !od.move) { od.move = moveKind(od); ch = true; }
      if (!od.protein && Object.keys(marks).some(m => m.startsWith('meal_') && marks[m])) { od.protein = protein(); ch = true; }
    }
    if (ch) LS.set(x, od);
  });
  if (first) setSetting('kept30', 1);
}
/* Asks for every picture the offline helper hasn't saved yet, a few at a time, and reads each one to the end: the
   helper only finishes saving a picture once it has been read. (Before build 29 the pictures were asked for and never
   read. Small ones were saved anyway; the full-size ones this build brought in mostly were not.) */
async function savePhotos() {
  if (navigator.onLine === false) return;
  const files = Object.values(H.exercises).flatMap(e => (e.img || []).map(([f]) => 'photos/' + encodeURIComponent(f)));
  let saved = null;
  try { if (window.caches) saved = await caches.open('training-photos-1'); } catch (e) { }
  const todo = [];
  for (const u of files) { let hit = null; try { hit = saved && await saved.match(new URL(u, location.href).href); } catch (e) { } if (!hit) todo.push(u); }
  let allOk = true;
  const worker = async () => { while (todo.length) { const u = todo.shift(); try { const r = await fetch(u); if (!r.ok) throw new Error('http ' + r.status); await r.arrayBuffer(); } catch (e) { allOk = false; } } };
  await Promise.all([worker(), worker(), worker()]);
  if (allOk) prunePhotos(files);
}
/* The offline helper keeps every picture it has ever saved, by file name. Once all of this build's pictures are saved,
   drop the saved copies of pictures the app no longer uses (older, smaller versions), once per build. */
async function prunePhotos(files) {
  try {
    if (!window.caches || settings().pruned === VERSION) return;
    const keep = new Set(files.map(u => new URL(u, location.href).pathname));
    const c = await caches.open('training-photos-1');
    for (const req of await c.keys()) {
      const u = new URL(req.url);
      if (u.origin === location.origin && u.pathname.includes('/photos/') && !keep.has(u.pathname)) await c.delete(req);
    }
    setSetting('pruned', VERSION);
  } catch (e) { }
}
boot();
