/** Entry point: load data, own shared filter state, and coordinate UI modules. */
import {
  summary,
  filterRecords,
  median,
  neighborhoodSummary,
  yearlyPriceSummary,
  featureDistribution,
  priceByLevel,
  averageStepPct,
  ridgeUnitEffectPct,
  neighborhoodProfile,
  priceTrend,
} from './core.js';
import { renderLevelChart, renderAmesMap, renderTrend } from './insights.js';
import { NEIGHBORHOOD_GEO } from './geo.js';
import {
  renderScatter,
  renderNeighborhood,
  renderYearlyPrices,
  renderDistribution,
  clearChart,
  showTooltip,
} from './charts.js';
import { element, fillTable, formatUSD, formatInteger } from './dom.js';
import { loadDashboard } from './data.js';
import { createEstimator } from './estimator.js';
import { createPropertyPanel } from './profile.js';

let data;
let bounds;
let estimator;
let propertyPanel;
let visibleRows = [];
let annualPrices = [];
let currentPeers = [];
let currentAmenities = [];
const state = {};
const LEVEL_LABELS = {
  OverallQual: 'Material & finish quality',
  BedroomAbvGr: 'Bedrooms above ground',
  TotRmsAbvGrd: 'Rooms above ground',
  FullBath: 'Full bathrooms',
  Fireplaces: 'Fireplaces',
};
const view = { feature: 'OverallQual', map: 'bubbles' };

function defaultState() {
  return {
    neighborhoods: ['all'],
    priceMin: bounds.priceMin,
    priceMax: bounds.priceMax,
    qualityMin: 1,
    qualityMax: 10,
    bedrooms: '',
    area: null,
    logPrice: false,
    houseId: null,
    priceTolerance: 0.1,
    comparisonScope: 'all',
  };
}

function syncControls() {
  const bindings = [
    ['price-window', 'priceTolerance'],
    ['comparison-scope', 'comparisonScope'],
    ['bedrooms', 'bedrooms'],
    ['price-min', 'priceMin'],
    ['price-max', 'priceMax'],
    ['quality-min', 'qualityMin'],
    ['quality-max', 'qualityMax'],
  ];
  for (const [id, key] of bindings) element(id).value = String(state[key]);
  element('log-price').checked = state.logPrice;
  for (const option of element('neighborhoods').options)
    option.selected = state.neighborhoods.includes(option.value);
}

function renderProfile() {
  const result = propertyPanel.render({
    selectedId: state.houseId,
    visibleRows,
    tolerance: state.priceTolerance,
    candidateScope: state.comparisonScope,
  });
  currentPeers = result.peers;
  currentAmenities = result.amenities;
}

function selectHouse(id) {
  showTooltip(null);
  state.houseId = id;
  renderProfile();
  document
    .querySelectorAll('.scatter-point')
    .forEach((node) => node.classList.toggle('selected', node.__data__?.id === id));
  element('house-panel').scrollIntoView({
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches
      ? 'instant'
      : 'smooth',
    block: 'start',
  });
}

function rangesAreInvalid() {
  const numericBounds = [
    state.priceMin,
    state.priceMax,
    state.qualityMin,
    state.qualityMax,
  ];
  return (
    !numericBounds.every(Number.isFinite) ||
    state.priceMin > state.priceMax ||
    state.qualityMin > state.qualityMax ||
    state.qualityMin < 1 ||
    state.qualityMax > 10
  );
}

function renderSummary(stats, invalid) {
  element('status').textContent = invalid
    ? 'Enter valid ranges: minimum must not exceed maximum; quality must stay within 1–10.'
    : !visibleRows.length
      ? 'No records match this selection'
      : `${formatInteger(stats.n)} matching historical sales · Ames, Iowa · 2006–2010.`;
  element('status').classList.toggle('error', invalid || !visibleRows.length);
  element('model-caption').textContent = 'HouseLens 3 · Observed transactions';
  element('metric-n').textContent = formatInteger(stats.n);
  element('metric-n-detail').textContent = `of ${data.meta.n} source sales`;
  element('metric-median').textContent = formatUSD(stats.median);
  element('metric-mean').textContent = formatUSD(stats.mean);
  const area = median(visibleRows.map((row) => row.GrLivArea));
  element('metric-area').textContent =
    area == null ? 'N/A' : formatInteger(Math.round(area));
  element('brush-readout').textContent = state.area
    ? `Living area: ${Math.round(state.area[0])}–${Math.round(state.area[1])} sq ft`
    : 'Living area: all';
}

