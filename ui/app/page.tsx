"use client";

import { useEffect, useMemo, useRef, useState } from "react";

type Decision = "scale" | "hold" | "cut";
type Filter = "all" | Decision;
type WorkflowState = "idle" | "running" | "completed";

type Ad = {
  rank: number;
  id: string;
  campaign: string;
  spend: number;
  installs: number;
  ecac: number;
  ltv: number;
  ratio: number;
  active: number;
  arpdau: number;
  d1: number;
  d7: number;
  d14: number;
  d30: number;
  type: Decision;
  decision: string;
  rationale: string;
};

const ads: Ad[] = [
  {
    rank: 1,
    id: "ad_102",
    campaign: "camp_us_ios_01",
    spend: 180,
    installs: 120,
    ecac: 1.5,
    ltv: 1.86,
    ratio: 1.24,
    active: 8.43,
    arpdau: 0.221,
    d1: 50,
    d7: 31.7,
    d14: 18.3,
    d30: 21.7,
    type: "scale",
    decision: "Scale +20%",
    rationale:
      "Only ad above 1.0x observed payback with sufficient sample. It also leads the portfolio on D1/D7 retention and ARPDAU.",
  },
  {
    rank: 2,
    id: "ad_101",
    campaign: "camp_us_ios_01",
    spend: 650,
    installs: 450,
    ecac: 1.444,
    ltv: 0.95,
    ratio: 0.658,
    active: 7.14,
    arpdau: 0.133,
    d1: 42,
    d7: 21.1,
    d14: 16.4,
    d30: 11.3,
    type: "hold",
    decision: "Hold",
    rationale:
      "Not paid back by day 35, but the 450-user cohort retains and monetizes well enough to wait for the longer revenue tail.",
  },
  {
    rank: 3,
    id: "ad_104",
    campaign: "camp_global_test_02",
    spend: 45,
    installs: 25,
    ecac: 1.8,
    ltv: 0.488,
    ratio: 0.271,
    active: 5.28,
    arpdau: 0.092,
    d1: 32,
    d7: 20,
    d14: 16,
    d30: 12,
    type: "hold",
    decision: "Hold / capped test",
    rationale:
      "Current economics are weak, but 25 installs are too few for a confident cut. Keep spend capped while collecting more signal.",
  },
  {
    rank: 4,
    id: "ad_103",
    campaign: "camp_global_test_02",
    spend: 850,
    installs: 300,
    ecac: 2.833,
    ltv: 0.209,
    ratio: 0.074,
    active: 4.1,
    arpdau: 0.051,
    d1: 29,
    d7: 9,
    d14: 7.7,
    d30: 6,
    type: "cut",
    decision: "Cut / pause",
    rationale:
      "At 300 installs, 0.074x payback is decisive. Retention and ARPDAU are lowest, while CPI worsened from approximately $1.92 to $3.75.",
  },
];

const workflowStages = [
  {
    title: "Pull acquisition data",
    detail: "Campaign spend and daily installs from the Ad Manager API.",
    result: "$1,725 spend · 895 installs",
  },
  {
    title: "Join user activity",
    detail: "Attribute users and active days to ad_id.",
    result: "895 users · 5,588 active days",
  },
  {
    title: "Calculate economics",
    detail: "eCAC, windowed LTV, payback, ARPDAU, and retention.",
    result: "4 ad-level scorecards",
  },
  {
    title: "Apply decision rule",
    detail: "Use observed payback and sample-aware thresholds.",
    result: "1 Scale · 2 Hold · 1 Cut",
  },
  {
    title: "Execute and verify",
    detail: "PATCH approved actions and confirm the API response.",
    result: "2 HTTP 200 responses",
  },
];

