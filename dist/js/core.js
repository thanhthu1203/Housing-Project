/** Pure analytics. No DOM, D3, network or hidden model fitting. */
export const mean = (xs) =>
  xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
const finite = (x) => typeof x === 'number' && Number.isFinite(x);
export function quantile(values, p) {
  if (p < 0 || p > 1) throw new RangeError('p must be in [0,1]');
  const xs = values.filter(finite).sort((a, b) => a - b);
  if (!xs.length) return null;
  const i = (xs.length - 1) * p,
    lo = Math.floor(i),
    hi = Math.ceil(i);
  return xs[lo] + (xs[hi] - xs[lo]) * (i - lo);
}

export const median = (xs) => quantile(xs, 0.5);
export function summary(rows) {
  const prices = rows.map((r) => r.SalePrice).filter(finite);
  return {
    n: prices.length,
    mean: mean(prices),
    median: median(prices),
    q1: quantile(prices, 0.25),
    q3: quantile(prices, 0.75),
    min: prices.length ? Math.min(...prices) : null,
    max: prices.length ? Math.max(...prices) : null,
  };
}

// Shared cohort filters
export function filterRecords(rows, state = {}) {
  const {
    neighborhoods = ['all'],
    priceMin = -Infinity,
    priceMax = Infinity,
    qualityMin = 1,
    qualityMax = 10,
    bedrooms = '',
    area = null,
  } = state;
  if (priceMin > priceMax || qualityMin > qualityMax || !neighborhoods.length) return [];
  return rows.filter(
    (r) =>
      (neighborhoods.includes('all') || neighborhoods.includes(r.Neighborhood)) &&
      r.SalePrice >= priceMin &&
      r.SalePrice <= priceMax &&
      r.OverallQual >= qualityMin &&
      r.OverallQual <= qualityMax &&
      (bedrooms === '' || r.BedroomAbvGr === Number(bedrooms)) &&
      (!area || (r.GrLivArea >= area[0] && r.GrLivArea <= area[1])),
  );
}

// Ridge reconstruction and analysis helpers
export const backTransform = (logPrice) => Math.exp(logPrice);
/** Finite contrast at a declared anchor; never a causal renovation return. */
export function coefficientEffect(beta, anchor, step = 1) {
  return anchor * Math.expm1(beta * step);
}

export function coefficientDisplay(row, anchor) {
  return {
    ...row,
    value: coefficientEffect(row.beta_log_unit, anchor, row.step),
    lower: coefficientEffect(row.lower_log_unit, anchor, row.step),
    upper: coefficientEffect(row.upper_log_unit, anchor, row.step),
  };
}

export function modelMetrics(rows, model) {
  if (!rows.length)
    return {
      n: 0,
      rmse_log: null,
      r2_log: null,
      mae_usd: null,
      rmse_usd: null,
      mdape_pct: null,
      bias_usd: null,
    };
  const actual = rows.map((r) => r.SalePrice),
    logs = actual.map(Math.log),
    pred = rows.map((r) => r.predictions[model].usd),
    pl = rows.map((r) => r.predictions[model].log);
  const errors = actual.map((v, i) => v - pred[i]),
    logMean = mean(logs),
    total = logs.reduce((s, v) => s + (v - logMean) ** 2, 0);
  return {
    n: rows.length,
    rmse_log: Math.sqrt(mean(logs.map((v, i) => (v - pl[i]) ** 2))),
    r2_log: total ? 1 - logs.reduce((s, v, i) => s + (v - pl[i]) ** 2, 0) / total : null,
    mae_usd: mean(errors.map(Math.abs)),
    rmse_usd: Math.sqrt(mean(errors.map((v) => v * v))),
    mdape_pct: median(errors.map((e, i) => Math.abs(e) / actual[i])) * 100,
    bias_usd: mean(errors),
  };
}

// Observed group and annual summaries
export function neighborhoodSummary(rows) {
  const groups = new Map();
  for (const r of rows) {
    if (!groups.has(r.Neighborhood)) groups.set(r.Neighborhood, []);
    groups.get(r.Neighborhood).push(r);
  }
  return [...groups]
    .map(([name, group]) => ({ id: name, name, ...summary(group) }))
    .sort((a, b) => b.median - a.median || a.name.localeCompare(b.name));
}

/** Observed arithmetic means by sale year; a missing year is not a zero price. */
export function yearlyPriceSummary(rows) {
  return [2006, 2007, 2008, 2009, 2010].map((year) => {
    const prices = rows
      .filter((r) => r.YearSold === year)
      .map((r) => r.SalePrice)
      .filter(finite);
    return { year, n: prices.length, mean: mean(prices) };
  });
}

