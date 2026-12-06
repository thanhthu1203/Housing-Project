/** D3 rendering. Analytical values are supplied by core.js; no model is fitted here. */
const d3 = globalThis.d3;
const usd = d3.format('$,.0f'),
  comma = d3.format(',.0f');
const motion = () => (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 180);
const select = (id) => d3.select('#' + id);
export function showTooltip(lines, event) {
  const update = select('tooltip-root')
    .selectAll('.tooltip')
    .data(lines ? [{ key: 'tooltip', lines }] : [], (d) => d.key);
  update.exit().remove();
  const enter = update
    .enter()
    .append('div')
    .attr('class', 'tooltip')
    .attr('role', 'status');
  const node = enter.merge(update);
  node.each(function (d) {
    const box = d3.select(this);
    box.selectAll('*').remove();
    d.lines.forEach((text, i) => box.append(i ? 'div' : 'strong').text(text));
  });
  if (event && lines) {
    const rect = event.currentTarget?.getBoundingClientRect(),
      x = event.clientX || rect?.left || 20,
      y = event.clientY || rect?.top || 20;
    node
      .style('left', `${Math.max(8, Math.min(innerWidth - 300, x + 14))}px`)
      .style('top', `${Math.max(8, Math.min(innerHeight - 180, y + 12))}px`);
  }
}

function frame(
  id,
  width,
  height,
  x,
  y,
  {
    left = 76,
    right = 20,
    top = 30,
    bottom = 52,
    xFormat = usd,
    yFormat = usd,
    xLabel = '',
    yLabel = '',
  } = {},
) {
  const svg = select(id).attr('viewBox', `0 0 ${width} ${height}`).attr('height', height);
  const root = svg.selectAll('.plot-root').data([0]).join('g').attr('class', 'plot-root');
  root
    .selectAll('.grid')
    .data([0])
    .join('g')
    .attr('class', 'grid')
    .attr('transform', `translate(${left},0)`)
    .call(
      d3
        .axisLeft(y)
        .ticks(5)
        .tickSize(-(width - left - right))
        .tickFormat(() => ''),
    );
  root
    .selectAll('.x-axis')
    .data([0])
    .join('g')
    .attr('class', 'axis x-axis')
    .attr('transform', `translate(0,${height - bottom})`)
    .call(d3.axisBottom(x).ticks(5).tickFormat(xFormat));
  root
    .selectAll('.y-axis')
    .data([0])
    .join('g')
    .attr('class', 'axis y-axis')
    .attr('transform', `translate(${left},0)`)
    .call(d3.axisLeft(y).ticks(5).tickFormat(yFormat));
  root
    .selectAll('.x-label')
    .data([xLabel])
    .join('text')
    .attr('class', 'chart-label x-label')
    .attr('x', width - right)
    .attr('y', height - 7)
    .attr('text-anchor', 'end')
    .text((d) => d);
  root
    .selectAll('.y-label')
    .data([yLabel])
    .join('text')
    .attr('class', 'chart-label y-label')
    .attr('x', left)
    .attr('y', 15)
    .text((d) => d);
  return { svg, root };
}

export function clearChart(id) {
  select(id).selectAll('*').remove();
  select(id).attr('height', 0);
}

function keyboardPoints(nodes, callback) {
  nodes
    .attr('tabindex', (_, i) => (i === 0 ? 0 : -1))
    .attr('role', 'button')
    .on('keydown', (event, r) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        callback(r.id);
      }
      if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
        event.preventDefault();
        const all = nodes.nodes(),
          i = all.indexOf(event.currentTarget),
          next =
            all[(i + (event.key === 'ArrowRight' ? 1 : all.length - 1)) % all.length];
        nodes.attr('tabindex', -1);
        d3.select(next).attr('tabindex', 0);
        next.focus();
      }
    });
}

