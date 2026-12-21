// Repair estimate + "open now" badge. Sample turnaround and prices for a fictional workshop.
(() => {
  // [min days, max days, min $, max $] per item × job; a missing job = not offered for that item
  const T = {
    boots:    { resole: [10, 12, 120, 170], heels: [3, 4, 35, 55], stitch: [3, 5, 25, 60], clean: [2, 3, 30, 45], colour: [5, 7, 60, 90] },
    dress:    { resole: [8, 10, 95, 140], heels: [2, 3, 30, 45], stitch: [3, 5, 20, 50], clean: [2, 2, 25, 35], colour: [5, 7, 55, 80] },
    sneakers: { resole: [10, 14, 90, 130], stitch: [3, 4, 20, 40], clean: [2, 3, 30, 40], colour: [4, 6, 45, 70] },
    bag:      { stitch: [4, 6, 30, 80], clean: [3, 4, 40, 60], colour: [7, 10, 80, 140] }
  };
  const ITEM = { boots: 'Boots', dress: 'Dress shoes', sneakers: 'Sneakers', bag: 'Bag' };
  const MANY = { boots: 'Boots', dress: 'Dress shoes', sneakers: 'Sneakers', bag: 'Bags' };
  const JOB = { resole: 'resole', heels: 'heels', stitch: 'stitching', clean: 'deep clean', colour: 'colour restore' };
  const NOTE = {
    resole: {
      boots: 'We cut the old sole off the welt, add fresh cork, then stitch on a new leather or rubber sole and rebuild the heel to match.',
      dress: 'Old sole off, new leather sole stitched to the welt (or a thin rubber one for wet days), edges inked and burnished.',
      sneakers: 'For stitched cupsoles only: we unpick the old sole, fit a new one and re-stitch it round the edge.'
    },
    heels: {
      boots: 'Worn lifts come off and we stack new leather, finishing with a hard-wearing rubber top-piece.',
      dress: 'A new top-piece, or new lifts if it’s worn into the heel. Matched to the colour of the stack.'
    },
    stitch: {
      boots: 'Split seams, loose pull-tabs and zips sewn back by machine or by hand, in thread matched to the original.',
      dress: 'Burst seams and loose linings closed up with matched thread, by hand where the machine can’t reach.',
      sneakers: 'Split sidewalls and torn heel tabs closed up. Sole edges re-stitched where they’ve come away.',
      bag: 'Handles, strap ends and corners re-stitched with waxed thread, saddle-stitched by hand where it carries weight.'
    },
    clean: {
      boots: 'Salt and mud lifted out, leather washed with saddle soap, then fed with conditioner and brushed up.',
      dress: 'Old polish stripped, leather cleaned and fed, then a fresh wax shine.',
      sneakers: 'Uppers, midsoles and laces cleaned by hand with soft brushes and foam. Insoles freshened.',
      bag: 'Surface dirt and grease lifted, lining vacuumed, leather conditioned so it stays soft.'
    },
    colour: {
      boots: 'Faded or scuffed areas are cleaned back, re-dyed by hand and sealed. Built up thin, coat by coat.',
      dress: 'Scuffed toes and faded panels re-dyed and blended, then finished with cream and wax.',
      sneakers: 'Scuffs filled and touched up with flexible leather paint, colour-matched to the shoe.',
      bag: 'Worn corners and handles filled and re-coloured, then the whole bag sealed so the colour stays even.'
    }
  };
  // self-check: every offered combo has a note and sane numbers
  for (const i in T) for (const j in T[i]) {
    const [a, b, c, d] = T[i][j];
    console.assert(NOTE[j][i] && a <= b && c < d, 'estimate data', i, j);
  }

  const $ = id => document.getElementById(id);
  const out = document.querySelector('.est-out');
  const state = { item: 'boots', job: 'resole' };

  // ready date: add working days (Mon–Fri) to today
  const readyBy = n => { const d = new Date(); while (n > 0) { d.setDate(d.getDate() + 1); if (d.getDay() % 6) n--; } return d; };
  const fmtDay = d => d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });

  const render = (fromJob) => {
    const offered = T[state.item];
    let hint = '';
    if (!offered[state.job]) {
      hint = `${MANY[state.item]} don’t take a ${JOB[state.job]}, so we switched to ${JOB[Object.keys(offered)[0]]}.`;
      state.job = Object.keys(offered)[0];
    }
    document.querySelectorAll('#est-item .chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.v === state.item));
    document.querySelectorAll('#est-job .chip').forEach(c => {
      const ok = !!offered[c.dataset.v];
      c.disabled = !ok;
      c.setAttribute('aria-pressed', ok && c.dataset.v === state.job);
      c.title = ok ? '' : `Not offered for ${MANY[state.item].toLowerCase()}`;
    });
    if (!hint && !fromJob) {
      const off = Object.keys(JOB).filter(j => !offered[j]).map(j => JOB[j]);
      hint = off.length ? `Not offered for ${MANY[state.item].toLowerCase()}: ${off.join(', ')}.` : 'Every job is on the bench for these.';
    }
    if (hint) $('est-hint').textContent = hint;
    const [a, b, c, d] = offered[state.job];
    $('est-what').textContent = `${ITEM[state.item]} — ${JOB[state.job]}`;
    $('est-days').textContent = a === b ? a : `${a}–${b}`;
    $('est-price').textContent = `$${c}–${d}`;
    $('est-ready').textContent = `Drop off today, ready around ${fmtDay(readyBy(b))}`;
    $('est-note').textContent = NOTE[state.job][state.item];
    out.classList.remove('tick'); void out.offsetWidth; out.classList.add('tick');
  };
  $('est-item').addEventListener('click', e => { const c = e.target.closest('.chip'); if (c) { state.item = c.dataset.v; render(false); } });
  $('est-job').addEventListener('click', e => { const c = e.target.closest('.chip'); if (c && !c.disabled) { state.job = c.dataset.v; render(true); } });
  render(false);

  // Open-now badge (visitor's own clock; demo only)
  const OPEN = { 0: null, 1: null, 2: [9, 18], 3: [9, 18], 4: [9, 18], 5: [9, 18], 6: [10, 15] };
  const now = new Date(), o = OPEN[now.getDay()], h = now.getHours() + now.getMinutes() / 60;
  const badge = $('open-now'), isOpen = o && h >= o[0] && h < o[1];
  badge.classList.toggle('yes', !!isOpen);
  badge.querySelector('span').textContent = isOpen ? `Open now · until ${o[1] - 12}:00pm` : 'Closed right now (by your device’s clock)';
  document.querySelectorAll('.hours [data-d]').forEach(r => r.classList.toggle('today', r.dataset.d.split(',').includes(String(now.getDay()))));
})();