/** Retrospective price neighbours, not causal matches or a valuation algorithm. */
export function comparableHouses(rows, house, { tolerance = 0.1, limit = 6 } = {}) {
  if (
    !house ||
    !finite(house.SalePrice) ||
    house.SalePrice <= 0 ||
    !finite(tolerance) ||
    tolerance < 0
  )
    return [];
  return rows
    .filter(
      (r) =>
        r.id !== house.id &&
        finite(r.SalePrice) &&
        Math.abs(r.SalePrice - house.SalePrice) <= house.SalePrice * tolerance + 1e-8,
    )
    .sort(
      (a, b) =>
        Math.abs(a.SalePrice - house.SalePrice) -
          Math.abs(b.SalePrice - house.SalePrice) ||
        Math.abs(a.GrLivArea - house.GrLivArea) -
          Math.abs(b.GrLivArea - house.GrLivArea) ||
        String(a.id).localeCompare(String(b.id), undefined, { numeric: true }),
    )
    .slice(0, Math.max(0, Math.floor(limit)));
}

/** Rebuild the training-standardized, reference-coded design exactly as Python. */
export function designVector(record, spec) {
  const xs = spec.numeric.map(
    (name, i) => (record[name] - spec.means[i]) / spec.scales[i],
  );
  for (const name of spec.categorical)
    for (const level of spec.category_levels[name].slice(1))
      xs.push(String(record[name]) === String(level) ? 1 : 0);
  return xs;
}

export function predictLog(record, spec) {
  return (
    spec.intercept +
    designVector(record, spec).reduce((sum, x, i) => sum + x * spec.coefficients[i], 0)
  );
}

export function featureDistribution(rows, feature, count = 10) {
  if (!rows.length) return [];
  if (typeof rows[0][feature] === 'string') {
    const counts = new Map();
    for (const r of rows) counts.set(r[feature], (counts.get(r[feature]) || 0) + 1);
    return [...counts]
      .map(([label, n]) => ({ key: String(label), label: String(label), n }))
      .sort((a, b) => b.n - a.n);
  }
  const values = rows.map((r) => r[feature]),
    lo = Math.min(...values),
    hi = Math.max(...values),
    width = (hi - lo) / count || 1;
  const bins = Array.from({ length: count }, (_, i) => ({
    key: String(i),
    label: `${(lo + i * width).toFixed(1)}–${(lo + (i + 1) * width).toFixed(1)}`,
    n: 0,
  }));
  for (const x of values) bins[Math.min(count - 1, Math.floor((x - lo) / width))].n++;
  return bins;
}

/** Compare source amenities only; missing readings are not converted to absence. */
export function amenityComparison(houses) {
  const number = (value) =>
    value == null || value === '' || !Number.isFinite(Number(value)) || Number(value) < 0
      ? null
      : Number(value);
  const numeric = (facts, field, unit) => {
    const value = number(facts[field]);
    return {
      available: value == null ? null : value > 0,
      detail: value == null ? 'Not recorded' : `${value.toLocaleString('en-US')} ${unit}`,
    };
  };
  const definitions = [
    {
      key: 'air',
      label: 'Central air',
      read: (f) => ({
        available:
          f['Central Air'] === 'Y' ? true : f['Central Air'] === 'N' ? false : null,
        detail:
          f['Central Air'] === 'Y'
            ? 'Yes'
            : f['Central Air'] === 'N'
              ? 'No'
              : 'Not recorded',
      }),
    },
    {
      key: 'garage',
      label: 'Garage',
      read: (f) => {
        const spaces = number(f['Garage Cars']),
          area = number(f['Garage Area']);
        return {
          available:
            spaces > 0 || area > 0 ? true : spaces === 0 || area === 0 ? false : null,
          detail:
            [
              spaces == null ? null : `${spaces} spaces`,
              area == null ? null : `${area.toLocaleString('en-US')} sq ft`,
            ]
              .filter(Boolean)
              .join(' · ') || 'Not recorded',
        };
      },
    },
    {
      key: 'basement',
      label: 'Basement',
      read: (f) => numeric(f, 'Total Bsmt SF', 'sq ft'),
    },
    {
      key: 'fireplace',
      label: 'Fireplace',
      read: (f) => numeric(f, 'Fireplaces', 'fireplaces'),
    },
    {
      key: 'deck',
      label: 'Outdoor deck',
      read: (f) => numeric(f, 'Wood Deck SF', 'sq ft'),
    },
    {
      key: 'porch',
      label: 'Porch / sunroom',
      read: (f) => {
        const values = [
          'Open Porch SF',
          'Enclosed Porch',
          '3Ssn Porch',
          'Screen Porch',
        ].map((k) => number(f[k]));
        const present = values.some((v) => v > 0),
          known = values.every((v) => v !== null);
        return {
          available: present ? true : known ? false : null,
          detail: present
            ? `${values
                .filter((v) => v !== null)
                .reduce((a, b) => a + b, 0)
                .toLocaleString('en-US')} sq ft recorded`
            : known
              ? '0 sq ft'
              : 'Not fully recorded',
        };
      },
    },
    { key: 'pool', label: 'Pool', read: (f) => numeric(f, 'Pool Area', 'sq ft') },
  ];
  return definitions.map((d) => ({
    key: d.key,
    label: d.label,
    cells: houses.map((h) => ({ houseId: h.id, ...d.read(h.property?.facts || {}) })),
  }));
}
