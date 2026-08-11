/* Customer master page logic. */

async function loadCustomers() {
  const result = await apiRequest("/customers");
  const tbody = document.querySelector("#customers-table tbody");
  tbody.innerHTML = result.customers
    .map(
      (customer) => `
      <tr>
        <td>${customer.code}</td>
        <td>${customer.name}</td>
        <td>${customer.tin || "–"}</td>
        <td>${customer.credit_terms_days} days</td>
        <td class="num">${statusBadge(customer.status)}</td>
      </tr>`
    )
    .join("");

  TableUtils.init("customers-table");
}

document.getElementById("customer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runAction(async () => {
    const payload = {
      code: document.getElementById("cust-code").value.trim(),
      name: document.getElementById("cust-name").value.trim(),
      tin: document.getElementById("cust-tin").value.trim() || null,
      address: document.getElementById("cust-address").value.trim() || null,
      contact_number: document.getElementById("cust-contact").value.trim() || null,
      email: document.getElementById("cust-email").value.trim() || null,
      credit_terms_days: Number(document.getElementById("cust-terms").value),
    };
    await apiRequest("/customers", "POST", payload);
    toast(`Customer ${payload.code} created`);
    event.target.reset();
    await loadCustomers();
  });
});

runAction(loadCustomers);
