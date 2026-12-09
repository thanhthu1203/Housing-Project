import test from 'node:test';
import assert from 'node:assert/strict';
import {
  mean,
  median,
  summary,
  filterRecords,
  backTransform,
  coefficientEffect,
  modelMetrics,
  designVector,
  predictLog,
  featureDistribution,
  yearlyPriceSummary,
  comparableHouses,
  amenityComparison,
  priceByLevel,
  averageStepPct,
  ridgeUnitEffectPct,
  priceTrend,
} from '../dist/js/core.js';
const rows = [100, 200, 300].map((price, i) => ({
  id: String(i),
  SalePrice: price,
  Neighborhood: i ? 'B' : 'A',
  OverallQual: i + 5,
  BedroomAbvGr: i + 1,
  GrLivArea: (i + 1) * 500,
  predictions: { ridge: { usd: price - 10, log: Math.log(price - 10) } },
}));
test('hand-computed mean, median, quartiles', () => {
  assert.equal(mean([10, 20, 30]), 20);
  assert.equal(median([30, 10, 20, 40]), 25);
  assert.equal(summary(rows).median, 200);
});
test('log-dollar back-transform', () => {
  assert.ok(Math.abs(backTransform(Math.log(200000)) - 200000) < 1e-8);
});
test('finite coefficient contrast at a price anchor', () => {
  assert.ok(Math.abs(coefficientEffect(Math.log(1.1), 100000) - 10000) < 1e-9);
});
test('neighbourhood, price, quality, bedrooms and area filtering', () => {
  assert.equal(filterRecords(rows, { neighborhoods: ['A'] }).length, 1);
  assert.equal(filterRecords(rows, { priceMin: 150, priceMax: 250 }).length, 1);
  assert.equal(filterRecords(rows, { qualityMin: 6, qualityMax: 7 }).length, 2);
  assert.equal(filterRecords(rows, { bedrooms: '2' }).length, 1);
  assert.equal(filterRecords(rows, { area: [700, 1200] }).length, 1);
});
test('invalid ranges and an empty multi-select are empty', () => {
  assert.equal(filterRecords(rows, { priceMin: 300, priceMax: 100 }).length, 0);
  assert.equal(filterRecords(rows, { neighborhoods: [] }).length, 0);
});
test('empty inputs have explicit null statistics', () => {
  assert.equal(summary([]).median, null);
  assert.equal(modelMetrics([], 'ridge').mae_usd, null);
});
test('residual sign and denominator', () => {
  assert.equal(modelMetrics(rows, 'ridge').mae_usd, 10);
  assert.equal(modelMetrics(rows, 'ridge').bias_usd, 10);
});
test('reconstruct numeric standardization and reference coding', () => {
  const spec = {
    numeric: ['x'],
    categorical: ['c'],
    means: [10],
    scales: [2],
    category_levels: { c: ['A', 'B'] },
    intercept: 1,
    coefficients: [3, 4],
  };
  assert.deepEqual(designVector({ x: 12, c: 'B' }, spec), [1, 1]);
  assert.equal(predictLog({ x: 12, c: 'B' }, spec), 8);
});
test('feature distribution preserves total count', () => {
  assert.equal(
    featureDistribution(rows, 'GrLivArea').reduce((s, b) => s + b.n, 0),
    3,
  );
  assert.equal(featureDistribution(rows, 'Neighborhood')[0].n, 2);
});

// Averages are per transaction, not averages of neighbourhood averages.
test('yearly observed means use sale year and exact transaction counts', () => {
  const fixture = [
    { YearSold: 2006, YearBuilt: 2009, SalePrice: 100 },
    { YearSold: 2006, SalePrice: 300 },
    { YearSold: 2006, SalePrice: 500 },
    { YearSold: 2007, SalePrice: 900 },
  ];
  const result = yearlyPriceSummary(fixture);
  assert.deepEqual(
    result.map((r) => r.year),
    [2006, 2007, 2008, 2009, 2010],
  );
  assert.deepEqual(result[0], { year: 2006, n: 3, mean: 300 });
  assert.deepEqual(result[1], { year: 2007, n: 1, mean: 900 });
  assert.deepEqual(result[2], { year: 2008, n: 0, mean: null });
});
test('yearly means respond to the shared cohort and preserve missing years', () => {
  const fixture = [
    { ...rows[0], YearSold: 2006 },
    { ...rows[1], YearSold: 2006 },
    { ...rows[2], YearSold: 2008 },
  ];
  const result = yearlyPriceSummary(filterRecords(fixture, { neighborhoods: ['B'] }));
  assert.equal(result[0].mean, 200);
  assert.equal(result[2].mean, 300);
  assert.equal(
    result.reduce((n, r) => n + r.n, 0),
    2,
  );
  assert.ok(yearlyPriceSummary([]).every((r) => r.n === 0 && r.mean === null));
});

