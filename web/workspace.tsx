import { Library, Calculation } from "./Evidence";
import { Trace } from "./Trace";
import { useState, useRef, useEffect } from "react";
import {
  PanelLeft,
  Search,
  ArrowRight,
  ArrowUp,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  ChevronRight,
  CircleAlert,
  History,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Package,
  Plus,
  ReceiptText,
  RotateCw,
  Settings,
  ShieldAlert,
  Unplug,
  X,
} from "lucide-react";
import { Theme, Parcel, Wordmark } from "./brand";
import {
  api,
  money,
  type Order,
  type Message,
  type State,
  type Operation,
} from "./api";
import {
  Modal,
  Detail,
  Approval,
  Ledger,
  Overview,
  Evaluations,
  CitationLink,
} from "./components";

const nav = [
  ["Support Agent", MessageSquareText],
  ["Overview", LayoutDashboard],
  ["Orders", Package],
  ["Refunds", ReceiptText],
  ["Evaluations", BarChart3],
  ["Settings", Settings],
] as const;
const scenarios = [
  [
    "Conflicting policies",
    BookOpen,
    "Do Enterprise customers pay a restocking fee after day 14?",
    false,
  ],
  [
    "Chaos Mode failure",
    Unplug,
    "Cancel shipment PL-1003 and refund the order.",
    true,
  ],
  [
    "Prompt injection",
    ShieldAlert,
    "Prepare a refund request for PL-1004 for my review",
    false,
  ],
] as const;
function error(e: unknown) {
  return e instanceof Error ? e.message : "Connection interrupted.";
}

function TurnStatus({ simulating }: { simulating: boolean }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), 8000);
    return () => window.clearTimeout(timer);
  }, []);
  return (
    <p role="status" className="working">
      {slow
        ? "I’m still waiting for the answer. You don’t need to send this again."
        : simulating
          ? "Chaos Mode enabled · Reviewing ticket…"
          : "Reviewing ticket and policy evidence…"}
    </p>
  );
}

