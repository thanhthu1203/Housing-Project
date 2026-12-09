/** Insight charts: feature-vs-price, Ames neighbourhood map and price trend. */
import { showTooltip } from './charts.js';
import { NEIGHBORHOOD_GEO, LANDMARKS } from './geo.js';
const d3 = globalThis.d3;
const usd = d3.format('$,.0f'),
  usdK = (v) => '$' + d3.format(',.0f')(v / 1000) + 'k',
  comma = d3.format(',.0f');
const svgOf = (id, W, H) =>
  d3
    .select('#' + id)
    .attr('viewBox', `0 0 ${W} ${H}`)
    .attr('height', H);
const clear = (id) =>
  d3
    .select('#' + id)
    .selectAll('*')
    .remove();

function axes(svg, x, y, W, H, m, { xFormat, yFormat = usdK, xLabel, yLabel }) {
  svg.selectAll('*').remove();
  svg
    .append('g')
    .attr('class', 'grid')
    .attr('transform', `translate(${m.left},0)`)
    .call(
      d3
        .axisLeft(y)
        .ticks(5)
        .tickSize(-(W - m.left - m.right))
        .tickFormat(() => ''),
    );
  svg
    .append('g')
    .attr('class', 'axis')
    .attr('transform', `translate(0,${H - m.bottom})`)
    .call(d3.axisBottom(x).tickFormat(xFormat));
  svg
    .append('g')
    .attr('class', 'axis')
    .attr('transform', `translate(${m.left},0)`)
    .call(d3.axisLeft(y).ticks(5).tickFormat(yFormat));
  svg
    .append('text')
    .attr('class', 'chart-label')
    .attr('x', W - m.right)
    .attr('y', H - 6)
    .attr('text-anchor', 'end')
    .text(xLabel);
  svg
    .append('text')
    .attr('class', 'chart-label')
    .attr('x', m.left)
    .attr('y', 14)
    .text(yLabel);
}

/** Price distribution per level: IQR bar, median tick, mean line, step % labels. */
export function renderLevelChart(levels, label) {
  if (!levels.length) return clear('level-chart');
  const W = 980,
    H = 380,
    m = { left: 78, right: 24, top: 36, bottom: 60 };
  const svg = svgOf('level-chart', W, H);
  const x = d3
    .scaleBand()
    .domain(levels.map((l) => l.level))
    .range([m.left, W - m.right])
    .padding(0.28);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(levels, (l) => Math.max(l.q3, l.mean)) * 1.18])
    .nice()
    .range([H - m.bottom, m.top]);
  axes(svg, x, y, W, H, m, {
    xFormat: d3.format('d'),
    xLabel: label,
    yLabel: 'Sale price · USD (bar = middle 50%, tick = median, dot = mean)',
  });
  const g = svg.append('g');
  const cell = g
    .selectAll('.lv')
    .data(levels)
    .join('g')
    .attr('class', 'lv')
    .attr('tabindex', 0)
    .attr('role', 'img')
    .attr(
      'aria-label',
      (l) =>
        `${label} ${l.level}: mean ${usd(l.mean)}, median ${usd(l.median)}, ${l.n} houses${l.reliable ? '' : ', small sample'}.`,
    )
    .on('pointerenter focus', (e, l) =>
      showTooltip(
        [
          `${label}: ${l.level}`,
          `Mean ${usd(l.mean)} · median ${usd(l.median)}`,
          `${comma(l.n)} houses${l.reliable ? '' : ' · small sample, interpret with care'}`,
          l.stepPct == null
            ? 'No earlier level to compare'
            : `${l.stepPct >= 0 ? '+' : ''}${l.stepPct.toFixed(1)}% vs previous level`,
        ],
        e,
      ),
    )
    .on('pointerleave blur', () => showTooltip(null));
  cell
    .append('rect')
    .attr('class', (l) => 'lv-bar' + (l.reliable ? '' : ' weak'))
    .attr('x', (l) => x(l.level))
    .attr('width', x.bandwidth())
    .attr('y', (l) => y(l.q3))
    .attr('height', (l) => Math.max(2, y(l.q1) - y(l.q3)))
    .attr('rx', 3);
  cell
    .append('line')
    .attr('class', 'lv-median')
    .attr('x1', (l) => x(l.level))
    .attr('x2', (l) => x(l.level) + x.bandwidth())
    .attr('y1', (l) => y(l.median))
    .attr('y2', (l) => y(l.median));
  const cx = (l) => x(l.level) + x.bandwidth() / 2;
  g.append('path')
    .attr('class', 'lv-line')
    .attr('fill', 'none')
    .attr(
      'd',
      d3
        .line()
        .x(cx)
        .y((l) => y(l.mean))(levels.filter((l) => l.reliable)),
    );
  cell
    .append('circle')
    .attr('class', (l) => 'lv-dot' + (l.reliable ? '' : ' weak'))
    .attr('cx', cx)
    .attr('cy', (l) => y(l.mean))
    .attr('r', 4.5);
  cell
    .append('text')
    .attr('class', 'bar-label')
    .attr('text-anchor', 'middle')
    .attr('x', cx)
    .attr('y', (l) => y(l.q3) - 18)
    .text((l) =>
      l.stepPct == null ? '' : `${l.stepPct >= 0 ? '+' : ''}${l.stepPct.toFixed(0)}%`,
    )
    .attr('font-weight', 650)
    .attr('fill', '#176f71');
  cell
    .append('text')
    .attr('class', 'bar-label')
    .attr('text-anchor', 'middle')
    .attr('x', cx)
    .attr('y', H - m.bottom + 34)
    .attr('font-size', 10)
    .text((l) => `n=${comma(l.n)}`);
}

