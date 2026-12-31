import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  ShieldCheck,
  ClipboardCheck,
  ChartSpline,
  LibraryBig,
  Building2,
  CloudCheck,
  History,
  Activity,
  Download,
  ChevronDown,
  Menu,
  ChevronRight,
} from "lucide-react";
import { api, Drawer, ExportMenu } from "./common";
import {
  Overview,
  Risks,
  Tests,
  Controls,
  Vendors,
  Case,
  History as Log,
} from "./cases";
import { Quant, Cloud, Continuity } from "./science";
import "./theme.css";
const pages = {
  overview: [
    "Overview",
    LayoutDashboard,
    Overview,
    "Risk overview",
    "Monitor controls and review the most urgent decisions.",
  ],
  risks: [
    "Risk register",
    ShieldCheck,
    Risks,
    "Enterprise risk",
    "Review exposure, plan treatment and record acceptance.",
  ],
  itgc: [
    "Control testing",
    ClipboardCheck,
    Tests,
    "IT general controls",
    "Compare the original audit with a separate follow-up snapshot.",
  ],
  quant: [
    "Loss modelling",
    ChartSpline,
    Quant,
    "Cyber risk quantification",
    "Estimate annual loss and choose controls within a fixed budget.",
  ],
  controls: [
    "Control library",
    LibraryBig,
    Controls,
    "ISO 27001 readiness",
    "Review applicability, evidence and control ownership.",
  ],
  vendors: [
    "Third parties",
    Building2,
    Vendors,
    "Third-party risk",
    "Evaluate assurance evidence and schedule the next review.",
  ],
  cloud: [
    "Policy checks",
    CloudCheck,
    Cloud,
    "Continuous compliance",
    "Trace policy drift and validate the remediated configuration.",
  ],
  recovery: [
    "Continuity",
    Activity,
    Continuity,
    "Business continuity",
    "Test a dependency outage and verify a local backup.",
  ],
  history: [
    "Activity",
    History,
    Log,
    "Decision history",
    "Inspect before and after values for each recorded action.",
  ],
};
function Login({ ctx }) {
  const [role, choose] = useState("analyst"),
    [code, enter] = useState(""),
    [msg, error] = useState("");
  return (
    <form
      className="form"
      onSubmit={async (e) => {
        e.preventDefault();
        try {
          await api("login", { role, code });
          await ctx.refresh();
          ctx.close();
        } catch (ex) {
          error(ex.message);
        }
      }}
    >
      <p>
        Use the temporary code printed in the local server terminal. Viewers can
        browse all fictional records without signing in.
      </p>
      <label>
        Role
        <select value={role} onChange={(e) => choose(e.target.value)}>
          <option value="analyst">Analyst</option>
          <option value="reviewer">Reviewer</option>
        </select>
      </label>
      <label>
        Session code
        <input
          type="password"
          autoComplete="off"
          value={code}
          required
          onChange={(e) => enter(e.target.value)}
        />
      </label>
      <button className="primary">Sign in</button>
      {ctx.data.role !== "viewer" && (
        <button
          type="button"
          className="quiet"
          onClick={async () => {
            await api("logout", {});
            await ctx.refresh();
            ctx.close();
          }}
        >
          Return to viewer
        </button>
      )}
      {msg && <p className="error">{msg}</p>}
    </form>
  );
}
function App() {
  const [data, set] = useState(null),
    [loading, fail] = useState("Opening the case…"),
    [page, nav] = useState(
      Object.hasOwn(pages, location.hash.slice(1))
        ? location.hash.slice(1)
        : "overview",
    );
  const [mobile, toggle] = useState(false),
    [subset, limit] = useState(null),
    [detail, open] = useState(null),
    [exports, show] = useState(false),
    [toast, notify] = useState("");
  const refresh = async () => set(await api("case"));
  useEffect(() => {
    refresh().catch((e) => fail(e.message));
    const back = () => {
      let id = location.hash.slice(1);
      nav(Object.hasOwn(pages, id) ? id : "overview");
      limit(null);
      open(null);
    };
    addEventListener("popstate", back);
    return () => removeEventListener("popstate", back);
  }, []);
  useEffect(() => {
    if (toast) {
      let t = setTimeout(() => notify(""), 3800);
      return () => clearTimeout(t);
    }
  }, [toast]);
  if (!data) return <p className="empty">{loading}</p>;
  const go = (id, ids = null) => {
    history.pushState(null, "", "#" + id);
    limit(ids);
    nav(id);
    toggle(false);
    open(null);
    show(false);
    window.scrollTo(0, 0);
  };
  const ctx = {
    data,
    go,
    subset,
    notify,
    refresh,
    login: () => open({ kind: "login" }),
    inspect: (kind, row) => open({ kind, row }),
    close: () => open(null),
    mutate: async (kind, key, obj) => {
      await api("record/" + kind + "/" + key, obj);
      await refresh();
      open(null);
      notify("Saved to decision history");
    },
  };
  const [name, , View, title, desc] = pages[page];
  return (
    <div className="app" onClick={() => exports && show(false)}>
      {mobile && <div className="veil" onClick={() => toggle(false)} />}
      <nav className={mobile ? "expanded" : ""}>
        <div className="brand">
          <img src="/static/mark.svg" width="38" />
          <div>
            NordAxis<small>FINANCIAL</small>
          </div>
        </div>
        {Object.entries(pages).map(([id, [name, I]], i) => (
          <React.Fragment key={id}>
            {[0, 2, 8].includes(i) && (
              <h4>
                {i === 0
                  ? "Workspace"
                  : i === 2
                    ? "Assurance labs"
                    : "Administration"}
              </h4>
            )}
            <button
              className={id === page ? "active" : ""}
              onClick={() => go(id)}
            >
              <I size={17} />
              {name}
            </button>
          </React.Fragment>
        ))}
        <div className="navfoot">
          <div>
            <span className="dot" /> Local workspace
          </div>
          <small>Synthetic data · Q3 2026</small>
        </div>
      </nav>
      <main>
        <header className="row">
          <div className="inline">
            <button
              aria-label="Show menu"
              className="icon menu"
              onClick={() => toggle(!mobile)}
            >
              <Menu size={20} />
            </button>
            <span className="crumb">Risk office</span>
            <ChevronRight size={14} />
            <b>{name}</b>
          </div>
          <button className="account" onClick={ctx.login}>
            <i>{data.role[0].toUpperCase()}</i>
            {data.role}
            <ChevronDown size={14} />
          </button>
        </header>
        <div className="wrap">
          <div className="row heading">
            <div>
              <div className="eyebrow">
                NORDAXIS FINANCIAL &nbsp; / &nbsp; 30 SEP 2026
              </div>
              <h1>{title}</h1>
              <p>{desc}</p>
            </div>
            <div className="exportbox">
              <button className="primary" onClick={() => show(!exports)}>
                <Download size={16} />
                Export
                <ChevronDown size={14} />
              </button>
              {exports && <ExportMenu close={() => show(false)} />}
            </div>
          </div>
          <View key={page} ctx={ctx} />
          <div className="end">
            NordAxis Financial · Fictional case study · Amounts in CAD
          </div>
        </div>
      </main>
      {detail && (
        <Drawer
          close={ctx.close}
          title={
            detail.kind === "login"
              ? "Workspace access"
              : detail.row?.id || "New supplier"
          }
        >
          {detail.kind === "login" ? (
            <Login ctx={ctx} />
          ) : (
            <Case key={detail.kind + detail.row.id} {...detail} ctx={ctx} />
          )}
        </Drawer>
      )}
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </div>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
