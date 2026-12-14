// xa-2 results page: shared helpers, two calcs, and the drawings (v, tbl, forest, devtest, decomp, books, newscov).
// Each script runs in its own scope; the helpers are shared on window.XA2.
const X = (window.XA2 = {});

// ---- formats: the codes build_page.py checks ----
const F = {
  int: d3.format(','), f0: d3.format('.0f'), f1: d3.format('.1f'), f2: d3.format('.2f'), f3: d3.format('.3f'),
  f4: d3.format('.4f'), s1: d3.format('+.1f'), s2: d3.format('+.2f'), r3: d3.format('.3~r'), sr3: d3.format('+.3~r'),
  pct0: d3.format('.0%'), pct1: d3.format('.1%'), pct2: d3.format('.2%'), g: d3.format('~g'),
};
X.fmt = (v, code) => {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'boolean') return v ? 'yes' : 'no';
  if (!code || code === 'text') return String(v);
  const n = Number(v);
  if (!Number.isFinite(n) || !F[code]) return String(v);
  return F[code](n);
};

// ---- rows, status, colours ----
X.pick = (rows, el) => {
  const r = el.getAttribute('data-row');
  if (r !== null) return rows[+r];
  const w = el.getAttribute('data-where');
  if (!w) return undefined;
  const conds = w.split('&').map((kv) => kv.split('=').map(decodeURIComponent));
  const hit = rows.filter((row) => conds.every(([k, v]) => String(row[k]) === v));
  return hit.length === 1 ? hit[0] : undefined;
};
X.state = (ids) => {
  let st = 'ok';
  for (const id of ids) {
    const s = dash.data(id).status;
    if (s === 'error' || s === 'missing') return 'error';
    if (s !== 'ok' && st === 'ok') st = s;
  }
  return st;
};
X.settle = (el, st) => {
  if (st !== 'loading') el.classList.remove('dash-skeleton');
};
X.fail = (el, what) => {
  el.replaceChildren();
  const p = document.createElement('p');
  p.className = 'xa-err';
  p.textContent = what + ' could not be loaded.';
  el.appendChild(p);
};
X.col = (k) =>
  k === 'stop' ? 'var(--cds-chart-status-critical)' : k === 'muted' ? 'var(--cds-chart-muted)' : dash.colors[+k];
X.ordered = (rows, order, key) => {
  const ix = new Map(order.map((c, i) => [c, i]));
  const at = (r) => (ix.has(r[key]) ? ix.get(r[key]) : 999);
  return rows.slice().sort((a, b) => at(a) - at(b));
};

// ---- drawing helpers ----
X.textW = (svg, s, cls) => {
  const t = svg.append('text').attr('class', cls).text(s);
  const w = t.node().getComputedTextLength();
  t.remove();
  return w || String(s).length * 7;
};
X.svg = (el, W, H, label) => {
  el.replaceChildren();
  el.style.minHeight = H + 'px';
  // the viewBox lets a drawing narrower than its floor width shrink to fit a very small screen
  return d3.select(el).append('svg').attr('width', W).attr('height', H).attr('viewBox', `0 0 ${W} ${H}`)
    .style('max-width', '100%').style('height', 'auto').attr('role', 'img').attr('aria-label', label);
};
X.tip = (el, ev, title, lines) => {
  let t = el.querySelector(':scope > .xa-tip');
  if (!t) {
    t = document.createElement('div');
    t.className = 'xa-tip';
    el.appendChild(t);
  }
  t.replaceChildren();
  const h = document.createElement('div');
  h.className = 'xa-tip-h';
  h.textContent = title;
  t.appendChild(h);
  for (const [k, v] of lines) {
    const d = document.createElement('div');
    const s = document.createElement('span');
    s.className = 'xa-tip-m';
    s.textContent = k + ' ';
    d.appendChild(s);
    d.appendChild(document.createTextNode(v));
    t.appendChild(d);
  }
  t.hidden = false;
  const b = el.getBoundingClientRect();
  let px = ev.clientX - b.left + 14;
  let py = ev.clientY - b.top + 14;
  if (px + t.offsetWidth > b.width) px = Math.max(0, ev.clientX - b.left - t.offsetWidth - 14);
  if (py + t.offsetHeight > b.height) py = Math.max(0, ev.clientY - b.top - t.offsetHeight - 14);
  t.style.left = px + 'px';
  t.style.top = py + 'px';
};
X.hide = (el) => {
  const t = el.querySelector(':scope > .xa-tip');
  if (t) t.hidden = true;
};
X.hit = (sel, el, title, lines) =>
  sel
    .attr('fill', 'transparent')
    .style('cursor', 'default')
    .on('pointerenter pointermove pointerdown', (ev) => X.tip(el, ev, title, lines))
    .on('pointerleave', (ev) => {
      if (ev.pointerType !== 'touch') X.hide(el);
    });