/** Observed area/price points and the living-area brush. */
export function renderScatter(rows, state, meta, callbacks) {
  if (!rows.length) {
    clearChart('scatter');
    return;
  }
  const W = 980,
    H = 370,
    m = { left: 78, right: 22, top: 30, bottom: 95 };
  // The x scale stays fixed to the full dataset, so the area brush remains stable.
  const x = d3
    .scaleLinear()
    .domain([0, meta.max_area])
    .nice()
    .range([m.left, W - m.right]);
  const value = (r) => (state.logPrice ? Math.log(r.SalePrice) : r.SalePrice);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(rows, value) * 1.07])
    .nice()
    .range([H - m.bottom, m.top]);
  const colour = d3.scaleSequential(d3.interpolateViridis).domain([1, 10]);
  const { svg, root } = frame('scatter', W, H, x, y, {
    ...m,
    xFormat: comma,
    yFormat: state.logPrice ? d3.format('.1f') : usd,
    xLabel: 'Above-ground living area · sq ft',
    yLabel: state.logPrice
      ? 'Natural log of sale price (USD)'
      : 'Observed sale price · USD',
  });
  // Explicit keyed enter/update/exit: a house keeps its identity across filters.
  const update = root.selectAll('.scatter-point').data(rows, (d) => d.id);
  update.exit().remove();
  const enter = update.enter().append('path').attr('class', 'point scatter-point');
  const nodes = enter
    .merge(update)
    .attr('d', (r) => d3.symbol().type(d3.symbolCircle).size(30)())
    .attr('transform', (r) => `translate(${x(r.GrLivArea)},${y(value(r))})`)
    .attr('fill', (r) => colour(r.OverallQual))
    .attr('data-id', (r) => r.id)
    .classed('selected', (r) => r.id === state.houseId)
    .attr(
      'aria-label',
      (r) =>
        `House ${r.id}, ${r.Neighborhood}, ${comma(r.GrLivArea)} square feet, ${usd(r.SalePrice)}, quality ${r.OverallQual}, sold ${r.YearSold}.`,
    )
    .on('click', (event, r) => callbacks.house(r.id))
    .on('pointerenter focus', (event, r) =>
      showTooltip(
        [
          `House ${r.id} · ${r.Neighborhood}`,
          `${usd(r.SalePrice)} actual · ${r.BedroomAbvGr} bedrooms`,
          `${comma(r.GrLivArea)} sq ft · quality ${r.OverallQual}/10`,
          `Sold ${r.YearSold} · ${r.AgeAtSale} years old at sale`,
        ],
        event,
      ),
    )
    .on('pointerleave blur', () => showTooltip(null));
  keyboardPoints(nodes, callbacks.house);
  const stripY = H - 58;
  root
    .selectAll('.brush-background')
    .data([0])
    .join('rect')
    .attr('class', 'brush-background')
    .attr('x', m.left)
    .attr('y', stripY)
    .attr('width', W - m.left - m.right)
    .attr('height', 22);
  const brush = d3
    .brushX()
    .extent([
      [m.left, stripY],
      [W - m.right, stripY + 22],
    ])
    .on('end', (event) => {
      if (!event.sourceEvent) return;
      callbacks.brush(event.selection ? event.selection.map(x.invert) : null);
    });
  const brushNode = root
    .selectAll('.brush')
    .data([0])
    .join('g')
    .attr('class', 'brush')
    .call(brush);
  brushNode.call(brush.move, state.area ? state.area.map(x) : null);
  svg.node().__areaScale = x;
}