test('comparable houses exclude the selected house and respect exact price / tolerance', () => {
  const target = { id: '1', SalePrice: 100, GrLivArea: 1000 };
  const candidates = [
    target,
    { id: '2', SalePrice: 100, GrLivArea: 1100 },
    { id: '3', SalePrice: 110, GrLivArea: 900 },
    { id: '4', SalePrice: 111, GrLivArea: 1000 },
  ];
  assert.deepEqual(
    comparableHouses(candidates, target, { tolerance: 0 }).map((r) => r.id),
    ['2'],
  );
  assert.deepEqual(
    comparableHouses(candidates, target, { tolerance: 0.1 }).map((r) => r.id),
    ['2', '3'],
  );
});
test('comparable ranking is deterministic by price, area, then ID and capped', () => {
  const target = { id: '1', SalePrice: 200, GrLivArea: 1000 };
  const candidates = [
    { id: '12', SalePrice: 200, GrLivArea: 1100 },
    { id: '3', SalePrice: 200, GrLivArea: 1100 },
    { id: '9', SalePrice: 201, GrLivArea: 1000 },
  ];
  assert.deepEqual(
    comparableHouses(candidates, target, { tolerance: 0.1, limit: 2 }).map((r) => r.id),
    ['3', '12'],
  );
  assert.deepEqual(
    candidates.map((r) => r.id),
    ['12', '3', '9'],
  );
});
test('comparable search handles empty and invalid anchors without invented results', () => {
  assert.deepEqual(comparableHouses([], rows[0]), []);
  assert.deepEqual(comparableHouses(rows, null), []);
  assert.deepEqual(comparableHouses(rows, { id: 'x', SalePrice: 0 }), []);
  assert.deepEqual(comparableHouses(rows, rows[0], { tolerance: -0.1 }), []);
});

test('amenity comparisons distinguish source presence, absence and unknown', () => {
  const houses = [
    {
      id: 'yes',
      property: {
        facts: {
          'Central Air': 'Y',
          'Garage Cars': 2,
          'Garage Area': 500,
          'Total Bsmt SF': 1000,
          Fireplaces: 1,
          'Wood Deck SF': 100,
          'Pool Area': 50,
          'Open Porch SF': 20,
        },
      },
    },
    {
      id: 'no',
      property: {
        facts: {
          'Central Air': 'N',
          'Garage Cars': 0,
          'Garage Area': 0,
          'Total Bsmt SF': 0,
          Fireplaces: 0,
          'Wood Deck SF': 0,
          'Pool Area': 0,
          'Open Porch SF': 0,
          'Enclosed Porch': 0,
          '3Ssn Porch': 0,
          'Screen Porch': 0,
        },
      },
    },
    { id: 'unknown', property: { facts: {} } },
  ];
  for (const row of amenityComparison(houses))
    assert.deepEqual(
      row.cells.map((c) => c.available),
      [true, false, null],
    );
});
test('amenities use original facts instead of model-imputed display values', () => {
  const rows = amenityComparison([
    {
      id: 'x',
      GarageArea: 500,
      TotalBsmtSF: 1000,
      property: {
        facts: { 'Garage Area': null, 'Garage Cars': null, 'Total Bsmt SF': null },
      },
    },
  ]);
  assert.equal(rows.find((r) => r.key === 'garage').cells[0].available, null);
  assert.equal(rows.find((r) => r.key === 'basement').cells[0].available, null);
});
test('partial porch measurements do not invent absence or a complete total', () => {
  const rows = amenityComparison([
    { id: 'a', property: { facts: { 'Open Porch SF': 0 } } },
    { id: 'b', property: { facts: { 'Open Porch SF': 25 } } },
  ]);
  const porch = rows.find((r) => r.key === 'porch');
  assert.equal(porch.cells[0].available, null);
  assert.equal(porch.cells[1].available, true);
  assert.equal(porch.cells[1].detail, '25 sq ft recorded');
  assert.ok(amenityComparison([]).every((r) => r.cells.length === 0));
});

test('price by level: hand-computed means, steps and small-sample flag', () => {
  const data = [
    ...[100, 100, 100, 100, 100].map((SalePrice) => ({ SalePrice, OverallQual: 5 })),
    ...[150, 150, 150, 150, 150].map((SalePrice) => ({ SalePrice, OverallQual: 6 })),
    { SalePrice: 900, OverallQual: 9 },
  ];
  const levels = priceByLevel(data, 'OverallQual');
  assert.deepEqual(
    levels.map((l) => [l.level, l.n, l.reliable]),
    [
      [5, 5, true],
      [6, 5, true],
      [9, 1, false],
    ],
  );
  assert.equal(levels[1].stepPct, 50);
  assert.equal(levels[2].stepPct, null);
  assert.ok(Math.abs(averageStepPct(levels) - 50) < 1e-9);
});

test('ridge unit effect converts a standardized coefficient to percent per unit', () => {
  const spec = { numeric: ['A'], scales: [2], coefficients: [Math.log(1.1) * 2] };
  assert.ok(Math.abs(ridgeUnitEffectPct(spec, 'A') - 10) < 1e-9);
  assert.equal(ridgeUnitEffectPct(spec, 'B'), null);
});

test('price trend recovers an exact 5% annual growth', () => {
  const data = [];
  for (const year of [2006, 2007, 2008, 2009, 2010])
    for (let i = 0; i < 12; i++) {
      const SalePrice = 100000 * 1.05 ** (year - 2006);
      data.push({
        SalePrice,
        YearSold: year,
        predictions: { ridge: { log: Math.log(100000), usd: 100000 } },
      });
    }
  const t = priceTrend(data);
  assert.ok(Math.abs(t.annualPct - 5) < 1e-6);
  const p = t.projection.find((r) => r.year === 2012);
  assert.ok(Math.abs(p.level - 100000 * 1.05 ** 6) < 1);
  assert.ok(priceTrend(data.filter((r) => r.YearSold < 2008)).projection.length === 0);
});