X.axis = (svg, x, y0, ticks, fmt) =>
  svg.append('g').attr('class', 'xa-axis').attr('transform', `translate(0,${y0})`)
    .call(d3.axisBottom(x).tickValues(ticks).tickFormat(fmt).tickSizeOuter(0));
X.grid = (svg, x, ticks, y0, y1) =>
  svg.append('g').attr('class', 'xa-grid').selectAll('line').data(ticks).join('line')
    .attr('x1', (d) => x(d)).attr('x2', (d) => x(d)).attr('y1', y0).attr('y2', y1);
X.vline = (svg, xv, y0, y1, dashed) =>
  svg.append('line').attr('x1', xv).attr('x2', xv).attr('y1', y0).attr('y2', y1)
    .style('stroke', 'var(--cds-chart-reference)').attr('stroke-width', dashed ? 1.5 : 1)
    .attr('stroke-dasharray', dashed ? '4 3' : null);
X.nTicks = (px) => Math.max(3, Math.min(8, Math.floor(px / 60)));
// a bar from x0 to x1 (either order) whose far end has 4px rounded corners
X.bar = (x0, x1, y, h) => {
  const r = Math.min(4, Math.abs(x1 - x0), h / 2);
  if (x1 >= x0) {
    return `M${x0},${y}H${x1 - r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 - r},${y + h}H${x0}Z`;
  }
  return `M${x0},${y}H${x1 + r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 + r},${y + h}H${x0}Z`;
};
X.vbar = (x, w, y0, y1) => {
  const r = Math.min(4, w / 2, Math.abs(y0 - y1));
  if (y1 >= y0) return '';
  return `M${x},${y0}V${y1 + r}Q${x},${y1} ${x + r},${y1}H${x + w - r}Q${x + w},${y1} ${x + w},${y1 + r}V${y0}Z`;
};

// ---- legend swatches (style only) ----
document.querySelectorAll('.xa [data-sw]').forEach((el) => {
  el.style.background = X.col(el.getAttribute('data-sw'));
});
document.querySelectorAll('.xa [data-sw-ring]').forEach((el) => {
  el.style.borderColor = X.col(el.getAttribute('data-sw-ring'));
});

// ---- printing: open the closed tables and definitions, then close them again ----
const opened = [];
window.addEventListener('beforeprint', () => {
  document.querySelectorAll('.xa details').forEach((d) => {
    if (!d.open) {
      d.open = true;
      opened.push(d);
    }
  });
});
window.addEventListener('afterprint', () => {
  while (opened.length) opened.pop().open = false;
});

