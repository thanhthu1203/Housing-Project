/** Property facts, recorded sale and transparent same-price comparisons. */
import { comparableHouses, amenityComparison } from './core.js';
import { renderAmenityComparison, clearChart } from './charts.js';
import {
  element,
  fillTable,
  textCell,
  formatUSD,
  formatInteger,
  formatRecorded,
  formatSourceNumber,
} from './dom.js';
import { HOUSE_STYLES, BUILDING_TYPES, SALE_TYPES, SALE_CONDITIONS } from './labels.js';

/** Return display labels and values without replacing unknown facts with model inputs. */
function overviewEntries(row) {
  const facts = row.property.facts;
  const number = formatSourceNumber;
  const recorded = formatRecorded;
  const styles = HOUSE_STYLES;
  const types = BUILDING_TYPES;
  return [
    ['Bedrooms above ground', number(facts['Bedroom AbvGr'])],
    ['Rooms excluding bathrooms', number(facts['TotRms AbvGrd'])],
    [
      'Full / half bathrooms above ground',
      `${number(facts['Full Bath'])} / ${number(facts['Half Bath'])}`,
    ],
    ['Neighbourhood', row.Neighborhood],
    ['Recorded city', row.property.location],
    ['Age at sale', `${row.AgeAtSale} years`],
    [
      'Year built / remodelled',
      `${recorded(facts['Year Built'])} / ${recorded(facts['Year Remod/Add'])}`,
    ],
    ['Material / finish quality', `${number(facts['Overall Qual'])} / 10`],
    ['Overall condition', `${number(facts['Overall Cond'])} / 10`],
    ['Living area', `${number(facts['Gr Liv Area'])} sq ft`],
    ['Lot area', `${number(facts['Lot Area'])} sq ft`],
    [
      'Basement area',
      facts['Total Bsmt SF'] == null
        ? 'Not recorded'
        : `${number(facts['Total Bsmt SF'])} sq ft`,
    ],
    [
      'Garage capacity / area',
      `${number(facts['Garage Cars'])} cars / ${number(facts['Garage Area'])} sq ft`,
    ],
    ['House style', styles[facts['House Style']] || recorded(facts['House Style'])],
    ['Building type', types[facts['Bldg Type']] || recorded(facts['Bldg Type'])],
    ['Parcel identifier', row.property.parcel_id],
  ];
}

function renderHeader(house, visibleRows) {
  element('house-title').textContent = `House ${house.id} · ${house.Neighborhood}`;
  element('house-split').textContent = 'RECORDED SALE';
  element('house-features').textContent =
    `${formatUSD(house.SalePrice)} observed sale · ${house.property.location} · neighbourhood ${house.Neighborhood}. Ages and prices refer to the recorded historical sale.`;
  element('house-filter-note').textContent = visibleRows.some(
    (row) => row.id === house.id,
  )
    ? 'This house matches the current dashboard filters.'
    : 'This profile is outside the current dashboard filters. Your chart filters remain in place.';
}

function renderOverview(house) {
  const fragment = document.createDocumentFragment();
  for (const [label, value] of overviewEntries(house)) {
    const item = document.createElement('div');
    const term = document.createElement('dt');
    const description = document.createElement('dd');
    term.textContent = label;
    description.textContent = value;
    item.append(term, description);
    fragment.append(item);
  }
  element('house-facts').replaceChildren(fragment);
}

function renderRecordedSale(house) {
  const sale = house.property.sale_history[0];
  const date = new Intl.DateTimeFormat('en-US', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(sale.year, sale.month - 1, 1)));
  const container = document.createElement('div');
  const title = document.createElement('strong');
  const description = document.createElement('p');
  title.textContent = `${date} · ${formatUSD(sale.price)}`;
  description.textContent = `${SALE_TYPES[String(sale.sale_type).trim()] || sale.sale_type} · ${SALE_CONDITIONS[sale.sale_condition] || sale.sale_condition}`;
  container.append(title, description);
  element('sale-history').replaceChildren(container);
}

function renderSourceAttributes(house) {
  const facts = house.property.facts;
  const ungroupedNumbers = [
    'PID',
    'Order',
    'Year Built',
    'Year Remod/Add',
    'Garage Yr Blt',
    'Mo Sold',
    'Yr Sold',
  ];
  const rows = Object.entries(facts).map(([label, value]) => [
    label,
    value == null
      ? 'Not recorded'
      : typeof value === 'number' && !ungroupedNumbers.includes(label)
        ? formatSourceNumber(value)
        : String(value),
  ]);
  fillTable('house-attributes-body', rows);
  element('house-attributes-caption').textContent =
    `All ${Object.keys(facts).length} original fields for this source record; missing fields are shown as Not recorded. Category codes follow the source dictionary.`;
}

