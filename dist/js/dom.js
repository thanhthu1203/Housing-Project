/** Small DOM and number-formatting helpers shared by the UI modules. */
export const element = (id) => document.getElementById(id);

const dollarFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  maximumFractionDigits: 0,
});
export const formatUSD = (value) =>
  value == null ? 'N/A' : dollarFormatter.format(value);
export const formatInteger = (value) => value.toLocaleString('en-US');
export const formatRecorded = (value) => (value == null ? 'Not recorded' : String(value));
export const formatSourceNumber = (value) =>
  value == null ? 'Not recorded' : formatInteger(Number(value));

/** Replace table rows using textContent, keeping source values as plain text. */
export function fillTable(id, rows) {
  const fragment = document.createDocumentFragment();
  for (const values of rows) {
    const row = document.createElement('tr');
    for (const value of values) row.append(textCell(value));
    fragment.append(row);
  }
  element(id).replaceChildren(fragment);
}

export function textCell(value, tag = 'td') {
  const cell = document.createElement(tag);
  cell.textContent = String(value);
  return cell;
}