// ---- calcs ----
dash.calc('bookx', {
  inputs: ['books'],
  title: 'Ranges over the 24 books',
  description: 'Count of books; smallest and largest rank IC t; the range of the 1 h nets and the best 4 h net at 7 bp per side; the largest t of a 24 h book.',
  fn: (books) => {
    if (!books.length) return [];
    const at = (h) => books.filter((b) => +b.horizon_h === h);
    const pick = (rows, f) => rows.map((b) => +b[f]);
    return [{
      n_books: books.length,
      ic_t_min: Math.min(...pick(books, 'rank_ic_t')),
      ic_t_max: Math.max(...pick(books, 'rank_ic_t')),
      net1_min: Math.min(...pick(at(1), 'net7_bp')),
      net1_max: Math.max(...pick(at(1), 'net7_bp')),
      net4_max: Math.max(...pick(at(4), 'net7_bp')),
      t24_max: Math.max(...pick(at(24), 'net7_t')),
    }];
  },
});
dash.calc('retci', {
  inputs: ['cells'],
  title: 'Return intervals in basis points',
  description: "The 95% interval of the P-ret and N-ret statistics, from a fraction to basis points (× 10,000).",
  fn: (cells) =>
    cells.filter((c) => /^(P|N)-ret-/.test(c.cell))
      .map((c) => ({ cell: c.cell, lo_bp: +c.ci95_lo * 1e4, hi_bp: +c.ci95_hi * 1e4 })),
});

// ---- values in sentences and tiles ----
dash.draw('v', (el) => {
  const d = dash.data(el.getAttribute('data-source'));
  if (d.status !== 'ok') {
    el.textContent = '—';
    if (d.status !== 'loading') el.classList.remove('dash-skeleton');
    return;
  }
  el.classList.remove('dash-skeleton');
  const row = X.pick(Array.isArray(d.data) ? d.data : [], el);
  el.textContent = row ? X.fmt(row[el.getAttribute('data-field')], el.getAttribute('data-fmt')) : '—';
});

// ---- tables: rows from the table's source, columns from its headers ----
dash.draw('tbl', (tb) => {
  const table = tb.closest('table');
  const d = dash.data(table.getAttribute('data-source'));
  const ths = Array.from(table.querySelectorAll('thead th'));
  tb.replaceChildren();
  if (d.status !== 'ok') {
    if (d.status === 'error' || d.status === 'missing') {
      const td = tb.insertRow().insertCell();
      td.colSpan = ths.length;
      td.className = 'xa-err';
      td.textContent = 'This table could not be loaded.';
    }
    return;
  }
  for (const row of d.data) {
    const tr = tb.insertRow();
    for (const th of ths) {
      const td = tr.insertCell();
      td.textContent = X.fmt(row[th.getAttribute('data-field')], th.getAttribute('data-fmt'));
      if (th.classList.contains('num')) td.className = 'num';
    }
  }
});

// ---- the fifteen cells ----
const ORDER = ['P-vol-1', 'P-vol-4', 'P-vol-24', 'P-ret-4', 'P-ret-24', 'B-vol-1', 'B-vol-4', 'B-vol-24',
  'B-ret-4', 'B-ret-24', 'N-vol-1', 'N-vol-4', 'N-vol-24', 'N-ret-4', 'N-ret-24'];
const RULE = {
  'stop': ['stop', 'stop'],
  'propose a powered read on new data': ['0', 'propose'],
  'measurement only': ['muted', 'measure'],
};
// rows grouped by question, with a heading line above each group
X.layout = (rows, heads, top, rowH, headH) => {
  let y = top;
  let last = null;
  const pos = [];
  const hs = [];
  rows.forEach((r) => {
    const g = r.cell[0];
    if (g !== last) {
      if (last !== null) y += 6;
      hs.push({ text: heads[g] || g, y: y + headH - 6 });
      y += headH;
      last = g;
    }
    pos.push({ r, y: y + rowH / 2 });
    y += rowH;
  });
  return { pos, hs, bottom: y };
};

