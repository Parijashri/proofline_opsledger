const files = [
  ["Order files", "/workspace#orders"],
  ["Review request", "#tour"],
  ["Explore recovery", "#tour"],
  ["Test results", "/workspace#evaluations"],
];
export function CaseFiles({ pick }: { pick: (stage: number) => void }) {
  return (
    <div className="print-wrap">
      {files.map(([name, link], i) => (
        <a
          key={name}
          className={"file f" + i}
          href={link}
          onClick={() => {
            if (i === 1 || i === 2) pick(i + 1);
          }}
        >
          <svg
            aria-hidden="true"
            viewBox="0 0 88 82"
            fill="none"
            stroke="#10173a"
            strokeWidth="2.3"
            strokeLinejoin="round"
          >
            {i === 0 && (
              <>
                <path d="M5 68V13H32L41 22H76V68Z" fill="#f4aa13" />
                <path d="M9 34V22H69V65H9Z" fill="white" />
                <path d="M15 37V17L61 10L66 40" fill="#e8f0ff" />
                <path d="M6 70L14 32H84L76 70Z" fill="#ffdb42" />
                <path d="M15 35H80" stroke="#fffab3" strokeWidth="4" />
                <path d="M11 66H73L79 37" stroke="#fabb20" strokeWidth="4" />
                <path d="M21 42H42V51H19Z" fill="#fff" strokeWidth="1.4" />
              </>
            )}
            {i === 1 && (
              <g transform="rotate(10 42 42)">
                <path d="M14 5H57L71 19V73H14Z" fill="#d3dcf2" />
                <path d="M11 3H55L68 17V70H11Z" fill="#fff" />
                <path d="M54 3V18H68" fill="#acbddd" />
                <path
                  d="M19 17H39M19 25H47M19 34H57M19 42H44M19 50H36"
                  stroke="#4c5d7b"
                  strokeWidth="3"
                />
                <circle cx="60" cy="55" r="21" fill="#46d98b" />
                <path d="M44 51Q48 36 65 39" stroke="#bbffcf" strokeWidth="3" />
                <path d="M49 55L57 63 72 47" stroke="white" strokeWidth="5" />
              </g>
            )}
            {i === 2 && (
              <g transform="rotate(-9 44 43)">
                <path d="M4 24H83V68H4Z" fill="#ffb4b9" />
                <path d="M4 24L43 4 83 24 43 56Z" fill="#f17272" />
                <path d="M16 41V10H70V46" fill="#fffdf5" />
                <path d="M23 18H55M23 26H61M23 34H45" stroke="#495374" />
                <path d="M4 24L43 51 83 24V68H4Z" fill="#ff8e92" />
                <path d="M4 68L43 42 83 68Z" fill="#ffb6b9" />
                <circle cx="68" cy="57" r="16" fill="#ffed65" />
                <path
                  d="M60 59A8 8 0 1 0 62 51L59 54M59 47V54H66"
                  strokeWidth="3"
                />
              </g>
            )}
            {i === 3 && (
              <>
                <rect x="6" y="13" width="75" height="56" fill="#a5adcf" />
                <rect x="3" y="10" width="75" height="56" fill="#faf8f5" />
                <path d="M3 10H78V23H3Z" fill="#c5b4ff" />
                <path d="M9 16H13M17 16H21M25 16H29M65 16H73" strokeWidth="4" />
                <path
                  d="M14 56V43H24V56M34 56V36H44V56M54 56V29H64V56"
                  fill="#7884f8"
                />
                <path d="M10 56H71" />
                <path
                  d="M62 48L83 65 74 66 79 75 73 78 67 67 61 73Z"
                  fill="white"
                />
              </>
            )}
          </svg>
          <span>{name}</span>
        </a>
      ))}
    </div>
  );
}
