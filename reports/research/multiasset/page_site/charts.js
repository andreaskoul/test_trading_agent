// M-1 results page: helpers on window.M1 and the drawings (v, cum, roll, ivl, periods, s9, variants, tbody).
const M = (window.M1 = {});

const F = {
  f2: d3.format('.2f'), s2: d3.format('+.2f'), f3: d3.format('.3f'), f4: d3.format('.4f'), int: d3.format(','),
  pct1: d3.format('.1%'), pct2: d3.format('.2%'), spct2: d3.format('+.2%'), spct3: d3.format('+.3%'),
  pct3: d3.format('.3%'),
};
M.fmt = (v, code) => {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'boolean') return v ? 'yes' : 'no';
  if (!code || code === 'text') return String(v);
  const n = Number(v);
  return Number.isFinite(n) && F[code] ? F[code](n).replace('-', '−') : String(v);
};
M.pick = (rows, el) => {
  const r = el.getAttribute('data-row');
  if (r !== null) return rows[+r];
  const w = el.getAttribute('data-where');
  if (!w) return undefined;
  const conds = w.split('&').map((kv) => kv.split('=').map(decodeURIComponent));
  const hit = rows.filter((row) => conds.every(([k, v]) => String(row[k]) === v));
  return hit.length === 1 ? hit[0] : undefined;
};
M.state = (ids) => {
  let st = 'ok';
  for (const id of ids) {
    const s = dash.data(id).status;
    if (s === 'error' || s === 'missing') return 'error';
    if (s !== 'ok' && st === 'ok') st = s;
  }
  return st;
};
M.settle = (el, st) => {
  if (st !== 'loading') el.classList.remove('dash-skeleton');
};
M.fail = (el, what) => {
  el.replaceChildren();
  const p = document.createElement('p');
  p.className = 'm1-err';
  p.textContent = what + ' could not be loaded.';
  el.appendChild(p);
};
M.parse = d3.utcParse('%Y-%m');
M.textW = (svg, s, cls) => {
  const t = svg.append('text').attr('class', cls).text(s);
  const w = t.node().getComputedTextLength();
  t.remove();
  return w || String(s).length * 7;
};
M.svg = (el, W, H, label) => {
  el.replaceChildren();
  el.style.minHeight = H + 'px';
  return d3.select(el).append('svg').attr('width', W).attr('height', H).attr('viewBox', `0 0 ${W} ${H}`)
    .style('max-width', '100%').style('height', 'auto').attr('role', 'img').attr('aria-label', label);
};
M.tip = (el, x, y, title, lines) => {
  let t = el.querySelector(':scope > .m1-tip');
  if (!t) {
    t = document.createElement('div');
    t.className = 'm1-tip';
    el.appendChild(t);
  }
  t.replaceChildren();
  const h = document.createElement('div');
  h.className = 'm1-tip-h';
  h.textContent = title;
  t.appendChild(h);
  for (const [sw, k, v] of lines) {
    const row = document.createElement('div');
    row.className = 'm1-tip-r';
    const s = document.createElement('span');
    s.className = 'm1-sw';
    if (sw) s.style.background = sw;
    const a = document.createElement('span');
    a.textContent = k;
    const b = document.createElement('b');
    b.textContent = v;
    row.append(s, a, b);
    t.appendChild(row);
  }
  t.hidden = false;
  const W = el.clientWidth;
  const tw = t.offsetWidth;
  t.style.left = Math.max(0, Math.min(W - tw, x + 14 > W - tw ? x - tw - 14 : x + 14)) + 'px';
  t.style.top = Math.max(0, y - 10) + 'px';
};
M.untip = (el) => {
  const t = el.querySelector(':scope > .m1-tip');
  if (t) t.hidden = true;
};
M.yaxis = (g, y, W, fmt, ticks) => {
  g.call(d3.axisLeft(y).ticks(ticks).tickSize(-W).tickFormat(fmt));
  g.select('.domain').remove();
  g.selectAll('.tick line').attr('class', 'm1-grid');
  g.selectAll('text').attr('class', 'm1-tick');
};

// the swatches beside each legend name (style only, outside the drawings)
for (const s of document.querySelectorAll('[data-swatch]')) {
  const k = s.getAttribute('data-swatch');
  s.style.background = k === 'muted' ? 'var(--cds-chart-muted)' : dash.colors[+k];
}

// ---- single values: <b data-draw="v" data-source data-field data-where data-fmt> ----
dash.draw('v', (el) => {
  const id = el.getAttribute('data-source');
  const d = dash.data(id);
  M.settle(el, d.status);
  if (d.status !== 'ok') {
    el.textContent = '—';
    return;
  }
  const row = M.pick(d.data, el);
  el.textContent = row ? M.fmt(row[el.getAttribute('data-field')], el.getAttribute('data-fmt')) : '—';
});

