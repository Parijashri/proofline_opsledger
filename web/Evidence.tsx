import { useRef, useState } from "react";
import { money, type Decision, type Order, type Report } from "./api";
import ranking from "../reports/retrieval.json";

const policies = Object.entries(
  import.meta.glob<string>("../policies/*.md", {
    eager: true,
    query: "?raw",
    import: "default",
  }),
).map(([path, raw]) => {
  const [name, date, ...body] = raw.trim().split("\n");
  const scope = path.endsWith("/regional-exceptions.md")
    ? "EU · All tiers · E1 replaces R1 for the deadline only"
    : path.endsWith("/account-tier-rules.md")
      ? "All regions · Enterprise and Standard · A1 overrides R2 for Enterprise fees"
      : path.endsWith("/refund-addendum.md")
        ? "All regions and tiers · D1 overrides R2 for verified defects"
        : "All regions and tiers · See section conditions";
  return { name: name.slice(2), date, scope, body: body.join("\n").trim() };
});
export function Library({ trusted }: { trusted?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [q, set] = useState("");
  const matches = policies.filter((p) =>
    Object.values(p).join(" ").toLowerCase().includes(q.trim().toLowerCase()),
  );
  if (trusted === false)
    return <p role="alert">Policy review required · Refunds blocked</p>;
  return (
    <>
      <button
        className="plain"
        onClick={() => {
          setOpen(true);
          ref.current?.showModal();
        }}
      >
        View policies
      </button>
      <dialog
        ref={ref}
        style={{
          width: "min(680px,94vw)",
          maxHeight: "80dvh",
          overflowY: "auto",
          textAlign: "left",
        }}
        onClose={() => {
          set("");
          setOpen(false);
        }}
      >
        <div className="between">
          <h2>Policy library</h2>
          <button className="plain" onClick={() => ref.current?.close()}>
            Close
          </button>
        </div>
        <input
          type="search"
          aria-label="Search policies"
          placeholder="Search by rule, region, tier or phrase"
          value={q}
          onChange={(e) => set(e.target.value)}
          style={{ width: "100%" }}
        />
        <p aria-live="polite">
          {matches.length} of {policies.length} documents
        </p>
        {open &&
          matches.map((p) => (
            <details
              key={p.name}
              style={{ padding: "12px 0", borderTop: "1px solid #8885" }}
            >
              <summary style={{ cursor: "pointer" }}>
                <b>{p.name}</b>
                <br />
                {p.date}
              </summary>
              <p>{p.scope}</p>
              {p.body
                .split("\n")
                .map((line, i) =>
                  line.startsWith("## ") ? (
                    <strong key={i}>{line.slice(3)}</strong>
                  ) : (
                    line && <p key={i}>{line}</p>
                  ),
                )}
            </details>
          ))}
      </dialog>
    </>
  );
}

export function Calculation({
  order: o,
  decision: d,
}: {
  order?: Order;
  decision: Decision;
}) {
  if (!o || !d.eligible) return null;
  const waiver =
    d.rule === "Defect addendum"
      ? "D1 · Verified defect"
      : d.rule === "Tier waiver"
        ? "A1 · Enterprise account"
        : null;
  const fee = Math.floor((o.paid * 10 + 50) / 100);
  return (
    <details>
      <summary style={{ cursor: "pointer" }}>Refund calculation</summary>
      {o.region === "EU" && d.rule !== "Cancellation" && o.delivered && (
        <p>
          E1 extends R1 from 30 to 45 days for EU deliveries. The fee rule stays
          in effect.
        </p>
      )}
      {(waiver || d.rule === "Standard late return") && (
        <p>
          R2 · 10% × {money(o.paid)} = {money(fee)} after rounding half cents
          up.
        </p>
      )}
      {waiver && (
        <p>
          {waiver} overrides R2. Fee waived in full ({money(fee)}).
        </p>
      )}
      {d.rule === "Early return" && <p>R2 · No fee through day 14.</p>}
      <p>
        Paid {money(o.paid)} − fee {money(o.paid - d.amount)} ={" "}
        <b>{money(d.amount)}</b>
      </p>
    </details>
  );
}
export function Retrieval() {
  return (
    <details className="panel" style={{ marginBlock: 16 }}>
      <summary style={{ cursor: "pointer" }}>
        Retrieval comparison · recorded benchmark
      </summary>
      <p>Correct policy ranked first / within the first five</p>
      {Object.entries(ranking).map(([k, v]) => (
        <p key={k}>
          {k === "vector"
            ? "Character trigrams"
            : k === "hybrid"
              ? "Weighted fusion"
              : "Keyword"}{" "}
          · {v.top1}/{v.total} first · {v.top5}/{v.total} within five
          <br />
          <progress
            style={{ width: "100%", accentColor: "#287460" }}
            aria-label={k + " top one"}
            max={v.total}
            value={v.top1}
          />
        </p>
      ))}
    </details>
  );
}
export function Failure({ item }: { item: Report["cases"][number] }) {
  const want = item.expected as {
    amount?: number;
    refs?: string[];
    order?: string;
  };
  const got = item.actual.at(-1) as
    | {
        decision?: Decision;
        events?: string[];
        lines?: { citations?: { id: string }[] }[];
      }
    | undefined;
  const calls =
    want.amount != null
      ? "Order lookup → Eligibility engine"
      : want.order
        ? "Order lookup"
        : item.group === "Policy conflicts"
          ? "Policy search"
          : "See case assertions";
  const amount = (n?: number) => (n == null ? "—" : money(n));
  return (
    <table
      style={{ width: "100%", textAlign: "left", overflowWrap: "anywhere" }}
    >
      <thead>
        <tr>
          <th>Final turn</th>
          <th>Expected</th>
          <th>Observed</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <th>Tools</th>
          <td>{calls}</td>
          <td>{got?.events?.join(" → ") || "—"}</td>
        </tr>
        <tr>
          <th>Refund</th>
          <td>{amount(want.amount)}</td>
          <td>{amount(got?.decision?.amount)}</td>
        </tr>
        <tr>
          <th>Sources</th>
          <td>{want.refs?.join(", ") || "—"}</td>
          <td>
            {got?.lines
              ?.flatMap((l) => l.citations?.map((c) => c.id) ?? [])
              .join(", ") || "—"}
          </td>
        </tr>
      </tbody>
    </table>
  );
}