function renderObservedViews() {
  const callbacks = {
    house: selectHouse,
    brush: (area) => {
      state.area = area;
      update();
    },
    neighborhood: (name) => {
      state.neighborhoods = [name];
      syncControls();
      update();
    },
  };
  renderScatter(
    visibleRows,
    state,
    { ...data.meta, max_area: bounds.areaMax },
    callbacks,
  );
  for (const id of ['scatter-empty', 'neighborhood-empty', 'yearly-empty'])
    element(id).hidden = visibleRows.length > 0;

  const neighborhoods = neighborhoodSummary(visibleRows);
  renderNeighborhood(neighborhoods, callbacks);
  fillTable(
    'neighborhood-body',
    neighborhoods.map((row) => [
      row.name,
      formatUSD(row.median),
      formatUSD(row.mean),
      row.n,
    ]),
  );

  annualPrices = yearlyPriceSummary(visibleRows);
  renderYearlyPrices(annualPrices);
  element('yearly-n').textContent =
    `n = ${formatInteger(visibleRows.length)} matching recorded sales. These are observed transaction prices.`;
  fillTable(
    'yearly-body',
    annualPrices.map((row) => [row.year, formatUSD(row.mean), formatInteger(row.n)]),
  );
  element('yearly-caption').textContent =
    `Arithmetic mean price by sale year; ${formatInteger(visibleRows.length)} matching houses. Empty years are N/A.`;

  fillTable(
    'scatter-body',
    visibleRows.map((row) => [
      row.id,
      row.Neighborhood,
      formatInteger(row.GrLivArea),
      row.BedroomAbvGr,
      row.OverallQual,
      formatUSD(row.SalePrice),
      row.YearSold,
    ]),
  );
  element('scatter-caption').textContent =
    `${visibleRows.length} recorded sales; USD and square feet.`;
}

const pct = (v) => (v == null ? 'N/A' : `${v >= 0 ? '+' : ''}${v.toFixed(1)}%`);
const callout = (id, items) =>
  element(id).replaceChildren(
    ...items.map(([label, value, note]) => {
      const box = document.createElement('div');
      for (const [tag, text] of [
        ['span', label],
        ['strong', value],
        ['small', note],
      ])
        box.append(Object.assign(document.createElement(tag), { textContent: text }));
      return box;
    }),
  );

/** Sections 04–06: feature-vs-price, Ames map and trend extrapolation. */
function renderInsights() {
  const empty = visibleRows.length === 0;
  for (const id of ['level-empty', 'map-empty']) element(id).hidden = !empty;
  const levels = priceByLevel(visibleRows, view.feature);
  renderLevelChart(levels, LEVEL_LABELS[view.feature]);
  const spec = data.linear_specs.ridge;
  const adjusted = ridgeUnitEffectPct(spec, view.feature);
  callout('level-callout', [
    [
      'Raw gap, per +1 level',
      pct(averageStepPct(levels)),
      'average step in mean price, current filters',
    ],
    [
      'Holding other features fixed',
      pct(adjusted),
      adjusted == null ? 'Not a model input' : 'Ridge estimate, whole dataset',
    ],
  ]);
  fillTable(
    'level-body',
    levels.map((l) => [
      l.level,
      l.n + (l.reliable ? '' : ' (small)'),
      formatUSD(l.mean),
      formatUSD(l.median),
      pct(l.stepPct),
    ]),
  );

  const profile = neighborhoodProfile(visibleRows).filter(
    (p) => NEIGHBORHOOD_GEO[p.name],
  );
  renderAmesMap(profile, visibleRows, view.map, {
    neighborhood: (name) => {
      state.neighborhoods = [name];
      syncControls();
      update();
    },
    house: selectHouse,
  });
  fillTable(
    'map-body',
    profile.map((p) => [
      `${NEIGHBORHOOD_GEO[p.name].label} (${p.name})`,
      p.n,
      `${p.share.toFixed(1)}%`,
      formatUSD(p.median),
      p.quality.toFixed(1),
    ]),
  );

  const trend = priceTrend(visibleRows);
  renderTrend(trend, annualPrices);
  element('trend-empty').hidden = !!trend?.projection.length;
  element('trend-empty').textContent = trend?.reason || 'No records match this selection';
  const end = trend?.projection.at(-1);
  callout(
    'trend-callout',
    trend?.projection.length
      ? [
          [
            'Trend, per year',
            pct(trend.annualPct),
            `±${trend.slopeSePct.toFixed(1)} pts standard error · mix-adjusted`,
          ],
          [
            `Extrapolated ${end.year}`,
            formatUSD(end.level),
            `95% range ${formatUSD(end.lo95)}–${formatUSD(end.hi95)}`,
          ],
        ]
      : [],
  );
  fillTable(
    'trend-body',
    (trend?.projection || []).map((p) => [
      p.year,
      p.future ? 'Extrapolated' : 'Fitted',
      formatUSD(p.level),
      `${formatUSD(p.lo80)}–${formatUSD(p.hi80)}`,
      `${formatUSD(p.lo95)}–${formatUSD(p.hi95)}`,
    ]),
  );
}