/** Observed neighbourhood medians; activating a bar filters the cohort. */
export function renderNeighborhood(rows, callbacks) {
  if (!rows.length) {
    clearChart('neighborhood');
    return;
  }
  const W = 980,
    H = 45 + rows.length * 25,
    left = 100,
    right = 145;
  const x = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (r) => r.median) * 1.05])
    .nice()
    .range([left, W - right]);
  const y = d3
    .scaleBand()
    .domain(rows.map((r) => r.name))
    .range([12, H - 35])
    .padding(0.25);
  const svg = select('neighborhood').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H);
  svg
    .selectAll('.bar-axis')
    .data([0])
    .join('g')
    .attr('class', 'axis bar-axis')
    .attr('transform', `translate(0,${H - 30})`)
    .call(d3.axisBottom(x).ticks(5).tickFormat(usd));
  const update = svg.selectAll('.neighborhood-bar').data(rows, (r) => r.id);
  update.exit().remove();
  update
    .enter()
    .append('rect')
    .attr('class', 'neighborhood-bar')
    .merge(update)
    .attr('x', left)
    .attr('y', (r) => y(r.name))
    .attr('height', y.bandwidth())
    .attr('width', (r) => x(r.median) - left)
    .attr('tabindex', 0)
    .attr('role', 'button')
    .attr(
      'aria-label',
      (r) =>
        `${r.name}, median ${usd(r.median)}, ${r.n} houses. Filter this neighbourhood.`,
    )
    .on('click', (event, r) => callbacks.neighborhood(r.name))
    .on('keydown', (event, r) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        callbacks.neighborhood(r.name);
      }
    });
  const labels = svg.selectAll('.bar-name').data(rows, (r) => r.id);
  labels.exit().remove();
  labels
    .enter()
    .append('text')
    .attr('class', 'bar-label bar-name')
    .merge(labels)
    .attr('x', left - 8)
    .attr('y', (r) => y(r.name) + y.bandwidth() / 2 + 3)
    .attr('text-anchor', 'end')
    .text((r) => r.name);
  const values = svg.selectAll('.bar-value').data(rows, (r) => r.id);
  values.exit().remove();
  values
    .enter()
    .append('text')
    .attr('class', 'bar-label bar-value')
    .merge(values)
    .attr('x', (r) => x(r.median) + 7)
    .attr('y', (r) => y(r.name) + y.bandwidth() / 2 + 3)
    .text((r) => `${usd(r.median)} · n=${r.n}`);
}

/** Mean observed prices for the five sale years; missing years break the line. */
export function renderYearlyPrices(rows) {
  const observed = rows.filter((r) => r.n > 0);
  if (!observed.length) {
    clearChart('yearly-price');
    return;
  }
  const W = 980,
    H = 330,
    m = { left: 85, right: 85, top: 55, bottom: 55 };
  const x = d3
    .scaleLinear()
    .domain([2005.7, 2010.3])
    .range([m.left, W - m.right]);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(observed, (r) => r.mean) * 1.24])
    .nice()
    .range([H - m.bottom, m.top]);
  const { root } = frame('yearly-price', W, H, x, y, {
    ...m,
    xFormat: d3.format('d'),
    xLabel: 'Year of sale',
    yLabel: 'Average observed sale price · USD',
  });
  root.select('.x-axis').call(
    d3
      .axisBottom(x)
      .tickValues(rows.map((r) => r.year))
      .tickFormat(d3.format('d')),
  );
  root
    .selectAll('.yearly-line')
    .data([rows])
    .join('path')
    .attr('class', 'yearly-line')
    .attr('fill', 'none')
    .attr('stroke', '#176f71')
    .attr('stroke-width', 2.5)
    .attr(
      'd',
      d3
        .line()
        .defined((r) => r.n > 0)
        .x((r) => x(r.year))
        .y((r) => y(r.mean)),
    );
  const tooltip = (r) => [
    String(r.year),
    `Mean observed price: ${usd(r.mean)}`,
    `${comma(r.n)} matching sales · historical USD`,
  ];
  const update = root.selectAll('.yearly-point').data(observed, (r) => r.year);
  update.exit().remove();
  update
    .enter()
    .append('circle')
    .attr('class', 'yearly-point')
    .merge(update)
    .attr('cx', (r) => x(r.year))
    .attr('cy', (r) => y(r.mean))
    .attr('r', 5)
    .attr('fill', '#176f71')
    .attr('stroke', '#fff')
    .attr('stroke-width', 1.5)
    .attr('tabindex', 0)
    .attr('role', 'img')
    .attr(
      'aria-label',
      (r) => `${r.year}: average observed price ${usd(r.mean)}, ${r.n} houses.`,
    )
    .on('pointerenter focus', (event, r) => showTooltip(tooltip(r), event))
    .on('pointerleave blur', () => showTooltip(null))
    .on('keydown', (event, r) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        showTooltip(tooltip(r), event);
      }
      if (event.key === 'Escape') showTooltip(null);
    });
  const labels = root.selectAll('.yearly-value').data(rows, (r) => r.year);
  labels.exit().remove();
  labels
    .enter()
    .append('text')
    .attr('class', 'bar-label yearly-value')
    .merge(labels)
    .attr('x', (r) => x(r.year))
    .attr('y', (r) => (r.n ? y(r.mean) - 22 : H - m.bottom - 32))
    .attr('text-anchor', 'middle')
    .attr('font-weight', 650)
    .text((r) => (r.n ? usd(r.mean) : 'No sales'));
  const counts = root.selectAll('.yearly-count').data(rows, (r) => r.year);
  counts.exit().remove();
  counts
    .enter()
    .append('text')
    .attr('class', 'bar-label yearly-count')
    .merge(counts)
    .attr('x', (r) => x(r.year))
    .attr('y', (r) => (r.n ? y(r.mean) - 7 : H - m.bottom - 17))
    .attr('text-anchor', 'middle')
    .attr('font-size', 10)
    .text((r) => `n = ${comma(r.n)}`);
}