// ---- table bodies: <tbody data-draw="tbody"> inside <table data-source data-row-key>, <th data-field data-fmt> ----
dash.draw('tbody', (el) => {
  const tbl = el.closest('table');
  const id = tbl.getAttribute('data-source');
  const key = tbl.getAttribute('data-row-key');
  const d = dash.data(id);
  M.settle(tbl, d.status);
  el.replaceChildren();
  if (d.status !== 'ok') return;
  const cols = [...tbl.querySelectorAll('thead th')].map((th) => [th.getAttribute('data-field'), th.getAttribute('data-fmt')]);
  const only = tbl.getAttribute('data-only');
  const rows = only ? d.data.filter((r) => only.split(',').includes(String(r[key]))) : d.data;
  for (const r of rows) {
    const tr = document.createElement('tr');
    tr.setAttribute('data-key', encodeURIComponent(r[key]));
    for (const [f, code] of cols) {
      const td = document.createElement('td');
      td.textContent = M.fmt(r[f], code);
      if (code && code !== 'text') td.className = 'm1-num';
      tr.appendChild(td);
    }
    el.appendChild(tr);
  }
});

// ---- line charts over months ----
M.lines = (el, opt) => {
  const ids = opt.sources;
  const st = M.state(ids);
  M.settle(el, st);
  if (st === 'error') return M.fail(el, 'This chart');
  if (st !== 'ok') {
    el.replaceChildren();
    el.textContent = '—';
    return;
  }
  const rows = dash.data(ids[0]).data.map((r) => ({ ...r, t: M.parse(r.month) }));
  const W = Math.max(300, el.clientWidth);
  const H = opt.H || 300;
  const svg = M.svg(el, W, H, opt.label);
  const vals = [];
  for (const s of opt.series) for (const r of rows) if (r[s.key] !== null) vals.push(+r[s.key]);
  let [lo, hi] = d3.extent(vals);
  if (opt.zero) {
    lo = Math.min(lo, 0);
    hi = Math.max(hi, 0);
  }
  const y0 = d3.scaleLinear().domain([lo, hi]).nice(6);
  const lw = d3.max(y0.ticks(6).map((v) => M.textW(svg, opt.yFmt(v), 'm1-tick')));
  const m = { l: lw + 10, r: 12, t: 10, b: 26 };
  const iw = W - m.l - m.r;
  const ih = H - m.t - m.b;
  const x = d3.scaleUtc().domain(d3.extent(rows, (r) => r.t)).range([0, iw]);
  const y = y0.range([ih, 0]);
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  if (opt.shadeFrom) {
    const s = M.parse(opt.shadeFrom);
    g.append('rect').attr('class', 'm1-shade').attr('x', x(s)).attr('y', 0).attr('width', iw - x(s)).attr('height', ih);
    g.append('text').attr('class', 'm1-tick').attr('x', x(s) + 4).attr('y', 12).text(opt.shadeLabel);
  }
  M.yaxis(g.append('g'), y, iw, opt.yFmt, 6);
  const xt = Math.max(2, Math.min(10, Math.floor(iw / 70)));
  const xa = g.append('g').attr('transform', `translate(0,${ih})`)
    .call(d3.axisBottom(x).ticks(xt).tickSizeOuter(0).tickFormat(d3.utcFormat('%Y')));
  xa.selectAll('text').attr('class', 'm1-tick');
  xa.select('.domain').attr('class', 'm1-axis');
  if (opt.zero) g.append('line').attr('class', 'm1-ref').attr('x1', 0).attr('x2', iw).attr('y1', y(0)).attr('y2', y(0));
  for (const s of opt.series) {
    const line = d3.line().defined((r) => r[s.key] !== null).x((r) => x(r.t)).y((r) => y(+r[s.key]));
    g.append('path').datum(rows).attr('fill', 'none').attr('stroke-width', 2).style('stroke', s.color)
      .attr('stroke-dasharray', s.dash || null).attr('d', line);
  }
  const cross = g.append('line').attr('class', 'm1-cross').attr('y1', 0).attr('y2', ih).style('opacity', 0);
  const dots = opt.series.map((s) => g.append('circle').attr('r', 4).style('fill', s.color).style('opacity', 0));
  const bis = d3.bisector((r) => r.t).center;
  g.append('rect').attr('width', iw).attr('height', ih).attr('fill', 'transparent')
    .on('pointermove', (ev) => {
      const [px] = d3.pointer(ev);
      const r = rows[bis(rows, x.invert(px))];
      if (!r) return;
      cross.attr('x1', x(r.t)).attr('x2', x(r.t)).style('opacity', 1);
      opt.series.forEach((s, i) => {
        const v = r[s.key];
        dots[i].attr('cx', x(r.t)).attr('cy', v === null ? -99 : y(+v)).style('opacity', v === null ? 0 : 1);
      });
      M.tip(el, m.l + x(r.t), m.t + d3.pointer(ev)[1], r.month,
        opt.series.map((s) => [s.color, s.label, r[s.key] === null ? '—' : opt.tipFmt(r[s.key])]));
    })
    .on('pointerleave', () => {
      cross.style('opacity', 0);
      dots.forEach((d) => d.style('opacity', 0));
      M.untip(el);
    });
};

