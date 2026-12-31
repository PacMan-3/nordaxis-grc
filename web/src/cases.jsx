import React, { useState, useEffect } from "react";
import {
  ShieldCheck,
  ChartNoAxesCombined,
  AlarmClock,
  Building2,
  ArrowRight,
} from "lucide-react";
import {
  api,
  Chart,
  Panel,
  Stats,
  Tag,
  Grid,
  Detail,
  Access,
  risk,
  count,
  fmt,
} from "./common";
const cols = [
  ["id", "Risk ID"],
  ["title", "Risk scenario", (r) => <b>{r.title}</b>],
  ["service", "Service"],
  ["owner", "Owner"],
  ["residual", "Residual", (r) => <Tag>{r.rating}</Tag>],
  ["due", "Review by"],
  ["status", "Workflow"],
];
function Exposure({ data, choose }) {
  const [inherent, set] = useState(false);
  return (
    <Panel
      cls="matrix"
      title="Risk heatmap"
      side={
        <select
          aria-label="Exposure"
          value={inherent ? "Inherent" : "Residual"}
          onChange={(e) => set(e.target.value === "Inherent")}
        >
          <option>Residual</option>
          <option>Inherent</option>
        </select>
      }
    >
      <div className="plot">
        <small className="ytitle">Likelihood</small>
        <div className="cells">
          {[5, 4, 3, 2, 1].map((y) => (
            <React.Fragment key={y}>
              <span>{y}</span>
              {[1, 2, 3, 4, 5].map((x) => {
                const ids = data.risks
                  .filter(
                    (r) =>
                      r.impact === x &&
                      (inherent ? r.likelihood : r.residual_likelihood) === y,
                  )
                  .map((r) => r.id);
                return (
                  <button
                    key={x}
                    title={
                      ids.length + " risks · impact " + x + " · likelihood " + y
                    }
                    disabled={!ids.length}
                    onClick={() => choose(ids)}
                    className={"heat " + risk(x * y)}
                  >
                    {ids.length || "–"}
                  </button>
                );
              })}
            </React.Fragment>
          ))}
          <span />
          {[1, 2, 3, 4, 5].map((x) => (
            <span key={x}>{x}</span>
          ))}
        </div>
      </div>
      <div className="xtitle">Impact</div>
    </Panel>
  );
}
export function Overview({ ctx }) {
  const { data: d, go, inspect } = ctx;
  const rate = d.trend.at(-1).pass_rate;
  const hot = d.risks.filter((x) => x.residual >= 12);
  const overdue = hot.filter(
    (x) => x.due < d.cutoff && !["Accepted", "Verified"].includes(x.status),
  );
  const sorted = [...overdue].sort(
    (a, b) => b.residual - a.residual || a.due.localeCompare(b.due),
  );
  return (
    <>
      <Stats
        items={[
          [
            "Registered risks",
            d.risks.length,
            hot.length + " high or critical",
            ShieldCheck,
          ],
          [
            "Control pass rate",
            rate + "%",
            "September · 3 monthly tests",
            ChartNoAxesCombined,
          ],
          [
            "Overdue reviews",
            overdue.length,
            "High and critical risks",
            AlarmClock,
          ],
          [
            "Suppliers on hold",
            count(d.vendors, (r) => r.decision === "Hold"),
            "Of " + d.vendors.length + " suppliers",
            Building2,
          ],
        ]}
      />
      <div className="duo">
        <Panel
          title="Control performance"
          side={<small>Trailing 12 months</small>}
        >
          <div className="legend">
            <span className="dot" />
            Change, incident and backup tests
          </div>
          <Chart
            pts={d.trend.map((x) => x.pass_rate)}
            min={95}
            max={99}
            labels={"Oct Nov Dec Jan Feb Mar Apr May Jun Jul Aug Sep".split(
              " ",
            )}
          />
          <div className="caption">
            Pass rate by test instance across{" "}
            {fmt(d.trend.reduce((a, r) => a + r.tested, 0))} annual records.
          </div>
        </Panel>
        <Exposure data={d} choose={(ids) => go("risks", ids)} />
      </div>
      <Panel
        title="Priority reviews"
        side={
          <button className="link" onClick={() => go("risks")}>
            All risks <ArrowRight size={15} />
          </button>
        }
      >
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {cols.slice(0, -1).map((c) => (
                  <th key={c[0]}>{c[1]}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sorted.slice(0, 5).map((r) => (
                <tr
                  key={r.id}
                  className="linkrow"
                  onClick={() => inspect("risks", r)}
                >
                  {cols.slice(0, -1).map(([k, h, f]) => (
                    <td key={k}>
                      {k === "id" ? (
                        <button className="textbutton">{r.id}</button>
                      ) : f ? (
                        f(r)
                      ) : (
                        r[k]
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}
export function Risks({ ctx }) {
  const { data: d, subset, go, inspect } = ctx;
  const [status, set] = useState("All stages");
  const list = d.risks.filter(
    (r) =>
      (!subset || subset.includes(r.id)) &&
      (status === "All stages" || status === r.status),
  );
  return (
    <>
      <Stats
        items={[
          ["In scope", list.length, "Filtered portfolio"],
          [
            "Pending",
            count(list, (x) => x.status === "Pending"),
            "Awaiting review",
          ],
          [
            "Accepted",
            count(list, (x) => x.status === "Accepted"),
            "Time-bound decisions",
          ],
          [
            "High or critical",
            count(list, (x) => x.residual >= 12),
            "Residual score ≥ 12",
          ],
        ]}
      />
      <Panel
        title="Risk register"
        side={
          subset ? (
            <button className="link" onClick={() => go("risks")}>
              Clear selection
            </button>
          ) : (
            <small>Open a risk to manage treatment</small>
          )
        }
      >
        <Grid
          rows={list}
          columns={cols}
          onPick={(x) => inspect("risks", x)}
          extra={
            <select
              aria-label="Filter stages"
              value={status}
              onChange={(e) => set(e.target.value)}
            >
              {[
                "All stages",
                "Open",
                "Pending",
                "Treating",
                "Verified",
                "Returned",
                "Accepted",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          }
        />
      </Panel>
    </>
  );
}
export function Tests({ ctx }) {
  const t = ctx.data.tests;
  const sum = (k) => t.reduce((a, r) => a + r[k], 0);
  return (
    <>
      <Stats
        items={[
          ["Tests", 8, "Full populations"],
          ["Initial exceptions", fmt(sum("failed")), "Test instances"],
          ["Follow-up", sum("remaining"), "Including historical failures"],
          [
            "Cleared tests",
            count(t, (x) => !x.remaining),
            "No remaining exceptions",
          ],
        ]}
      />
      <Panel
        title="Control testing"
        side={<small>Open a row to inspect evidence</small>}
      >
        <Grid
          rows={t}
          columns={[
            ["id", "Test"],
            ["title", "Objective"],
            ["control", "Control"],
            ["tested", "Tested"],
            ["failed", "Failed"],
            ["remaining", "Remaining"],
            ["stage", "Action", (r) => <Tag>{r.stage}</Tag>],
          ]}
          onPick={(x) => ctx.inspect("tests", x)}
        />
      </Panel>
      <p className="note">
        The follow-up repeats the SQL tests on a separate snapshot. Late
        changes, incidents and historical backup gaps stay on record. Review a
        fresh period before closure.
      </p>
    </>
  );
}
function Exceptions({ row }) {
  const [follow, toggle] = useState(false),
    [records, set] = useState([]);
  useEffect(() => {
    let active = true;
    api("exceptions/" + row.id + "?retest=" + follow).then((x) => {
      if (active) set(x);
    });
    return () => {
      active = false;
    };
  }, [row.id, follow]);
  return (
    <Panel
      title="Exceptions"
      side={
        <button className="link" onClick={() => toggle(!follow)}>
          {follow ? "View baseline" : "View follow-up"}
        </button>
      }
    >
      <Grid
        rows={records}
        columns={[
          ["item", "Item"],
          ["reason", "Reason"],
        ]}
        pageSize={4}
        onPick={null}
      />
      {records[0] && (
        <details>
          <summary>First record</summary>
          <Detail object={records[0]} />
        </details>
      )}
    </Panel>
  );
}
export function Controls({ ctx }) {
  const c = ctx.data.controls;
  return (
    <>
      <Stats
        items={[
          ["Control library", c.length, "93 Annex A references + 7 local"],
          ["Excluded", count(c, (x) => !x.applicable), "With scope rationale"],
          [
            "Working papers",
            count(c, (x) => x.tests.length),
            "Linked to test results",
          ],
          [
            "Evidence requests",
            count(c, (x) => x.evidence === "Requested"),
            "Awaiting a response",
          ],
        ]}
      />
      <Panel
        title="Statement of applicability"
        side={<small>Illustrative mappings</small>}
      >
        <Grid
          rows={c}
          columns={[
            ["id", "Reference"],
            ["title", "Review subject"],
            ["owner", "Owner"],
            ["csf", "CSF category"],
            ["evidence", "Evidence"],
            ["status", "Status", (r) => <Tag>{r.status}</Tag>],
          ]}
          onPick={(x) => ctx.inspect("controls", x)}
        />
      </Panel>
    </>
  );
}
export function Vendors({ ctx }) {
  const v = ctx.data.vendors;
  return (
    <>
      <Stats
        items={[
          ["Suppliers", v.length, "On file"],
          ...["Hold", "Conditional", "Approve"].map((x) => [
            x,
            count(v, (a) => a.decision === x),
            "Review outcome",
          ]),
        ]}
      />
      <Panel
        title="Third-party register"
        side={
          <button
            className="primary"
            onClick={() => ctx.inspect("vendors", {})}
          >
            + Assess supplier
          </button>
        }
      >
        <Grid
          rows={v}
          columns={[
            ["id", "ID"],
            ["name", "Vendor"],
            ["service", "Service"],
            ["tier", "Tier"],
            ["residual", "Score"],
            ["review", "Review by"],
            ["decision", "Decision", (r) => <Tag>{r.decision}</Tag>],
          ]}
          onPick={(x) => ctx.inspect("vendors", x)}
        />
      </Panel>
    </>
  );
}
export function History({ ctx }) {
  return (
    <Panel title="Decision log" side={<small>Stored locally · UTC</small>}>
      <Grid
        rows={ctx.data.history}
        columns={[
          ["when", "Date", (r) => r.when.slice(0, 19).replace("T", " ")],
          ["actor", "Role"],
          ["item", "Case"],
          ["operation", "Action"],
          ["note", "Reason"],
        ]}
        onPick={(x) => ctx.inspect("history", x)}
      />
    </Panel>
  );
}
export function Case({ ctx, kind, row: r }) {
  const d = ctx.data;
  const [note, setNote] = useState(""),
    [due, setDue] = useState("2026-12-31"),
    [revised, setL] = useState(2),
    [err, error] = useState(""),
    [busy, setBusy] = useState(false);
  const [supplier, update] = useState({
    name: r.name || "",
    service: r.service || "",
    criticality: r.criticality || 3,
    sensitivity: r.sensitivity || 3,
    answers: r.answers?.map((a) => a.status) || Array(6).fill("Missing"),
  });
  if (kind === "history")
    return (
      <>
        <Detail object={r} omit={["before", "after"]} />
        {["before", "after"].map((x) => (
          <details key={x}>
            <summary>{x}</summary>
            <pre>{JSON.stringify(JSON.parse(r[x]), null, 2)}</pre>
          </details>
        ))}
      </>
    );
  const operations =
    kind === "risks"
      ? {
          Pending: ["Accept", "Return"],
          Treating: ["Verify", "Treat"],
          Accepted: [],
          Verified: [],
        }[r.status] || ["Submit", "Treat"]
      : kind === "controls"
        ? r.applicable
          ? ["Record evidence", "Request evidence"]
          : []
        : kind === "tests"
          ? r.stage === "Assigned"
            ? ["Validate"]
            : ["Assign"]
          : [r.id ? "Reassess" : "Onboard"];
  const role = (op) =>
    ["Validate", "Accept", "Return", "Verify"].includes(op)
      ? "reviewer"
      : "analyst";
  const allowed = operations.filter((x) => role(x) === d.role);
  const act = async (operation) => {
    try {
      setBusy(true);
      error("");
      await ctx.mutate(kind, r.id || "new", {
        operation,
        version: r.version || 0,
        note,
        ...(kind === "vendors" ? supplier : {}),
        ...(kind === "risks" ? { due, revised } : {}),
      });
    } catch (e) {
      error(e.message);
    } finally {
      setBusy(false);
    }
  };
  const control = d.controls.find((c) => c.id === r.control);
  const related = d.risks.filter(
    (x) => x.control === (r.control || r.id) || (x.vendor === r.id && r.id),
  );
  return (
    <>
      <Detail object={r} omit={["version"]} />
      {control && (
        <button
          className="link"
          onClick={() => ctx.inspect("controls", control)}
        >
          {control.id} · {control.title} <ArrowRight size={14} />
        </button>
      )}
      {r.tests?.map((id) => (
        <button
          className="link"
          key={id}
          onClick={() =>
            ctx.inspect(
              "tests",
              d.tests.find((t) => t.id === id),
            )
          }
        >
          Inspect {id}
          <ArrowRight size={14} />
        </button>
      ))}
      {related.length > 0 && (
        <p>
          <button
            className="link"
            onClick={() =>
              ctx.go(
                "risks",
                related.map((x) => x.id),
              )
            }
          >
            {related.length} related risks <ArrowRight size={14} />
          </button>
        </p>
      )}
      {kind === "vendors" && (
        <div className="form">
          <h3>Due diligence</h3>
          {!r.id &&
            ["name", "service"].map((k) => (
              <label key={k}>
                {k}
                <input
                  value={supplier[k]}
                  maxLength="48"
                  onChange={(e) => update({ ...supplier, [k]: e.target.value })}
                />
              </label>
            ))}
          {["criticality", "sensitivity"].map((k) => (
            <label key={k}>
              {k}
              <select
                value={supplier[k]}
                onChange={(e) => update({ ...supplier, [k]: +e.target.value })}
              >
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
          ))}
          {(r.answers || d.vendors[0].answers).map((a, i) => (
            <label key={i}>
              {a.question}
              <small>{a.request}</small>
              <select
                value={supplier.answers[i]}
                onChange={(e) =>
                  update({
                    ...supplier,
                    answers: supplier.answers.map((v, j) =>
                      j === i ? e.target.value : v,
                    ),
                  })
                }
              >
                {[
                  "Missing",
                  "Verified",
                  "Expired",
                  "Contradicted",
                  "Out of scope",
                  "No",
                ].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              {r.id && <small>{a.action}</small>}
            </label>
          ))}
        </div>
      )}
      {kind === "tests" && <Exceptions row={r} />}
      {operations.length > 0 && (
        <div className="form">
          <h3>Record a decision</h3>
          {allowed.length > 0 ? (
            <>
              {kind === "risks" && d.role === "analyst" && (
                <label>
                  Review deadline
                  <input
                    type="date"
                    value={due}
                    onChange={(e) => setDue(e.target.value)}
                  />
                </label>
              )}
              {allowed.includes("Verify") && (
                <label>
                  Reassessed likelihood
                  <select
                    value={revised}
                    onChange={(e) => setL(+e.target.value)}
                  >
                    {[1, 2, 3, 4, 5].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </label>
              )}
              <label>
                Rationale or evidence reference
                <textarea
                  value={note}
                  maxLength="480"
                  placeholder="Describe the evidence and next step"
                  onChange={(e) => setNote(e.target.value)}
                />
              </label>
              <div className="inline">
                {allowed.map((op) => (
                  <button
                    className="primary"
                    key={op}
                    disabled={busy || note.trim().length < 5}
                    onClick={() => act(op)}
                  >
                    {{
                      Submit: "Propose acceptance",
                      Treat: "Plan treatment",
                      Verify: "Verify treatment",
                    }[op] || op}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <Access ctx={ctx} need={role(operations[0])} />
          )}
          {err && <p className="error">{err}</p>}
        </div>
      )}
      {d.history
        .filter((e) => e.item === r.id)
        .map((e) => (
          <p key={e.id} className="note">
            {e.actor} · {e.operation} · {e.note}
          </p>
        ))}
    </>
  );
}
