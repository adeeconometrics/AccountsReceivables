/* Aging report page logic: data view + PDF download. */

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

async function loadAging() {
  const asOf = document.getElementById("aging-asof").value || todayIso();
  const report = await apiRequest(`/reports/aging?as_of=${asOf}`);

  const summaryBody = document.querySelector("#aging-summary-table tbody");
  summaryBody.innerHTML = report.customer_summaries
    .map(
      (summary) => `
      <tr>
        <td>${summary.name} <span class="hint">(${summary.code})</span></td>
        <td class="num">${formatMoney(summary.buckets["0_30"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["31_60"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["61_90"] || 0)}</td>
        <td class="num">${formatMoney(summary.buckets["over_90"] || 0)}</td>
        <td class="num">${formatMoney(summary.total)}</td>
      </tr>`
    )
    .join("");
  const summaryFoot = document.querySelector("#aging-summary-table tfoot");
  summaryFoot.innerHTML = `
    <tr class="total-row">
      <td><strong>Grand total</strong></td>
      <td class="num"><strong>${formatMoney(report.totals["0_30"] || 0)}</strong></td>
      <td class="num"><strong>${formatMoney(report.totals["31_60"] || 0)}</strong></td>
      <td class="num"><strong>${formatMoney(report.totals["61_90"] || 0)}</strong></td>
      <td class="num"><strong>${formatMoney(report.totals["over_90"] || 0)}</strong></td>
      <td class="num"><strong>${formatMoney(
        Object.values(report.totals).reduce((sum, value) => sum + value, 0)
      )}</strong></td>
    </tr>`;
  TableUtils.init("aging-summary-table", { order: [[0, "asc"]] });

  const detailBody = document.querySelector("#aging-detail-table tbody");
  detailBody.innerHTML = report.rows
    .map(
      (row) => `
      <tr>
        <td>${row.invoice_number}</td>
        <td>${row.customer_name}</td>
        <td>${formatDate(row.due_date)}</td>
        <td class="num">${row.days_overdue}</td>
        <td>${report.bucket_labels[row.bucket]}</td>
        <td class="num">${formatMoney(row.balance)}</td>
      </tr>`
    )
    .join("");

  TableUtils.init("aging-detail-table");
}

document.getElementById("aging-refresh").addEventListener("click", () =>
  runAction(loadAging)
);

document.getElementById("aging-pdf").addEventListener("click", () =>
  runAction(async () => {
    const asOf = document.getElementById("aging-asof").value || todayIso();
    await _downloadPDFReport(`/reports/aging/pdf?as_of=${asOf}`, `aging_${asOf}.pdf`);
  })
);

runAction(loadAging);
