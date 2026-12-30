import { useState } from "react";
import { ListTree } from "lucide-react";
import { Modal } from "./components";
import type { TraceStep } from "./api";

export function Trace({ steps }: { steps: TraceStep[] }) {
  const [open, show] = useState(false);
  if (!steps.length) return null;
  return (
    <>
      <button className="plain trace-link" onClick={() => show(true)}>
        <ListTree size={15} />
        Execution trace
      </button>
      {open && (
        <Modal title="Execution trace" close={() => show(false)}>
          <p className="quiet">
            Recorded server steps · {steps.length} entries
          </p>
          <div className="timeline">
            {steps.map((s, i) => (
              <details key={i} open={i === 0}>
                <summary>
                  {s.name} <b>{s.ms.toFixed(2)} ms</b>
                </summary>
                {s.request_id && <pre>Request {s.request_id}</pre>}
                <div className="label">Input</div>
                <pre>{JSON.stringify(s.input, null, 2)}</pre>
                <div className="label">Output</div>
                <pre>{JSON.stringify(s.output, null, 2)}</pre>
              </details>
            ))}
          </div>
        </Modal>
      )}
    </>
  );
}