dash.draw('forest', (el) => {
  const st = X.state(['cells', 'summary']);
  if (st !== 'ok') {
    if (st === 'error') X.fail(el, 'This chart');
    X.settle(el, st);
    return;
  }
  el.classList.remove('dash-skeleton');
  const rows = X.ordered(dash.data('cells').data, ORDER, 'cell');
  const barZ = +dash.data('summary').data[0].bar_z;
  const L = X.layout(rows, { P: 'P · D-P against its benchmark', B: 'B · the market-state buckets', N: 'N · news added to D-P' }, 24, 22, 22);
  const H = L.bottom + 40;
  const W = Math.max(260, el.clientWidth);
  const tmax = d3.max(rows, (r) => +r.t);
  const svg = X.svg(el, W, H, `t statistic and 95% interval of the ${rows.length} cells. The largest t is ${d3.format('.2f')(tmax)}; the bar is z ${d3.format('.2f')(barZ)}.`);
  const lw = d3.max(rows, (r) => X.textW(svg, r.cell, 'xa-lab'));
  const rw = d3.max(Object.values(RULE), (v) => X.textW(svg, v[1], 'xa-lab-m'));
  const m = { l: lw + 14, r: rw + 16 };
  const lo = Math.min(-4, d3.min(rows, (r) => +r.t_lo));
  const hi = Math.max(barZ + 0.5, d3.max(rows, (r) => +r.t_hi));
  const x = d3.scaleLinear().domain([lo, hi]).nice().range([m.l, W - m.r]);
  const ticks = x.ticks(X.nTicks(W - m.l - m.r));
  X.grid(svg, x, ticks, 14, H - 40);
  X.axis(svg, x, H - 40, ticks, d3.format('~g'));
  svg.append('text').attr('class', 'xa-lab-m').attr('x', W - m.r).attr('y', H - 4).attr('text-anchor', 'end').text('t statistic');
  X.vline(svg, x(0), 14, H - 40, false);
  X.vline(svg, x(barZ), 14, H - 40, true);
  svg.append('text').attr('class', 'xa-lab-m').attr('x', Math.min(x(barZ), W - m.r - 4)).attr('y', 10)
    .attr('text-anchor', 'middle').text(`bar z ${d3.format('.2f')(barZ)}`);
  L.hs.forEach((h) => svg.append('text').attr('class', 'xa-lab-m').attr('x', 0).attr('y', h.y).text(h.text));
  L.pos.forEach(({ r, y }) => {
    const [ck, short] = RULE[r.rule] || ['muted', String(r.rule)];
    const c = X.col(ck);
    svg.append('text').attr('class', 'xa-lab').attr('x', m.l - 12).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').text(r.cell);
    svg.append('line').attr('x1', x(+r.t_lo)).attr('x2', x(+r.t_hi)).attr('y1', y).attr('y2', y)
      .style('stroke', c).attr('stroke-width', 2).attr('stroke-linecap', 'round');
    svg.append('circle').attr('cx', x(+r.t)).attr('cy', y).attr('r', 4.5).style('fill', c)
      .style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
    svg.append('text').attr('class', 'xa-lab-m').attr('x', W - m.r + 12).attr('y', y).attr('dy', '0.32em').text(short);
    X.hit(svg.append('rect').attr('x', 0).attr('y', y - 11).attr('width', W).attr('height', 22), el, r.cell, [
      ['', String(r.comparison)],
      ['t', `${X.fmt(r.t, 'f2')} (95%: ${X.fmt(r.t_lo, 'f2')} to ${X.fmt(r.t_hi, 'f2')})`],
      ['p, one-sided', X.fmt(r.p_one_sided, 'r3')],
      ['Holm p', X.fmt(r.holm_p, 'r3')],
      ['Power in the lock', X.fmt(r.power_in_lock, 'f3')],
      ['Rule', String(r.rule)],
    ]);
  });
});

