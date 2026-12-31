import React, { useState } from "react";
import {
  api,
  Chart,
  Panel,
  Grid,
  Stats,
  Tag,
  Range,
  Access,
  cash,
  compact,
  count,
  Detail,
} from "./common";
export function Quant({ ctx }) {
  const [q, set] = useState(ctx.data.quant),
    [args, update] = useState({
      budget: 350000,
      frequency: 1,
      severity: 1,
      effect: 1,
    }),
    [busy, load] = useState(false);
  const run = async () => {
    try {
      load(true);
      set(await api("quant?" + new URLSearchParams(args)));
    } catch (e) {
      ctx.notify(e.message);
    } finally {
      load(false);
    }
  };
  return (
    <>
      <Stats
        items={[
          ["Current loss", compact(q.current.mean), "Annual mean · CAD"],
          ["After controls", compact(q.proposed.mean), "Annual mean · CAD"],
          ["Control cost", cash(q.spend), "Budget " + cash(q.budget)],
          ["Net benefit", cash(q.net), "Expected annual savings"],
        ]}
      />
      <div className="duo">
        <Panel
          title="Annual loss exceedance"
          side={<small>100,000 years</small>}
        >
          <div className="legend">
            <span className="dot" /> Proposed <span className="dot gold" />{" "}
            Current
          </div>
          <Chart
            pts={q.curve.map((x) => x.proposed)}
            compare={q.curve.map((x) => x.current)}
            labels={q.curve.map((x, i) =>
              i % 8 === 0 ? "$" + x.cad / 1e6 + "M" : "",
            )}
          />
          <div className="caption">
            95th percentile loss changes from {cash(q.current.p95)} to{" "}
            {cash(q.proposed.p95)}.{" "}
            <a
              download="scenario.json"
              className="link"
              href={
                "data:application/json;charset=utf-8," +
                encodeURIComponent(JSON.stringify(q, null, 2))
              }
            >
              Save run
            </a>
          </div>
        </Panel>
        <Panel title="Model assumptions">
          <div className="ranges">
            {[
              ["budget", "Annual budget", 0, 1000000, 10000],
              ["frequency", "Event frequency", 0.25, 2, 0.05],
              ["severity", "Loss severity", 0.25, 2, 0.05],
              ["effect", "Control effectiveness", 0, 1.4, 0.05],
            ].map(([k, name, min, max, step]) => (
              <Range
                key={k}
                name={name}
                min={min}
                max={max}
                step={step}
                value={args[k]}
                set={(v) => update({ ...args, [k]: v })}
                show={(v) => (k === "budget" ? cash(v) : v.toFixed(2) + "×")}
              />
            ))}
            <button className="primary" disabled={busy} onClick={run}>
              {busy ? "Calculating…" : "Run simulation"}
            </button>
          </div>
        </Panel>
      </div>
      <Panel
        title="Control investments"
        side={<small>32 combinations evaluated</small>}
      >
        <Grid
          rows={q.scenarios}
          columns={[
            ["name", "Scenario"],
            ["control", "Treatment"],
            ["cost", "Cost", (r) => cash(r.cost)],
            ["avoided", "Loss avoided", (r) => cash(r.avoided)],
            ["net", "Net", (r) => cash(r.net)],
            [
              "id",
              "Selection",
              (r) => (
                <Tag>{q.funded.includes(r.id) ? "Funded" : "Deferred"}</Tag>
              ),
            ],
          ]}
          onPick={(r) => ctx.go("risks", [r.id])}
        />
      </Panel>
      <Panel
        title="Sensitivity to avoided losses"
        side={<small>Selected investments held fixed</small>}
      >
        <div className="sensitivity">
          {q.sensitivity.map((x) => (
            <div key={x.factor}>
              <small>{Math.round(x.factor * 100)}% of estimate</small>
              <h3>{cash(x.net)}</h3>
            </div>
          ))}
        </div>
      </Panel>
      <p className="note">
        All values use synthetic assumptions. This view runs independent what-if
        scenarios. The committee brief and workbook preserve the baseline
        budget.
      </p>
    </>
  );
}
export function Cloud({ ctx }) {
  const rows = ctx.data.cloud;
  return (
    <>
      <Stats
        items={[
          ["Checks", rows.length, "Six services × five rules"],
          [
            "New drift",
            count(rows, (x) => x.status === "Drift"),
            "Since baseline",
          ],
          [
            "Observed failures",
            count(rows, (x) => x.status !== "Pass"),
            "Policy gate blocked",
          ],
          [
            "Still failing",
            count(rows, (x) => x.retest === "Fail"),
            "After remediation",
          ],
        ]}
      />
      <Panel
        title="Policy evidence"
        side={
          <a
            href="/api/oscal"
            download="assessment-results.json"
            className="link"
          >
            Download OSCAL
          </a>
        }
      >
        <Grid
          rows={rows}
          columns={[
            ["asset", "Service"],
            ["check", "Rule"],
            ["control", "ISO ref."],
            ["nist", "NIST"],
            ["cis", "CIS"],
            [
              "before",
              "Baseline",
              (r) => <Tag>{r.before ? "Pass" : "Fail"}</Tag>,
            ],
            ["status", "Observed", (r) => <Tag>{r.status}</Tag>],
            ["retest", "Follow-up", (r) => <Tag>{r.retest}</Tag>],
          ]}
          onPick={(r) =>
            ctx.inspect(
              "controls",
              ctx.data.controls.find((c) => c.id === r.control),
            )
          }
        />
      </Panel>
      <p className="note">
        The archive still lacks a recovery replica. Keep the release on hold
        until a new snapshot passes. These checks use offline Terraform
        fixtures.
      </p>
    </>
  );
}
export function Continuity({ ctx }) {
  const [rows, set] = useState(ctx.data.services),
    [delay, wait] = useState(0),
    [fast, accelerate] = useState(false),
    [run, busy] = useState(false);
  async function update(d, f) {
    try {
      set(await api("continuity?delay=" + d + "&accelerated=" + f));
    } catch (e) {
      ctx.notify(e.message);
    }
  }
  const drill = async () => {
    try {
      busy(true);
      await ctx.mutate("drills", "new", {
        operation: "Restore",
        note: "Restored isolated ledger and checked the copy against the source snapshot.",
      });
    } catch (e) {
      ctx.notify(e.message);
    } finally {
      busy(false);
    }
  };
  return (
    <>
      <Stats
        items={[
          ["Services", rows.length, "Critical processes"],
          ["RTO missed", count(rows, (x) => x.time_gap), "Time to recovery"],
          ["RPO missed", count(rows, (x) => x.data_gap), "Data age limit"],
          [
            "Service exposure",
            compact(rows.reduce((a, x) => a + x.exposure, 0)),
            "Gross · overlaps possible",
          ],
        ]}
      />
      <Panel
        title="Recovery sequence"
        side={
          <button
            className="quiet"
            onClick={() => {
              accelerate(!fast);
              update(delay, !fast);
            }}
          >
            {fast ? "Use baseline" : "Accelerate ledger"}
          </button>
        }
      >
        <div className="ranges">
          <Range
            name="Mobilization delay"
            max={90}
            step={5}
            value={delay}
            show={(v) => v + " min"}
            set={(v) => {
              wait(v);
              update(v, fast);
            }}
          />
          <div className="legend">
            <span className="dot" />
            {fast ? "Accelerated ledger" : "Baseline plan"} · minutes from
            declaration
          </div>
          {rows.map((r) => (
            <div className="gantt" key={r.id}>
              <span>{r.name}</span>
              <div>
                <i
                  style={{
                    left: r.start / 4 + "%",
                    width: (r.recovered - r.start) / 4 + "%",
                    background: r.time_gap ? "#d56743" : "#168671",
                  }}
                />
                <u style={{ left: r.rto / 4 + "%" }} />
              </div>
              <b>{r.recovered}m</b>
            </div>
          ))}
        </div>
      </Panel>
      <Panel
        title="Business impact analysis"
        side={<small>All times in minutes</small>}
      >
        <Grid
          rows={rows}
          columns={[
            ["name", "Process"],
            ["depends", "Dependency"],
            ["rto", "RTO"],
            ["recovered", "Actual"],
            ["rpo", "RPO"],
            ["copy_age", "Age"],
            ["status", "Result", (r) => <Tag>{r.status}</Tag>],
            ["workaround", "Interim procedure"],
          ]}
        />
      </Panel>
      <Panel title="Restore verification">
        <div className="ranges">
          <p>
            Restore 10,000 synthetic rows into a fresh SQLite database.
            Reconcile the digest and identify items requiring replay.
          </p>
          {ctx.data.role === "analyst" ? (
            <button disabled={run} onClick={drill} className="primary">
              Run restore drill
            </button>
          ) : (
            <Access ctx={ctx} need="analyst" />
          )}
          {ctx.data.drills.map((x) => (
            <details key={x.id} open>
              <summary>
                {x.id} · {x.verified ? "Verified" : "Mismatch"} · {x.restore_ms}{" "}
                ms
              </summary>
              <Detail object={x} />
            </details>
          ))}
        </div>
      </Panel>
    </>
  );
}
