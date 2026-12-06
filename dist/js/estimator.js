/** Optional scenario form: one fixed Ridge model; no fitting in the browser. */
import { predictLog } from './core.js';
import { element, formatUSD } from './dom.js';
import { ESTIMATE_LABELS } from './labels.js';

export function createEstimator(spec) {
  let selectedHouse = null;
  let activeHouseId = null;

  function createInput(key, house) {
    const label = document.createElement('label');
    label.textContent = ESTIMATE_LABELS[key] || key;
    let input;

    if (spec.numeric.includes(key)) {
      input = document.createElement('input');
      input.type = 'number';
      input.step = 'any';
      input.min = [
        'OverallQual',
        'OverallCond',
        'KitchenQual',
        'GrLivArea',
        'LotArea',
      ].includes(key)
        ? '1'
        : '0';
      if (['OverallQual', 'OverallCond'].includes(key)) input.max = '10';
      if (key === 'KitchenQual') input.max = '5';
      if (key.startsWith('Year')) {
        input.min = '1800';
        input.max = '2010';
      }
    } else {
      input = document.createElement('select');
      const levels = [...new Set([...spec.category_levels[key], house[key]])].sort();
      for (const value of levels) {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = value;
        input.append(option);
      }
    }

    input.name = key;
    input.required = true;
    input.value = String(house[key]);
    label.append(input);
    return label;
  }

  function buildForm(house) {
    selectedHouse = house;
    activeHouseId = house.id;
    const fields = document.createDocumentFragment();
    for (const key of [...spec.numeric, ...spec.categorical])
      fields.append(createInput(key, house));
    element('estimate-inputs').replaceChildren(fields);
    element('estimate-value').textContent = formatUSD(house.predictions.ridge.usd);
    element('estimate-status').textContent =
      'Inputs start from the selected historical house.';
  }

  function submitScenario(event) {
    event.preventDefault();
    const form = element('estimate-form');
    const record = {};
    for (const key of spec.numeric) {
      record[key] = Number(form.elements.namedItem(key).value);
      if (!Number.isFinite(record[key])) {
        element('estimate-status').textContent = 'Enter finite values for every feature.';
        return;
      }
    }
    for (const key of spec.categorical) record[key] = form.elements.namedItem(key).value;

    const estimate = Math.exp(predictLog(record, spec));
    if (!Number.isFinite(estimate) || estimate <= 0) {
      element('estimate-status').textContent =
        'These feature values are outside the supported numerical range.';
      return;
    }
    element('estimate-value').textContent = formatUSD(estimate);
    element('estimate-status').textContent =
      'Scenario estimate · historical USD · one fixed Ridge model. The comparable-house list still uses the selected actual sale price.';
  }

  element('estimate-form').addEventListener('submit', submitScenario);
  element('reset-estimate').addEventListener('click', () => {
    if (selectedHouse) buildForm(selectedHouse);
  });

  return {
    showHouse(house) {
      if (activeHouseId !== house.id) buildForm(house);
    },
    reset() {
      selectedHouse = null;
      activeHouseId = null;
      element('optional-estimate').open = false;
    },
  };
}