// ---- development against test, volatility cells ----
dash.draw('devtest', (el) => {
  const st = X.state(['cells']);
  if (st !== 'ok') {
    if (st === 'error') X.fail(el, 'This chart');
    X.settle(el, st);
    return;
  }
  el.classList.remove('dash-skeleton');
  const rows = X.ordered(dash.data('cells').data.filter((c) => c.target === 'volatility'), ORDER, 'cell');
  const L = X.layout(rows, { P: 'P · D-P against V0', B: 'B · buckets against V0', N: 'N · D-PN against D-P' }, 8, 22, 22);
  const H = L.bottom + 40;
  const W = Math.max(260, el.clientWidth);
  const svg = X.svg(el, W, H, `QLIKE ratio of the ${rows.length} volatility cells in development and in the test; below 1 beats the benchmark.`);
  const lw = d3.max(rows, (r) => X.textW(svg, r.cell, 'xa-lab'));
  const m = { l: lw + 14, r: 16 };
  const vals = rows.flatMap((r) => [+r.value, +r.value_dev]).concat([1]);
  const x = d3.scaleLinear().domain(d3.extent(vals)).nice().range([m.l, W - m.r]);
  const ticks = x.ticks(X.nTicks(W - m.l - m.r));
  X.grid(svg, x, ticks, 6, H - 40);
  X.axis(svg, x, H - 40, ticks, d3.format('~g'));
  svg.append('text').attr('class', 'xa-lab-m').attr('x', W - m.r).attr('y', H - 4).attr('text-anchor', 'end').text('QLIKE ratio (below 1: better)');
  X.vline(svg, x(1), 6, H - 40, true);
  L.hs.forEach((h) => svg.append('text').attr('class', 'xa-lab-m').attr('x', 0).attr('y', h.y).text(h.text));
  L.pos.forEach(({ r, y }) => {
    svg.append('text').attr('class', 'xa-lab').attr('x', m.l - 12).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').text(r.cell);
    svg.append('line').attr('x1', x(+r.value_dev)).attr('x2', x(+r.value)).attr('y1', y).attr('y2', y)
      .style('stroke', 'var(--cds-chart-muted)').attr('stroke-width', 2);
    [['value_dev', 1], ['value', 0]].forEach(([f, k]) => {
      svg.append('circle').attr('cx', x(+r[f])).attr('cy', y).attr('r', 4.5).style('fill', X.col(k))
        .style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
    });
    X.hit(svg.append('rect').attr('x', 0).attr('y', y - 11).attr('width', W).attr('height', 22), el, r.cell, [
      ['', String(r.comparison)],
      ['Development', X.fmt(r.value_dev, 'f4')],
      ['Test', X.fmt(r.value, 'f4')],
      ['Rule', String(r.rule)],
    ]);
  });
});

// ---- P-vol-1 by bucket ----
dash.draw('decomp', (el) => {
  const st = X.state(['decomp']);
  if (st !== 'ok') {
    if (st === 'error') X.fail(el, 'This chart');
    X.settle(el, st);
    return;
  }
  el.classList.remove('dash-skeleton');
  const rows = dash.data('decomp').data;
  const series = [['share_of_hours', 1, 'Share of the hours'], ['share_of_statistic', 0, "Share of P-vol-1's statistic"]];
  const bh = 9;
  const gh = series.length * bh + 2 + 12;
  const top = 6;
  const H = top + rows.length * gh + 30;
  const W = Math.max(260, el.clientWidth);
  const svg = X.svg(el, W, H, 'Share of the hours and share of the P-vol-1 statistic in each market-state bucket.');
  const lw = d3.max(rows, (r) => X.textW(svg, r.bucket, 'xa-lab'));
  const m = { l: lw + 14, r: 44 };
  const vals = rows.flatMap((r) => series.map((s) => +r[s[0]])).concat([0, 1]);
  const x = d3.scaleLinear().domain(d3.extent(vals)).range([m.l, W - m.r]);
  const ticks = x.ticks(X.nTicks(W - m.l - m.r));
  X.grid(svg, x, ticks, top, H - 30);
  X.axis(svg, x, H - 30, ticks, d3.format('.0%'));
  rows.forEach((r, i) => {
    const y0 = top + i * gh + 6;
    svg.append('text').attr('class', 'xa-lab').attr('x', m.l - 12).attr('y', y0 + bh + 1).attr('dy', '0.32em').attr('text-anchor', 'end').text(r.bucket);
    series.forEach(([f, k, name], j) => {
      const y = y0 + j * (bh + 2);
      svg.append('path').attr('d', X.bar(x(0), x(+r[f]), y, bh)).style('fill', X.col(k));
      if (i === rows.length - 1) {
        svg.append('text').attr('class', 'xa-lab').attr('x', x(+r[f]) + 6).attr('y', y + bh / 2).attr('dy', '0.32em').text(X.fmt(r[f], 'pct0'));
      }
    });
    X.hit(svg.append('rect').attr('x', 0).attr('y', y0 - 4).attr('width', W).attr('height', gh - 4), el, r.bucket, [
      ['Hours', X.fmt(r.hours, 'int')],
      ['Share of the hours', X.fmt(r.share_of_hours, 'pct1')],
      ['Bucket mean', X.fmt(r.bucket_mean, 'r3')],
      ['Share of the statistic', X.fmt(r.share_of_statistic, 'pct1')],
    ]);
  });
});

