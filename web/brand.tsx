import { Moon, Sun } from "lucide-react";
import { useState } from "react";
export function Wordmark() {
  return (
    <a href="/" className="mark">
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden>
        <path d="M3 10L16 3 29 10 16 17Z" fill="var(--red)" />
        <path
          d="M3 16L16 23 29 16M3 22L16 29 29 22"
          stroke="currentColor"
          style={{ strokeWidth: 3 }}
        />
      </svg>
      Proofline
    </a>
  );
}
export function Theme() {
  const [dark, set] = useState(
    document.documentElement.dataset.mode === "dark",
  );
  return (
    <button
      className="icon"
      aria-label={dark ? "Use light mode" : "Use dark mode"}
      onClick={() => {
        const mode = dark ? "light" : "dark";
        document.documentElement.dataset.mode = mode;
        set(!dark);
        try {
          localStorage.setItem("proof-theme", mode);
        } catch {}
      }}
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}
export function Parcel() {
  return (
    <svg
      className="parcel"
      viewBox="0 0 200 166"
      fill="none"
      stroke="#201f1d"
      strokeLinejoin="round"
      aria-hidden
    >
      <path fill="#fffaf3" d="M16 46L108 9 184 44V116L93 157 16 118Z" />
      <path fill="#dedad2" d="M93 82L184 44V116L93 157Z" />
      {Array.from({ length: 28 }, (_, i) => (
        <path
          key={i}
          strokeWidth=".65"
          d={`M${96 + i * 3.1} ${82 - i * 1.3}v72`}
        />
      ))}
      <path d="M16 46L93 82 184 44M93 82V157" />
      <path fill="#ee4437" d="M52 32L72 24 150 58V90L140 88 130 99V67Z" />
      <path fill="white" d="M28 68L71 88V121L28 101Z" />
      <path d="M34 77l30 14m-30 -8l18 8m-18 -2l28 13M38 115l20 10" />
      <path stroke="#e63932" d="M9 27h12M15 21v12M168 134h16M176 126v16" />
    </svg>
  );
}