function bindInsightControls() {
  for (const [attr, key] of [
    ['feature', 'feature'],
    ['map', 'map'],
  ])
    document.querySelectorAll(`[data-${attr}]`).forEach((button) =>
      button.addEventListener('click', () => {
        view[key] = button.dataset[attr];
        document
          .querySelectorAll(`[data-${attr}]`)
          .forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
        renderInsights();
      }),
    );
}

function renderPriceDistribution() {
  element('distribution-panel').hidden = visibleRows.length === 0;
  if (!visibleRows.length) {
    clearChart('feature-distribution');
    fillTable('distribution-body', []);
    return;
  }
  element('distribution-title').textContent =
    `Observed price distribution · ${visibleRows.length} sales`;
  const distribution = featureDistribution(visibleRows, 'SalePrice');
  renderDistribution(distribution);
  fillTable(
    'distribution-body',
    distribution.map((row) => [row.label, row.n]),
  );
}

function update() {
  if (!data) return;
  showTooltip(null);
  const invalid = rangesAreInvalid();
  visibleRows = invalid ? [] : filterRecords(data.records, state);
  const stats = summary(visibleRows);
  renderSummary(stats, invalid);
  renderObservedViews();
  renderPriceDistribution();
  renderInsights();
  renderProfile();
  element('coverage-footer').textContent =
    `HouseLens 3 · ${visibleRows.length}/${data.meta.n} historical sales shown.`;
  // Expose a copy for integration checks; browsing never fits another model.
  globalThis.houseLensSnapshot = () =>
    JSON.parse(
      JSON.stringify({
        version: '3.0',
        state,
        rows: visibleRows.map((row) => row.id),
        stats,
        yearly: annualPrices,
        peers: currentPeers.map((row) => row.id),
        amenities: currentAmenities,
        trend: priceTrend(visibleRows)?.annualPct ?? null,
      }),
    );
}

function reset() {
  Object.assign(state, defaultState());
  estimator.reset();
  syncControls();
  update();
}

function populateFilterOptions() {
  const fields = [
    ['neighborhoods', 'Neighborhood'],
    ['bedrooms', 'BedroomAbvGr'],
  ];
  for (const [id, key] of fields) {
    const values = [...new Set(data.records.map((row) => row[key]))].sort(
      key === 'BedroomAbvGr' ? (a, b) => a - b : undefined,
    );
    for (const value of values) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = key === 'BedroomAbvGr' ? `${value} bedrooms` : value;
      element(id).append(option);
    }
  }
}

function bindComparisonControls() {
  for (const [id, key] of [
    ['price-window', 'priceTolerance'],
    ['comparison-scope', 'comparisonScope'],
  ]) {
    element(id).addEventListener('change', () => {
      state[key] =
        key === 'priceTolerance' ? Number(element(id).value) : element(id).value;
      renderProfile();
    });
  }
}

function bindFilterControls() {
  element('neighborhoods').addEventListener('change', () => {
    const values = [...element('neighborhoods').selectedOptions].map(
      (option) => option.value,
    );
    state.neighborhoods =
      values.length > 1 ? values.filter((value) => value !== 'all') : values;
    syncControls();
    update();
  });
  element('bedrooms').addEventListener('change', () => {
    state.bedrooms = element('bedrooms').value;
    update();
  });
  for (const [id, key] of [
    ['price-min', 'priceMin'],
    ['price-max', 'priceMax'],
    ['quality-min', 'qualityMin'],
    ['quality-max', 'qualityMax'],
  ]) {
    element(id).addEventListener('change', () => {
      state[key] = element(id).value === '' ? NaN : Number(element(id).value);
      update();
    });
  }
  element('log-price').addEventListener('change', () => {
    state.logPrice = element('log-price').checked;
    update();
  });
  element('clear-brush').addEventListener('click', () => {
    state.area = null;
    update();
  });
  element('reset').addEventListener('click', reset);
}

async function init() {
  try {
    data = await loadDashboard();
    bounds = {
      priceMin: Math.min(...data.records.map((row) => row.SalePrice)),
      priceMax: Math.max(...data.records.map((row) => row.SalePrice)),
      areaMax: Math.max(...data.records.map((row) => row.GrLivArea)),
    };
    element('dataset-count').textContent = `${data.meta.n} recorded historical sales`;
    estimator = createEstimator(data.linear_specs.ridge);
    propertyPanel = createPropertyPanel({ data, estimator, onSelectHouse: selectHouse });
    populateFilterOptions();
    bindComparisonControls();
    bindFilterControls();
    bindInsightControls();
    reset();
  } catch (error) {
    console.error(error);
    element('status').className = 'error';
    element('status').textContent =
      `Unable to load the project. Run python scripts/serve.py. ${error.message}`;
  }
}

init();
