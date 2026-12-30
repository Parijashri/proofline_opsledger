import { Moon, Sun } from "lucide-react";
import { useState } from "react";
export function Wordmark() {
  return (
    <a href="/" className="mark">
      <svg
        width="36"
        height="38"
        viewBox="0 0 36 38"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M4 5L26 2l4 29-5-2-3 5-5-3-3 4-5-3-3 3Z"
          fill="var(--ivory)"
          stroke="currentColor"
          strokeWidth="2.6"
          strokeLinejoin="round"
        />
        <path
          d="M9 10l12-2M10 15l6-1"
          stroke="currentColor"
          strokeWidth="2.4"
        />
        <path
          d="M10 21l7 6Q26 12 34 8"
          stroke="var(--red)"
          strokeWidth="4.6"
          strokeLinejoin="round"
        />
      </svg>
      PROOFLINE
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