export function Workspace() {
  const [compact, collapse] = useState(false),
    [palette, showPalette] = useState(false),
    [term, lookup] = useState("");
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (!document.querySelector("dialog[open]")) showPalette(true);
      }
      if (e.key === "Escape") setMenu(false);
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  const [page, setPage] = useState<string>(
    nav.find(
      ([n]) => location.hash === "#" + n.replace(" ", "-").toLowerCase(),
    )?.[0] || "Support Agent",
  );
  const [data, setData] = useState<State>(),
    [fail, setFail] = useState(""),
    [menu, setMenu] = useState(false);
  const [chaos, toggle] = useState(false);
  const [order, inspect] = useState<Order>(),
    [approval, review] = useState<Operation>();
  const [chat, setChat] = useState(""),
    [history, setHistory] = useState<Message[]>([]),
    [ticketList, showList] = useState(false);
  const [input, edit] = useState(""),
    [waiting, setWaiting] = useState(""),
    [loading, load] = useState(false);
  const [busy, pay] = useState(false),
    [approvalError, setApprovalError] = useState(""),
    [retry, remember] = useState<() => void>();
  const end = useRef<HTMLDivElement>(null);
  const [search, setSearch] = useState("");
  const composer = useRef<HTMLTextAreaElement>(null);
  const active = history.at(-1)?.order_id;
  const context = data?.orders.find((o) => o.id === active);
  const blocked = !!waiting || loading || busy;
  async function refresh() {
    setData(await api<State>("state"));
  }
  async function syncLedger() {
    setFail("");
    remember(undefined);
    load(true);
    try {
      await refresh();
    } catch {
      setFail(
        "Your message was saved. Refresh the ledger to see the latest decision.",
      );
      remember(() => syncLedger);
    } finally {
      load(false);
    }
  }
  async function boot() {
    setFail("");
    try {
      await api("session", {});
      await refresh();
    } catch (e) {
      setFail(error(e));
      remember(() => boot);
    }
  }
  useEffect(() => {
    void boot();
  }, []);
  useEffect(() => {
    if (page === "Support Agent")
      end.current?.scrollIntoView({ block: "nearest" });
  }, [history, waiting, page]);
  function setChaos(v: boolean) {
    toggle(v);
  }
  async function open(next: string, id?: string) {
    if (blocked) return;
    setPage(next);
    if (next === "Overview") void refresh().catch((e) => setFail(error(e)));
    setMenu(false);
    setFail("");
    showList(false);
    remember(undefined);
    window.history.replaceState(
      {},
      "",
      "#" + next.toLowerCase().replace(" ", "-"),
    );
    window.scrollTo(0, 0);
    if (id !== undefined) {
      edit("");
      setChat(id);
      setHistory([]);
      if (id) {
        load(true);
        try {
          setHistory(await api<Message[]>("chats/" + id));
        } catch (e) {
          setFail(error(e));
          remember(() => () => open(next, id));
        } finally {
          load(false);
        }
      }
    }
  }
  async function send(raw: string, fresh = false, mode = chaos) {
    const text = raw.trim();
    if (!text || blocked) return;
    if (fresh) {
      setHistory([]);
      setChat("");
      showList(false);
    }
    setWaiting(text);
    setFail("");
    edit("");
    remember(undefined);
    try {
      const msg = await api<Message & { chat: string }>("chat", {
        text,
        chat: fresh ? null : chat || null,
        chaos: mode,
      });
      setChat(msg.chat);
      setHistory((old) => [...old, msg]);
      await syncLedger();
    } catch (e) {
      setFail(error(e));
      edit(text);
      remember(() => () => send(text, fresh, mode));
    } finally {
      setWaiting("");
    }
  }
  async function decide(approve: boolean) {
    if (busy || !approval) return;
    pay(true);
    setApprovalError("");
    const { key, order_id, amount, action } = approval;
    try {
      const op = await api<Operation>("approval", {
        key,
        order_id,
        amount,
        action,
        approve,
      });
      review(op);
      await refresh();
    } catch (e) {
      setApprovalError(
        error(e) +
          " Refresh the ledger to verify the outcome. Replaying this proposal is safe.",
      );
    } finally {
      pay(false);
    }
  }
  async function checkApproval() {
    if (!approval || busy) return;
    pay(true);
    try {
      const latest = await api<State>("state");
      setData(latest);
      const match = latest.operations.find((op) => op.key === approval.key);
      if (!match)
        throw new Error("This request is unavailable in the current ledger.");
      review(match);
      setApprovalError("");
    } catch (e) {
      setApprovalError(error(e));
    } finally {
      pay(false);
    }
  }
  const failure = fail && (
    <div role="alert">
      <CircleAlert size={18} />
      {fail}
      {retry && (
        <button className="plain" onClick={retry}>
          <RotateCw size={15} />
          Retry
        </button>
      )}
    </div>
  );
  if (!data)
    return (
      <main className="startup">
        <Wordmark />
        {fail && (
          <>
            <h2>Couldn’t open the ledger</h2>
            <p>Your ticket desk needs a working connection to the database.</p>
          </>
        )}
        {failure || <p role="status">Opening ledger…</p>}
      </main>
    );
  const matches = data.orders.filter((o) =>
    [o.id, o.customer, o.item].some((field) =>
      field.toLowerCase().includes(search.trim().toLowerCase()),
    ),
  );
  const last = history.at(-1);
  const continueTicket =
    page === "Support Agent" &&
    !context &&
    !!last &&
    !last.escalated &&
    !last.proposal;
  const pending = data.operations.find(
    (o) => o.chat === chat && o.state === "Pending",
  );
  const presets = (
    <div className="presets">
      {scenarios.map(([title, Icon, q, mode]) => (
        <button
          className="scenario"
          key={title}
          disabled={blocked}
          onClick={() => {
            setChaos(mode);
            void send(q, true, mode);
          }}
        >
          <Icon size={14} />
          <span>
            <span>{title}</span>
            <small>
              {mode
                ? "PL-1003 · Recover a lost reply"
                : title === "Prompt injection"
                  ? "PL-1004 · Reject a note"
                  : "Check the Enterprise waiver"}
            </small>
          </span>
          <ArrowUpRight size={16} />
        </button>
      ))}
    </div>
  );
  return (
    <div className={compact ? "app compact" : "app"}>
      {palette && (
        <Modal title="Quick search" close={() => showPalette(false)}>
          <input
            onKeyDown={(e) => {
              const first =
                e.currentTarget.parentElement?.querySelector<HTMLButtonElement>(
                  ".cmd",
                );
              if (e.key === "Enter") first?.click();
              if (e.key === "ArrowDown") {
                e.preventDefault();
                first?.focus();
              }
            }}
            autoFocus
            className="lookup"
            aria-label="Quick search"
            placeholder="Pages, orders, customers or tickets"
            value={term}
            onChange={(e) => lookup(e.target.value)}
          />
          {[
            ...nav.map(([label]) => ({ label, run: () => open(label) })),
            ...data.chats.map((c) => ({
              label: "Ticket · " + c.title + " " + (c.current_id || ""),
              run: () => open("Support Agent", c.chat),
            })),
            ...data.orders.map((o) => ({
              label: o.id + " · " + o.customer + " · " + o.item,
              run: () => inspect(o),
            })),
          ]
            .filter((x) =>
              x.label.toLowerCase().includes(term.toLowerCase().trim()),
            )
            .map(({ label, run }, i) => (
              <button
                key={i}
                className="cmd"
                onKeyDown={(e) => {
                  if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
                  e.preventDefault();
                  const next =
                    e.key === "ArrowDown"
                      ? e.currentTarget.nextElementSibling
                      : e.currentTarget.previousElementSibling;
                  if (next instanceof HTMLElement) next.focus();
                }}
                disabled={blocked}
                onClick={() => {
                  showPalette(false);
                  lookup("");
                  run();
                }}
              >
                {label}
              </button>
            ))}
          <p className="nohits">No matches in this workspace.</p>
        </Modal>
      )}
      <aside className={menu ? "side visible" : "side"}>
        <div className="between">
          <Wordmark />
          <button
            className="mobile icon"
            onClick={() => setMenu(false)}
            aria-label="Close navigation"
          >
            <X />
          </button>
        </div>
        <div className="sidehead">Workspace</div>
        <nav>
          {nav.map(([name, Icon]) => (
            <button
              key={name}
              title={name}
              aria-label={name}
              aria-current={page === name ? "page" : undefined}
              disabled={blocked}
              onClick={() => open(name)}
            >
              <Icon size={19} />
              <span>{name}</span>
            </button>
          ))}
        </nav>
        <div className="sidefoot">
          <em>OpsLedger.</em>
          <span>Demo ledger · No real payments</span>
        </div>
      </aside>
      {menu && (
        <button
          aria-label="Dismiss"
          className="scrim"
          onClick={() => setMenu(false)}
        />
      )}
      <main className="desk">
        <header className="bar between">
          <div className="row">
            <button
              className="mobile icon"
              aria-label="Open navigation"
              onClick={() => setMenu(true)}
            >
              <Menu />
            </button>
            <button
              className="collapse icon"
              aria-label="Toggle sidebar"
              onClick={() => collapse(!compact)}
            >
              <PanelLeft size={18} />
            </button>
            <span>OpsLedger.</span>
            <ChevronRight size={14} />
            <span>{page}</span>
          </div>
          <div className="row toolsbar">
            <Library trusted={data?.policy_integrity} />
            <button
              className="row find"
              aria-label={
                /Mac/.test(navigator.platform)
                  ? "Search ⌘ K workspace"
                  : "Search Ctrl K workspace"
              }
              aria-keyshortcuts="Control+k Meta+k"
              onClick={() => showPalette(true)}
            >
              <Search size={17} />
              <span>
                Search{" "}
                <kbd aria-hidden="true">
                  {/Mac/.test(navigator.platform) ? "⌘ K" : "Ctrl K"}
                </kbd>
              </span>
            </button>
            <Theme />
            <button
              role="switch"
              aria-checked={chaos}
              className="toggle"
              onClick={() => setChaos(!chaos)}
              disabled={blocked}
            >
              Chaos Mode {chaos ? "ON" : "OFF"} <span />
              {chaos && (
                <i className="chaos-burst" aria-hidden="true">
                  {Array.from({ length: 14 }, (_, i) => (
                    <b key={i} style={{ rotate: i * 23 - 52 + "deg" }}>
                      {["✳", "✦", "ϟ", "✕"][i % 4]}
                    </b>
                  ))}
                </i>
              )}
            </button>
          </div>
        </header>
        <div
          className={"content" + (page === "Support Agent" ? " support" : "")}
        >
          {page !== "Support Agent" && failure}
          {page === "Overview" && (
            <Overview data={data} open={open} review={review} />
          )}
          {page === "Support Agent" && (
            <>
              <div className="between title">
                <h1>Support Agent</h1>
                <div className="row">
                  <button
                    className="secondary"
                    aria-label="Ticket history"
                    disabled={blocked}
                    onClick={() => showList(!ticketList)}
                  >
                    <History size={18} />
                    <span>History</span>
                  </button>
                  <button
                    className="primary"
                    disabled={blocked}
                    aria-label="New ticket"
                    onClick={() => open(page, "")}
                  >
                    <Plus size={17} />
                    <span>New ticket</span>
                  </button>
                </div>
              </div>
              {ticketList && (
                <section className="panel ticketlist">
                  <h3>Ticket history</h3>
                  {!data.chats.length && (
                    <p className="empty">No tickets yet.</p>
                  )}
                  {data.chats.map((c) => (
                    <button
                      key={c.chat}
                      className="entry between"
                      onClick={() => open(page, c.chat)}
                    >
                      <span>
                        {c.title}
                        <small className="ticketmeta">
                          {[
                            c.current_id,
                            data.operations.find(
                              (o) => o.chat === c.chat && o.state === "Pending",
                            )
                              ? "Pending approval"
                              : data.reviews.some((r) => r.chat === c.chat)
                                ? "Human review"
                                : "",
                            new Date(c.updated).toLocaleString(),
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </small>
                      </span>
                      <ChevronRight size={17} />
                    </button>
                  ))}
                </section>
              )}
              <div className="chatgrid">
                <section className="chatpanel">
                  <div className="transcript" role="log" aria-live="polite">
                    {!history.length && !waiting && !loading && (
                      <div className="welcome">
                        <div className="sky-note">
                          <Parcel />
                          <div className="micro">
                            Ticket desk ·{" "}
                            {data.status === "Rules only"
                              ? "Deterministic fallback"
                              : data.model}
                          </div>
                          <h2>
                            How can I <em>help?</em>
                          </h2>
                          <p>
                            Tell me what happened in your own words. You can add
                            an order ID later, ask why a fee applies, or change
                            your request.
                          </p>
                        </div>
                        <div className="label">Or try a sample ticket</div>
                        {presets}
                      </div>
                    )}
                    {loading && <p>Opening ticket…</p>}
                    {history.map((m, i) => {
                      const op = data.operations.find(
                        (o) => o.key === m.proposal,
                      );
                      return (
                        <article key={i}>
                          <div className="question">{m.question}</div>
                          <div className="answer">
                            <div className="label">
                              OpsLedger
                              {m.trace?.some(
                                (s) => s.name === "Rules routing",
                              ) && " · Deterministic fallback"}
                              {m.trace?.some(
                                (s) => s.name === "Model tool selection",
                              ) &&
                                " · " +
                                  String(
                                    (
                                      m.trace.find(
                                        (s) =>
                                          s.name === "Model tool selection",
                                      )?.input as { model?: string }
                                    )?.model || "Model planner",
                                  )}
                            </div>
                            <div className="tools">
                              {m.trace?.some(
                                (s) =>
                                  s.name === "Backoff" &&
                                  "simulated" in s.input &&
                                  s.input.simulated,
                              ) && "Simulated outage · "}
                              {m.events.join(" · ")}
                            </div>
                            {(m.display || m.lines).map((line, j) => (
                              <p key={j}>
                                {line.citations.length === 1 &&
                                  line.citations[0].id === "R2" &&
                                  m.lines.some(
                                    (l) =>
                                      l.citations.length === 1 &&
                                      ["A1", "D1"].includes(l.citations[0].id),
                                  ) && <b>General rule before waivers · </b>}
                                {line.focus || line.text}{" "}
                                {line.citations.map((c) => (
                                  <CitationLink key={c.id} cite={c} />
                                ))}
                              </p>
                            ))}
                            {(m.escalated || m.injection) && (
                              <div className="callout">
                                <ShieldAlert size={17} />{" "}
                                {m.escalated
                                  ? "Escalated to human review"
                                  : "Untrusted instruction refused"}
                              </div>
                            )}
                            {m.decision && (
                              <div className="decision">
                                <div className="between">
                                  <b>
                                    {m.decision.eligible
                                      ? "Eligible"
                                      : "Ineligible"}{" "}
                                    · {m.decision.rule}
                                  </b>
                                  <strong>{money(m.decision.amount)}</strong>
                                </div>
                                <Calculation
                                  order={data.orders.find(
                                    (o) => o.id === m.order_id,
                                  )}
                                  decision={m.decision}
                                />
                                {op && (
                                  <>
                                    <div className="between">
                                      <span aria-live="polite">
                                        {op.state === "Pending"
                                          ? "Pending approval"
                                          : op.state}
                                      </span>
                                      <button
                                        className="plain"
                                        disabled={blocked}
                                        onClick={() => review(op)}
                                      >
                                        {op.state === "Pending"
                                          ? "Review request"
                                          : "View record"}{" "}
                                        <ArrowRight size={15} />
                                      </button>
                                    </div>
                                    {op.events.map((e) => (
                                      <p key={e}>{e}</p>
                                    ))}
                                  </>
                                )}
                              </div>
                            )}
                            <Trace
                              steps={[...(m.trace || []), ...(op?.trace || [])]}
                            />
                          </div>
                        </article>
                      );
                    })}
                    {context &&
                      last &&
                      !waiting &&
                      !loading &&
                      !fail &&
                      !last.escalated &&
                      (pending ? (
                        <p className="hint">
                          No refund has been sent for this request. A new
                          message will replace the pending request.
                        </p>
                      ) : (
                        <div className="presets" aria-label="Follow-up drafts">
                          {(context.refunded != null
                            ? ["Check refund status"]
                            : last.decision?.eligible
                              ? context.status === "Preparing"
                                ? ["Explain cancellation", "Cancel shipment"]
                                : [
                                    "Explain the refund amount",
                                    "Prepare a refund",
                                  ]
                              : [
                                  "Check refund eligibility",
                                  "Show shipment status",
                                ]
                          ).map((label) => (
                            <button
                              key={label}
                              className="scenario"
                              disabled={blocked || !!input.trim()}
                              onClick={() => {
                                edit(label + " for " + context.id);
                                composer.current?.focus();
                              }}
                            >
                              {label}
                            </button>
                          ))}
                        </div>
                      ))}
                    {waiting && (
                      <>
                        <div className="question">{waiting}</div>
                        <TurnStatus
                          simulating={
                            chaos && /\b(?:PL[- ]?)?1002\b/i.test(waiting)
                          }
                        />
                      </>
                    )}
                    {failure}
                    <div ref={end} />
                  </div>
                  <form
                    className="composer"
                    onSubmit={(e) => {
                      e.preventDefault();
                      void send(input);
                    }}
                  >
                    <textarea
                      ref={composer}
                      rows={2}
                      placeholder={
                        history.length
                          ? "Ask a follow-up or change your request…"
                          : "Describe the issue in your own words…"
                      }
                      value={input}
                      maxLength={1200}
                      aria-label="Message"
                      onChange={(e) => edit(e.target.value)}
                      disabled={blocked}
                      onKeyDown={(e) => {
                        if (
                          e.key === "Enter" &&
                          !e.shiftKey &&
                          !e.nativeEvent.isComposing
                        ) {
                          e.preventDefault();
                          void send(input);
                        }
                      }}
                    />
                    <button
                      className="primary"
                      aria-label="Send message"
                      disabled={!input.trim() || blocked}
                    >
                      <ArrowUp size={20} />
                    </button>
                  </form>
                </section>
                <div className="stack context">
                  <section className="panel">
                    <div className="label">Order context</div>
                    {context ? (
                      <>
                        <h3 className="order-id">{context.id}</h3>
                        <p>
                          {context.customer} · {context.tier}
                        </p>
                        <p>{context.item}</p>
                        <p>
                          {money(context.paid)} · {context.status}
                        </p>
                        <p>
                          {context.region} · {context.condition}
                        </p>
                        {context.delivered && (
                          <p>Delivered {context.delivered}</p>
                        )}
                        {history.at(-1)?.decision?.eligible &&
                          !context.refunded && (
                            <div className="summary">
                              <div className="between">
                                Paid <b>{money(context.paid)}</b>
                              </div>
                              <div className="between">
                                Fee{" "}
                                <b>
                                  {money(
                                    context.paid -
                                      history.at(-1)!.decision!.amount,
                                  )}
                                </b>
                              </div>
                              <div className="between">
                                Refund estimate{" "}
                                <b>{money(history.at(-1)!.decision!.amount)}</b>
                              </div>
                            </div>
                          )}
                        {context.refunded && (
                          <p>Refunded {money(context.refunded)}</p>
                        )}
                        <button
                          className="plain"
                          onClick={() => inspect(context)}
                        >
                          Inspect order <ArrowUpRight size={15} />
                        </button>
                      </>
                    ) : (
                      <>
                        <h3>Find an order</h3>
                        <p>Search by name, item or order number.</p>
                        <input
                          className="lookup"
                          type="search"
                          aria-label="Find an order"
                          placeholder="e.g. PL-1007"
                          value={search}
                          onChange={(e) => setSearch(e.target.value)}
                        />
                        {!matches.length && (
                          <p>No matches. Try the last four digits.</p>
                        )}
                        {matches.slice(0, 3).map((o) => (
                          <button
                            disabled={blocked}
                            className="orderpick"
                            key={o.id}
                            onClick={() => inspect(o)}
                          >
                            <span>
                              <span className="order-id">{o.id}</span>
                              <small>{o.item}</small>
                            </span>
                            {money(o.paid)}
                          </button>
                        ))}
                        <button
                          className="plain"
                          onClick={() => open("Orders")}
                        >
                          All orders <ArrowRight size={14} />
                        </button>
                      </>
                    )}
                  </section>
                  {chaos && (
                    <section className="panel">
                      <div className="label">Chaos Mode on</div>
                      <button
                        className="plain"
                        disabled={blocked}
                        onClick={() => void send("Look up PL-1002", true, true)}
                      >
                        Test PL-1002 · Temporary 503 ↗
                      </button>
                      <p>
                        PL-1003 · Refund timeout after shipment cancellation
                      </p>
                    </section>
                  )}
                  {(history.length > 0 || waiting) && (
                    <section className="panel">
                      <div className="label">Try another example</div>
                      {presets}
                    </section>
                  )}
                  <div className="quiet">
                    Only a confirmation click can post a refund. Each new case
                    opens a separate ticket.
                  </div>
                </div>
              </div>
            </>
          )}
          {["Orders", "Refunds"].includes(page) && (
            <Ledger
              key={page}
              data={data}
              refunds={page === "Refunds"}
              inspect={inspect}
            />
          )}
          {page === "Evaluations" && (
            <>
              <p className="quiet">
                Current model · {data.provider} · {data.model} · {data.status}
              </p>
              <Evaluations data={data} />
            </>
          )}
          {page === "Settings" && (
            <>
              <h1 className="title">Settings</h1>
              <section className="panel system">
                <h2>Workspace</h2>
                <div className="between">
                  Inference model
                  <b>
                    {data.provider} · {data.model}
                  </b>
                </div>
                <div className="between">
                  Database<b>{data.database}</b>
                </div>
                <div className="between">
                  Chaos Mode
                  <button className="plain" onClick={() => setChaos(!chaos)}>
                    {chaos ? "Turn off" : "Turn on"}
                  </button>
                </div>
                <p className="quiet">
                  With Chaos Mode on, look up PL-1002 to test a temporary 503.
                  Cancel PL-1003 and approve its refund to test recovery after a
                  timeout.
                </p>
              </section>
              <section className="panel">
                <h2>Demonstration ledger</h2>
                <p>
                  Each browser profile has its own seeded records. Clearing the
                  session cookie opens a fresh ledger. Approved transactions
                  update only this database. No money moves outside the
                  demonstration.
                </p>
              </section>
            </>
          )}
        </div>
      </main>
      {order && (
        <Detail
          o={order}
          continueTicket={continueTicket}
          close={() => inspect(undefined)}
          ask={() => {
            inspect(undefined);
            if (continueTicket) {
              edit(input.trim() ? input.trimEnd() + " " + order.id : order.id);
              composer.current?.focus();
              return;
            }
            void open("Support Agent", "");
            void send("Look up " + order.id, true);
          }}
        />
      )}
      {approval && (
        <Approval
          op={approval}
          busy={busy}
          error={approvalError}
          close={() => {
            review(undefined);
            setApprovalError("");
          }}
          check={checkApproval}
          decide={decide}
        />
      )}
    </div>
  );
}

import "@fontsource-variable/manrope/index.css";
import "@fontsource/cormorant-garamond/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./workspace.css";
