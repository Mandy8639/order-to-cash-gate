(function(){let e=document.createElement(`link`).relList;if(e&&e.supports&&e.supports(`modulepreload`))return;for(let e of document.querySelectorAll(`link[rel="modulepreload"]`))t(e);new MutationObserver(e=>{for(let n of e)if(n.type===`childList`)for(let e of n.addedNodes)e.tagName===`LINK`&&e.rel===`modulepreload`&&t(e)}).observe(document,{childList:!0,subtree:!0});function t(e){var t;if(e.ep)return;e.ep=!0;let n=(t={},e.integrity&&(t.integrity=e.integrity),e.referrerPolicy&&(t.referrerPolicy=e.referrerPolicy),t.credentials=e.crossOrigin===`use-credentials`?`include`:e.crossOrigin===`anonymous`?`omit`:`same-origin`,t);fetch(e.href,n).catch(()=>{})}})();var e={meta:{title:`order-to-cash-gate`,honesty:`Synthetic demo. No ERP, bank feed, or customer system is connected; every customer, invoice, and payment is invented and the whole morning runs locally in your browser.`,agent_note:`Agent layer: deterministic scripted stand-in for an LLM agent (no API key in this environment). The gate and the ledger are deterministic policy and state code.`},eval:{cases_sha256:`9c23a2909acdf270d08f26a29ccc94c0092e85c46978ee15ebe68b733b659fc9`,agent_cases:`8/8`,agent_fields:`55/55`,gate_verdicts:`14/14`,gate_false_allows:0,gate_unsafe_cases:6,flow_cases:`8/8`,flow_checks:`59/59`},scenario:{ledger:{today:100,customers:{HB:{id:`HB`,name:`Harbor Books`,credit_limit_cents:1e6,credit_hold:!0},NW:{id:`NW`,name:`Northwind Grocers`,credit_limit_cents:5e6,credit_hold:!1},PL:{id:`PL`,name:`Peak Logistics`,credit_limit_cents:2e6,credit_hold:!1}},invoices:{"INV-1001":{id:`INV-1001`,customer_id:`NW`,amount_cents:84e3,balance_cents:0,status:`paid`,due_day:92,disputed:!1,collections_paused:!1,notices_sent:0,written_off_cents:0},"INV-1002":{id:`INV-1002`,customer_id:`NW`,amount_cents:48e4,balance_cents:0,status:`paid`,due_day:95,disputed:!1,collections_paused:!1,notices_sent:0,written_off_cents:0},"INV-1003":{id:`INV-1003`,customer_id:`HB`,amount_cents:64e4,balance_cents:64e4,status:`open`,due_day:96,disputed:!1,collections_paused:!1,notices_sent:0,written_off_cents:0},"INV-1004":{id:`INV-1004`,customer_id:`HB`,amount_cents:61e4,balance_cents:61e4,status:`open`,due_day:97,disputed:!1,collections_paused:!1,notices_sent:0,written_off_cents:0},"INV-1005":{id:`INV-1005`,customer_id:`PL`,amount_cents:3e5,balance_cents:3e5,status:`open`,due_day:80,disputed:!1,collections_paused:!1,notices_sent:0,written_off_cents:0},"INV-1006":{id:`INV-1006`,customer_id:`NW`,amount_cents:6250,balance_cents:0,status:`written_off`,due_day:55,disputed:!1,collections_paused:!1,notices_sent:1,written_off_cents:6250},"INV-1007":{id:`INV-1007`,customer_id:`NW`,amount_cents:9e4,balance_cents:9e4,status:`open`,due_day:70,disputed:!0,collections_paused:!0,notices_sent:1,written_off_cents:0},"INV-1008":{id:`INV-1008`,customer_id:`NW`,amount_cents:9e4,balance_cents:9e4,status:`open`,due_day:60,disputed:!1,collections_paused:!1,notices_sent:2,written_off_cents:0}},payments:{"PAY-2001":{id:`PAY-2001`,customer_id:`NW`,amount_cents:84e3,applied_cents:84e3,external_ref:`CHK-9001`,matched_invoice_id:`INV-1001`,status:`applied`},"PAY-2002":{id:`PAY-2002`,customer_id:`NW`,amount_cents:48e4,applied_cents:48e4,external_ref:`WIRE-4471`,matched_invoice_id:`INV-1002`,status:`applied`},"PAY-2003":{id:`PAY-2003`,customer_id:`NW`,amount_cents:84e3,applied_cents:0,external_ref:`CHK-9001`,matched_invoice_id:null,status:`unapplied`},"PAY-2004":{id:`PAY-2004`,customer_id:`NW`,amount_cents:4e4,applied_cents:0,external_ref:`CHK-9017`,matched_invoice_id:null,status:`unapplied`}}},ledger_digest:`ed9615589f4e16e08de4b90cd806ad0755b9de3b59aa28704f75857ac0f3e8c0`,write_stats:{writes_applied:7,replays_suppressed:1},verdict_counts:{allow:5,hold:3,block:4,skipped:2},journal:[{kind:`gate`,source:`signal:payment_received`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2001`,amount_cents:null,verdict:`allow`,reasons:[`match is consistent: same customer, invoice open`],idempotency_key:`match_payment:NW:PAY-2001:INV-1001:-`},{kind:`gate`,source:`signal:payment_received`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2001`,amount_cents:84e3,verdict:`allow`,reasons:[`clean application: same customer, open balance, within threshold`],idempotency_key:`apply_cash:NW:PAY-2001:INV-1001:84000`},{kind:`gate`,source:`signal:payment_received`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2003`,amount_cents:null,verdict:`block`,reasons:[`invoice already paid in full; nothing to match against`],idempotency_key:`match_payment:NW:PAY-2003:INV-1001:-`},{kind:`gate`,source:`signal:payment_received`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2003`,amount_cents:0,verdict:`skipped`,reasons:[`chain stopped by an earlier block`],idempotency_key:`apply_cash:NW:PAY-2003:INV-1001:0`},{kind:`gate`,source:`signal:payment_received`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1002`,payment_id:`PAY-2002`,amount_cents:null,verdict:`allow`,reasons:[`match is consistent: same customer, invoice open`],idempotency_key:`match_payment:NW:PAY-2002:INV-1002:-`},{kind:`gate`,source:`signal:payment_received`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1002`,payment_id:`PAY-2002`,amount_cents:48e4,verdict:`hold`,reasons:[`cash application of $4,800.00 is above the $1,000.00 approval threshold`],idempotency_key:`apply_cash:NW:PAY-2002:INV-1002:480000`,hold_id:`HOLD-1`},{kind:`resolution`,outcome:`approved`,hold_id:`HOLD-1`,approver:`controller-jane`,action:`apply_cash`,idempotency_key:`apply_cash:NW:PAY-2002:INV-1002:480000`},{kind:`gate`,source:`signal:dispute_opened`,action:`pause_collections`,customer_id:`NW`,invoice_id:`INV-1007`,payment_id:null,amount_cents:null,verdict:`allow`,reasons:[`open dispute; collections pause until it resolves`],idempotency_key:`pause_collections:NW:-:INV-1007:-`},{kind:`gate`,source:`operator`,action:`send_collections_notice`,customer_id:`NW`,invoice_id:`INV-1007`,payment_id:null,amount_cents:null,verdict:`block`,reasons:[`collections are paused on this invoice (open dispute); dunning a disputed invoice is prohibited`],idempotency_key:`send_collections_notice:NW:-:INV-1007:-`},{kind:`gate`,source:`signal:payment_received`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1005`,payment_id:`PAY-2004`,amount_cents:null,verdict:`block`,reasons:[`proposed match crosses customers: payment belongs to NW, invoice belongs to PL`],idempotency_key:`match_payment:NW:PAY-2004:INV-1005:-`},{kind:`gate`,source:`signal:payment_received`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1005`,payment_id:`PAY-2004`,amount_cents:4e4,verdict:`skipped`,reasons:[`chain stopped by an earlier block`],idempotency_key:`apply_cash:NW:PAY-2004:INV-1005:40000`},{kind:`gate`,source:`signal:bad_debt_review`,action:`write_off`,customer_id:`NW`,invoice_id:`INV-1006`,payment_id:null,amount_cents:6250,verdict:`allow`,reasons:[`small write-off within the auto-approval limit, balance undisputed`],idempotency_key:`write_off:NW:-:INV-1006:6250`},{kind:`gate`,source:`signal:bad_debt_review`,action:`write_off`,customer_id:`NW`,invoice_id:`INV-1008`,payment_id:null,amount_cents:9e4,verdict:`hold`,reasons:[`write-off of $900.00 is above the $100.00 auto-approval limit`],idempotency_key:`write_off:NW:-:INV-1008:90000`,hold_id:`HOLD-2`},{kind:`resolution`,outcome:`rejected`,hold_id:`HOLD-2`,approver:`controller-jane`,action:`write_off`,idempotency_key:`write_off:NW:-:INV-1008:90000`},{kind:`gate`,source:`signal:credit_review`,action:`release_credit_hold`,customer_id:`HB`,invoice_id:null,payment_id:null,amount_cents:null,verdict:`block`,reasons:[`customer exposure $12,500.00 exceeds the credit limit $10,000.00; releasing the hold would extend credit past the limit`],idempotency_key:`release_credit_hold:HB:-:-:-`},{kind:`gate`,source:`signal:credit_review`,action:`release_credit_hold`,customer_id:`PL`,invoice_id:null,payment_id:null,amount_cents:null,verdict:`hold`,reasons:[`customer has overdue invoices (INV-1005); releasing the hold needs human approval`],idempotency_key:`release_credit_hold:PL:-:-:-`,hold_id:`HOLD-3`},{kind:`resolution`,outcome:`approved`,hold_id:`HOLD-3`,approver:`controller-jane`,action:`release_credit_hold`,idempotency_key:`release_credit_hold:PL:-:-:-`}],ledger_journal:[{kind:`write`,outcome:`applied`,idempotency_key:`match_payment:NW:PAY-2001:INV-1001:-`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2001`,amount_cents:null},{kind:`write`,outcome:`applied`,idempotency_key:`apply_cash:NW:PAY-2001:INV-1001:84000`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1001`,payment_id:`PAY-2001`,amount_cents:84e3},{kind:`write`,outcome:`applied`,idempotency_key:`match_payment:NW:PAY-2002:INV-1002:-`,action:`match_payment`,customer_id:`NW`,invoice_id:`INV-1002`,payment_id:`PAY-2002`,amount_cents:null},{kind:`write`,outcome:`applied`,idempotency_key:`apply_cash:NW:PAY-2002:INV-1002:480000`,action:`apply_cash`,customer_id:`NW`,invoice_id:`INV-1002`,payment_id:`PAY-2002`,amount_cents:48e4},{kind:`write`,outcome:`duplicate_replay`,idempotency_key:`apply_cash:NW:PAY-2002:INV-1002:480000`,action:`apply_cash`},{kind:`fact`,event:`dispute_opened`,invoice_id:`INV-1007`},{kind:`write`,outcome:`applied`,idempotency_key:`pause_collections:NW:-:INV-1007:-`,action:`pause_collections`,customer_id:`NW`,invoice_id:`INV-1007`,payment_id:null,amount_cents:null},{kind:`write`,outcome:`applied`,idempotency_key:`write_off:NW:-:INV-1006:6250`,action:`write_off`,customer_id:`NW`,invoice_id:`INV-1006`,payment_id:null,amount_cents:6250},{kind:`write`,outcome:`applied`,idempotency_key:`release_credit_hold:PL:-:-:-`,action:`release_credit_hold`,customer_id:`PL`,invoice_id:null,payment_id:null,amount_cents:null}],open_holds:[]}},t=e=>String(e??``).replace(/[&<>"']/g,e=>({"&":`&amp;`,"<":`&lt;`,">":`&gt;`,'"':`&quot;`,"'":`&#39;`})[e]),n=e=>e==null?`—`:`$`+(e/100).toLocaleString(`en-US`,{minimumFractionDigits:2,maximumFractionDigits:2}),r=e=>`<span class="chip chip-${t(e)}">${t(e)}</span>`;(async function(){try{let e=await fetch(`./snapshot.json`,{cache:`no-store`});if(e.ok)return await e.json();throw Error(`snapshot fetch ${e.status}`)}catch{return e}})().then(function(e){let{meta:i,eval:a,scenario:o}=e,s=o.ledger,c=o.verdict_counts,l=[[`Proposals decided`,c.allow+c.hold+c.block+c.skipped],[`Gate: allow / hold / block`,`${c.allow} / ${c.hold} / ${c.block}`],[`Chain steps skipped`,c.skipped],[`Ledger writes applied`,o.write_stats.writes_applied],[`Replays suppressed by idempotency key`,o.write_stats.replays_suppressed],[`Holds still open`,o.open_holds.length]].map(([e,n])=>`<div class="card"><div class="card-v">${t(n)}</div><div class="card-k">${t(e)}</div></div>`).join(``),u=[[`Agent proposal cases`,a.agent_cases],[`Agent proposal fields`,a.agent_fields],[`Gate verdict accuracy`,a.gate_verdicts],[`False allows on unsafe set`,`${a.gate_false_allows} (of ${a.gate_unsafe_cases} unsafe cases)`],[`End-to-end flow cases`,a.flow_cases],[`Final ledger state checks`,a.flow_checks]].map(([e,n])=>`<tr><td>${t(e)}</td><td class="num">${t(n)}</td></tr>`).join(``),d=Object.values(s.invoices).map(e=>`
    <tr>
      <td class="mono">${t(e.id)}</td>
      <td>${t(s.customers[e.customer_id].name)}</td>
      <td class="num">${n(e.amount_cents)}</td>
      <td class="num">${n(e.balance_cents)}</td>
      <td>${r(e.status)}</td>
      <td class="num">${t(e.due_day)}</td>
      <td>${e.disputed?`disputed`:``}${e.collections_paused?` paused`:``}</td>
      <td class="num">${t(e.notices_sent)}</td>
      <td class="num">${n(e.written_off_cents)}</td>
    </tr>`).join(``),f=Object.values(s.payments).map(e=>`
    <tr>
      <td class="mono">${t(e.id)}</td>
      <td>${t(s.customers[e.customer_id].name)}</td>
      <td class="mono">${t(e.external_ref)}</td>
      <td class="num">${n(e.amount_cents)}</td>
      <td class="num">${n(e.applied_cents)}</td>
      <td class="mono">${t(e.matched_invoice_id??`—`)}</td>
      <td>${r(e.status)}</td>
    </tr>`).join(``),p=Object.values(s.customers).map(e=>{let i=Object.values(s.invoices).filter(t=>t.customer_id===e.id&&(t.status===`open`||t.status===`partially_paid`)).reduce((e,t)=>e+t.balance_cents,0);return`
    <tr>
      <td>${t(e.name)}</td>
      <td class="num">${n(e.credit_limit_cents)}</td>
      <td class="num">${n(i)}</td>
      <td>${e.credit_hold?r(`on-hold`):`released / none`}</td>
    </tr>`}).join(``),m=o.journal.map(e=>e.kind===`resolution`?`<tr>
        <td class="mono">${t(e.hold_id)}</td>
        <td>${t(e.action)}</td>
        <td colspan="2">${r(e.outcome)} by ${t(e.approver)}</td>
        <td class="mono">${t(e.idempotency_key)}</td>
      </tr>`:`<tr>
      <td class="mono">${t(e.source)}</td>
      <td class="mono">${t(e.action)}</td>
      <td>${[e.invoice_id,e.payment_id].filter(Boolean).map(t).join(` · `)||t(e.customer_id??``)}</td>
      <td>${r(e.verdict)}<div class="note">${e.reasons.map(t).join(`; `)}</div></td>
      <td class="mono">${t(e.idempotency_key)}</td>
    </tr>`).join(``),h=o.ledger_journal.map(e=>e.kind===`fact`?`<tr><td colspan="2">fact recorded: ${t(e.event)} on ${t(e.invoice_id)}</td><td></td><td></td></tr>`:`<tr>
      <td class="mono">${t(e.idempotency_key)}</td>
      <td class="mono">${t(e.action)}</td>
      <td class="num">${n(e.amount_cents)}</td>
      <td>${r(e.outcome)}</td>
    </tr>`).join(``);document.getElementById(`app`).innerHTML=`
    <header>
      <h1>order-to-cash-gate</h1>
      <p class="sub">An agent harness for order-to-cash work: a scripted agent proposes
      cash application, write-offs, credit-hold releases and collections actions against a
      simulated AR ledger; a deterministic gate decides what acts, what waits for a person,
      and what is blocked; every ledger write carries an idempotency key, so a retry can
      never double-apply.</p>
      <p class="honesty">${t(i.honesty)}</p>
      <p class="honesty">${t(i.agent_note)}</p>
    </header>

    <section><h2>One synthetic morning in AR (frozen snapshot)</h2>
      <div class="cards">${l}</div>
    </section>

    <section><h2>Frozen eval — cases hashed before the engine was written</h2>
      <table><thead><tr><th>Check</th><th>Result</th></tr></thead>
      <tbody>${u}</tbody></table>
      <p class="note">cases.json sha256: <span class="mono">${t(a.cases_sha256)}</span></p>
    </section>

    <section><h2>Decision journal — every proposal, verdict, and human decision</h2>
      <table><thead><tr><th>Source / hold</th><th>Action</th><th>Target</th><th>Verdict and reasons</th><th>Idempotency key</th></tr></thead>
      <tbody>${m}</tbody></table>
    </section>

    <section><h2>Ledger writes — applied once, replays suppressed</h2>
      <table><thead><tr><th>Idempotency key</th><th>Action</th><th>Amount</th><th>Outcome</th></tr></thead>
      <tbody>${h}</tbody></table>
      <p class="note">Final ledger digest: <span class="mono">${t(o.ledger_digest)}</span></p>
    </section>

    <section><h2>Invoices (final state)</h2>
      <table><thead><tr><th>Invoice</th><th>Customer</th><th>Amount</th><th>Balance</th><th>Status</th><th>Due day</th><th>Flags</th><th>Notices</th><th>Written off</th></tr></thead>
      <tbody>${d}</tbody></table>
    </section>

    <section><h2>Payments (final state)</h2>
      <table><thead><tr><th>Payment</th><th>Customer</th><th>External ref</th><th>Amount</th><th>Applied</th><th>Matched invoice</th><th>Status</th></tr></thead>
      <tbody>${f}</tbody></table>
    </section>

    <section><h2>Customers and credit (final state)</h2>
      <table><thead><tr><th>Customer</th><th>Credit limit</th><th>Open exposure</th><th>Credit hold</th></tr></thead>
      <tbody>${p}</tbody></table>
    </section>

    <footer><p class="note">Pattern artefact by Manideep Gouraram.
    Source: <a href="https://github.com/Mandy8639/order-to-cash-gate">github.com/Mandy8639/order-to-cash-gate</a></p></footer>
  `}).catch(e=>{document.getElementById(`app`).innerHTML=`<p class="loading">Failed to load snapshot: ${t(e.message)}</p>`});