const apiActions = [
  {
    id: "api-102",
    path: "/api/v1/campaigns/ad_102",
    action: "SCALE_UP · adjustment_percentage: 20",
    request: {
      method: "PATCH",
      path: "/api/v1/campaigns/ad_102",
      body: { action: "SCALE_UP", adjustment_percentage: 20 },
      snapshot_id: "uecc_2026_08_21",
    },
    response: {
      status: 200,
      ok: true,
      campaign_id: "ad_102",
      action_applied: "SCALE_UP",
      adjustment_percentage: 20,
      verified: true,
    },
  },
  {
    id: "api-103",
    path: "/api/v1/campaigns/ad_103",
    action: "PAUSE · adjustment_percentage: 0",
    request: {
      method: "PATCH",
      path: "/api/v1/campaigns/ad_103",
      body: { action: "PAUSE", adjustment_percentage: 0 },
      snapshot_id: "uecc_2026_08_21",
    },
    response: {
      status: 200,
      ok: true,
      campaign_id: "ad_103",
      action_applied: "PAUSE",
      adjustment_percentage: 0,
      verified: true,
    },
  },
];

const decisionSymbol: Record<Decision, string> = {
  scale: "↗",
  hold: "Ⅱ",
  cut: "■",
};

function DecisionBadge({ ad }: { ad: Ad }) {
  return (
    <span className={`status status--${ad.type}`}>
      <span aria-hidden="true">{decisionSymbol[ad.type]}</span>
      {ad.decision}
    </span>
  );
}

function SectionHeading({
  id,
  title,
  copy,
  children,
}: {
  id: string;
  title: string;
  copy?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="section__head">
      <div>
        <h2 className="section__title" id={id}>
          {title}
        </h2>
        {copy ? <p className="section__copy">{copy}</p> : null}
      </div>
      {children}
    </div>
  );
}

