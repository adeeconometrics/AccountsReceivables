/* Dashboard page logic: counts + aging at a glance. */

async function loadDashboard() {
  const [customers, invoices, receipts, aging] = await Promise.all([
    apiRequest("/customers"),
    apiRequest("/invoices"),
    apiRequest("/receipts"),
    apiRequest("/reports/aging"),
  ]);

  document.getElementById("count-customers").textContent = customers.count;
  document.getElementById("count-invoices").textContent = invoices.count;

  const totalOutstanding = Object.values(aging.totals).reduce((sum, value) => sum + value, 0);
  const overdue =
    (aging.totals["31_60"] || 0) + (aging.totals["61_90"] || 0) + (aging.totals["over_90"] || 0);
  document.getElementById("total-outstanding").textContent = formatMoney(totalOutstanding);
  document.getElementById("total-overdue").textContent = formatMoney(overdue);

  const tbody = document.querySelector("#aging-table tbody");
  tbody.innerHTML = aging.customer_summaries
    .map(
      (summary) => `
      <tr>
        <td>${summary.name}</td>
        <td class="num">${formatMoney(summary.buckets["0_30"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["31_60"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["61_90"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["over_90"] || 0)}</td>
        <td class="num">${formatMoney(summary.total)}</td>
      </tr>`
    )
    .join("");

  TableUtils.init("aging-table", { order: [[0, "asc"]] });
}

runAction(loadDashboard);
