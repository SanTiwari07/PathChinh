/* Pieces used by both the review page and the engineer page. */
export const LINKS = {
  github: "https://github.com/SanTiwari07/PathChinh",
  board: "https://github.com/SanTiwari07/PathChinh/tree/main/hardware/rider-node/pcb",
  wokwi: "https://wokwi.com/projects/484359004953500673",
  hardlabs: "https://www.hardlabs.io/boards/santiwari07--potholedetection",
  data: "https://doi.org/10.5281/zenodo.19699810",
};

/** A link to another site opens in a new tab, so nobody loses their place here. */
export const Out = ({ to, children, ...rest }) => (
  <a href={to} target="_blank" rel="noopener noreferrer" {...rest}>{children}</a>
);

export function Logo({ href, text = "PathChinh" }) {
  const mark = (
    <>
      <svg viewBox="0 0 38 38" width="36" height="36" aria-hidden="true">
        <rect width="38" height="38" rx="7" fill="#0b5d43" />
        <path d="M10 32V23Q10 18 16 16T22 6M18 32V25Q18 22 23 20T29 6" stroke="#fff" strokeWidth="2.5" fill="none" />
        <circle cx="20" cy="17.5" r="3.6" fill="#ffc629" />
      </svg>
      {text}
    </>
  );
  return href ? <a className="logo" href={href}>{mark}</a> : <span className="logo">{mark}</span>;
}

/**
 * columns: [{ title, num }]   num columns hold figures and align right
 * rows: [{ key, className, cells }]
 */
export function Table({ columns, rows, className = "" }) {
  return (
    <div className={"scroll " + className} tabIndex="0">
      <table>
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th key={i} scope="col" className={c.num ? "num" : undefined}>{c.title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} data-key={row.key} className={row.className}>
              {row.cells.map((cell, i) => (
                <td key={i} className={columns[i].num ? "num" : undefined}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Two bars on one scale: this place, and the same riders everywhere else. */
export function RateBars({ here, elsewhere, place, noun = "riders" }) {
  const scale = Math.max(here, elsewhere, 1);
  const bar = (label, value, className) => (
    <div className={"rate " + className}>
      <span>{label}</span>
      <div><i style={{ width: (100 * value) / scale + "%" }} /></div>
      <b>{value.toFixed(1)}</b>
    </div>
  );
  return (
    <div className="rates">
      {bar(place, here, "here")}
      {bar("Rest of the road", elsewhere, "elsewhere")}
      <p className="quiet">Per 100 {noun} who moved sideways. Both bars are the same riders.</p>
    </div>
  );
}

export const Tick = ({ ok }) => (
  <svg className={"tick" + (ok ? " ok" : "")} viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
    <circle cx="12" cy="12" r="11" />
    <path d={ok ? "M7 12.5l3.4 3.4L17 9" : "M8.5 8.5l7 7M15.5 8.5l-7 7"} />
  </svg>
);