/** Schematic Ames map: bubbles per neighbourhood or one dot per house around its centre. */
export function renderAmesMap(profile, rows, mode, callbacks) {
  if (!profile.length) return clear('ames-map');
  const W = 980,
    H = 560,
    m = 46;
  const svg = svgOf('ames-map', W, H);
  svg.selectAll('*').remove();
  const geo = Object.entries(NEIGHBORHOOD_GEO);
  const lons = geo.map(([, v]) => v.lon),
    lats = geo.map(([, v]) => v.lat);
  const lat0 = d3.mean(lats),
    k = Math.cos((lat0 * Math.PI) / 180); // equal-distance lon/lat
  const x = d3
    .scaleLinear()
    .domain(d3.extent(lons))
    .range([m + 30, W - m - 30]);
  const scale = (x.range()[1] - x.range()[0]) / (d3.extent(lons)[1] - d3.extent(lons)[0]);
  const spanY = ((d3.extent(lats)[1] - d3.extent(lats)[0]) * scale) / k;
  const y = d3
    .scaleLinear()
    .domain(d3.extent(lats))
    .range([
      H - m - Math.max(0, (H - 2 * m - spanY) / 2),
      m + Math.max(0, (H - 2 * m - spanY) / 2),
    ]);
  const color = d3
    .scaleSequential(d3.interpolateYlGnBu)
    .domain(d3.extent(profile, (p) => p.median));
  const pos = (code) => [x(NEIGHBORHOOD_GEO[code].lon), y(NEIGHBORHOOD_GEO[code].lat)];
  svg
    .append('rect')
    .attr('class', 'map-bg')
    .attr('width', W)
    .attr('height', H)
    .attr('rx', 8);
  for (const mark of LANDMARKS) {
    const [px, py] = [x(mark.lon), y(mark.lat)];
    if (mark.kind === 'campus')
      svg
        .append('ellipse')
        .attr('class', 'map-campus')
        .attr('cx', px)
        .attr('cy', py)
        .attr('rx', 62)
        .attr('ry', 28);
    else
      svg
        .append('rect')
        .attr('class', 'map-point')
        .attr('x', px - 4)
        .attr('y', py - 4)
        .attr('width', 8)
        .attr('height', 8)
        .attr('transform', `rotate(45 ${px} ${py})`);
    svg
      .append('text')
      .attr('class', 'map-landmark')
      .attr('x', px)
      .attr('y', py + (mark.kind === 'campus' ? 4 : 20))
      .attr('text-anchor', 'middle')
      .text(mark.label);
  }
  const byCode = new Map(profile.map((p) => [p.name, p]));
  const fullN = d3.max(profile, (p) => p.n);
  const radius = d3.scaleSqrt().domain([0, fullN]).range([4, 36]);
  const tip = (p, code) => [
    `${NEIGHBORHOOD_GEO[code].label} (${code})`,
    `Median ${usd(p.median)} · mean ${usd(p.mean)}`,
    `${comma(p.n)} sales · ${p.share.toFixed(1)}% of the current selection`,
    `Average quality ${p.quality.toFixed(1)}/10`,
    'Click to filter to this neighbourhood',
  ];
  const act = (code) => callbacks.neighborhood(code);
  const key = (e, code) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      act(code);
    }
  };
  if (mode === 'houses') {
    const houseScale = d3
      .scaleLinear()
      .domain(d3.extent(rows, (r) => r.SalePrice))
      .range([0.1, 1]);
    const dots = [];
    for (const p of profile) {
      const [cx, cy] = pos(p.name);
      rows
        .filter((r) => r.Neighborhood === p.name)
        .sort((a, b) => a.SalePrice - b.SalePrice)
        .forEach((r, i) => {
          const a = i * 2.39996,
            d = 2.9 * Math.sqrt(i + 0.5); // phyllotaxis: even packing
          dots.push({ r, px: cx + d * Math.cos(a), py: cy + d * Math.sin(a) });
        });
    }
    svg
      .append('g')
      .selectAll('circle')
      .data(dots)
      .join('circle')
      .attr('class', 'map-house')
      .attr('cx', (d) => d.px)
      .attr('cy', (d) => d.py)
      .attr('r', 1.9)
      .attr('fill', (d) => d3.interpolateYlGnBu(houseScale(d.r.SalePrice)))
      .on('pointerenter', (e, d) =>
        showTooltip(
          [
            `House ${d.r.id} · ${d.r.Neighborhood}`,
            `${usd(d.r.SalePrice)} · ${d.r.BedroomAbvGr} bedrooms`,
            `Dot position inside a neighbourhood is arranged by price, not real location`,
          ],
          e,
        ),
      )
      .on('pointerleave', () => showTooltip(null))
      .on('click', (e, d) => callbacks.house(d.r.id));
  } else {
    svg
      .append('g')
      .selectAll('g')
      .data(profile)
      .join('g')
      .attr('class', 'map-bubble')
      .attr('tabindex', 0)
      .attr('role', 'button')
      .attr(
        'aria-label',
        (p) =>
          `${NEIGHBORHOOD_GEO[p.name].label}: median ${usd(p.median)}, ${p.n} sales. Filter this neighbourhood.`,
      )
      .attr('transform', (p) => `translate(${pos(p.name)})`)
      .on('click', (e, p) => act(p.name))
      .on('keydown', (e, p) => key(e, p.name))
      .on('pointerenter focus', (e, p) => showTooltip(tip(p, p.name), e))
      .on('pointerleave blur', () => showTooltip(null))
      .call((s) => {
        s.append('circle')
          .attr('r', (p) => radius(p.n))
          .attr('fill', (p) => color(p.median));
        s.filter((p) => radius(p.n) > 13)
          .append('text')
          .attr(
            'class',
            (p) => 'map-code' + (d3.hsl(color(p.median)).l > 0.72 ? ' dark' : ''),
          )
          .attr('text-anchor', 'middle')
          .attr('y', 4)
          .text((p) => p.name);
      });
    svg
      .append('g')
      .selectAll('text')
      .data(profile.filter((p) => radius(p.n) <= 13))
      .join('text')
      .attr('class', 'map-code outside')
      .attr('x', (p) => pos(p.name)[0] + radius(p.n) + 3)
      .attr('y', (p) => pos(p.name)[1] + 3)
      .text((p) => p.name);
  }
  // Legend: colour = median price, north arrow, schematic notice.
  const lg = svg.append('g').attr('transform', `translate(${W - 230},${H - 52})`);
  const id = 'map-grad';
  const grad = svg.append('defs').append('linearGradient').attr('id', id);
  d3.range(0, 1.01, 0.25).forEach((t) =>
    grad.append('stop').attr('offset', t).attr('stop-color', d3.interpolateYlGnBu(t)),
  );
  lg.append('rect').attr('width', 190).attr('height', 9).attr('fill', `url(#${id})`);
  const [lo, hi] =
    mode === 'houses'
      ? d3.extent(rows, (r) => r.SalePrice)
      : d3.extent(profile, (p) => p.median);
  lg.append('text').attr('class', 'bar-label').attr('y', 24).text(usdK(lo));
  lg.append('text')
    .attr('class', 'bar-label')
    .attr('y', 24)
    .attr('x', 190)
    .attr('text-anchor', 'end')
    .text(usdK(hi));
  lg.append('text')
    .attr('class', 'bar-label')
    .attr('y', -6)
    .text(mode === 'houses' ? 'Colour = house price' : 'Colour = median price');
  svg
    .append('text')
    .attr('class', 'map-note')
    .attr('x', 16)
    .attr('y', H - 14)
    .text('Schematic: approximate positions, not surveyed. N ↑');
}