dash.draw('cum', (el) => M.lines(el, {
  sources: ['monthly'], H: 320, zero: true, shadeFrom: '2010-01', shadeLabel: 'from 2010',
  label: 'Running sum of monthly net excess returns, 1976 to 2026: the book at L and at R costs, and the own-time placebo',
  yFmt: d3.format('.0%'), tipFmt: (v) => M.fmt(v, 'pct2'),
  series: [
    { key: 'cum_L', label: 'Book, net at L', color: dash.colors[0] },
    { key: 'cum_R', label: 'Book, net at R', color: dash.colors[1], dash: '5 3' },
    { key: 'cum_placebo', label: 'Own-time placebo', color: 'var(--cds-chart-muted)' },
  ],
}));

dash.draw('roll', (el) => M.lines(el, {
  sources: ['monthly'], H: 280, zero: true, shadeFrom: '2010-01', shadeLabel: 'from 2010',
  label: 'Rolling 60-month annual Sharpe ratio of the book at L and of the own-time placebo',
  yFmt: d3.format('.1f'), tipFmt: (v) => M.fmt(v, 's2'),
  series: [
    { key: 'roll_sharpe_L', label: 'Book, net at L', color: dash.colors[0] },
    { key: 'roll_sharpe_placebo', label: 'Own-time placebo', color: 'var(--cds-chart-muted)' },
  ],
}));

dash.draw('s9', (el) => M.lines(el, {
  sources: ['s9'], H: 280, zero: true,
  label: 'Running sum of monthly net excess returns of the book on daily ETF closes, 2007 to 2026, filled at the signal close and one session later',
  yFmt: d3.format('.1%'), tipFmt: (v) => M.fmt(v, 'pct2'),
  series: [
    { key: 'cum_lag0', label: 'Fill at the signal close (lag 0)', color: dash.colors[0] },
    { key: 'cum_lag1', label: 'Fill next session (lag 1)', color: dash.colors[1], dash: '5 3' },
  ],
}));

// ---- horizontal Sharpe dots or bars with labels on the left ----
M.hbars = (el, opt) => {
  const st = M.state([opt.source]);
  M.settle(el, st);
  if (st === 'error') return M.fail(el, 'This chart');
  if (st !== 'ok') {
    el.replaceChildren();
    el.textContent = '—';
    return;
  }
  const rows = opt.rows(dash.data(opt.source).data);
  const W = Math.max(300, el.clientWidth);
  const band = 30;
  const H = rows.length * band + 34;
  const svg = M.svg(el, W, H, opt.label);
  const lw = d3.max(rows.map((r) => M.textW(svg, r[opt.name], 'm1-lab')));
  const vw = M.textW(svg, '−0.00', 'm1-val');
  const m = { l: lw + 12, r: vw + 12, t: 6, b: 26 };
  const iw = W - m.l - m.r;
  const ext = d3.extent(rows.flatMap((r) => opt.ext(r)).concat(opt.refs.map((q) => q.v)));
  const x = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(0, ext[1])]).nice().range([0, iw]);
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  const ih = rows.length * band;
  const nt = Math.max(3, Math.floor(iw / 80));
  const xa = g.append('g').attr('transform', `translate(0,${ih})`)
    .call(d3.axisBottom(x).ticks(nt).tickSize(-ih).tickFormat((v) => x.tickFormat(nt)(v).replace('-', '−')));
  xa.select('.domain').remove();
  xa.selectAll('.tick line').attr('class', 'm1-grid');
  xa.selectAll('text').attr('class', 'm1-tick');
  g.append('line').attr('class', 'm1-ref').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', ih);
  for (const q of opt.refs) {
    g.append('line').attr('class', 'm1-refd').attr('x1', x(q.v)).attr('x2', x(q.v)).attr('y1', 0).attr('y2', ih);
  }
  rows.forEach((r, i) => {
    const cy = i * band + band / 2;
    const row = g.append('g');
    if (opt.group && i > 0 && r[opt.group] !== rows[i - 1][opt.group]) {
      g.append('line').attr('class', 'm1-sep').attr('x1', -m.l + 4).attr('x2', iw).attr('y1', i * band).attr('y2', i * band);
    }
    row.append('text').attr('class', 'm1-lab').attr('x', -10).attr('y', cy).attr('dy', '0.35em')
      .attr('text-anchor', 'end').text(r[opt.name]);
    opt.mark(row, r, x, cy);
    row.append('text').attr('class', 'm1-val').attr('x', iw + 8).attr('y', cy).attr('dy', '0.35em')
      .text(M.fmt(r[opt.value], 's2'));
    row.append('rect').attr('x', -m.l).attr('y', i * band).attr('width', W).attr('height', band).attr('fill', 'transparent')
      .on('pointermove', (ev) => {
        const [px, py] = d3.pointer(ev, el);
        M.tip(el, px, py, r[opt.title || opt.name], opt.tip(r));
      })
      .on('pointerleave', () => M.untip(el));
  });
};

