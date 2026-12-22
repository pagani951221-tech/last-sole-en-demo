// The boot photo is the price list. Prices, times and descriptions are read from the table further down the page.
(() => {
  const $ = id => document.getElementById(id);
  const work = $('work'), parts = $('parts'), boot = $('boot'), inputs = [...parts.querySelectorAll('input')];
  const calm = matchMedia('(prefers-reduced-motion:reduce)');
  // the phone layout has its own, wider spaced points
  const phone = () => getComputedStyle(mark).display !== 'none';
  const spot = i => (phone() && i.dataset.m ? i.dataset.m.split(',').map(Number) : [+i.dataset.x, +i.dataset.y]);
  const place = (e, i) => { const [x, y] = (i.dataset.m || i.dataset.x + ',' + i.dataset.y).split(','); e.style.setProperty('--x', x); e.style.setProperty('--y', y); };
  const add = c => { const e = document.createElement('i'); e.className = c; boot.append(e); return e; };
  const pins = inputs.map(i => { const e = add('pin'); place(e, i); return e; }), mark = add('mark');

  const date = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
  let settled = false;

  // the shop is shut on Sunday and Monday, so those days don't count
  const ready = n => { const d = new Date(); while (n > 0) { d.setDate(d.getDate() + 1); if (d.getDay() > 1) n--; } return d; };

  const show = () => {
    const kind = $('kind').querySelector(':checked').value, changed = !settled || kind !== work.dataset.kind;
    work.dataset.kind = kind;
    const now = parts.querySelector(':checked'), key = now.value, row = $('job-' + key);
    document.querySelectorAll('[data-k]').forEach(e => e.classList.toggle('on', e.dataset.k === key));
    document.querySelectorAll('.prices tr').forEach(r => r.classList.toggle('on', r === row));
    place(mark, now);
    if (changed) inputs.forEach((i, n) => {
      const c = $('job-' + i.value).querySelector(`[data-h=${kind}]`), no = !c.dataset.max;
      i.parentNode.querySelector('span').textContent = no ? 'not offered' : 'from ' + c.textContent.trim().split(' ')[0];
      i.parentNode.classList.toggle('no', no);
      pins[n].classList.toggle('no', no);
    });
    $('q-name').textContent = row.querySelector('th b').textContent;
    $('q-what').textContent = row.querySelector('th span').textContent;
    const cells = [...row.querySelectorAll('td')];
    $('q-prices').replaceChildren(...cells.map(c => {
      const div = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
      div.classList.toggle('on', c.dataset.h === kind);
      dt.textContent = c.dataset.h;
      if (c.dataset.max) dd.append(c.querySelector('b').cloneNode(true), c.querySelector('span').textContent);
      else dd.textContent = 'Not offered';
      div.append(dt, dd);
      return div;
    }));
    const max = cells.find(c => c.dataset.h === kind).dataset.max;
    const day = date.format(ready(+max || 0)).replace(/ (?=\S+$)/, '\u00a0');
    $('q-ready').textContent = max ? `${kind} left with us today would be ready by ${day}.` : `We don’t offer this for ${kind.toLowerCase()}.`;
    const l = now.parentNode;
    if (parts.scrollWidth > parts.clientWidth) parts.scrollTo({ left: l.offsetLeft - (parts.clientWidth - l.offsetWidth) / 2, behavior: settled && !calm.matches ? 'smooth' : 'auto' });
  };

  const pick = (e, reach) => {
    const r = boot.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 1100, y = (e.clientY - r.top) / r.width * 1100;
    const far = i => { const [a, b] = spot(i); return Math.hypot(a - x, b - y); };
    const near = inputs.reduce((a, b) => (far(b) < far(a) ? b : a));
    if (far(near) > reach || near.checked) return;
    near.checked = true;
    show();
    return true;
  };

  parts.addEventListener('change', show);
  $('kind').addEventListener('change', show);
  // clicking the photo picks the nearest marked part
  boot.addEventListener('click', e => { pick(e, 160); if (phone()) work.classList.add('used'); });
  // a finger sliding along the boot picks each part it passes; up and down still scrolls the page
  let from = null;
  const stop = () => { from = null; boot.classList.remove('press'); };
  boot.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') { from = e.clientX; boot.classList.add('press'); } });
  boot.addEventListener('pointermove', e => {
    if (from === null || Math.abs(e.clientX - from) < 8) return;
    from = 1e9;
    work.classList.add('used');
    if (pick(e, 1e4) && !calm.matches) navigator.vibrate?.(8);
  });
  ['pointerup', 'pointercancel'].forEach(t => boot.addEventListener(t, stop));
  show();
  settled = true;
})();
