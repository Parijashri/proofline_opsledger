import { createRoot } from "react-dom/client";
import { useState } from "react";
import { ArrowUpRight, ArrowRight, Check, Menu, X } from "lucide-react";
import "@fontsource-variable/geist/index.css";
import "@fontsource-variable/geist-mono/index.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "./style.css";
import "./paper.css";
import { Workspace } from "./workspace";
import { Wordmark, Theme, Parcel } from "./brand";
const steps = [
  [
    "Order lookup",
    "Find the shipment",
    "Ask to cancel PL-1003. The agent looks up the porcelain lamp and checks the shipment status before proposing a refund.",
  ],
  [
    "Policy check",
    "Read the evidence",
    "Open a citation to inspect the source section. The backend checks eligibility and calculates the amount in cents.",
  ],
  [
    "Approval",
    "Review the request",
    "Check the shipment action and the proposed $219.99 refund. Only your confirmation can post the refund.",
  ],
  [
    "Recovery",
    "Find the receipt",
    "Chaos Mode simulates a missing payment response. Open the trace, then search Refunds for 1003 to check that only one receipt exists.",
  ],
];
const href = "/workspace#support-agent";
function Landing() {
  const [stage, pick] = useState(0),
    [menu, toggle] = useState(false);
  return (
    <main className="paper">
      <header className="top">
        <Wordmark />
        <nav className={menu ? "expanded" : ""} onClick={() => toggle(false)}>
          <a href="#tour">Walkthrough</a>
          <a href="#controls">Safeguards</a>
          <a href="#faq">FAQ</a>
        </nav>
        <div className="row">
          <Theme />
          <a className="pill" href={href}>
            Workspace <ArrowUpRight size={16} />
          </a>
          <button
            className="burger"
            aria-label="Menu"
            aria-expanded={menu}
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <section className="spread">
        <div className="copy">
          <div className="micro">
            <i /> OpsLedger &nbsp; / &nbsp; Support operations
          </div>
          <h1>
            Every refund.
            <br />
            <em>
              Accounted for<span>.</span>
            </em>
          </h1>
          <p>
            Investigate a ticket, check the policy and approve a refund.
            Proofline keeps the evidence beside every decision.
          </p>
          <div className="ctas">
            <a className="pill" href={href}>
              Enter OpsLedger <ArrowRight size={18} />
            </a>
            <a href="#tour">Explore a case ↓</a>
          </div>
        </div>
        <div
          className="art"
          onPointerMove={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            e.currentTarget.style.setProperty(
              "--tilt",
              ((e.clientX - r.left) / r.width - 0.5) * 12 + "deg",
            );
          }}
          onPointerLeave={(e) => e.currentTarget.style.removeProperty("--tilt")}
        >
          <div className="orbital" />
          <div className="folder" />
          <div className="sheet back">
            <b>01 / Shipment</b>
            <div className="barcode" />
          </div>
          <div className="sheet front">
            <div className="between">
              <b>OpsLedger.</b> PL-1003
            </div>
            <hr />
            <Parcel />
            <div className="between">
              Porcelain lamp <b>$219.99</b>
            </div>
            <hr />
            <div className="between">
              <div className="barcode" />
              Sample order
            </div>
          </div>
          <a className="tag" href="#tour" onClick={() => pick(2)}>
            <Check size={19} /> Review request ↗
          </a>
          <a
            href="#tour"
            className="seal"
            title="Explore recovery"
            onClick={() => pick(3)}
          >
            PROOF
            <br />✳<br />
            LINE<span className="sr">Explore recovery</span>
          </a>
        </div>
      </section>
      <section id="tour" className="tour">
        <div>
          <div className="micro">01 / Interactive case guide</div>
          <h2>
            The missing <em>receipt.</em>
          </h2>
          <p>
            A refund goes through, but the reply never arrives. What should the
            operator do next?
          </p>
          <div className="steps">
            {steps.map(([title], i) => (
              <button
                key={title}
                aria-pressed={i === stage}
                onClick={() => pick(i)}
              >
                0{i + 1}　{title}
                <ArrowRight size={16} />
              </button>
            ))}
          </div>
        </div>
        <article aria-live="polite">
          <div className="micro">PL-1003 · Chaos Mode example</div>
          <h3>{steps[stage][1]}</h3>
          <p>{steps[stage][2]}</p>
          <a href={href} className="pill">
            Open Support Agent ↗
          </a>
        </article>
      </section>
      <section id="controls" className="trust">
        <div className="micro">02 / Safeguards</div>
        <h2>
          What the agent <em>can’t do.</em>
        </h2>
        <p>
          It can’t approve its own refund. Customer notes stay separate from
          instructions, and the database limits each order to one refund per
          ledger.
        </p>
        <a href="/workspace#evaluations">Inspect saved evaluations ↗</a>
      </section>
      <section id="faq">
        <div className="micro">03 / Field notes</div>
        {[
          [
            "Do I need an account?",
            "The hosted demo opens a separate fictional ledger for each browser session. No visitor API key is needed.",
          ],
          [
            "Does this move real money?",
            "No. Approvals update the demo database. The payment provider and failures are simulated.",
          ],
          [
            "How can I check an answer?",
            "Open a citation for the source text or expand Execution trace to inspect retrieval, tool calls and timings.",
          ],
          [
            "Where do unresolved tickets go?",
            "Review flags appear in Overview. They stay in the demo workspace.",
          ],
        ].map(([q, a]) => (
          <details key={q}>
            <summary>{q}</summary>
            <p>{a}</p>
          </details>
        ))}
      </section>
      <footer>
        <Wordmark />
        <a href={href}>Open workspace ↗</a>
        <a href="https://github.com/Parijashri/proofline_opsledger">GitHub ↗</a>
      </footer>
    </main>
  );
}
try {
  document.documentElement.dataset.mode =
    localStorage.getItem("proof-theme") || "light";
} catch {}
createRoot(document.getElementById("root")!).render(
  location.pathname.startsWith("/workspace") ? <Workspace /> : <Landing />,
);
