/** Entry point: load data, own shared filter state, and coordinate UI modules. */
import {
  summary,
  filterRecords,
  median,
  neighborhoodSummary,
  yearlyPriceSummary,
  featureDistribution,
} from './core.js';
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
    reset();
  } catch (error) {
    console.error(error);
    element('status').className = 'error';
    element('status').textContent =
      `Unable to load the project. Run python scripts/serve.py. ${error.message}`;
  }
}

init();