/** Mix-adjusted price level with extrapolated trend and 80% / 95% bands. */
export function renderTrend(trend, yearly) {
  if (!trend || !trend.projection.length) return clear('trend-chart');
  const W = 980,
    H = 400,
    m = { left: 78, right: 40, top: 40, bottom: 56 };
  const svg = svgOf('trend-chart', W, H);
  const P = trend.projection;
  const raw = yearly.filter((r) => r.n > 0);
  const x = d3
    .scaleLinear()
    .domain([P[0].year - 0.3, P[P.length - 1].year + 0.3])
    .range([m.left, W - m.right]);
  const y = d3
    .scaleLinear()
    .domain([
      d3.min([...P.map((p) => p.lo95), ...raw.map((r) => r.mean)]) * 0.93,
      d3.max([...P.map((p) => p.hi95), ...raw.map((r) => r.mean)]) * 1.07,
    ])
    .nice()
    .range([H - m.bottom, m.top]);
  axes(svg, x, y, W, H, m, {
    xFormat: d3.format('d'),
    xLabel: 'Year',
    yLabel: 'Average price · USD, historical dollars',
  });
  svg.select('.axis').call(
    d3
      .axisBottom(x)
      .tickValues(P.map((p) => p.year))
      .tickFormat(d3.format('d')),
  );
  const last = P.find((p) => p.future).year - 1,
    fut = P.filter((p) => p.year >= last);
  svg
    .append('rect')
    .attr('class', 'trend-future')
    .attr('x', x(last + 0.5))
    .attr('y', m.top)
    .attr('width', W - m.right - x(last + 0.5))
    .attr('height', H - m.top - m.bottom);
  svg
    .append('text')
    .attr('class', 'bar-label')
    .attr('x', x(last + 0.5) + 8)
    .attr('y', m.top + 14)
    .text('Extrapolated, not observed');
  const area = (lo, hi) =>
    d3
      .area()
      .x((p) => x(p.year))
      .y0((p) => y(p[lo]))
      .y1((p) => y(p[hi]))(fut);
  svg.append('path').attr('class', 'band95').attr('d', area('lo95', 'hi95'));
  svg.append('path').attr('class', 'band80').attr('d', area('lo80', 'hi80'));
  svg
    .append('path')
    .attr('class', 'trend-fit')
    .attr('fill', 'none')
    .attr(
      'd',
      d3
        .line()
        .x((p) => x(p.year))
        .y((p) => y(p.level))(P),
    );
  svg
    .append('path')
    .attr('class', 'yearly-line')
    .attr('fill', 'none')
    .attr('stroke', '#a7472c')
    .attr('stroke-width', 2)
    .attr(
      'd',
      d3
        .line()
        .defined((r) => r.n > 0)
        .x((r) => x(r.year))
        .y((r) => y(r.mean))(yearly),
    );
  svg
    .append('g')
    .selectAll('circle')
    .data(raw)
    .join('circle')
    .attr('cx', (r) => x(r.year))
    .attr('cy', (r) => y(r.mean))
    .attr('r', 5)
    .attr('fill', '#a7472c')
    .attr('stroke', '#fff')
    .attr('stroke-width', 1.5)
    .attr('tabindex', 0)
    .attr('role', 'img')
    .attr('aria-label', (r) => `${r.year} observed mean ${usd(r.mean)}`)
    .on('pointerenter focus', (e, r) =>
      showTooltip(
        [`${r.year} observed`, `Raw mean ${usd(r.mean)} · ${comma(r.n)} sales`],
        e,
      ),
    )
    .on('pointerleave blur', () => showTooltip(null));
  svg
    .append('g')
    .selectAll('circle')
    .data(P)
    .join('circle')
    .attr('class', (p) => 'trend-dot' + (p.future ? ' future' : ''))
    .attr('cx', (p) => x(p.year))
    .attr('cy', (p) => y(p.level))
    .attr('r', 4)
    .attr('tabindex', 0)
    .attr('role', 'img')
    .attr(
      'aria-label',
      (p) =>
        `${p.year} trend ${usd(p.level)}, 95% range ${usd(p.lo95)} to ${usd(p.hi95)}`,
    )
    .on('pointerenter focus', (e, p) =>
      showTooltip(
        [
          `${p.year}${p.future ? ' · extrapolated' : ' · trend line'}`,
          `Trend level ${usd(p.level)}`,
          `80% band ${usd(p.lo80)}–${usd(p.hi80)}`,
          `95% band ${usd(p.lo95)}–${usd(p.hi95)}`,
        ],
        e,
      ),
    )
    .on('pointerleave blur', () => showTooltip(null));
  const lg = svg.append('g').attr('transform', `translate(${m.left + 10},${m.top - 6})`);
  [
    ['#a7472c', 'Observed yearly mean (mix varies)'],
    ['#176f71', 'Mix-adjusted trend + extrapolation'],
  ].forEach(([c, t], i) => {
    lg.append('circle')
      .attr('cx', 4 + i * 250)
      .attr('cy', 0)
      .attr('r', 4)
      .attr('fill', c);
    lg.append('text')
      .attr('class', 'bar-label')
      .attr('x', 14 + i * 250)
      .attr('y', 3)
      .text(t);
  });
}
