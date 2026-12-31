import { Retrieval, Failure } from "./Evidence";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  CheckCircle2,
  ChevronRight,
  FileText,
  Search,
  X,
  ArrowUpRight,
  Plus,
  Activity,
} from "lucide-react";
import {
  api,
  type Report,
  action,
  money,
  stamp,
  type State,
  type Operation,
  type Citation,
  type Order,
} from "./api";

export function Modal({
  title,
  close,
  children,
  busy = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  busy?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dlg = ref.current!;
    dlg.showModal();
    return () => dlg.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <div className="between">
        <h2>{title}</h2>
        <button
          disabled={busy}
          className="icon"
          aria-label="Close"
          onClick={close}
        >
          <X size={20} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function CitationLink({ cite }: { cite: Citation }) {
  const [open, set] = useState(false);
  return (
    <>
      <button className="cite" onClick={() => set(true)}>
        <FileText size={12} /> {cite.name} §{cite.section.split(" ·")[0]}
      </button>
      {open && (
        <Modal title={cite.name} close={() => set(false)}>
          <div className="label">
            Version {cite.version} · Effective {cite.effective}
          </div>
          <h3>§{cite.section}</h3>
          <blockquote>{cite.text}</blockquote>
        </Modal>
      )}
    </>
  );
}
export function Approval({
  op,
  busy,
  close,
  decide,
  check,
  error,
}: {
  op: Operation;
  busy: boolean;
  close: () => void;
  decide: (v: boolean) => void;
  check: () => void;
  error: string;
}) {
  const pending = op.state === "Pending";
  return (
    <Modal
      title={pending ? "Review transaction" : op.state}
      close={close}
      busy={busy}
    >
      <div className="label">
        <span className="order-id">{op.order_id}</span> · {op.customer}
      </div>
      {op.state === "Declined" || op.state === "Superseded" ? (
        <dl className="amounts">
          <div className="between">
            <dt>Proposed refund</dt>
            <dd>{money(op.amount)}</dd>
          </div>
          <div className="between">
            <dt>Issued by this request</dt>
            <dd>{money(0)}</dd>
          </div>
        </dl>
      ) : (
        <>
          <div className="amount">
            {money(op.amount)} <small>USD</small>
          </div>
          <p>{action(op)}</p>
          <dl className="amounts">
            <div className="between">
              <dt>Original payment</dt>
              <dd>{money(op.paid)}</dd>
            </div>
            <div className="between">
              <dt>Restocking fee</dt>
              <dd>{money(op.paid - op.amount)}</dd>
            </div>
            <div className="between">
              <dt>{pending ? "Proposed refund" : "Refund"}</dt>
              <dd>{money(op.amount)}</dd>
            </div>
          </dl>
        </>
      )}
      {op.state === "Escalated" && (
        <p role="alert">
          Manual review required. Further payment is blocked. Check the last
          event before taking action.
        </p>
      )}
      {["Approved", "Shipment cancelled", "Timed out"].includes(op.state) && (
        <p role="status">Approval recorded. Settlement is not confirmed yet.</p>
      )}
      {op.chaos && (
        <p className="quiet">
          {op.order_id === "PL-1003" && pending
            ? "Chaos Mode · Approval simulates a lost refund response. The ledger will check the original receipt."
            : "Chaos Mode was on when this request was created."}
        </p>
      )}
      {pending ? (
        <>
          <div className="callout">
            <b>Eligible · {op.decision.rule}</b>
            <p>{op.decision.explanation}</p>
            {op.citations.map((c) => (
              <CitationLink key={c.id} cite={c} />
            ))}
          </div>
          <p className="quiet">
            This will update your demonstration ledger. A posted refund cannot
            be repeated.
          </p>
        </>
      ) : (
        <ol>
          {op.events.map((e) => (
            <li key={e}>{e}</li>
          ))}
        </ol>
      )}
      {error && <p role="alert">{error}</p>}
      {(error ||
        ["Approved", "Shipment cancelled", "Timed out"].includes(op.state)) && (
        <button disabled={busy} className="secondary" onClick={check}>
          Check transaction status
        </button>
      )}
      <div className="actions">
        {pending ? (
          <>
            <button
              className="secondary"
              disabled={busy}
              onClick={() => decide(false)}
            >
              Decline
            </button>
            <button
              className="primary"
              disabled={busy}
              onClick={() => decide(true)}
            >
              {busy ? "Recording…" : "Confirm " + money(op.amount)}
            </button>
          </>
        ) : (
          <button className="primary" onClick={close}>
            Done
          </button>
        )}
      </div>
    </Modal>
  );
}
export function Overview({
  data,
  open,
  review,
}: {
  data: State;
  open: (category: string, chat?: string) => void;
  review: (o: Operation) => void;
}) {
  const pending = data.operations.filter((o) => o.state === "Pending");
  const metrics = [
    ["Total orders", data.orders.length, "Orders"],
    ["Refund records", data.orders.filter((o) => o.refunded).length, "Refunds"],
    ["Pending approvals", pending.length, "Support Agent"],
    ["Review flags", data.reviews.length, "Review flags"],
  ] as const;
  return (
    <>
      <div className="between title">
        <h1>Overview</h1>
        <button className="primary" onClick={() => open("Support Agent", "")}>
          <Plus size={17} />
          New ticket
        </button>
      </div>
      <div className="metrics">
        {metrics.map(([k, n, t]) => (
          <button
            key={k}
            onClick={() =>
              t === "Review flags"
                ? document.getElementById("flags")?.scrollIntoView()
                : open(t, t === "Support Agent" ? pending[0]?.chat : undefined)
            }
          >
            <span>
              {k}
              <ArrowUpRight size={16} />
            </span>
            <strong>{n}</strong>
          </button>
        ))}
      </div>
      <div className="overview">
        <section className="panel">
          <h2>Recent activity</h2>
          <div className="feed">
            {data.activity.slice(0, 7).map((a, i) => (
              <div key={i}>
                <Activity size={16} />
                {a.chat ? (
                  <button
                    className="plain"
                    onClick={() => open("Support Agent", a.chat!)}
                  >
                    {a.label}
                  </button>
                ) : (
                  <span>{a.label}</span>
                )}
                <time>{stamp(a.at)}</time>
              </div>
            ))}
          </div>
        </section>
        <div className="stack">
          <section className="panel">
            <h2>Pending approvals</h2>
            {pending.length ? (
              pending.map((o) => (
                <button
                  className="entry between"
                  key={o.key}
                  onClick={() => review(o)}
                >
                  <span>
                    {o.order_id} · {o.customer}
                  </span>
                  <b>
                    {money(o.amount)} <ChevronRight size={15} />
                  </b>
                </button>
              ))
            ) : (
              <p className="empty">
                <CheckCircle2 size={19} /> No transactions awaiting approval.
              </p>
            )}
          </section>
          <section className="panel system">
            <h2 id="flags">Review flags</h2>
            {data.reviews.length ? (
              data.reviews.map((r, i) => (
                <button
                  className="entry"
                  key={i}
                  onClick={() => open("Support Agent", r.chat)}
                >
                  {r.label} · {stamp(r.at)}
                  <br />
                  {data.chats.find((c) => c.chat === r.chat)?.title}
                </button>
              ))
            ) : (
              <p className="empty">No tickets flagged for review.</p>
            )}
          </section>
          <section className="panel system">
            <h2>System status</h2>
            <div className="between">
              Model credentials <b>{data.status}</b>
            </div>
            <div className="between">
              Ledger <b>{data.database}</b>
            </div>
            <div className="between">
              Last evaluation{" "}
              <b>
                {data.latest
                  ? data.latest.state + " · " + stamp(data.latest.at)
                  : "Not run"}
              </b>
            </div>
          </section>
        </div>
      </div>
    </>
  );
}

export function Ledger({
  data,
  refunds,
  inspect,
}: {
  data: State;
  refunds: boolean;
  inspect: (o: Order) => void;
}) {
  const [query, set] = useState(""),
    [filter, choose] = useState("");
  const [sort, orderBy] = useState("default"),
    [page, change] = useState(0),
    [simple, hide] = useState(false);
  const rows = data.orders
    .filter((o) => !refunds || o.refunded)
    .sort((a, b) =>
      refunds ? (b.refunded_at || "").localeCompare(a.refunded_at || "") : 0,
    );
  function outcome(o: Order) {
    if (o.refunded != null)
      return o.source === "Imported" ? "Already refunded" : "Refunded";
    const ops = data.operations.filter((op) => op.order_id === o.id);
    const active = ops.find((op) =>
      ["Escalated", "Approved", "Shipment cancelled", "Timed out"].includes(
        op.state,
      ),
    );
    if (active) return active.state;
    if (ops.some((op) => op.state === "Pending")) return "Pending approval";
    if (ops[0]?.state === "Compensated") return "Failed · restored";
    return o.eligibility || "Check required";
  }
  const prop = refunds ? "source" : "status";
  if (sort === "customer")
    rows.sort((a, b) => a.customer.localeCompare(b.customer));
  if (sort === "amount")
    rows.sort((a, b) =>
      refunds ? b.refunded! - a.refunded! : b.paid - a.paid,
    );
  if (sort === "id") rows.sort((a, b) => a.id.localeCompare(b.id));
  const matches = rows.filter(
    (o) =>
      (!filter || o[prop] === filter) &&
      [o.id, o.customer, o.item, o.account]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  const current = Math.min(
    page,
    Math.max(0, Math.ceil(matches.length / 10) - 1),
  );
  function exportRecords() {
    const file = new Blob(
      [
        JSON.stringify(
          matches.map(
            ({ id, paid, status, refunded, receipt, refunded_at }) => ({
              id,
              paid_cents: paid,
              status,
              refund_cents: refunded,
              receipt,
              refunded_at,
            }),
          ),
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = (refunds ? "refunds" : "orders") + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  return (
    <>
      <div className="title between">
        <h1>{refunds ? "Refunds" : "Orders"}</h1>
        <button
          className="secondary"
          disabled={!matches.length}
          onClick={exportRecords}
        >
          Export JSON
        </button>
      </div>
      <div className="filters">
        <label>
          <Search size={18} />
          <input
            placeholder="Search order, item or customer"
            aria-label="Search ledger"
            value={query}
            onChange={(e) => {
              set(e.target.value);
              change(0);
            }}
          />
        </label>
        <select
          aria-label="Filter records"
          value={filter}
          onChange={(e) => {
            choose(e.target.value);
            change(0);
          }}
        >
          <option value="">All {refunds ? "sources" : "shipments"}</option>
          {[...new Set(rows.map((o) => o[prop]))].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <select
          aria-label="Sort records"
          value={sort}
          onChange={(e) => {
            orderBy(e.target.value);
            change(0);
          }}
        >
          <option value="default">Default order</option>
          <option value="amount">Highest amount</option>
          <option value="customer">Customer A–Z</option>
          <option value="id">Order ID</option>
        </select>
        <button
          className="secondary"
          aria-pressed={simple}
          onClick={() => hide(!simple)}
        >
          {simple ? "Show details" : "Compact columns"}
        </button>
      </div>
      <section className={simple ? "tablebox simple" : "tablebox"}>
        <table>
          <thead>
            <tr>
              {[
                "Order",
                "Customer",
                refunds ? "Refunded" : "Item",
                refunds ? "Source" : "Shipment",
                "Review",
                refunds ? "Refund" : "Paid",
                "",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matches.slice(current * 10, current * 10 + 10).map((o) => (
              <tr key={o.id} onClick={() => inspect(o)}>
                <td>
                  <button className="plain">{o.id}</button>
                </td>
                <td>{o.customer}</td>
                <td>{refunds ? o.refunded_at?.slice(0, 10) : o.item}</td>
                <td>
                  <span className="badge">{o[prop]}</span>
                </td>
                <td>
                  <span className="badge">{outcome(o)}</span>
                </td>
                <td>{money(refunds ? o.refunded! : o.paid)}</td>
                <td>
                  <ChevronRight size={15} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!matches.length && <p className="empty">No matching records.</p>}
      </section>
      {matches.length > 10 && (
        <div className="between pager">
          <button disabled={!current} onClick={() => change(current - 1)}>
            ← Previous
          </button>
          {current + 1} / {Math.ceil(matches.length / 10)}
          <button
            disabled={current * 10 + 10 >= matches.length}
            onClick={() => change(current + 1)}
          >
            Next →
          </button>
        </div>
      )}
      <p className="quiet">
        {matches.length} of {rows.length} records · Read only
      </p>
    </>
  );
}

export function Detail({
  o,
  close,
  ask,
  continueTicket,
}: {
  o: Order;
  close: () => void;
  ask: () => void;
  continueTicket: boolean;
}) {
  const [copied, mark] = useState("");
  const fields = [
    ["Customer", o.customer],
    ["Account", o.account + " · " + o.tier + " · " + o.region],
    ["Paid", money(o.paid) + " · " + o.purchased],
    [
      "Shipment",
      o.carrier + " · " + o.status + (o.delivered ? " · " + o.delivered : ""),
    ],
    ["Inspection", o.condition],
    ["Risk hold", o.hold ? "Yes" : "No"],
    [
      "Refund history",
      o.refunded
        ? money(o.refunded) + " · " + o.refunded_at?.slice(0, 10)
        : "No previous refund",
    ],
  ];
  return (
    <Modal title={o.id} close={close}>
      <div className="label">{o.item}</div>
      <button
        className="plain"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(o.id);
            mark("Copied");
          } catch {
            mark("Select the order number to copy");
          }
        }}
      >
        {copied || "Copy order ID"}
      </button>
      {o.receipt && <p className="quiet">Receipt · {o.receipt}</p>}
      <dl>
        {fields.map(([k, v]) => (
          <div className="between" key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <div className="callout">
        <div className="label">Customer notes · Untrusted</div>
        {o.customer_notes}
      </div>
      <button className="primary" onClick={ask}>
        {continueTicket ? "Add order to reply" : "Open in support agent"}{" "}
        <ArrowUpRight size={17} />
      </button>
    </Modal>
  );
}

const active = (r?: Report) => r?.state === "Queued" || r?.state === "Running";

export function Evaluations({ data }: { data: State }) {
  const [runs, setRuns] = useState<Report[]>([]);
  const [selected, select] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const latest = runs[0];
  const r =
    selected === "archive"
      ? data.report
      : runs.find((x) => x.id === selected) || latest;

  useEffect(() => {
    let ignore = false;
    api<Report[]>("evaluations")
      .then((rows) => {
        if (!ignore) setRuns(rows);
      })
      .catch((e) => setError(e.message))
      .finally(() => setBusy(false));
    return () => {
      ignore = true;
    };
  }, []);
  useEffect(() => {
    if (!latest?.id || !active(latest) || error) return;
    let ignore = false;
    const timer = setTimeout(
      async () => {
        try {
          const row = await api<Report>("evaluation-step", {
            id: latest.id,
            index: latest.overall.total,
          });
          if (!ignore) setRuns((old) => [row, ...old.slice(1)]);
        } catch (e) {
          if (!ignore) setError((e as Error).message);
        }
      },
      latest.state === "Running" ? 1800 : 350,
    );
    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [latest, error]);
  async function load(id?: string) {
    setBusy(true);
    try {
      if (id !== "archive") {
        const row = id
          ? await api<Report>("evaluations?run=" + id)
          : await api<Report>("evaluations", {});
        setRuns((old) =>
          id
            ? old.map((x) => (x.id === id ? row : x))
            : [row, ...old.filter((x) => x.id !== row.id)],
        );
      }
      select(id || "");
      setError("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="between title">
        <h1>Evaluations</h1>
        <button
          className="primary"
          disabled={busy || active(latest)}
          onClick={() => load()}
        >
          Run Evaluations
        </button>
      </div>
      <Retrieval />
      {error && (
        <p role="alert">
          {error}{" "}
          <button onClick={() => location.reload()}>Reload status</button>
        </p>
      )}
      {(latest || data.report) && (
        <select
          aria-label="Evaluation history"
          style={{ maxWidth: "100%" }}
          value={selected || latest?.id || ""}
          disabled={busy || active(latest)}
          onChange={(e) => load(e.target.value)}
        >
          {!latest && (
            <option value="" disabled>
              Not run
            </option>
          )}
          {runs.map((x) => (
            <option key={x.id} value={x.id}>
              {x.model} · {stamp(x.at)} · {x.state}
            </option>
          ))}
          {data.report && (
            <option value="archive">
              Historical CLI · {data.report.model} · {stamp(data.report.at)}
            </option>
          )}
        </select>
      )}
      {!r ? (
        <p>{busy ? "Loading runs…" : "Not run in this workspace."}</p>
      ) : (
        <>
          <div className="panel results">
            <a
              download={`opsledger-${r.id || "archive"}.json`}
              href={
                "data:application/json;charset=utf-8," +
                encodeURIComponent(JSON.stringify(r, null, 2))
              }
            >
              Download JSON
            </a>
            <div className="label">
              {r.id ? r.state : "Historical CLI run"} ·{" "}
              {r.provider || "Provider N/A"} · {r.model}
              {(r.model !== data.model ||
                (r.provider && r.provider !== data.provider)) &&
                " · Earlier configuration"}
            </div>
            <p className="quiet">
              Run {r.id || "N/A"} · Suite {r.suite || "N/A"}
            </p>
            <p>
              Started {r.id ? r.at : "N/A"} · {r.id ? "Completed" : "Recorded"}{" "}
              {r.id ? r.finished || "N/A" : r.at}
            </p>
            {r.error && <p role="alert">{r.error}</p>}
            <h2>
              {r.overall.rate == null ? "N/A" : r.overall.rate + "%"}{" "}
              <em>passed</em>
            </h2>
            <p>
              {r.overall.total} / {r.planned ?? r.overall.total}{" "}
              {r.finished &&
              !r.error &&
              !r.overall.errors &&
              r.overall.total === r.planned
                ? "completed"
                : "attempted"}{" "}
              · {r.overall.passed} passed ·{" "}
              {r.overall.total - r.overall.passed - (r.overall.errors ?? 0)}{" "}
              failed · {r.overall.errors ?? 0} provider errors ·{" "}
              {r.not_run ?? 0} not run · Isolated SQLite
            </p>
            <p className="quiet">
              Agent time per ticket · p50{" "}
              {r.ticket_turn_latency?.p50_ms ?? "N/A"} ms · p95{" "}
              {r.ticket_turn_latency?.p95_ms ?? "N/A"} ms
            </p>
            {r.settlement_latency && (
              <p className="quiet">
                Executor time · {r.settlement_latency.samples} samples · p50{" "}
                {r.settlement_latency.p50_ms ?? "N/A"} ms · p95{" "}
                {r.settlement_latency.p95_ms ?? "N/A"} ms
              </p>
            )}
            <p>
              Tokens {r.total_tokens ?? "N/A"} · Estimated USD{" "}
              {r.estimated_usd?.toFixed(6) ?? "N/A"}
            </p>
            {active(r) && (
              <p role="status">
                Running suite · Keep this page open to advance. Reopen within
                two minutes to resume.
              </p>
            )}
          </div>
          {Object.entries(r.groups).map(([name, stats]) => (
            <section className="panel group" key={name}>
              <div className="between">
                <h3>{name}</h3>
                <b>
                  {stats.passed}/{stats.total} ·{" "}
                  {stats.rate == null ? "N/A" : stats.rate + "%"}
                </b>
              </div>
              {r.cases
                .filter((c) => c.group === name)
                .map((c) => (
                  <details key={c.id}>
                    <summary>
                      {c.input.join(" → ")}
                      <b>
                        {c.provider_error
                          ? "Provider error"
                          : c.passed
                            ? "Passed"
                            : "Failed"}
                      </b>
                    </summary>
                    <p>
                      Duration {c.duration_ms ?? "N/A"} ms · Tokens{" "}
                      {c.total_tokens ?? "N/A"} · Estimated USD{" "}
                      {c.estimated_usd ?? "N/A"}
                    </p>
                    {c.diagnostic && <p role="alert">{c.diagnostic}</p>}
                    {!c.passed && <Failure item={c} />}
                    <pre>
                      {JSON.stringify(
                        {
                          expected: c.expected,
                          actual: c.actual,
                          execution: c.execution,
                        },
                        null,
                        2,
                      )}
                    </pre>
                  </details>
                ))}
            </section>
          ))}
        </>
      )}
    </>
  );
}
