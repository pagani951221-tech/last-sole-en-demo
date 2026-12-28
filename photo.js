// Prices, times and descriptions are read from the table, so there is one place to change them.
(() => {
  const $ = id => document.getElementById(id);
  const date = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
  // the shop is shut on Sunday and Monday, so those days don't count
  const ready = n => { const d = new Date(); while (n > 0) { d.setDate(d.getDate() + 1); if (d.getDay() > 1) n--; } return d; };
  $('kind').addEventListener('change', e => { $('prices').dataset.kind = e.target.value; });
})();
// The change: two pieces of boot leather close over the picture, are laced up, the lace is pulled out, and they open on the next one.
const PV = {
  d: 1900, w: .62,
  swap({ box, b, W, H, mv, el, till }) {
    till(.5);
    const w = Math.ceil(W / 2) + 1, h = H - 60, u = Math.max(9, Math.min(W, h) * .017), n = 5, gap = u * 5.2, Y = i => h * (.1 + .8 * i / (n - 1));
    const g = el('fxh', box, `perspective:${Math.max(W, H) * 1.5}px;perspective-origin:50% ${h / 2}px`);
    for (const s of [-1, 1]) {
      const f = el('fxl', g, `${s < 0 ? 'left' : 'right'}:0;top:0;width:${w}px;height:${H}px;transform-origin:${s < 0 ? 0 : 100}% 50%;background:linear-gradient(${s < 0 ? 270 : 90}deg,rgba(30,12,2,.55),transparent ${u * 2.4}px,transparent ${u * 12}px,rgba(255,226,190,.1) 60%,rgba(30,12,2,.3)),var(--lea) ${s < 0 ? 100 : 0}% 0/${Math.max(250, W * .19)}px`);
      // the seam along the edge, and the holes for the lace
      for (const k of [1.7, 8.4]) el('fxl', f, `top:0;height:100%;width:0;${s < 0 ? 'right' : 'left'}:${u * k}px;border-left:${u * .3}px dashed #E9CFA0;filter:drop-shadow(0 1px 0 rgba(30,12,2,.7))`);
      for (let i = 0; i < n; i++) el('fxl', f, `${s < 0 ? 'right' : 'left'}:${gap - u * 1.5}px;top:${Y(i) - u * 1.5}px;width:${u * 3}px;height:${u * 3}px;border-radius:50%;background:radial-gradient(circle,#1b0c03 34%,#8d6a35 38%,#f3dca6 52%,#a47c3f 66%,transparent 69%)`);
      mv(f, [{ transform: `translateX(${s * 104}%) rotateY(0deg)`, offset: 0, easing: 'cubic-bezier(.2,.7,.25,1)' }, { transform: 'translateX(0%) rotateY(0deg)', offset: .32 }, { transform: 'translateX(0%) rotateY(0deg)', offset: .6, easing: 'cubic-bezier(.6,0,.7,.7)' }, { transform: `translateX(${s * 24}%) rotateY(${s * 96}deg)`, offset: 1 }]);
    }
    // the lace: single lengths from hole to hole, going in from below and coming out from the top
    const L = Math.hypot(2 * gap, Y(1) - Y(0)), A = Math.atan2(Y(1) - Y(0), 2 * gap) * 180 / Math.PI, q = 1 / (n - 1);
    for (let i = 0; i < n - 1; i++) for (const s of [-1, 1]) {
      const p = el('fxl', g, `overflow:visible;left:${W / 2 - s * gap}px;top:${Y(i) - u * .5}px;width:${L}px;height:${u}px;transform:rotate(${s > 0 ? A : 180 - A}deg);transform-origin:0 50%`), c = el('fxh', p, `border-radius:${u}px;transform-origin:100% 50%;background:repeating-linear-gradient(115deg,rgba(0,0,0,.24) 0 ${u * .16}px,transparent 0 ${u * .5}px),linear-gradient(#5a3a22,#c79a68 45%,#4a2d18);box-shadow:0 ${u * .3}px ${u * .5}px rgba(20,8,0,.5)`);
      const on = .3 + .12 * (1 - (i + 1) * q), off = .5 + .1 * i * q, st = s < 0 ? .012 : 0;
      mv(c, [{ transform: 'scaleX(0)', offset: 0 }, { transform: 'scaleX(0)', offset: on + st }, { transform: 'scaleX(1)', offset: on + st + .045 }, { transform: 'scaleX(1)', offset: off + st }, { transform: 'scaleX(0)', offset: off + st + .045 }, { transform: 'scaleX(0)', offset: 1 }]);
    }
    return b;
  }
};
// Photo version: one full-screen photograph per stop. Scrolling, the buttons, a sideways swipe or a tap on the picture bring the next one.
// How it changes is the site's own PV.swap: it puts the moving pieces into box and returns the scene that lies underneath; going back plays the same thing backwards.
(() => {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)], { min, max, abs, round } = Math;
  const RM = matchMedia('(prefers-reduced-motion:reduce)').matches, show = $('.pv'), wall = $('.pw', show), SC = $$('.ps', wall), SAY = $$('.py>*', show), TB = $$('[data-go]', show);
  const N = SC.length - 1, D = PV.d || 1100, EZ = 'cubic-bezier(.66,0,.2,1)';
  let cur = 0, want = 0, busy = false, hold = null, ht = 0, drift = [];
  const el = (c, p, css = '', html = '') => { const e = document.createElement('div'); e.className = c; e.style.cssText = css; e.innerHTML = html; p?.append(e); return e; };
  const poly = P => `polygon(${P.map(p => `${p[0].toFixed(1)}px ${p[1].toFixed(1)}px`).join(',')})`;

  function prep(a, b, back) {
    const W = wall.clientWidth, H = wall.clientHeight, A = [], box = el('fx');
    box.setAttribute('aria-hidden', 'true');
    // a second copy of a whole scene, in the state it is in now
    const copy = (s, p, x = 0, y = 0) => {
      const c = s.cloneNode(true), t = getComputedStyle($('img', s)).transform;
      c.classList.add('on'); c.style.cssText += `;inset:auto;left:${x}px;top:${y}px;width:${W}px;height:${H}px`;
      $$('img', c).forEach(i => { i.style.transform = t; }); p?.append(c); return c;
    };
    // mv(piece, from, to, start 0..1, end 0..1, easing) or mv(piece, whole list of keyframes)
    const mv = (e, f, to, t0 = 0, t1 = 1, ez = EZ) => {
      let K = f;
      if (!Array.isArray(f)) { K = [{ ...f, offset: 0 }]; if (t0) K.push({ ...f, offset: t0 }); K.at(-1).easing = ez; K.push({ ...to, offset: t1 }); if (t1 < 1) K.push({ ...to, offset: 1 }); }
      A.push(e.animate(K, { duration: D, fill: 'both', direction: back ? 'reverse' : 'normal' })); return e;
    };
    // a window of radius R (css gives its shape) that moves and grows over the picture while scene b stands still behind it; f(0..1) gives x, y from the middle and the scale
    const iris = (R, css, f, t0 = 0, t1 = 1) => {
      const k0 = 2 * R / min(W, H), w = el('fxl', box, `left:${W / 2 - R}px;top:${H / 2 - R}px;width:${2 * R}px;height:${2 * R}px;${css}`), i = el('fxh', w), n = 44, K = [], L = [];
      copy(b, i, W / 2 * -1 + R, H / 2 * -1 + R);
      for (let j = 0; j <= n; j++) {
        const { x = 0, y = 0, s } = f(j / n), g = min(1, s * k0), o = t0 + (t1 - t0) * j / n;
        K.push({ transform: `translate(${x}px,${y}px) scale(${s})`, offset: o }); L.push({ transform: `scale(${min(k0, 1 / s)}) translate(${-x * g}px,${-y * g}px)`, offset: o });
      }
      [K, L].forEach(q => { if (t0) q.unshift({ ...q[0], offset: 0 }); if (t1 < 1) q.push({ ...q.at(-1), offset: 1 }); });
      mv(w, K); mv(i, L); return w;
    };
    // for coverings: scene a is there until the middle, then it is gone
    const till = (t = .5) => mv(copy(a, box), [{ opacity: 1, offset: 0 }, { opacity: 1, offset: t }, { opacity: 0, offset: t }, { opacity: 0, offset: 1 }]);
    const under = PV.swap({ box, a, b, W, H, P: W < H, copy, mv, el, poly, till, iris });
    if (!back && under == b) {
      $$('img', b).forEach(i => mv(i, { transform: 'scale(1.12)' }, { transform: 'none' }, .1, 1, 'cubic-bezier(.2,.6,.2,1)'));
      $$('.pt', b).forEach((e, i) => mv(e, { translate: '0 .4em', opacity: 0 }, { translate: '0 0', opacity: 1 }, min(.6, (PV.w ?? .4) + .08 * i), 1, 'cubic-bezier(.2,.7,.2,1)'));
    }
    return { box, A, under };
  }
  async function swing(a, b, back) {
    const { box, A, under } = prep(a, b, back);
    under.classList.add('on'); wall.append(box); (under == b ? a : b).classList.remove('on');
    await Promise.all(A.map(x => x.finished));
    (back ? a : b).classList.add('on'); (back ? b : a).classList.remove('on'); A.forEach(x => x.cancel()); box.remove();
  }
  const ready = s => Promise.race([Promise.all($$('img', s).map(m => { m.loading = 'eager'; return m.decode().catch(() => { }); })), new Promise(r => setTimeout(r, 900))]);
  const ui = i => {
    show.dataset.i = i;
    const s = SC[i].style;
    document.documentElement.style.setProperty('--hk', s.getPropertyValue('--h') || s.getPropertyValue('--k'));
    SAY.forEach((e, k) => e.classList.toggle('on', k == i));
    TB.forEach(e => e.setAttribute('aria-pressed', e.dataset.go == i));
    dispatchEvent(new CustomEvent('stop', { detail: i }));
  };
  // while a picture stands still the camera moves in a little
  const live = () => { drift.forEach(d => d.cancel()); if (!RM) drift = $$('img', SC[cur]).map(i => i.animate([{ transform: 'none' }, { transform: 'scale(1.05)' }], { duration: 9000, easing: 'cubic-bezier(.35,0,.65,1)', fill: 'forwards' })); };
  async function go(i) {
    want = i; ui(i); if (busy) return; busy = true;
    while (cur != want) {
      const a = cur, b = want;
      await ready(SC[b]);
      if (!RM) await swing(SC[min(a, b)], SC[max(a, b)], b < a);
      cur = b; SC.forEach((s, k) => s.classList.toggle('on', k == b)); live();
    }
    busy = false;
  }
  // with a wall after the pictures (.up) the last picture stays one screen longer, for the wall to come up over it
  const span = () => show.offsetHeight - innerHeight * (show.classList.contains('up') ? 2 : 1), at = () => round(min(1, max(0, (scrollY - show.offsetTop) / span())) * N);
  // a button goes straight to its picture; the scroll position follows without playing the ones in between
  const jump = i => {
    hold = show.offsetTop + span() * i / N; clearTimeout(ht); ht = setTimeout(() => { hold = null; }, 1800);
    scrollTo({ top: hold, behavior: RM ? 'instant' : 'smooth' }); go(i);
  };
  addEventListener('scroll', () => {
    if (hold != null) { if (abs(scrollY - hold) < 3) hold = null; return; }
    const i = at(); if (i != want) go(i);
  }, { passive: true });
  ['wheel', 'touchstart'].forEach(e => addEventListener(e, () => { hold = null; }, { passive: true }));
  TB.forEach(b => b.addEventListener('click', () => jump(+b.dataset.go)));
  let x0 = 0, y0 = 0;
  wall.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; });
  wall.addEventListener('pointerup', e => {
    if (e.button || e.target.closest('a,button,label')) return;
    const x = e.clientX - x0, y = e.clientY - y0, i = abs(x) > 44 && abs(x) > 1.4 * abs(y) ? want - Math.sign(x) : abs(x) + abs(y) < 9 ? want + 1 : want;
    if (i != want && i >= 0 && i <= N) jump(i);
  });
  // the first time such layers are drawn costs a hitch: draw the middle of one change once, almost transparent, right after loading
  addEventListener('load', async () => {
    for (const s of SC) await ready(s);
    $$('.wk img').forEach(i => { if (i.offsetParent) i.loading = 'eager'; });   // not the wall for the other orientation
    if (RM || busy || cur) return;
    const { box, A } = prep(SC[0], SC[1]);
    box.style.opacity = .004;
    A.forEach(x => { if (box.contains(x.effect.target)) { x.pause(); x.currentTime = D * .45; } else x.cancel(); });
    wall.append(box); setTimeout(() => { A.forEach(x => x.cancel()); box.remove(); }, 250);
  });
  ui(0); live(); if (at()) go(at());
})();