// ---- the 24 books, one panel per horizon ----
const MODELS = ['D-P', 'D-PN', 'ridge', 'gbm', 'D-PnoX', 'D-PN-pca', 'D-PN-noCC', 'D-P-2020'];
dash.draw('books', (el) => {
  const st = X.state(['books']);
  if (st !== 'ok') {
    if (st === 'error') X.fail(el, 'This chart');
    X.settle(el, st);
    return;
  }
  el.classList.remove('dash-skeleton');
  const all = dash.data('books').data;
  const hs = Array.from(new Set(all.map((b) => +b.horizon_h))).sort((a, b) => a - b);
  const W = Math.max(260, el.clientWidth);
  const cols = W >= 960 ? hs.length : 1;
  const gap = 24;
  const pw = (W - gap * (cols - 1)) / cols;
  const rowH = 20;
  const nRows = d3.max(hs, (h) => all.filter((b) => +b.horizon_h === h).length);
  const ph = 24 + nRows * rowH + 40;
  const H = Math.ceil(hs.length / cols) * (ph + 16) - 16;
  const svg = X.svg(el, W, H, 'Net per period at 7 bp per side with 95% intervals, and gross, for 8 models at each horizon.');
  const lw = d3.max(all, (b) => X.textW(svg, b.model, 'xa-lab'));
  hs.forEach((h, i) => {
    const rows = X.ordered(all.filter((b) => +b.horizon_h === h), MODELS, 'model');
    const ox = (i % cols) * (pw + gap);
    const oy = Math.floor(i / cols) * (ph + 16);
    const g = svg.append('g').attr('transform', `translate(${ox},${oy})`);
    const m = { l: lw + 14, r: 12 };
    const lo = d3.min(rows, (b) => Math.min(+b.net7_bp - 1.96 * +b.net7_se_bp, +b.gross_bp, 0));
    const hi = d3.max(rows, (b) => Math.max(+b.net7_bp + 1.96 * +b.net7_se_bp, +b.gross_bp, 0));
    const x = d3.scaleLinear().domain([lo, hi]).nice().range([m.l, pw - m.r]);
    const ticks = x.ticks(X.nTicks(pw - m.l - m.r));
    const y0 = 24;
    const y1 = y0 + rows.length * rowH;
    g.append('text').attr('class', 'xa-lab').attr('x', 0).attr('y', 14)
      .text(`${h} h · ${X.fmt(rows[0].periods, 'int')} periods`);
    X.grid(g, x, ticks, y0, y1);
    X.axis(g, x, y1, ticks, d3.format('~g'));
    g.append('text').attr('class', 'xa-lab-m').attr('x', pw - m.r).attr('y', y1 + 36).attr('text-anchor', 'end').text('bp per period');
    X.vline(g, x(0), y0, y1, false);
    rows.forEach((b, j) => {
      const y = y0 + j * rowH + rowH / 2;
      const c = X.col(0);
      g.append('text').attr('class', 'xa-lab').attr('x', m.l - 12).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').text(b.model);
      g.append('line').attr('x1', x(+b.net7_bp - 1.96 * +b.net7_se_bp)).attr('x2', x(+b.net7_bp + 1.96 * +b.net7_se_bp))
        .attr('y1', y).attr('y2', y).style('stroke', c).attr('stroke-width', 2).attr('stroke-linecap', 'round');
      g.append('circle').attr('cx', x(+b.gross_bp)).attr('cy', y).attr('r', 4).style('fill', 'none')
        .style('stroke', X.col(1)).attr('stroke-width', 2);
      g.append('circle').attr('cx', x(+b.net7_bp)).attr('cy', y).attr('r', 4.5).style('fill', c)
        .style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
      X.hit(g.append('rect').attr('x', 0).attr('y', y - rowH / 2).attr('width', pw).attr('height', rowH), el, `${b.model} · ${h} h`, [
        ['Net at 7 bp', `${X.fmt(b.net7_bp, 's2')} bp (SE ${X.fmt(b.net7_se_bp, 'f2')}, t ${X.fmt(b.net7_t, 'f2')})`],
        ['Gross', `${X.fmt(b.gross_bp, 's2')} bp`],
        ['Net at 10 bp', `${X.fmt(b.net10_bp, 's2')} bp`],
        ['Rank IC', `${X.fmt(b.rank_ic, 'f4')} (t ${X.fmt(b.rank_ic_t, 'f2')})`],
        ['Turnover', X.fmt(b.turnover, 'f2')],
        ['Role', String(b.role)],
      ]);
    });
  });
});