export default function Home() {
  const [filter, setFilter] = useState<Filter>("all");
  const [selectedId, setSelectedId] = useState("ad_102");
  const [workflowState, setWorkflowState] = useState<WorkflowState>("idle");
  const [activeStage, setActiveStage] = useState(-1);
  const [openApiIds, setOpenApiIds] = useState<Set<string>>(new Set());
  const replayTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  const visibleAds = useMemo(
    () => (filter === "all" ? ads : ads.filter((ad) => ad.type === filter)),
    [filter],
  );
  const selectedAd = ads.find((ad) => ad.id === selectedId) ?? ads[0];

  useEffect(() => {
    if (!visibleAds.some((ad) => ad.id === selectedId)) {
      setSelectedId(visibleAds[0]?.id ?? ads[0].id);
    }
  }, [selectedId, visibleAds]);

  useEffect(
    () => () => {
      if (replayTimer.current) clearInterval(replayTimer.current);
    },
    [],
  );

  function replayWorkflow() {
    if (replayTimer.current) clearInterval(replayTimer.current);
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setActiveStage(workflowStages.length);
      setWorkflowState("completed");
      return;
    }
    let nextStage = 0;
    setWorkflowState("running");
    setActiveStage(nextStage);
    replayTimer.current = setInterval(() => {
      nextStage += 1;
      if (nextStage >= workflowStages.length) {
        if (replayTimer.current) clearInterval(replayTimer.current);
        replayTimer.current = null;
        setActiveStage(workflowStages.length);
        setWorkflowState("completed");
      } else {
        setActiveStage(nextStage);
      }
    }, 650);
  }

  function toggleApi(id: string) {
    setOpenApiIds((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  const workflowStatus =
    workflowState === "completed"
      ? "Replay completed"
      : workflowState === "running"
        ? `Replaying stage ${activeStage + 1} of 5`
        : "Ready to replay";
  const workflowNote =
    workflowState === "completed"
      ? "All calculations and two execution records matched the validated snapshot."
      : workflowState === "running"
        ? workflowStages[activeStage]?.title
        : "Inputs and API evidence are frozen to the validated snapshot.";

  return (
    <div className="shell">
      <header className="topbar">
        <div className="topbar__inner">
          <div className="brand">
            <div className="brandmark" aria-hidden="true">
              <span className="brandbar brandbar--one" />
              <span className="brandbar brandbar--two" />
              <span className="brandbar brandbar--three" />
            </div>
            <div>
              <div className="brand__title">Unit Economics Command Center</div>
              <div className="brand__sub">Growth intelligence agent · validated snapshot</div>
            </div>
          </div>
          <div className="topbar__meta">
            <span className="chip">Jul 18 – Aug 21, 2026</span>
            <span className="chip">
              <span className="chip__dot" />Data checks passed
            </span>
          </div>
        </div>
      </header>

      <main>
        <section className="hero" aria-labelledby="overview-title">
          <div className="hero__grid">
            <div>
              <div className="eyebrow">Portfolio recommendation</div>
              <h1 id="overview-title">Scale ad_102. Pause ad_103. Hold the rest.</h1>
              <p className="hero__summary">
                One ad has crossed observed payback with enough volume. One is destroying value
                at scale. The remaining cohorts need more revenue maturity or more sample.
              </p>
              <div className="hero__context">
                <span className="chip dark-chip">35-day observation window</span>
                <span className="chip dark-chip">Windowed LTV, not full lifetime value</span>
                <span className="chip dark-chip">895 attributed users</span>
              </div>
            </div>
            <div className="hero__actions" aria-label="Priority decisions">
              <article className="decision-card decision-card--scale">
                <div className="decision-card__icon" aria-hidden="true">↗</div>
                <div>
                  <div className="decision-card__title">Scale ad_102 by 20%</div>
                  <div className="decision-card__detail">
                    Best payback, retention, and ARPDAU · 120 installs
                  </div>
                </div>
                <div className="decision-card__metric">1.240x<span>LTV / eCAC</span></div>
              </article>
              <article className="decision-card decision-card--cut">
                <div className="decision-card__icon" aria-hidden="true">■</div>
                <div>
                  <div className="decision-card__title">Pause ad_103</div>
                  <div className="decision-card__detail">
                    CPI worsened from ~$1.92 to $3.75 · 300 installs
                  </div>
                </div>
                <div className="decision-card__metric">0.074x<span>LTV / eCAC</span></div>
              </article>
            </div>
          </div>
          <div className="kpis" aria-label="Portfolio KPIs">
            <div className="kpi"><div className="kpi__label">Spend</div><div className="kpi__value">$1,725</div><div className="kpi__sub">Across four ads</div></div>
            <div className="kpi"><div className="kpi__label">Installs</div><div className="kpi__value">895</div><div className="kpi__sub">Fully attributed</div></div>
            <div className="kpi"><div className="kpi__label">Observed revenue</div><div className="kpi__value">$725.54</div><div className="kpi__sub">Within snapshot window</div></div>
            <div className="kpi"><div className="kpi__label">Observed payback</div><div className="kpi__value">0.421x</div><div className="kpi__sub">Portfolio LTV / eCAC</div></div>
          </div>
        </section>

        <section className="section" aria-labelledby="performance-title">
          <SectionHeading
            id="performance-title"
            title="Ad performance comparison"
            copy="Ranked by observed LTV/eCAC. Select an ad to inspect the recommendation logic."
          >
            <div className="segmented" role="group" aria-label="Filter ads by decision">
              {(["all", "scale", "hold", "cut"] as Filter[]).map((value) => (
                <button
                  className="filter-btn"
                  key={value}
                  aria-pressed={filter === value}
                  onClick={() => setFilter(value)}
                >
                  {value[0].toUpperCase() + value.slice(1)}
                  <span className="count">
                    {value === "all" ? ads.length : ads.filter((ad) => ad.type === value).length}
                  </span>
                </button>
              ))}
            </div>
          </SectionHeading>
          <div className="performance-layout">
            <div className="card table-card">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>#</th><th>Ad / campaign</th><th>Spend / installs</th><th>eCAC / LTV</th><th>LTV/eCAC</th><th>D7</th><th>Decision</th></tr>
                  </thead>
                  <tbody>
                    {visibleAds.map((ad) => (
                      <tr
                        className={ad.id === selectedId ? "is-selected" : ""}
                        key={ad.id}
                        onClick={() => setSelectedId(ad.id)}
                        onKeyDown={(event) => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault();
                            setSelectedId(ad.id);
                          }
                        }}
                        tabIndex={0}
                        role="button"
                        aria-label={`Inspect ${ad.id}`}
                      >
                        <td className="rank">{ad.rank}</td>
                        <td><div className="ad-name">{ad.id}</div><div className="campaign">{ad.campaign}</div></td>
                        <td><div className="metric-main">${ad.spend.toLocaleString()}</div><div className="metric-sub">{ad.installs} installs</div></td>
                        <td><div className="metric-main">${ad.ecac.toFixed(3)}</div><div className="metric-sub">${ad.ltv.toFixed(3)} LTV</div></td>
                        <td className="ratio-cell"><div className="ratio-value"><span>{ad.ratio.toFixed(3)}x</span></div><div className="ratio-track"><div className="ratio-fill" style={{ width: `${Math.min((ad.ratio / 1.25) * 100, 100)}%` }} /></div></td>
                        <td><div className="metric-main">{ad.d7.toFixed(1)}%</div></td>
                        <td><DecisionBadge ad={ad} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <aside className="card detail-card" aria-live="polite">
              <div className="detail-card__top">
                <div><div className="detail-card__name">{selectedAd.id}</div><div className="detail-card__campaign">{selectedAd.campaign} · {selectedAd.installs} installs</div></div>
                <DecisionBadge ad={selectedAd} />
              </div>
              <div className="detail-rationale">{selectedAd.rationale}</div>
              <div className="detail-grid">
                <div className="detail-stat"><div className="detail-stat__label">Observed payback</div><div className="detail-stat__value">{selectedAd.ratio.toFixed(3)}x</div></div>
                <div className="detail-stat"><div className="detail-stat__label">ARPDAU</div><div className="detail-stat__value">${selectedAd.arpdau.toFixed(3)}</div></div>
                <div className="detail-stat"><div className="detail-stat__label">Avg active days</div><div className="detail-stat__value">{selectedAd.active.toFixed(2)}</div></div>
                <div className="detail-stat"><div className="detail-stat__label">D1 → D30</div><div className="detail-stat__value">{selectedAd.d1.toFixed(1)}% → {selectedAd.d30.toFixed(1)}%</div></div>
              </div>
              <div className="rulebox">
                <div className="rulebox__title">Sample-aware decision rule</div>
                <div className="rule"><strong>Scale</strong><span>≥ 1.0x and ≥ 100 installs</span></div>
                <div className="rule"><strong>Cut</strong><span>&lt; 0.20x and ≥ 100 installs</span></div>
                <div className="rule"><strong>Hold</strong><span>All other cases</span></div>
              </div>
            </aside>
          </div>
        </section>

        <section className="section" aria-labelledby="retention-title">
          <SectionHeading
            id="retention-title"
            title="Retention and monetization"
            copy="Exact-age cohort retention paired with observed revenue quality."
          />
          <div className="analytics-grid">
            <article className="card chart-card">
              <div className="chart-title">Retention by exact cohort age</div>
              <div className="chart-note">Each bar shows the reported point estimate and value; no hover is required.</div>
              <div className="retention-chart">
                {ads.map((ad) => (
                  <div className="retention-row" key={ad.id}>
                    <div className="retention-ad"><strong>{ad.id}</strong><span>{ad.installs} users</span></div>
                    {(["d1", "d7", "d14", "d30"] as const).map((age) => (
                      <div className="retention-point" key={age}>
                        <div className="retention-point__value"><span className="retention-point__age">{age.toUpperCase()}</span><span>{ad[age].toFixed(1)}%</span></div>
                        <div className="retention-point__bar"><div className="retention-point__fill" style={{ width: `${(ad[age] / 50) * 100}%` }} /></div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
              <div className="method-note"><strong>Interpretation:</strong> exact-age retention can be non-monotonic in finite cohorts. ad_102 and especially the 25-install ad_104 cohort should be read with sampling noise in mind.</div>
            </article>
            <article className="card chart-card">
              <div className="chart-title">Monetization quality</div>
              <div className="chart-note">ARPDAU with average active days shown as context.</div>
              <div className="monetization-list">
                {ads.map((ad) => (
                  <div className="money-row" key={ad.id}>
                    <div className="money-row__top"><div><div className="money-row__ad">{ad.id}</div><div className="money-row__sub">{ad.active.toFixed(2)} avg active days</div></div><div className="money-row__value">${ad.arpdau.toFixed(3)}</div></div>
                    <div className="money-track"><div className="money-fill" style={{ width: `${(ad.arpdau / 0.221) * 100}%` }} /></div>
                  </div>
                ))}
              </div>
              <div className="money-footer"><span>Highest ARPDAU: ad_102</span><span>$0.221 / active day</span></div>
            </article>
          </div>
        </section>

        <section className="section" aria-labelledby="workflow-title">
          <SectionHeading
            id="workflow-title"
            title="Agent decision workflow"
            copy="A transparent replay of the validated analysis snapshot, not a new production mutation."
          />
          <article className="card workflow-card" data-state={workflowState}>
            <div className="workflow-toolbar">
              <div>
                <div className="workflow-status"><span className="workflow-status__dot" /><span>{workflowStatus}</span></div>
                <div className="chart-note">{workflowNote}</div>
              </div>
              <button className="button button--primary" onClick={replayWorkflow} disabled={workflowState === "running"}>
                {workflowState === "running" ? "Replay running…" : workflowState === "completed" ? "Replay again" : "Replay analysis"}
              </button>
            </div>
            <div className="workflow-stages">
              {workflowStages.map((stage, index) => {
                const done = workflowState === "completed" || (workflowState === "running" && index < activeStage);
                const active = workflowState === "running" && index === activeStage;
                return (
                  <div className={`stage ${done ? "is-done" : ""} ${active ? "is-active" : ""}`} key={stage.title}>
                    <div className="stage__num">{done ? "✓" : index + 1}</div>
                    <div className="stage__title">{stage.title}</div>
                    <div className="stage__detail">{stage.detail}</div>
                    <div className="stage__result">{stage.result}</div>
                  </div>
                );
              })}
            </div>
            <div className="workflow-caption">ⓘ Replay animates previously validated stages. It does not issue additional PATCH requests.</div>
          </article>
        </section>

        <section className="section" aria-labelledby="api-title">
          <SectionHeading
            id="api-title"
            title="API execution evidence"
            copy="Two successful actions, verified with HTTP 200 responses. Expand for request and response payloads."
          >
            <span className="chip"><span className="chip__dot" />2 of 2 verified</span>
          </SectionHeading>
          <div className="api-list">
            {apiActions.map((api) => {
              const isOpen = openApiIds.has(api.id);
              return (
                <article className="card api-card" key={api.id}>
                  <button className="api-toggle" aria-expanded={isOpen} aria-controls={`${api.id}-panel`} onClick={() => toggleApi(api.id)}>
                    <span className="method-badge">PATCH</span>
                    <span><span className="api-path">{api.path}</span><span className="api-action">{api.action}</span></span>
                    <span className="http-ok">HTTP 200</span>
                    <span className="chevron" aria-hidden="true">⌄</span>
                  </button>
                  {isOpen ? (
                    <div className="api-panel" id={`${api.id}-panel`}>
                      <div className="codebox"><div className="codebox__label">Request</div><pre>{JSON.stringify(api.request, null, 2)}</pre></div>
                      <div className="codebox"><div className="codebox__label">Response</div><pre>{JSON.stringify(api.response, null, 2)}</pre></div>
                    </div>
                  ) : null}
                </article>
              );
            })}
          </div>
        </section>

        <section className="section" aria-labelledby="method-title">
          <SectionHeading id="method-title" title="Methodology and caveats" />
          <div className="card caveats">
            <div className="caveat"><div className="caveat__icon">1</div><div><strong>Windowed LTV</strong><br />Revenue is observed only from Jul 18 to Aug 21, not across a full customer lifetime.</div></div>
            <div className="caveat"><div className="caveat__icon">2</div><div><strong>Revenue maturity</strong><br />Paid cohorts may require 60–180 days to reach full payback.</div></div>
            <div className="caveat"><div className="caveat__icon">3</div><div><strong>Not causal lift</strong><br />Attribution and ad revenue are assumed complete; results do not establish incrementality.</div></div>
            <div className="caveat"><div className="caveat__icon">4</div><div><strong>Small sample</strong><br />ad_104 has only 25 installs and remains a capped directional test.</div></div>
          </div>
        </section>

        <footer className="footer"><span>Validated snapshot · 2026-07-18 to 2026-08-21</span><span>Designed for a 30-second executive read and a 2–3 minute evidence review</span></footer>
      </main>
    </div>
  );
}