function renderAmenityTable(houses, amenities) {
  const headings = document.createDocumentFragment();
  headings.append(textCell('Amenity', 'th'));
  for (const house of houses)
    headings.append(
      textCell(`${house.id === houses[0].id ? 'Selected' : 'House'} #${house.id}`, 'th'),
    );
  element('amenity-table-head').replaceChildren(headings);
  fillTable(
    'amenity-table-body',
    amenities.map((row) => [
      row.label,
      ...row.cells.map(
        (cell) =>
          `${cell.available === true ? 'Yes' : cell.available === false ? 'No' : 'Unknown'} · ${cell.detail}`,
      ),
    ]),
  );
}

function renderComparisonTable(houses, onSelectHouse) {
  const selected = houses[0];
  const body = document.createDocumentFragment();
  for (const house of houses) {
    const row = document.createElement('tr');
    const action = document.createElement('td');
    if (house.id === selected.id) {
      row.className = 'comparison-selected';
      action.textContent = `Selected #${house.id}`;
    } else {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'open-house';
      button.dataset.houseId = house.id;
      button.textContent = `Open #${house.id}`;
      button.addEventListener('click', () => onSelectHouse(house.id));
      action.append(button);
    }
    row.append(action);
    const difference =
      ((house.SalePrice - selected.SalePrice) / selected.SalePrice) * 100;
    const values = [
      formatUSD(house.SalePrice),
      `${difference >= 0 ? '+' : ''}${difference.toFixed(1)}%`,
      house.BedroomAbvGr,
      house.TotRmsAbvGrd,
      house.FullBath,
      house.Neighborhood,
      formatInteger(house.GrLivArea),
      `${house.OverallQual}/10`,
      `${house.AgeAtSale} years`,
      house.YearSold,
    ];
    for (const value of values) row.append(textCell(value));
    body.append(row);
  }
  element('comparable-body').replaceChildren(body);
}

function clearProfile() {
  element('house-title').textContent = 'Select a historical sale.';
  element('house-features').textContent =
    'Select a house to inspect its source facts, recorded sale and similarly priced alternatives.';
  element('house-split').textContent = 'NO HOUSE SELECTED';
  clearChart('amenities');
  return { peers: [], amenities: [] };
}

/** Keep profile rendering independent from filter-event wiring and model estimation. */
export function createPropertyPanel({ data, estimator, onSelectHouse }) {
  const recordsById = new Map(data.records.map((house) => [house.id, house]));
  return {
    render({ selectedId, visibleRows, tolerance, candidateScope }) {
      const house = recordsById.get(selectedId);
      element('house-content').hidden = !house;
      if (!house) return clearProfile();

      renderHeader(house, visibleRows);
      renderOverview(house);
      renderRecordedSale(house);
      renderSourceAttributes(house);
      estimator.showHouse(house);
      element('house-prediction-note').textContent =
        (house.split === 'test'
          ? 'Held out during fitting. '
          : 'Training record: this estimate is in sample. ') +
        'One fixed Ridge model. This historical estimate is not a transaction appraisal.';

      const candidates = candidateScope === 'all' ? data.records : visibleRows;
      const peers = comparableHouses(candidates, house, { tolerance, limit: 6 });
      const lower = house.SalePrice * (1 - tolerance);
      const upper = house.SalePrice * (1 + tolerance);
      element('comparable-description').textContent =
        `${peers.length} alternatives shown · ${tolerance === 0 ? 'same observed price' : `price window ${formatUSD(lower)}–${formatUSD(upper)}`} · candidate scope: ${candidates.length} ${candidateScope === 'all' ? 'source sales' : 'matching sales'}. Different sale years and house characteristics can affect comparisons.`;
      element('comparable-empty').hidden = peers.length > 0;

      const houses = [house, ...peers];
      const amenities = amenityComparison(houses);
      renderAmenityComparison(houses, amenities, onSelectHouse);
      renderAmenityTable(houses, amenities);
      renderComparisonTable(houses, onSelectHouse);
      return { peers, amenities };
    },
  };
}
