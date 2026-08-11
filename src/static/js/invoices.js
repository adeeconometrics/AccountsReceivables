/* Invoice page logic: line-item editor, draft creation, issue/void/PDF actions. */

const linesTbody = document.querySelector("#lines-table tbody");

function addLineRow() {
  const row = document.createElement("tr");
  row.innerHTML = `
    <td><input type="text" class="line-desc" placeholder="Description"></td>
    <td class="num"><input type="number" class="line-qty" value="1" min="0.01" step="0.01"></td>
    <td class="num"><input type="number" class="line-price" value="0" min="0" step="0.01"></td>
    <td class="num line-amount">–</td>
    <td><button type="button" class="btn small line-remove">✕</button></td>`;
  const update = () => {
    const qty = Number(row.querySelector(".line-qty").value) || 0;
    const price = Number(row.querySelector(".line-price").value) || 0;
    row.querySelector(".line-amount").textContent = formatMoney(qty * price);
  };
  row.querySelector(".line-qty").addEventListener("input", update);
  row.querySelector(".line-price").addEventListener("input", update);
  row.querySelector(".line-remove").addEventListener("click", () => row.remove());
  linesTbody.appendChild(row);
  update();
}

async function loadCustomers() {
  const result = await apiRequest("/customers");
  const options = result.customers
    .map((customer) => `<option value="${customer.id}">${customer.code} — ${customer.name}</option>`)
    .join("");
  document.getElementById("inv-customer").innerHTML = options;
}

async function loadInvoices() {
  const result = await apiRequest("/invoices");
  const customers = await apiRequest("/customers");
  const customerById = Object.fromEntries(customers.customers.map((c) => [c.id, c]));

  const tbody = document.querySelector("#invoices-table tbody");
  tbody.innerHTML = result.invoices
    .map((invoice) => {
      const customer = customerById[invoice.customer_id];
      const actions = [];
      if (invoice.status === "draft") {
        actions.push(
          `<button class="btn small" data-action="issue" data-id="${invoice.id}">Issue</button>`
        );
      }
      if (["issued", "partially_paid"].includes(invoice.status)) {
        actions.push(
          `<button class="btn small" data-action="void" data-id="${invoice.id}">Void</button>`
        );
      }
      actions.push(
        `<button class="btn small" data-action="pdf" data-id="${invoice.id}" data-name="${invoice.invoice_number}">PDF</button>`
      );
      return `
      <tr>
        <td>${invoice.invoice_number}</td>
        <td>${customer ? customer.name : "–"}</td>
        <td>${formatDate(invoice.invoice_date)}</td>
        <td>${formatDate(invoice.due_date)}</td>
        <td>${statusBadge(invoice.status)}</td>
        <td class="num">${formatMoney(invoice.total_amount)}</td>
        <td class="num">${formatMoney(invoice.balance)}</td>
        <td>${actions.join(" ")}</td>
      </tr>`;
    })
    .join("");

  tbody.querySelectorAll("[data-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      await runAction(async () => {
        if (button.dataset.action === "pdf") {
          await _downloadPDFReport(
            `/invoices/${button.dataset.id}/pdf`,
            `${button.dataset.name}.pdf`
          );
          return;
        }
        await apiRequest(`/invoices/${button.dataset.id}/${button.dataset.action}`, "POST");
        toast(`Invoice ${button.dataset.action}d`);
        await loadInvoices();
      });
    });
  });

  TableUtils.init("invoices-table");
}

document.getElementById("add-line").addEventListener("click", addLineRow);
addLineRow();

document.getElementById("invoice-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runAction(async () => {
    const lines = Array.from(linesTbody.querySelectorAll("tr")).map((row) => {
      const quantity = Number(row.querySelector(".line-qty").value);
      const unit_price = Number(row.querySelector(".line-price").value);
      return {
        description: row.querySelector(".line-desc").value.trim(),
        quantity,
        unit_price,
        amount: quantity * unit_price, // recomputed server-side; required by DTO
        gl_account_code: "4100",
      };
    });
    if (lines.some((line) => !line.description || line.quantity <= 0)) {
      throw new Error("Each line needs a description and a positive quantity");
    }
    const payload = {
      customer_id: document.getElementById("inv-customer").value,
      invoice_date: `${document.getElementById("inv-date").value}T00:00:00`,
      due_date: `${document.getElementById("inv-due").value}T00:00:00`,
      lines,
      remarks: document.getElementById("inv-remarks").value.trim() || null,
    };
    const invoice = await apiRequest("/invoices", "POST", payload);
    toast(`Draft ${invoice.invoice_number} created`);
    event.target.reset();
    await loadInvoices();
  });
});

runAction(async () => {
  await Promise.all([loadCustomers(), loadInvoices()]);
});
