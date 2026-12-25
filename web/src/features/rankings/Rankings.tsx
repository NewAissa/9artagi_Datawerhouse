import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useApi } from "../../core/useApi";
import { useFilters } from "../../core/filters";
import { num } from "../../core/format";
import { Value } from "../../components/Value";
import { Status } from "../../components/ui";

const POSITIONS = ["Attacker", "Midfielder", "Defender", "Goalkeeper"];

function KpiCoverage({ coverage }: { coverage?: any }) {
  if (!coverage || !Number.isFinite(coverage.total_records) ||
      coverage.total_records <= 0) {
    return <small className="muted">Coverage unavailable</small>;
  }

  const count = coverage.effective_records ?? coverage.available_records;
  const total = coverage.total_records;

  const percentage =
    coverage.rate_coverage_pct ?? coverage.coverage_pct;

  if (!Number.isFinite(count) || !Number.isFinite(percentage)) {
    return <small className="muted">Coverage unavailable</small>;
  }

  return (
    <small
      className="muted"
      title={`${count} of ${total} selected player-club-competition-season records support this KPI.`}
    >
      {count}/{total} · {percentage.toFixed(0)}% coverage
    </small>
  );
}

export function Rankings() {
  const { meta, minMinutes } = useFilters();
  const [pos, setPos] = useState("Attacker");
  const [weights, setWeights] = useState<Record<string, number>>({});

  const extra = useMemo(
    () => `&position=${pos}&weights=${encodeURIComponent(JSON.stringify(weights))}`,
    [pos, weights]
  );

  const { data: d, err, loading } = useApi<any>("/api/rankings", extra);
  const kpis = meta?.kpis[pos] ?? [];

  return (
    <>
      <div className="tabs" role="tablist" aria-label="Position">
        {POSITIONS.map(p => (
          <button
            key={p}
            role="tab"
            aria-selected={p === pos}
            className={p === pos ? "on" : ""}
            onClick={() => setPos(p)}
          >
            {p}
          </button>
        ))}
      </div>

      <details className="panel weights">
        <summary>
          Score weights <span className="muted">(0 = ignore a KPI, 3 = count triple)</span>
        </summary>
        <div className="wgrid">
          {kpis.map(k => (
            <label key={k.key}>
              {k.label}: <b>{weights[k.key] ?? 1}</b>
              <input
                type="range"
                min={0}
                max={3}
                step={0.5}
                value={weights[k.key] ?? 1}
                onChange={e =>
                  setWeights(w => ({ ...w, [k.key]: +e.target.value }))
                }
              />
            </label>
          ))}
        </div>
      </details>

      {(!d || err || loading || d.count === 0) && (
        <Status loading={loading} err={err} empty={d?.count === 0} />
      )}

      {d && d.count > 0 && !err && (
        <section className="panel wide">
          <p className="muted">
            {d.count} {pos.toLowerCase()}s with at least {minMinutes} minutes,
            compared with each other. Score is the weighted average of
            percentiles inside this group (100 = best).
          </p>

          <p className="muted">
            KPI coverage shows how many selected player-club-competition-season
            records support each statistic. Per-90 coverage also requires
            valid minutes. Missing values are not treated as zero.
          </p>

          {d.count < 8 && (
            <p className="warn">
              Small peer group: percentiles are rough. Add more players to
              the warehouse for stronger comparisons.
            </p>
          )}

          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Player</th>
                  <th>Age</th>
                  <th>Club</th>
                  <th>Minutes</th>
                  <th>Confidence</th>
                  <th>Score</th>
                  <th>Why</th>
                  <th>Limits</th>
                  {kpis.map(k => <th key={k.key}>{k.label}</th>)}
                </tr>
              </thead>

              <tbody>
                {d.rows.map((r: any, i: number) => (
                  <tr key={r.id}>
                    <td className="rank">
                      {r.score == null ? "—" : i + 1}
                    </td>

                    <td>
                      <Link
                        to={`/player?id=${r.id}`}
                        className="plink rank-player"
                      >
                        {r.photo_url && (
                          <img
                            className="rank-player-photo"
                            src={r.photo_url}
                            alt=""
                            loading="lazy"
                          />
                        )}
                        <span>{r.name}</span>
                      </Link>
                    </td>

                    <td><Value v={r.age} /></td>
                    <td className="club">
                      <span className="rank-club">
                        {r.logo_url && (
                          <img
                            className="rank-club-logo"
                            src={r.logo_url}
                            alt=""
                            loading="lazy"
                          />
                        )}
                        <span>{r.club}</span>
                      </span>
                    </td>
                    <td>{num(r.minutes)}</td>

                    <td>
                      <span className={`conf ${r.confidence}`}>
                        {r.confidence}
                      </span>
                    </td>

                    <td className="score">
                      {r.score == null ? (
                        <span className="nr">not enough KPIs</span>
                      ) : (
                        <div
                          className="gauge"
                          title={`${r.score.toFixed(0)} / 100`}
                        >
                          <i style={{ width: `${r.score}%` }} />
                          <b>{r.score.toFixed(0)}</b>
                        </div>
                      )}
                    </td>

                    <td className="why">{r.why}</td>
                    <td className="muted">{r.limits.join(", ")}</td>

                    {kpis.map(k => (
                      <td key={k.key}>
                        <div><Value v={r.kpis[k.key]} digits={2} /></div>
                        <KpiCoverage coverage={r.coverage?.[k.key]} />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="muted note">
            A high score means: worth a closer look by an analyst.
            It is not a selection and says nothing about national-team eligibility.
          </p>
        </section>
      )}
    </>
  );
}
