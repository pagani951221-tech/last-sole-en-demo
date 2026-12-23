// Prices, times and descriptions are read from the table, so there is one place to change them.
(() => {
  const $ = id => document.getElementById(id);
  const date = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
  // the shop is shut on Sunday and Monday, so those days don't count
  const ready = n => { const d = new Date(); while (n > 0) { d.setDate(d.getDate() + 1); if (d.getDay() > 1) n--; } return d; };

  $('tags').addEventListener('change', e => {
    const row = $('job-' + e.target.value), cell = row.querySelector('[data-h=Boots]');
    $('q-name').textContent = row.querySelector('th').textContent;
    $('q-what').textContent = row.dataset.what;
    $('q-cost').replaceChildren(cell.querySelector('b').cloneNode(true), ' ' + cell.querySelector('span').textContent);
    $('q-ready').textContent = `In today, ready by ${date.format(ready(+cell.dataset.max)).replace(/ (?=\S+$)/, '\u00a0')}.`;
  });
  $('kind').addEventListener('change', e => { $('prices').dataset.kind = e.target.value; });
  const root = document.documentElement, show = document.querySelector('.show');
  const head = () => { root.classList.toggle('past', scrollY > innerHeight * .4); root.classList.toggle('done', show.getBoundingClientRect().bottom < 70); };
  addEventListener('scroll', head, { passive: true });
  head();

  // somebody scrolls before the boot itself is there: every stop then shows its own picture together with its own words (the stops as in src/scene.js)
  const words = [...document.querySelectorAll('.caps>li')], still = document.querySelector('.still');
  let stop = 0;
  const early = () => {
    if (root.matches('.live,.no3d')) return removeEventListener('scroll', early);
    const r = show.getBoundingClientRect(), f = Math.min(1, Math.max(0, -r.top / (r.height - innerHeight))) * 6.5, k = Math.min(6, Math.floor(f + .34));
    if (k == stop) return;
    stop = k;
    const img = new Image;
    img.src = `img/s${k}${innerWidth / innerHeight < .95 ? '-m' : ''}.webp?v=6`;
    img.decode().catch(() => {}).then(() => {
      if (stop != k || root.matches('.live')) return;
      still.className = 'still s' + k;
      still.replaceChildren(img);
      words.forEach((w, i) => w.classList.toggle('on', i == k));
    });
  };
  addEventListener('scroll', early, { passive: true });
  early();
})();
