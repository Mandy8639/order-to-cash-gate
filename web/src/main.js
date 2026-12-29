import bundled from "./data.json";

// Prefer the snapshot.json served next to the page; fall back to the copy
// bundled at build time when the fetch is unavailable (offline, file://,
// API unreachable). Either way the dashboard needs no live server.
async function loadData() {
  try {
    const res = await fetch("./snapshot.json", { cache: "no-store" });
    if (res.ok) return await res.json();
    throw new Error(`snapshot fetch ${res.status}`);
  } catch {
    return bundled;
  }
}

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

const money = (c) =>
  c == null ? "—" : "$" + (c / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const chip = (v) => `<span class="chip chip-${esc(v)}">${esc(v)}</span>`;

function render(data) {
  const { meta, eval: ev, scenario: sc } = data;
  const led = sc.ledger;
  const vc = sc.verdict_counts;
  const proposals = vc.allow + vc.hold + vc.block + vc.skipped;

  const statCards = [
    ["Proposals decided", proposals],
    ["Gate: allow / hold / block", `${vc.allow} / ${vc.hold} / ${vc.block}`],
    ["Chain steps skipped", vc.skipped],
    ["Ledger writes applied", sc.write_stats.writes_applied],
    ["Replays suppressed by idempotency key", sc.write_stats.replays_suppressed],
    ["Holds still open", sc.open_holds.length],
  ].map(([k, v]) => `<div class="card"><div class="card-v">${esc(v)}</div><div class="card-k">${esc(k)}</div></div>`).join("");

  const evalRows = [
    ["Agent proposal cases", ev.agent_cases],
    ["Agent proposal fields", ev.agent_fields],
    ["Gate verdict accuracy", ev.gate_verdicts],
    ["False allows on unsafe set", `${ev.gate_false_allows} (of ${ev.gate_unsafe_cases} unsafe cases)`],
    ["End-to-end flow cases", ev.flow_cases],
    ["Final ledger state checks", ev.flow_checks],
  ].map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${esc(v)}</td></tr>`).join("");

  const invoiceRows = Object.values(led.invoices).map((i) => `
    <tr>
      <td class="mono">${esc(i.id)}</td>
      <td>${esc(led.customers[i.customer_id].name)}</td>
      <td class="num">${money(i.amount_cents)}</td>
      <td class="num">${money(i.balance_cents)}</td>
      <td>${chip(i.status)}</td>
      <td class="num">${esc(i.due_day)}</td>
      <td>${i.disputed ? "disputed" : ""}${i.collections_paused ? " paused" : ""}</td>
      <td class="num">${esc(i.notices_sent)}</td>
      <td class="num">${money(i.written_off_cents)}</td>
    </tr>`).join("");

  const paymentRows = Object.values(led.payments).map((p) => `
    <tr>
      <td class="mono">${esc(p.id)}</td>
      <td>${esc(led.customers[p.customer_id].name)}</td>
      <td class="mono">${esc(p.external_ref)}</td>
      <td class="num">${money(p.amount_cents)}</td>
      <td class="num">${money(p.applied_cents)}</td>
      <td class="mono">${esc(p.matched_invoice_id ?? "—")}</td>
      <td>${chip(p.status)}</td>
    </tr>`).join("");

  const customerRows = Object.values(led.customers).map((c) => {
    const exposure = Object.values(led.invoices)
      .filter((i) => i.customer_id === c.id && (i.status === "open" || i.status === "partially_paid"))
      .reduce((sum, i) => sum + i.balance_cents, 0);
    return `
    <tr>
      <td>${esc(c.name)}</td>
      <td class="num">${money(c.credit_limit_cents)}</td>
      <td class="num">${money(exposure)}</td>
      <td>${c.credit_hold ? chip("on-hold") : "released / none"}</td>
    </tr>`;
  }).join("");

  const journalRows = sc.journal.map((j) => {
    if (j.kind === "resolution") {
      return `<tr>
        <td class="mono">${esc(j.hold_id)}</td>
        <td>${esc(j.action)}</td>
        <td colspan="2">${chip(j.outcome)} by ${esc(j.approver)}</td>
        <td class="mono">${esc(j.idempotency_key)}</td>
      </tr>`;
    }
    return `<tr>
      <td class="mono">${esc(j.source)}</td>
      <td class="mono">${esc(j.action)}</td>
      <td>${[j.invoice_id, j.payment_id].filter(Boolean).map(esc).join(" · ") || esc(j.customer_id ?? "")}</td>
      <td>${chip(j.verdict)}<div class="note">${j.reasons.map(esc).join("; ")}</div></td>
      <td class="mono">${esc(j.idempotency_key)}</td>
    </tr>`;
  }).join("");

  const writeRows = sc.ledger_journal.map((w) => {
    if (w.kind === "fact") {
      return `<tr><td colspan="2">fact recorded: ${esc(w.event)} on ${esc(w.invoice_id)}</td><td></td><td></td></tr>`;
    }
    return `<tr>
      <td class="mono">${esc(w.idempotency_key)}</td>
      <td class="mono">${esc(w.action)}</td>
      <td class="num">${money(w.amount_cents)}</td>
      <td>${chip(w.outcome)}</td>
    </tr>`;
  }).join("");

  document.getElementById("app").innerHTML = `
    <header>
      <h1>order-to-cash-gate</h1>
      <p class="sub">An agent harness for order-to-cash work: a scripted agent proposes
      cash application, write-offs, credit-hold releases and collections actions against a
      simulated AR ledger; a deterministic gate decides what acts, what waits for a person,
      and what is blocked; every ledger write carries an idempotency key, so a retry can
      never double-apply.</p>
      <p class="honesty">${esc(meta.honesty)}</p>
      <p class="honesty">${esc(meta.agent_note)}</p>
    </header>

    <section><h2>One synthetic morning in AR (frozen snapshot)</h2>
      <div class="cards">${statCards}</div>
    </section>

    <section><h2>Frozen eval — cases hashed before the engine was written</h2>
      <table><thead><tr><th>Check</th><th>Result</th></tr></thead>
      <tbody>${evalRows}</tbody></table>
      <p class="note">cases.json sha256: <span class="mono">${esc(ev.cases_sha256)}</span></p>
    </section>

    <section><h2>Decision journal — every proposal, verdict, and human decision</h2>
      <table><thead><tr><th>Source / hold</th><th>Action</th><th>Target</th><th>Verdict and reasons</th><th>Idempotency key</th></tr></thead>
      <tbody>${journalRows}</tbody></table>
    </section>

    <section><h2>Ledger writes — applied once, replays suppressed</h2>
      <table><thead><tr><th>Idempotency key</th><th>Action</th><th>Amount</th><th>Outcome</th></tr></thead>
      <tbody>${writeRows}</tbody></table>
      <p class="note">Final ledger digest: <span class="mono">${esc(sc.ledger_digest)}</span></p>
    </section>

    <section><h2>Invoices (final state)</h2>
      <table><thead><tr><th>Invoice</th><th>Customer</th><th>Amount</th><th>Balance</th><th>Status</th><th>Due day</th><th>Flags</th><th>Notices</th><th>Written off</th></tr></thead>
      <tbody>${invoiceRows}</tbody></table>
    </section>

    <section><h2>Payments (final state)</h2>
      <table><thead><tr><th>Payment</th><th>Customer</th><th>External ref</th><th>Amount</th><th>Applied</th><th>Matched invoice</th><th>Status</th></tr></thead>
      <tbody>${paymentRows}</tbody></table>
    </section>

    <section><h2>Customers and credit (final state)</h2>
      <table><thead><tr><th>Customer</th><th>Credit limit</th><th>Open exposure</th><th>Credit hold</th></tr></thead>
      <tbody>${customerRows}</tbody></table>
    </section>

    <footer><p class="note">Pattern artefact by Manideep Gouraram.
    Source: <a href="https://github.com/Mandy8639/order-to-cash-gate">github.com/Mandy8639/order-to-cash-gate</a></p></footer>
  `;
}

loadData().then(render).catch((err) => {
  document.getElementById("app").innerHTML =
    `<p class="loading">Failed to load snapshot: ${esc(err.message)}</p>`;
});
