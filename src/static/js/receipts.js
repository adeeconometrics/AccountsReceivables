/* Collections page logic: record payments, list receipts. */

async function loadCustomers() {
  const result = await apiRequest("/customers");
  const options = result.customers
    .map((customer) => `<option value="${customer.id}">${customer.code} — ${customer.name}</option>`)
    .join("");
  document.getElementById("rcpt-customer").innerHTML = options;
}

async function loadReceipts() {
  const result = await apiRequest("/receipts");
  const customers = await apiRequest("/customers");
  const customerById = Object.fromEntries(customers.customers.map((c) => [c.id, c]));

  const tbody = document.querySelector("#receipts-table tbody");
  tbody.innerHTML = result.receipts
    .map((receipt) => {
      const allocated = receipt.allocations.reduce((sum, alloc) => sum + alloc.amount, 0);
      const customer = customerById[receipt.customer_id];
      return `
      <tr>
        <td>${receipt.receipt_number}</td>
        <td>${customer ? customer.name : "–"}</td>
        <td>${formatDate(receipt.payment_date)}</td>
        <td class="num">${formatMoney(receipt.amount)}</td>
        <td class="num">${formatMoney(allocated)}</td>
        <td class="num">${formatMoney(receipt.unallocated_amount)}</td>
      </tr>`;
    })
    .join("");

  TableUtils.init("receipts-table");
}

document.getElementById("receipt-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runAction(async () => {
    const payload = {
      customer_id: document.getElementById("rcpt-customer").value,
      payment_date: `${document.getElementById("rcpt-date").value}T00:00:00`,
      amount: Number(document.getElementById("rcpt-amount").value),
      remarks: document.getElementById("rcpt-remarks").value.trim() || null,
    };
    const receipt = await apiRequest("/receipts", "POST", payload);
    toast(`${receipt.receipt_number} recorded`);
    event.target.reset();
    await loadReceipts();
  });
});

runAction(async () => {
  await Promise.all([loadCustomers(), loadReceipts()]);
});
