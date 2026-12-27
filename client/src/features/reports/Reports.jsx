import { useState } from "react";
import { DataState, Field, Notice } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { api } from "../../services/api.js";
import { dayText, hourText, minutesText } from "../../utils/format.js";
import ColumnChart from "./ColumnChart.jsx";

export default function Reports() {
  const [date, setDate] = useState(""); // empty: the hospital's today
  const live = useLiveData(() => api.dailyReport(date), date);
  const { run, busy, error } = useAction();
  const report = live.data;

  const download = () =>
    run(async () => {
      const url = URL.createObjectURL(await api.dailyReportCsv(report.date));
      const link = document.createElement("a");
      link.href = url;
      link.download = `footfall-${report.date}.csv`;
      link.click();
      URL.revokeObjectURL(url);
    });

  return (
    <div className="page stack">
      <div className="title-row">
        <h1>Daily footfall</h1>
        <Field label="Day">
          <input type="date" value={date || report?.date || ""} onChange={(e) => setDate(e.target.value)} />
        </Field>
        <button type="button" className="btn" onClick={download} disabled={busy || !report}>
          Download CSV
        </button>
      </div>
      <Notice tone="error">{error}</Notice>
      <DataState {...live}>{report && <Report report={report} />}</DataState>
    </div>
  );
}

function Report({ report }) {
  const { totals } = report;
  const tiles = [
    ["Tokens issued", totals.registered, `${report.unique_patients} different patients`],
    ["Seen", totals.completed],
    ["No-shows", totals.no_show],
    ["Average wait", minutesText(totals.average_wait_minutes), "Registration to first call"],
    ["Average visit", minutesText(totals.average_service_minutes)],
  ];
  return (
    <>
      <dl className="tiles">
        {tiles.map(([label, value, note]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
            {note && <dd className="tile-note">{note}</dd>}
          </div>
        ))}
      </dl>

      <div className="chart-grid">
        <section className="panel">
          {report.by_hour.length ? (
            <ColumnChart
              title="Tokens issued by hour"
              unit="token"
              rows={report.by_hour.map((h) => ({ label: hourText(h.hour), value: h.registered }))}
            />
          ) : (
            <p className="muted">No tokens were issued on {dayText(report.date)}.</p>
          )}
        </section>
        <section className="panel">
          <ColumnChart
            title={`Tokens issued, 7 days to ${dayText(report.date)}`}
            unit="token"
            rows={report.last_7_days.map((d) => ({
              label: dayText(d.date),
              short: dayText(d.date, { weekday: "short" }),
              value: d.registered,
            }))}
          />
        </section>
      </div>

      {report.departments.length > 0 && (
        <section className="panel">
          <h2>By department</h2>
          <div className="table-wrap">
            <table className="numeric">
              <thead>
                <tr>
                  <th>Department</th><th>Issued</th><th>Seen</th><th>No-shows</th><th>Cancelled</th>
                  <th>Unfinished</th><th>Average wait</th><th>Average visit</th>
                </tr>
              </thead>
              <tbody>
                {report.departments.map((d) => (
                  <tr key={d.department_id}><th scope="row">{d.department_name}</th><Cells row={d} /></tr>
                ))}
              </tbody>
              <tfoot>
                <tr><th scope="row">Total</th><Cells row={totals} /></tr>
              </tfoot>
            </table>
          </div>
        </section>
      )}
    </>
  );
}

function Cells({ row }) {
  return (
    <>
      <td>{row.registered}</td>
      <td>{row.completed}</td>
      <td>{row.no_show}</td>
      <td>{row.cancelled}</td>
      <td>{row.unfinished}</td>
      <td>{minutesText(row.average_wait_minutes)}</td>
      <td>{minutesText(row.average_service_minutes)}</td>
    </>
  );
}
