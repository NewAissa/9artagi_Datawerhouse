import { useApi } from "../../core/useApi";
import { Value } from "../../components/Value";
import { Panel, Status } from "../../components/ui";

const LIMITS = [
  ["Available seasons", "The current dataset covers seasons 2022/23 to 2024/25. The source API plan limits access to newer season data."],
  ["Eligibility is never assumed", "Nationality or a Wikidata entry does not prove FIFA eligibility. Verification by authorized staff is required."],
  ["League strength is not equal", "A rate in one league is not directly comparable with another. League context is useful, but does not automatically correct the comparison."],
  ["Small samples", "Below the minimum minutes threshold, a rate is not shown. Confidence is reported alongside every ranking score."],
];

function displayReason(value: string) {
  const normalized = String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/[_-]+/g, " ");

  if (
    normalized.includes("not reported") ||
    normalized.includes("source does not report") ||
    normalized.includes("source not reported")
  ) {
    return "Unavailable in source";
  }

  return normalized || "Unspecified";
}

export function Quality() {
  const { data: d, err, loading } = useApi<any>("/api/quality");

  if (!d || err || loading) {
    return <Status loading={loading} err={err} />;
  }

  const states = [
    {
      title: "Reported value",
      description: "A numeric value supplied by the source.",
      value: 12,
    },
    {
      title: "Recorded zero",
      description: "The source explicitly supplied 0. It is a valid value.",
      value: 0,
    },
    {
      title: "Unavailable value",
      description: "No usable value is available. It remains NULL and is not treated as zero.",
      value: null,
    },
  ];

  return (
    <>
      <div className="states">
        {states.map(state => (
          <div key={state.title} className="state">
            <strong>{state.title}</strong>
            <span className="muted">{state.description}</span>
            <span className="ex">
              <Value v={state.value} />
            </span>
          </div>
        ))}
      </div>

      <div className="grid2">
        <Panel
          title="How complete is each statistic?"
          note="Share of eligible player-season records with a known value. Low coverage reflects source-data limitations, not necessarily pipeline errors."
        >
          <div className="bars">
            {d.completeness.map((c: any) => (
              <div key={c.measure} className="bar">
                <span>{c.measure.replace(/_/g, " ")}</span>
                <i>
                  <b style={{ width: `${c.pct}%` }} />
                </i>
                <em>{c.pct.toFixed(0)}%</em>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Rejected records, kept for audit" note={`Data: ${d.source}`}>
          <table>
            <thead>
              <tr>
                <th>Reason</th>
                <th>Rows</th>
              </tr>
            </thead>
            <tbody>
              {d.rejected.map((r: any) => (
                <tr key={r.reason}>
                  <td>{displayReason(r.reason)}</td>
                  <td>{r.rows}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {d.goalkeeperGaps.length > 0 && (
            <p className="warn">
              Goalkeeper records requiring source verification:
              {" "}{d.goalkeeperGaps.join(", ")}.
              Save-related metrics should be interpreted with caution.
            </p>
          )}
        </Panel>
      </div>

      <Panel
        title="Missing values by reason"
        wide
        note="Missing values remain NULL in the fact table. This audit ledger records why each field is unavailable."
      >
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Dataset</th>
                <th>Field</th>
                <th>Reason</th>
                <th>Missing values</th>
                <th>Affected records</th>
              </tr>
            </thead>
            <tbody>
              {(d.missingness || []).slice(0, 30).map((r: any, i: number) => (
                <tr key={`${r.dataset}-${r.field_name}-${r.missing_reason}-${i}`}>
                  <td>{r.dataset}</td>
                  <td>{r.field_name.replace(/_/g, " ")}</td>
                  <td>{displayReason(r.missing_reason)}</td>
                  <td>{r.missing_count}</td>
                  <td>{r.affected_records}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Panel title="Latest ETL runs" wide>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Run</th>
                <th>Step</th>
                <th>Status</th>
                <th>Finished</th>
                <th>Read</th>
                <th>Loaded</th>
                <th>Rejected</th>
                <th>Message</th>
              </tr>
            </thead>
            <tbody>
              {d.runs.map((r: any) => (
                <tr key={r.run_id}>
                  <td>{r.run_id}</td>
                  <td>{r.step}</td>
                  <td>
                    <span className={`conf ${r.status === "success" ? "High" : "Low"}`}>
                      {r.status}
                    </span>
                  </td>
                  <td>{String(r.finished_at).slice(0, 16)}</td>
                  <td>{r.rows_read}</td>
                  <td>{r.rows_loaded}</td>
                  <td>{r.rows_rejected}</td>
                  <td className="muted">{r.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Panel title="Limits to keep in mind" wide>
        <ul className="limits">
          {LIMITS.map(([title, description]) => (
            <li key={title}>
              <b>{title}</b>: {description}
            </li>
          ))}
        </ul>
      </Panel>
    </>
  );
}
