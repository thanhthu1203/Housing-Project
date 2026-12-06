/** Load the same dashboard payload in server and standalone-file modes. */
export async function loadDashboard() {
  const embedded = document.getElementById('embedded-data');
  if (embedded) return JSON.parse(embedded.textContent);

  const response = await fetch('data/dashboard.json');
  if (!response.ok) throw new Error(`Local dataset HTTP ${response.status}`);
  return response.json();
}