dash.draw('periods', (el) => M.hbars(el, {
  source: 'periods', name: 'short', title: 'period', value: 'sharpe', group: 'group', refs: [],
  label: 'Annual Sharpe ratio of the book at L by period, and on daily ETF closes at two fills',
  rows: (d) => d, ext: (r) => [+r.sharpe],
  mark: (g, r, x, cy) => {
    const v = +r.sharpe;
    g.append('rect').attr('x', Math.min(x(0), x(v))).attr('y', cy - 9).attr('width', Math.abs(x(v) - x(0)))
      .attr('height', 18).attr('rx', 3).style('fill', r.group === 'Monthly panel' ? dash.colors[0] : dash.colors[1]);
  },
  tip: (r) => [[null, 'Sharpe', M.fmt(r.sharpe, 's2')], [null, 'Mean a year', M.fmt(r.mean_year, 'spct2')],
    [null, 'Vol a year', M.fmt(r.vol_year, 'pct2')], [null, 'Months', M.fmt(r.months, 'int')]],
}));

dash.draw('ivl', (el) => M.hbars(el, {
  source: 'intervals', name: 'series', value: 'sharpe', refs: [],
  label: '95 percent bootstrap intervals of the annual Sharpe ratio at L and R costs, with zero and the recorded hurdles',
  rows: (d) => d, ext: (r) => [+r.lo, +r.hi, +r.h_recorded],
  mark: (g, r, x, cy) => {
    g.append('line').attr('x1', x(+r.lo)).attr('x2', x(+r.hi)).attr('y1', cy).attr('y2', cy)
      .attr('stroke-width', 3).style('stroke', dash.colors[0]);
    for (const v of [+r.lo, +r.hi]) {
      g.append('line').attr('x1', x(v)).attr('x2', x(v)).attr('y1', cy - 7).attr('y2', cy + 7)
        .attr('stroke-width', 2).style('stroke', dash.colors[0]);
    }
    g.append('path').attr('d', d3.symbol(d3.symbolDiamond, 70)()).attr('transform', `translate(${x(+r.h_recorded)},${cy})`)
      .style('fill', 'var(--cds-chart-muted)');
    g.append('circle').attr('cx', x(+r.sharpe)).attr('cy', cy).attr('r', 5.5).style('fill', dash.colors[0])
      .style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
  },
  tip: (r) => [[null, 'Sharpe', M.fmt(r.sharpe, 's2')], [null, '95% interval', `${M.fmt(r.lo, 's2')} to ${M.fmt(r.hi, 's2')}`],
    [null, 'Hurdle, recorded only', M.fmt(r.h_recorded, 'f3')]],
}));

dash.draw('variants', (el) => {
  const A1 = (dash.data('variants').data || []).find((r) => r.key === 'A1');
  M.hbars(el, {
    source: 'variants', name: 'variant', value: 'sharpe', group: 'group',
    refs: A1 ? [{ v: +A1.sharpe }] : [],
    label: 'Annual Sharpe ratio of the registered rows and of each secondary variant, net at L unless named',
    rows: (d) => d, ext: (r) => [+r.sharpe],
    mark: (g, r, x, cy) => {
      g.append('line').attr('class', 'm1-stem').attr('x1', x(0)).attr('x2', x(+r.sharpe)).attr('y1', cy).attr('y2', cy);
      g.append('circle').attr('cx', x(+r.sharpe)).attr('cy', cy).attr('r', 5.5)
        .style('fill', r.key === 'A1' ? dash.colors[0] : r.group === 'Registered' ? 'var(--cds-chart-muted)' : dash.colors[1])
        .style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
    },
    tip: (r) => [[null, r.group, ''], [null, 'Sharpe', M.fmt(r.sharpe, 's2')], [null, 'Mean a year', M.fmt(r.mean_year, 'spct2')],
      [null, 'Vol a year', M.fmt(r.vol_year, 'pct2')], [null, 'Months', M.fmt(r.months, 'int')]],
  });
});