// ---- news coverage by month ----
dash.draw('newscov', (el) => {
  const st = X.state(['newscov']);
  if (st !== 'ok') {
    if (st === 'error') X.fail(el, 'This chart');
    X.settle(el, st);
    return;
  }
  el.classList.remove('dash-skeleton');
  const rows = dash.data('newscov').data;
  const series = [['share_union', 0], ['share_nocc', 1]];
  const W = Math.max(260, el.clientWidth);
  const H = 220;
  const svg = X.svg(el, W, H, 'Share of each month’s hours covered by news, with all archives and without CryptoCompare.');
  const m = { l: X.textW(svg, '100%', 'xa-lab-m') + 10, r: 8, t: 8, b: 30 };
  const x = d3.scaleBand().domain(rows.map((r) => r.month)).range([m.l, W - m.r]).paddingInner(0.25).paddingOuter(0.1);
  const xi = d3.scaleBand().domain(series.map((s) => s[0])).range([0, x.bandwidth()]).paddingInner(0.12);
  const y = d3.scaleLinear().domain([0, 1]).range([H - m.b, m.t]);
  svg.append('g').attr('class', 'xa-grid').selectAll('line').data([0, 0.5, 1]).join('line')
    .attr('x1', m.l).attr('x2', W - m.r).attr('y1', (d) => y(d)).attr('y2', (d) => y(d));
  svg.append('g').attr('class', 'xa-axis').attr('transform', `translate(${m.l},0)`)
    .call(d3.axisLeft(y).tickValues([0, 0.5, 1]).tickFormat(d3.format('.0%')).tickSize(0).tickPadding(6))
    .call((g) => g.select('.domain').remove());
  const parse = d3.utcParse('%Y-%m');
  const lab = d3.utcFormat('%b %y');
  const every = Math.max(1, Math.ceil(rows.length / Math.max(2, Math.floor((W - m.l - m.r) / 56))));
  svg.append('g').attr('class', 'xa-axis').attr('transform', `translate(0,${H - m.b})`)
    .call(d3.axisBottom(x).tickValues(rows.map((r) => r.month).filter((_, i) => i % every === 0))
      .tickFormat((d) => { const t = parse(d); return t ? lab(t) : d; }).tickSizeOuter(0));
  rows.forEach((r) => {
    series.forEach(([f, k]) => {
      const v = +r[f];
      if (v > 0) {
        svg.append('path').attr('d', X.vbar(x(r.month) + xi(f), xi.bandwidth(), y(0), y(v))).style('fill', X.col(k));
      }
    });
    X.hit(svg.append('rect').attr('x', x(r.month) - (x.step() - x.bandwidth()) / 2).attr('y', m.t)
      .attr('width', x.step()).attr('height', H - m.t - m.b), el, String(r.month), [
      ['Hours', X.fmt(r.hours, 'int')],
      ['All archives', `${X.fmt(r.covered_union, 'int')} (${X.fmt(r.share_union, 'pct1')})`],
      ['Without CryptoCompare', `${X.fmt(r.covered_nocc, 'int')} (${X.fmt(r.share_nocc, 'pct1')})`],
    ]);
  });
});
