// The boot photo is the price list. Prices, times and descriptions are read from the table further down the page.
(() => {
  const $ = id => document.getElementById(id);
  const parts = $('parts'), boot = $('boot'), inputs = [...parts.querySelectorAll('input')];

  // the shop is shut on Sunday and Monday, so those days don't count
  const ready = n => { const d = new Date(); while (n > 0) { d.setDate(d.getDate() + 1); if (d.getDay() > 1) n--; } return d; };

  const show = () => {
    const key = parts.querySelector(':checked').value, row = $('job-' + key);
    document.querySelectorAll('[data-k]').forEach(e => e.classList.toggle('on', e.dataset.k === key));
    document.querySelectorAll('.prices tr').forEach(r => r.classList.toggle('on', r === row));
    $('q-name').textContent = row.querySelector('th b').textContent;
    $('q-what').textContent = row.querySelector('th span').textContent;
    const cells = [...row.querySelectorAll('td')];
    $('q-prices').replaceChildren(...cells.map(c => {
      const div = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = c.dataset.h;
      if (c.dataset.max) dd.append(c.querySelector('b').cloneNode(true), c.querySelector('span').textContent);
      else dd.textContent = 'Not offered';
      div.append(dt, dd);
      return div;
    }));
    const day = ready(+cells[0].dataset.max).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
    $('q-ready').textContent = `Boots left with us today would be ready by ${day}.`;
  };

  parts.addEventListener('change', show);
  // clicking the photo picks the nearest marked part
  boot.addEventListener('click', e => {
    const r = boot.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 1100, y = (e.clientY - r.top) / r.width * 1100;
    const far = i => Math.hypot(i.dataset.x - x, i.dataset.y - y);
    const near = inputs.reduce((a, b) => (far(b) < far(a) ? b : a));
    if (far(near) < 160) { near.checked = true; show(); }
  });
  show();
})();
