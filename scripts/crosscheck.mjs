import fs from 'node:fs';
import { predictLog, modelMetrics } from '../dist/js/core.js';
const data = JSON.parse(
  fs.readFileSync(new URL('../data/processed/dashboard.json', import.meta.url)),
);
const checks = [];
for (const key of ['ridge']) {
  const errors = data.records.map((r) =>
    Math.abs(predictLog(r, data.linear_specs[key]) - r.predictions[key].log),
  );
  const max = Math.max(...errors);
  if (max > 1e-6) throw Error(`${key} prediction cross-check failed: ${max}`);
  const metrics = modelMetrics(
      data.records.filter((r) => r.split === 'test'),
      key,
    ),
    python = data.models[key].test;
  for (const name of ['rmse_log', 'r2_log', 'mae_usd', 'mdape_pct'])
    if (Math.abs(metrics[name] - python[name]) > 1e-6)
      throw Error('Metric mismatch ' + name);
  checks.push({
    model: key,
    n: data.records.length,
    max_absolute_log_error: max,
    example: {
      id: data.records[0].id,
      python: data.records[0].predictions[key].log,
      javascript: predictLog(data.records[0], data.linear_specs[key]),
    },
  });
}
const result = { status: 'pass', tolerance_log: 1e-6, checks };
fs.writeFileSync(
  new URL('../docs/crosscheck.json', import.meta.url),
  JSON.stringify(result, null, 2) + '\n',
);
console.log(JSON.stringify(result, null, 2));