/** Observed-price histogram with supplied bin counts. */
export function renderDistribution(rows) {
  if (!rows.length) {
    clearChart('feature-distribution');
    return;
  }
  const W = 980,
    H = 155,
    left = 30,
    right = 20;
  const x = d3
      .scaleBand()
      .domain(rows.map((r) => r.key))
      .range([left, W - right])
      .padding(0.12),
    y = d3
      .scaleLinear()
      .domain([0, d3.max(rows, (r) => r.n)])
      .nice()
      .range([H - 32, 20]);
  const svg = select('feature-distribution')
    .attr('viewBox', `0 0 ${W} ${H}`)
    .attr('height', H);
  const update = svg.selectAll('.distribution-bar').data(rows, (r) => r.key);
  update.exit().remove();
  update
    .enter()
    .append('rect')
    .attr('class', 'distribution-bar')
    .merge(update)
    .attr('x', (r) => x(r.key))
    .attr('y', (r) => y(r.n))
    .attr('width', x.bandwidth())
    .attr('height', (r) => H - 32 - y(r.n))
    .attr('fill', '#176f71');
  const ticks = svg.selectAll('.distribution-label').data(rows, (r) => r.key);
  ticks.exit().remove();
  ticks
    .enter()
    .append('text')
    .attr('class', 'bar-label distribution-label')
    .merge(ticks)
    .attr('x', (r) => x(r.key) + x.bandwidth() / 2)
    .attr('y', H - 15)
    .attr('text-anchor', 'middle')
    .attr('font-size', 8)
    .text((r) => (r.label.length > 12 ? r.label.slice(0, 12) + '…' : r.label));
  const counts = svg.selectAll('.distribution-count').data(rows, (r) => r.key);
  counts.exit().remove();
  counts
    .enter()
    .append('text')
    .attr('class', 'bar-label distribution-count')
    .merge(counts)
    .attr('x', (r) => x(r.key) + x.bandwidth() / 2)
    .attr('y', (r) => y(r.n) - 5)
    .attr('text-anchor', 'middle')
    .text((r) => r.n);
}

