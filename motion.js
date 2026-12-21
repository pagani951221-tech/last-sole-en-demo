// Last & Sole motion: seam intro (once per session), reveals, ruler strip, pinned "anatomy of a resole",
// lightbox, desktop cursor + magnetic buttons. Scroll work writes only transform/opacity in one rAF.
(() => {
  const R = document.documentElement;
  R.classList.add('js');
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE = matchMedia('(hover:hover) and (pointer:fine)').matches;
  const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

  /* ---------- lightbox (works with or without motion) ---------- */
  const lb = $('#lightbox'), lbImg = $('#lb-img');
  $$('.zoomable').forEach(b => b.addEventListener('click', () => {
    lbImg.src = b.dataset.full; lbImg.alt = b.getAttribute('aria-label').replace('Enlarge photo: ', '');
    lb.showModal();
  }));
  $('.lb-close').addEventListener('click', () => lb.close());
  lb.addEventListener('click', e => { if (e.target === lb) lb.close(); });

  const layers = $$('.ly'), labels = $$('.lbl');
  const explode = e => {
    layers.forEach(g => { g.style.transform = `translate3d(0,${g.dataset.o * e}px,0)`; });
    labels.forEach(g => { g.style.transform = `translate3d(0,${g.dataset.o * e}px,0)`; g.style.opacity = clamp((e - .55) * 2.4); });
  };

  const heroIn = () => $$('.hero .lines, .hero .reveal').forEach(e => e.classList.add('in'));
  const reveals = $$('.lines, .reveal');
  if (RM || !('IntersectionObserver' in window)) {
    reveals.forEach(e => e.classList.add('in')); R.classList.remove('pre');
    explode(1); // static, labelled diagram
    return;
  }

  /* ---------- intro: only the first visit in this tab session ---------- */
  if (!R.classList.contains('seen')) {
    try { sessionStorage.setItem('ls-intro', '1'); } catch (e) {}
    setTimeout(() => {
      R.classList.add('go');
      setTimeout(heroIn, 380);
      setTimeout(() => R.classList.remove('pre', 'go'), 1150);
    }, 1700);
  } else { R.classList.remove('pre'); heroIn(); }

  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting || e.target.closest('.hero')) return;
    e.target.classList.add('in'); io.unobserve(e.target);
  }), { rootMargin: '0px 0px -12% 0px' });
  reveals.forEach(e => io.observe(e));

  /* ---------- scroll scenes ---------- */
  const bar = $('.progress i'), nav = $('.nav'), heroImg = $('.tag-img img');
  const ruler = $('.ruler'), track = $('.ruler-track');
  const an = $('.anatomy'), nEl = $('#an-n'), anBar = $('.an-bar i'), steps = $$('.step'), aps = $$('.ap'), ground = $('.ground');
  let M = {}, lastStep = 0, queued = false;

  const measure = () => {
    const y = scrollY, vh = innerHeight;
    const box = el => { const r = el.getBoundingClientRect(); return { top: r.top + y, h: el.offsetHeight }; };
    M = { vh, max: R.scrollHeight - vh, ruler: box(ruler), an: box(an) };
    frame();
  };

  const frame = () => {
    queued = false;
    const y = scrollY, vh = M.vh;
    bar.style.transform = `scaleX(${clamp(y / M.max)})`;
    nav.classList.toggle('scrolled', y > 8);
    if (y < vh * 1.3) heroImg.style.transform = `translate3d(0,${y * .08}px,0) scale(${1.1 - clamp(y / vh) * .1})`;

    const rt = y + vh - M.ruler.top;
    if (rt > 0 && rt < vh + M.ruler.h) track.style.transform = `translate3d(${-rt * .3}px,0,0)`;

    // anatomy: layers pull apart, hold with labels, then go back together
    const t = y - M.an.top, h = M.an.h - vh;
    if (t > -vh && t < h + vh) {
      const p = clamp(t / h);
      explode(ease(clamp((p - .08) / .22)) * (1 - ease(clamp((p - .72) / .18))));
      ground.style.opacity = 1 - clamp((p - .08) / .22) * .7 + clamp((p - .72) / .18) * .7;
      anBar.style.transform = `scaleX(${p})`;
      const st = Math.min(3, Math.floor(p * 4));
      if (st !== lastStep) { steps[lastStep].classList.remove('on'); steps[st].classList.add('on'); nEl.textContent = '0' + (st + 1); lastStep = st; }
      aps.forEach((el, i) => {
        const inP = i ? ease(clamp((p - i * .25 + .08) / .16)) : 1;
        const next = i < 3 ? ease(clamp((p - (i + 1) * .25 + .08) / .16)) : 0;
        el.style.opacity = inP;
        el.style.transform = `translate3d(0,${(1 - inP) * 26}%,0) scale(${(1.12 - .12 * inP) * (1 - .08 * next)})`;
      });
    }
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', () => requestAnimationFrame(measure));
  addEventListener('load', measure);
  measure();

  /* ---------- desktop only: cursor + magnetic buttons ---------- */
  if (!FINE) return;
  const cur = $('.cursor'), dot = $('.c-dot'), ring = $('.c-ring');
  let mx = -100, my = -100, rx = -100, ry = -100, running = false;
  const loop = () => {
    rx += (mx - rx) * .2; ry += (my - ry) * .2;
    ring.style.transform = `translate3d(${rx}px,${ry}px,0)`;
    if (Math.abs(mx - rx) + Math.abs(my - ry) > .3) requestAnimationFrame(loop); else running = false;
  };
  addEventListener('pointermove', e => {
    mx = e.clientX; my = e.clientY;
    dot.style.transform = `translate3d(${mx}px,${my}px,0)`;
    cur.classList.remove('hide');
    if (!running) { running = true; requestAnimationFrame(loop); }
  }, { passive: true });
  document.addEventListener('pointerleave', () => cur.classList.add('hide'));
  $$('.zoomable').forEach(el => {
    el.addEventListener('pointerenter', () => cur.classList.add('big'));
    el.addEventListener('pointerleave', () => cur.classList.remove('big'));
  });
  $$('.btn').forEach(b => {
    b.addEventListener('pointermove', e => {
      const r = b.getBoundingClientRect();
      b.style.transition = 'background-color .3s, transform .2s';
      b.style.transform = `translate3d(${(e.clientX - r.left - r.width / 2) * .25}px,${(e.clientY - r.top - r.height / 2) * .35}px,0)`;
    });
    b.addEventListener('pointerleave', () => { b.style.transition = 'background-color .3s, transform .7s cubic-bezier(.16,1,.3,1)'; b.style.transform = ''; });
  });
})();
