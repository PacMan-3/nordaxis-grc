import React, { useState, useEffect } from "react";
import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Search,
  X,
  Download,
  LockKeyhole,
} from "lucide-react";
export async function api(path, payload) {
  const r = await fetch(
    "/api/" + path,
    payload
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-NordAxis": "case" },
          body: JSON.stringify(payload),
        }
      : {},
  );
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : e.detail?.[0]?.msg || "Request failed. Refresh the case.",
    );
  }
  return r.json();
}
export const fmt = (n) => n.toLocaleString("en-CA");
export const cash = (n) => "$" + fmt(n);
export const compact = (n) =>
  "$" + (n >= 1e6 ? (n / 1e6).toFixed(2) + "M" : Math.round(n / 1000) + "k");
export const count = (xs, test) => xs.filter(test).length;
export const risk = (v) =>
  v >= 20 ? "Critical" : v >= 12 ? "High" : v >= 6 ? "Moderate" : "Low";
export function Tag({ children }) {
  const tone = [
    "Critical",
    "Hold",
    "Fail",
    "Gap",
    "Miss",
    "Drift",
    "Contradicted",
    "Open exceptions",
  ].includes(children)
    ? "red"
    : [
          "High",
          "Partial",
          "Conditional",
          "Pending",
          "Missing",
          "Expired",
          "Out of scope",
          "Returned",
          "Requested",
          "No",
        ].includes(children)
      ? "amber"
      : [
            "Low",
            "Met",
            "Implemented",
            "Funded",
            "Verified",
            "Validated",
            "Approve",
            "Pass",
            "Accepted",
            "Recorded",
          ].includes(children)
        ? "green"
        : "neutral";
  return <span className={"tag " + tone}>{children}</span>;
}
export function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([title, value, sub, Icon], i) => (
        <article className="panel metric" key={title}>
          <div className="row">
            <span>{title}</span>
            {Icon && <Icon className={"ico i" + i} size={18} />}
          </div>
          <strong>{value}</strong>
          <small>{sub}</small>
        </article>
      ))}
    </div>
  );
}
export function Panel({ title, side, children, cls = "" }) {
  return (
    <section className={"panel " + cls}>
      <div className="panelhead row">
        <h2>{title}</h2>
        {side}
      </div>
      {children}
    </section>
  );
}
export function Detail({ object, omit = [] }) {
  return (
    <dl>
      {Object.entries(object)
        .filter(
          ([k, v]) => !omit.includes(k) && v !== null && typeof v !== "object",
        )
        .map(([k, v]) => (
          <div key={k}>
            <dt>{k.replaceAll("_", " ")}</dt>
            <dd>{String(v)}</dd>
          </div>
        ))}
    </dl>
  );
}
export function Grid({
  rows,
  columns,
  onPick,
  pageSize = 9,
  filter = "",
  label = "Search records",
  extra,
}) {
  const [q, setQ] = useState(filter),
    [page, setPage] = useState(0),
    [sort, setSort] = useState(null);
  useEffect(() => {
    setPage(0);
    setQ(filter);
  }, [filter]);
  const shown = rows.filter((r) =>
    Object.values(r).some(
      (v) =>
        typeof v !== "object" &&
        String(v).toLowerCase().includes(q.toLowerCase()),
    ),
  );
  if (sort)
    shown.sort(
      (a, b) =>
        String(a[sort.k] ?? "").localeCompare(String(b[sort.k] ?? ""), "en", {
          numeric: true,
        }) * sort.dir,
    );
  const p = Math.min(page, Math.max(0, Math.ceil(shown.length / pageSize) - 1));
  return (
    <>
      <div className="row filters">
        <label className="field">
          <Search size={16} />
          <input
            type="search"
            placeholder={label}
            aria-label={label}
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(0);
            }}
          />
        </label>
        {extra}
        <small>{shown.length} records</small>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {columns.map(([k, h]) => (
                <th key={k}>
                  <button
                    onClick={() =>
                      setSort({ k, dir: sort?.k === k ? -sort.dir : 1 })
                    }
                  >
                    {h}
                    {sort?.k === k ? (sort.dir > 0 ? " ↑" : " ↓") : ""}
                  </button>
                </th>
              ))}
              {onPick && <th />}
            </tr>
          </thead>
          <tbody>
            {shown.slice(p * pageSize, (p + 1) * pageSize).map((r, i) => (
              <tr
                key={i}
                className={onPick ? "linkrow" : ""}
                onClick={() => onPick?.(r)}
              >
                {columns.map(([k, h, render]) => (
                  <td key={k}>{render ? render(r) : String(r[k] ?? "—")}</td>
                ))}
                {onPick && (
                  <td>
                    <button
                      className="icon"
                      aria-label={"Inspect " + (r.id || r.item || i)}
                    >
                      <ArrowUpRight size={15} />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!shown.length && <p className="empty">No matching records.</p>}
      {shown.length > pageSize && (
        <footer className="row">
          <small>
            Page {p + 1} of {Math.ceil(shown.length / pageSize)}
          </small>
          <div className="inline">
            <button
              className="quiet"
              aria-label="Previous"
              disabled={!p}
              onClick={() => setPage(p - 1)}
            >
              <ChevronLeft size={16} />
            </button>
            <button
              className="quiet"
              aria-label="Next"
              disabled={(p + 1) * pageSize >= shown.length}
              onClick={() => setPage(p + 1)}
            >
              <ChevronRight size={16} />
            </button>
          </div>
        </footer>
      )}
    </>
  );
}
export function Drawer({ title, close, children }) {
  useEffect(() => {
    const f = (e) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, [close]);
  return (
    <div
      className="shade"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <aside role="dialog" aria-modal="true" aria-label={title}>
        <div className="row drawerhead">
          <h2>{title}</h2>
          <button className="icon" aria-label="Close" onClick={close}>
            <X size={21} />
          </button>
        </div>
        {children}
      </aside>
    </div>
  );
}
export function Access({ ctx, need }) {
  return (
    <div className="note">
      This step requires the {need} role.{" "}
      <button className="link" onClick={ctx.login}>
        <LockKeyhole size={14} />
        Sign in
      </button>
    </div>
  );
}
export function ExportMenu({ close }) {
  return (
    <div className="exports">
      {[
        ["pdf", "Committee brief · EN / FR"],
        ["xlsx", "Excel workpapers"],
        ["zip", "Evidence bundle"],
        ["oscal", "OSCAL results"],
      ].map(([ext, t]) => (
        <a
          key={ext}
          onClick={close}
          href={ext === "oscal" ? "/api/oscal" : "/api/export/" + ext}
          download={ext === "oscal" ? "assessment-results.json" : undefined}
        >
          <Download size={15} />
          {t}
        </a>
      ))}
    </div>
  );
}
export function Range({
  name,
  value,
  set,
  min = 0,
  max,
  step = 1,
  show = (x) => x,
}) {
  return (
    <label className="range">
      <span className="row">
        {name}
        <b>{show(value)}</b>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => set(+e.target.value)}
      />
    </label>
  );
}
export function Chart({
  pts,
  compare,
  labels,
  min = 0,
  max = 100,
  unit = "%",
  decimals = 0,
}) {
  const [pick, setPick] = useState(null);
  const x = (i) => 42 + (590 * i) / (pts.length - 1),
    y = (n) => 185 - (165 * (n - min)) / (max - min);
  const coords = (arr) => arr.map((n, i) => x(i) + "," + y(n)).join(" ");
  return (
    <div className="chart">
      <svg
        viewBox="0 0 650 226"
        role="img"
        aria-label="Trend. Hover over a period for exact figures"
        onMouseLeave={() => setPick(null)}
      >
        <defs>
          <linearGradient id="shade" x2="0" y2="1">
            <stop offset="0%" stopColor="#159379" stopOpacity=".19" />
            <stop offset="100%" stopColor="#159379" stopOpacity=".01" />
          </linearGradient>
        </defs>
        {Array.from({ length: 5 }, (_, i) => {
          const n = min + ((max - min) * i) / 4;
          return (
            <g key={i}>
              <line
                x1="42"
                x2="632"
                y1={y(n)}
                y2={y(n)}
                stroke="#dae4e2"
                strokeDasharray="4 4"
              />
              <text x="0" y={y(n) + 4}>
                {n.toFixed(decimals) + unit}
              </text>
            </g>
          );
        })}
        <polygon
          points={"42,185 " + coords(pts) + " 632,185"}
          fill="url(#shade)"
        />
        {compare && (
          <polyline
            points={coords(compare)}
            stroke="#d28b38"
            strokeDasharray="6 4"
            fill="none"
            strokeWidth="2.2"
          />
        )}
        <polyline
          points={coords(pts)}
          stroke="#0e7c67"
          strokeLinejoin="round"
          fill="none"
          strokeWidth="3"
        />
        {pts.map((p, i) => (
          <g key={i}>
            {labels[i] && (
              <text x={x(i)} textAnchor="middle" y="211">
                {labels[i]}
              </text>
            )}
            {(!compare || i === pick) && (
              <circle
                cx={x(i)}
                cy={y(p)}
                r={pick === i ? 5 : 3.5}
                fill="white"
                stroke="#0e7c67"
                strokeWidth="2.5"
              />
            )}
            <rect
              x={x(i) - 295 / (pts.length - 1)}
              y="0"
              width={590 / (pts.length - 1)}
              height="190"
              fill="transparent"
              onMouseEnter={() => setPick(i)}
            />
          </g>
        ))}
        {pick !== null && (
          <g
            transform={
              "translate(" + Math.max(42, Math.min(488, x(pick) - 67)) + ",2)"
            }
            pointerEvents="none"
          >
            <rect rx="6" width="150" height="26" fill="#163331" />
            <text className="value" x="75" y="18" textAnchor="middle">
              {(labels[pick] || "$" + pick * 0.25 + "M") +
                "   " +
                pts[pick] +
                unit +
                (compare ? " / " + compare[pick] + unit : "")}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}