/** Source amenity states and quantities for the selected house and peers. */
export function renderAmenityComparison(houses, rows, onHouse) {
  if (!houses.length) {
    clearChart('amenities');
    return;
  }
  const W = 980,
    left = 175,
    right = 20,
    top = 75,
    rowHeight = 44,
    H = top + rows.length * rowHeight + 25;
  const x = d3
    .scaleBand()
    .domain(houses.map((h) => h.id))
    .range([left, W - right])
    .padding(0.08);
  const y = d3
    .scaleBand()
    .domain(rows.map((r) => r.key))
    .range([top, H - 25])
    .padding(0.12);
  const svg = select('amenities').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H);
  const headings = svg.selectAll('.amenity-house').data(houses, (h) => h.id);
  headings.exit().remove();
  headings
    .enter()
    .append('text')
    .attr('class', 'amenity-house')
    .merge(headings)
    .attr('x', (h) => x(h.id) + x.bandwidth() / 2)
    .attr('y', 43)
    .attr('text-anchor', 'middle')
    .attr('fill', '#162f47')
    .attr('font-size', 11)
    .attr('font-weight', (h) => (h.id === houses[0].id ? 750 : 500))
    .attr('tabindex', 0)
    .attr('role', 'button')
    .text((h) => `${h.id === houses[0].id ? 'Selected' : 'House'} #${h.id}`)
    .on('click', (event, h) => onHouse(h.id))
    .on('keydown', (event, h) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        onHouse(h.id);
      }
    });
  const labels = svg.selectAll('.amenity-label').data(rows, (r) => r.key);
  labels.exit().remove();
  labels
    .enter()
    .append('text')
    .attr('class', 'amenity-label')
    .merge(labels)
    .attr('x', left - 12)
    .attr('y', (r) => y(r.key) + y.bandwidth() / 2 + 4)
    .attr('text-anchor', 'end')
    .attr('font-size', 12)
    .attr('fill', '#243a4e')
    .text((r) => r.label);
  const cells = rows.flatMap((row) =>
    row.cells.map((cell) => ({
      ...cell,
      key: row.key + '-' + cell.houseId,
      amenity: row.label,
      rowKey: row.key,
    })),
  );
  const update = svg.selectAll('.amenity-cell').data(cells, (c) => c.key);
  update.exit().remove();
  const enter = update.enter().append('g').attr('class', 'amenity-cell');
  enter.append('rect');
  enter.append('text').attr('class', 'amenity-status');
  enter.append('text').attr('class', 'amenity-detail');
  const nodes = enter
    .merge(update)
    .attr('transform', (c) => `translate(${x(c.houseId)},${y(c.rowKey)})`)
    .attr('tabindex', 0)
    .attr('role', 'img')
    .attr('data-house-id', (c) => c.houseId)
    .attr('data-amenity', (c) => c.rowKey)
    .attr(
      'aria-label',
      (c) =>
        `House ${c.houseId}, ${c.amenity}: ${c.available === true ? 'Yes' : c.available === false ? 'No' : 'Unknown'}. ${c.detail}`,
    )
    .on('pointerenter focus', (event, c) =>
      showTooltip(
        [
          `House ${c.houseId} · ${c.amenity}`,
          c.available === true ? 'Yes' : c.available === false ? 'No' : 'Unknown',
          c.detail,
        ],
        event,
      ),
    )
    .on('pointerleave blur', () => showTooltip(null))
    .on('keydown', (event, c) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        showTooltip([c.amenity, c.detail], event);
      }
      if (event.key === 'Escape') showTooltip(null);
    });
  nodes
    .select('rect')
    .attr('width', x.bandwidth())
    .attr('height', y.bandwidth())
    .attr('rx', 4)
    .attr('fill', (c) =>
      c.available === true ? '#dcece6' : c.available === false ? '#edf0f2' : '#fff0d5',
    )
    .attr('stroke', (c) => (c.houseId === houses[0].id ? '#527e73' : '#dbe0df'));
  nodes
    .select('.amenity-status')
    .attr('x', x.bandwidth() / 2)
    .attr('y', y.bandwidth() / 2 - 3)
    .attr('text-anchor', 'middle')
    .attr('font-size', 11)
    .attr('fill', '#243a4e')
    .text((c) =>
      c.available === true ? '✓ Yes' : c.available === false ? '— No' : '? Unknown',
    );
  nodes
    .select('.amenity-detail')
    .attr('x', x.bandwidth() / 2)
    .attr('y', y.bandwidth() / 2 + 11)
    .attr('text-anchor', 'middle')
    .attr('font-size', 8.5)
    .attr('fill', '#526574')
    .text((c) => c.detail.split(' · ')[0].replace(' recorded', ''));
}
