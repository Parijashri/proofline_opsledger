import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ScanLine,
  ShieldCheck,
} from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource/cormorant-garamond/latin-500.css";
import "@fontsource/cormorant-garamond/latin-500-italic.css";
import "@fontsource/cormorant-garamond/latin-600.css";
import "./style.css";
import { Workspace } from "./workspace";

import { Wordmark } from "./brand";
// A series of continuous paths, like the engraved lines on a security print.
function Engraving() {
  const paths = Array.from({ length: 100 }, (_, i) => {
    const t = i / 99;
    const points = Array.from({ length: 241 }, (_, j) => {
      const a = (Math.PI * 2 * j) / 240;
      const width = 67 * (2 * t - 1),
        angle = 1.5 * a + 0.32;
      const radius = 174 + width * Math.cos(angle) + 21 * Math.cos(3 * a + 0.4);
      const x = radius * Math.cos(a);
      const y = radius * Math.sin(a);
      const z = width * Math.sin(angle) + 51 * Math.sin(2 * a - 0.65);
      return [
        (300 + x * 1.1 + 0.18 * y).toFixed(1),
        (221 + y * 0.65 + z * 0.88 - x * 0.32).toFixed(1),
      ].join(",");
    });
    return <path key={i} d={"M" + points.join("L")} />;
  });
  return (
    <svg
      aria-hidden="true"
      viewBox="0 -30 600 510"
      className="engraving"
      fill="none"
      stroke="currentColor"
      strokeWidth=".86"
    >
      {paths}
    </svg>
  );
}
function Landing() {
  return (
    <main className="home">
      <header className="wrap mast">
        <Wordmark />
        <nav>
          <a href="#about">About</a>
          <a href="#capabilities">Capabilities</a>
          <a href="/workspace">
            Access <ArrowUpRight size={16} />
          </a>
        </nav>
      </header>
      <section className="wrap hero">
        <div className="intro">
          <div className="eyebrow">Introducing OpsLedger · 001</div>
          <h1>
            Clarity in
            <br />
            every <em>decision.</em>
          </h1>
          <p>
            Intelligent support operations, grounded in evidence and designed
            for accountable execution.
          </p>
          <a className="primary enter" href="/workspace">
            Enter OpsLedger <ArrowRight size={19} />
          </a>
        </div>
        <Engraving />
      </section>
      <section id="about">
        <div className="wrap fold">
          <div>
            <h2>OpsLedger.</h2>
            <em>Intelligence that knows its limits.</em>
          </div>
          <p>
            An AI-assisted support operations platform transforming customer
            requests into evidence-backed decisions and safely executed actions.
          </p>
        </div>
      </section>
      <section id="capabilities" className="wrap principles">
        {(
          [
            [BookOpen, "Evidence", "Decisions grounded in policy."],
            [ScanLine, "Precision", "Deterministic business rules."],
            [ShieldCheck, "Accountability", "Human-approved execution."],
          ] as const
        ).map(([Icon, k, v]) => (
          <div key={k}>
            <Icon size={31} strokeWidth={1.2} />
            <div>
              <strong>{k}</strong>
              <p>{v}</p>
            </div>
          </div>
        ))}
      </section>
      <footer className="wrap">
        <span>Proofline Technologies</span>
        <span>Evidence-led · Human-approved · Traceable</span>
      </footer>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(
  location.pathname.startsWith("/workspace") ? <Workspace /> : <Landing />,
);
