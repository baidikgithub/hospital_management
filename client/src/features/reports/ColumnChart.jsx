/** One series of counts. Hover or focus a column for its value; a table sits underneath. */
export default function ColumnChart({ title, unit, rows }) {
  const top = niceTop(Math.max(...rows.map((r) => r.value)));
  const peak = rows.reduce((best, row) => (row.value > best.value ? row : best), rows[0]);

  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      <div className="chart-plot">
        <div className="chart-axis" aria-hidden="true">
          {[top, top / 2, 0].map((tick) => <span key={tick}>{tick.toLocaleString()}</span>)}
        </div>
        <ul className="chart-columns">
          {rows.map((row) => (
            <li key={row.label} tabIndex={0} aria-label={`${row.label}: ${row.value} ${row.value === 1 ? unit : `${unit}s`}`}>
              <span className="chart-column" style={{ height: `${(row.value / top) * 100}%` }}>
                {row === peak && row.value > 0 && <b className="chart-peak">{row.value.toLocaleString()}</b>}
              </span>
              <span className="chart-tip" role="presentation">
                <strong>{row.value.toLocaleString()}</strong> {row.value === 1 ? unit : `${unit}s`}
                <br />
                {row.label}
              </span>
            </li>
          ))}
        </ul>
        <div className="chart-labels" aria-hidden="true">
          {rows.map((row) => <span key={row.label}>{row.short ?? row.label}</span>)}
        </div>
      </div>
      <details>
        <summary>View as table</summary>
        <table>
          <tbody>
            {rows.map((row) => (
              <tr key={row.label}><th scope="row">{row.label}</th><td>{row.value.toLocaleString()}</td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}

/** Smallest even, round axis maximum that holds the largest value. */
function niceTop(max) {
  const power = 10 ** Math.floor(Math.log10(Math.max(max, 1)));
  const step = [1, 2, 4, 6, 8, 10].find((n) => n * power >= max) * power;
  return Math.max(step, 2);
}
