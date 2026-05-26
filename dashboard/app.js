const paths = {
  overview: "../artifacts/dashboard/overview.json",
  funnel: "../artifacts/dashboard/funnel.json",
  segments: "../artifacts/dashboard/segments.json",
  anomalies: "../artifacts/dashboard/anomalies.json",
  brief: "../artifacts/dashboard/ai_brief.json",
  retention: "../artifacts/dashboard/retention.json",
  userProfile: "../artifacts/dashboard/user_profile.json",
  attribution: "../artifacts/dashboard/attribution.json",
  drivers: "../artifacts/dashboard/anomaly_drivers.json",
};

const state = {
  overview: null,
  funnel: null,
  segments: null,
  anomalies: null,
  brief: null,
  retention: null,
  userProfile: null,
  attribution: null,
  drivers: null,
};

const formatNumber = new Intl.NumberFormat("en-US");
const formatMoney = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});
const formatPct = (value) => (value == null ? "n/a" : `${(value * 100).toFixed(2)}%`);

function shortNumber(value) {
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `${(value / 1_000_000_000).toFixed(2)}B`;
  if (abs >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return formatNumber.format(value);
}

function setStatus(message, isVisible = true) {
  const node = document.getElementById("status");
  node.textContent = message;
  node.classList.toggle("visible", isVisible);
}

async function loadJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Failed to load ${path}: ${response.status}`);
  }
  return response.json();
}

async function loadData() {
  const [overview, funnel, segments, anomalies, brief, retention, userProfile, attribution, drivers] = await Promise.all([
    loadJson(paths.overview),
    loadJson(paths.funnel),
    loadJson(paths.segments),
    loadJson(paths.anomalies),
    loadJson(paths.brief),
    loadJson(paths.retention),
    loadJson(paths.userProfile),
    loadJson(paths.attribution),
    loadJson(paths.drivers),
  ]);
  state.overview = overview;
  state.funnel = funnel;
  state.segments = segments;
  state.anomalies = anomalies;
  state.brief = brief;
  state.retention = retention;
  state.userProfile = userProfile;
  state.attribution = attribution;
  state.drivers = drivers;
}

function renderMetadata() {
  const range = state.overview.date_range;
  document.getElementById("coverageLabel").textContent = `${range.start} to ${range.end}`;
  document.getElementById("generatedAt").textContent = new Date(state.overview.generated_at_utc).toLocaleString();
}

function renderKpis() {
  const totals = state.overview.totals;
  const cards = [
    ["Total Events", shortNumber(totals.total_events), "Full raw scan"],
    ["Purchases", shortNumber(totals.purchases), `${formatPct(totals.view_to_purchase_rate)} view to purchase`],
    ["Estimated GMV", formatMoney.format(totals.estimated_gmv), "Positive purchase prices"],
    ["Cart Conversion", formatPct(totals.cart_to_purchase_rate), `${shortNumber(totals.carts)} cart events`],
  ];

  document.getElementById("kpiGrid").innerHTML = cards
    .map(
      ([label, value, detail]) => `
        <article class="kpi-card">
          <span>${label}</span>
          <strong>${value}</strong>
          <small>${detail}</small>
        </article>
      `,
    )
    .join("");
}

function scale(values, minOut, maxOut) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  return (value) => {
    if (max === min) return (minOut + maxOut) / 2;
    return minOut + ((value - min) / (max - min)) * (maxOut - minOut);
  };
}

function linePath(points) {
  return points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(" ");
}

function renderTrendChart() {
  const data = state.overview.daily_metrics;
  const width = 900;
  const height = 320;
  const pad = { top: 18, right: 22, bottom: 34, left: 46 };
  const x = scale(data.map((_, index) => index), pad.left, width - pad.right);
  const gmvY = scale(data.map((row) => Number(row.estimated_gmv)), height - pad.bottom, pad.top);
  const purchaseY = scale(data.map((row) => row.purchases), height - pad.bottom, pad.top);
  const eventY = scale(data.map((row) => row.total_events), height - pad.bottom, pad.top);

  const gmvPoints = data.map((row, index) => ({ x: x(index), y: gmvY(Number(row.estimated_gmv)) }));
  const purchasePoints = data.map((row, index) => ({ x: x(index), y: purchaseY(row.purchases) }));
  const eventPoints = data.map((row, index) => ({ x: x(index), y: eventY(row.total_events) }));
  const ticks = data.filter((_, index) => index % 10 === 0 || index === data.length - 1);

  document.getElementById("trendChart").innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Daily trend chart">
      <rect x="0" y="0" width="${width}" height="${height}" fill="#fbfcfa"></rect>
      <line x1="${pad.left}" y1="${height - pad.bottom}" x2="${width - pad.right}" y2="${height - pad.bottom}" stroke="#cbd4ce"></line>
      <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${height - pad.bottom}" stroke="#cbd4ce"></line>
      ${ticks
        .map((row, index) => {
          const dataIndex = data.indexOf(row);
          return `<text x="${x(dataIndex)}" y="${height - 10}" text-anchor="${index === 0 ? "start" : "middle"}" fill="#647067" font-size="12">${String(row.event_date).slice(5)}</text>`;
        })
        .join("")}
      <path d="${linePath(eventPoints)}" fill="none" stroke="#3b6ea8" stroke-width="3"></path>
      <path d="${linePath(gmvPoints)}" fill="none" stroke="#1d6f66" stroke-width="3"></path>
      <path d="${linePath(purchasePoints)}" fill="none" stroke="#b35c27" stroke-width="3"></path>
      <g transform="translate(${width - 330}, 24)">
        <circle cx="0" cy="0" r="5" fill="#3b6ea8"></circle><text x="12" y="4" fill="#17201b" font-size="13">Events</text>
        <circle cx="88" cy="0" r="5" fill="#1d6f66"></circle><text x="100" y="4" fill="#17201b" font-size="13">GMV</text>
        <circle cx="160" cy="0" r="5" fill="#b35c27"></circle><text x="172" y="4" fill="#17201b" font-size="13">Purchases</text>
      </g>
    </svg>
  `;
}

function renderCategoryList() {
  const top = state.overview.top_categories.slice(0, 8);
  const maxGmv = Math.max(...top.map((row) => Number(row.estimated_gmv)));
  document.getElementById("categoryList").innerHTML = top
    .map((row) => {
      const pct = maxGmv ? (Number(row.estimated_gmv) / maxGmv) * 100 : 0;
      return `
        <article class="rank-row">
          <div class="rank-topline">
            <strong>${row.category_key}</strong>
            <span>${formatMoney.format(row.estimated_gmv)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <small>${shortNumber(row.purchases)} purchases · ${formatPct(row.conversion_proxy)} conversion proxy</small>
        </article>
      `;
    })
    .join("");
}

function renderFunnel() {
  const max = Math.max(...state.funnel.event_funnel.map((stage) => stage.count));
  document.getElementById("funnelSteps").innerHTML = state.funnel.event_funnel
    .map((stage) => {
      const pct = max ? (stage.count / max) * 100 : 0;
      return `
        <article class="funnel-step">
          <div class="funnel-topline">
            <strong>${stage.stage}</strong>
            <span>${shortNumber(stage.count)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <span>${formatPct(stage.rate_from_previous)} from previous stage</span>
        </article>
      `;
    })
    .join("");

  const rates = [
    ["View to cart", state.funnel.rates.view_to_cart_rate],
    ["Cart to purchase", state.funnel.rates.cart_to_purchase_rate],
    ["View to purchase", state.funnel.rates.view_to_purchase_rate],
  ];
  document.getElementById("rateGrid").innerHTML = rates
    .map(([label, value]) => `<article class="rate-card"><span>${label}</span><strong>${formatPct(value)}</strong></article>`)
    .join("");

  document.getElementById("funnelNotes").innerHTML = state.funnel.methodology_notes
    .map((note) => `<article class="note-card">${note}</article>`)
    .join("");
}

function renderRetention() {
  const summary = state.retention.summary;
  const cards = [
    ["Active Retention", formatPct(summary.active_retention_rate), `${formatNumber.format(summary.oct_active_retained_in_nov)} Oct users returned`],
    ["Purchase Repeat", formatPct(summary.purchase_user_repeat_rate), `${formatNumber.format(summary.oct_purchasers_purchased_in_nov)} repeat purchasers`],
    ["Purchaser Reactivation", formatPct(summary.purchaser_reactivation_rate), `${formatNumber.format(summary.oct_purchasers_active_in_nov)} active in Nov`],
    ["Observed New Nov Users", shortNumber(summary.nov_observed_new_users), "Absent from October data"],
  ];
  document.getElementById("retentionGrid").innerHTML = cards
    .map(
      ([label, value, detail]) => `
        <article class="kpi-card">
          <span>${label}</span>
          <strong>${value}</strong>
          <small>${detail}</small>
        </article>
      `,
    )
    .join("");

  const max = Math.max(summary.oct_active_users, summary.nov_active_users);
  const flow = [
    ["Oct active users", summary.oct_active_users],
    ["Retained into Nov", summary.oct_active_retained_in_nov],
    ["Nov active users", summary.nov_active_users],
    ["Nov observed-new users", summary.nov_observed_new_users],
  ];
  document.getElementById("retentionFlow").innerHTML = flow
    .map(([label, value]) => {
      const pct = max ? (value / max) * 100 : 0;
      return `
        <article class="funnel-step">
          <div class="funnel-topline">
            <strong>${label}</strong>
            <span>${shortNumber(value)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        </article>
      `;
    })
    .join("");

  document.getElementById("retentionCaveats").innerHTML = state.retention.caveats
    .map((note) => `<article class="note-card">${note}</article>`)
    .join("");
}

function formatLabel(value) {
  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function renderUserProfiles() {
  const summary = state.userProfile.summary;
  const cards = [
    ["Total Users", shortNumber(summary.total_users), `${summary.avg_active_days} active days on average`],
    [
      "Purchase Users",
      shortNumber(summary.purchase_users),
      `${formatPct(summary.purchase_users / summary.total_users)} of observed users`,
    ],
    ["Cart No Purchase", shortNumber(summary.cart_no_purchase_users), "High-intent unconverted pool"],
    ["Churn Risk Pool", shortNumber(summary.churn_risk_observed_users), "Active in Oct but absent in Nov"],
  ];
  document.getElementById("profileGrid").innerHTML = cards
    .map(
      ([label, value, detail]) => `
        <article class="kpi-card">
          <span>${label}</span>
          <strong>${value}</strong>
          <small>${detail}</small>
        </article>
      `,
    )
    .join("");

  document.getElementById("actionSegmentGrid").innerHTML = state.userProfile.recommended_actions
    .filter((row) => row.segment !== "monitor")
    .map(
      (row) => `
        <article class="profile-card">
          <span>${formatLabel(row.segment)}</span>
          <strong>${shortNumber(row.users)}</strong>
          <p>${row.recommended_action}</p>
          <small>${row.evidence}</small>
        </article>
      `,
    )
    .join("");

  const lifecycle = state.userProfile.segments.lifecycle;
  const maxLifecycleUsers = Math.max(...lifecycle.map((row) => row.users));
  document.getElementById("lifecycleList").innerHTML = lifecycle
    .map((row) => {
      const pct = maxLifecycleUsers ? (row.users / maxLifecycleUsers) * 100 : 0;
      return `
        <article class="rank-row">
          <div class="rank-topline">
            <strong>${formatLabel(row.segment)}</strong>
            <span>${shortNumber(row.users)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <small>${shortNumber(row.purchases)} purchases · ${formatMoney.format(row.gmv)} GMV</small>
        </article>
      `;
    })
    .join("");

  const tiers = state.userProfile.segments.value_tiers;
  const maxTierGmv = Math.max(...tiers.map((row) => Number(row.gmv)));
  document.getElementById("valueTierList").innerHTML = tiers
    .map((row) => {
      const pct = maxTierGmv ? (Number(row.gmv) / maxTierGmv) * 100 : 0;
      return `
        <article class="rank-row">
          <div class="rank-topline">
            <strong>${formatLabel(row.value_tier)}</strong>
            <span>${formatMoney.format(row.gmv)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <small>${formatMoney.format(row.avg_user_gmv)} avg user GMV · ${row.avg_active_days} avg active days</small>
        </article>
      `;
    })
    .join("");

  document.getElementById("affinityTable").innerHTML = state.userProfile.segments.category_affinity
    .slice(0, 15)
    .map(
      (row) => `
        <tr>
          <td>${row.category_key}</td>
          <td>${formatNumber.format(row.engaged_users)}</td>
          <td>${formatNumber.format(row.purchase_users)}</td>
          <td>${formatPct(row.category_user_purchase_rate)}</td>
          <td>${formatNumber.format(row.purchases)}</td>
          <td>${formatMoney.format(row.gmv)}</td>
        </tr>
      `,
    )
    .join("");

  document.getElementById("profileCaveats").innerHTML = state.userProfile.caveats
    .map((note) => `<article class="note-card">${note}</article>`)
    .join("");
}

function renderSegmentsTable() {
  document.getElementById("segmentsTable").innerHTML = state.segments.top_categories
    .map(
      (row) => `
        <tr>
          <td>${row.category_key}</td>
          <td>${formatNumber.format(row.total_events)}</td>
          <td>${formatNumber.format(row.views)}</td>
          <td>${formatNumber.format(row.carts)}</td>
          <td>${formatNumber.format(row.purchases)}</td>
          <td>${formatMoney.format(row.estimated_gmv)}</td>
          <td>${formatPct(row.conversion_proxy)}</td>
        </tr>
      `,
    )
    .join("");
}

function renderAnomalies() {
  document.getElementById("anomalyMethod").textContent = state.anomalies.method;
  document.getElementById("anomalyList").innerHTML = state.anomalies.anomalies
    .slice(0, 12)
    .map((item) => {
      const directionClass = item.confidence === "data_quality"
        ? "direction-quality"
        : item.direction === "increase"
          ? "direction-increase"
          : "direction-decrease";
      const confidenceLabel = item.confidence === "data_quality" ? "Data quality" : item.confidence;
      return `
        <article class="anomaly-card ${item.confidence === "data_quality" ? "quality-card" : ""}">
          <div>
            <strong>${item.metric_label}</strong>
            <span>${item.date}</span>
          </div>
          <div>
            <span>Observed</span>
            <strong>${formatMetricValue(item.metric, item.observed)}</strong>
          </div>
          <div>
            <span>7d avg</span>
            <strong>${formatMetricValue(item.metric, item.baseline_7d_avg)}</strong>
          </div>
          <div>
            <span>Change</span>
            <strong class="${directionClass}">${formatPct(item.pct_change)}</strong>
          </div>
          <div>
            <span>Confidence</span>
            <strong>${confidenceLabel}</strong>
          </div>
          ${item.quality_flag ? `<div class="quality-note">${item.quality_flag.replaceAll("_", " ")}</div>` : ""}
        </article>
      `;
    })
    .join("");

  document.getElementById("anomalyNotes").innerHTML = state.anomalies.notes
    .map((note) => `<article class="note-card">${note}</article>`)
    .join("");

  const first = state.attribution.analyses[0];
  document.getElementById("attributionList").innerHTML = first
    ? first.contributors.slice(0, 10).map((item) => {
        const observed = formatMetricValue(first.anomaly.metric, item.observed);
        const baseline = formatMetricValue(first.anomaly.metric, item.baseline_7d_avg);
        const delta = formatMetricValue(first.anomaly.metric, item.delta);
        return `
          <article class="anomaly-card">
            <div>
              <strong>${item.category_key}</strong>
              <span>${first.anomaly.metric_label} · ${first.anomaly.date}</span>
            </div>
            <div>
              <span>Observed</span>
              <strong>${observed}</strong>
            </div>
            <div>
              <span>7d avg</span>
              <strong>${baseline}</strong>
            </div>
            <div>
              <span>Delta</span>
              <strong class="${item.delta >= 0 ? "direction-increase" : "direction-decrease"}">${delta}</strong>
            </div>
            <div>
              <span>Type</span>
              <strong>Contribution</strong>
            </div>
          </article>
        `;
      }).join("")
    : '<article class="note-card">No attribution analysis is available.</article>';

  renderDriverEvidence();
  renderDriverTable();
  renderBrandTrendChart();
  renderSkuDriverTable();
}

function renderDriverEvidence() {
  const userMix = state.drivers.user_mix;
  const priorFunnel = state.drivers.prior_funnel_for_anomaly_purchase_users;
  const eventMix = state.drivers.event_mix.reduce((acc, item) => {
    acc[item.event_type] = item;
    return acc;
  }, {});
  const cards = [
    [
      "Prior 28d active",
      formatPct(userMix.active_in_prior_28d_share),
      `${formatNumber.format(userMix.active_in_prior_28d)} of ${formatNumber.format(userMix.anomaly_purchase_users)} purchase users`,
    ],
    [
      "No prior 28d activity",
      formatPct(userMix.no_activity_in_prior_28d_share),
      "Observed-new to the 28-day window",
    ],
    [
      "Prior cart signal",
      formatPct(priorFunnel.prior_cart_share),
      `${formatNumber.format(priorFunnel.had_prior_cart)} had cart activity before anomaly day`,
    ],
    [
      "Purchase lift",
      formatPct(eventMix.purchase?.pct_change),
      "Compared with previous 7-day average",
    ],
  ];
  document.getElementById("driverEvidence").innerHTML = cards
    .map(
      ([label, value, detail]) => `
        <article class="driver-card">
          <span>${label}</span>
          <strong>${value}</strong>
          <small>${detail}</small>
        </article>
      `,
    )
    .join("");
}

function renderDriverTable() {
  document.getElementById("driverTable").innerHTML = state.drivers.category_price_and_contribution
    .slice(0, 12)
    .map(
      (row) => `
        <tr>
          <td>${row.category_key}</td>
          <td>${formatNumber.format(Math.round(row.purchase_delta))}</td>
          <td>${formatMoney.format(row.gmv_delta)}</td>
          <td>${formatPct(row.avg_price_pct_change)}</td>
          <td>${formatPct(row.median_price_pct_change)}</td>
          <td>${formatNumber.format(Math.round(row.purchase_user_delta))}</td>
        </tr>
      `,
    )
    .join("");
}

function renderSkuDriverTable() {
  document.getElementById("skuDriverTable").innerHTML = state.drivers.smartphone_product_drivers
    .slice(0, 12)
    .map(
      (row) => `
        <tr>
          <td>${row.brand}</td>
          <td>${row.product_id}</td>
          <td>${formatNumber.format(Math.round(row.purchase_delta))}</td>
          <td>${formatMoney.format(row.gmv_delta)}</td>
          <td>${formatPct(row.avg_price_pct_change)}</td>
          <td>${formatNumber.format(Math.round(row.view_delta))}</td>
          <td>${formatNumber.format(Math.round(row.cart_delta))}</td>
        </tr>
      `,
    )
    .join("");
}

function renderBrandTrendChart() {
  const rows = state.drivers.smartphone_brand_trend;
  const brands = ["apple", "samsung", "xiaomi", "huawei"];
  const colors = {
    apple: "#1d6f66",
    samsung: "#3b6ea8",
    xiaomi: "#b35c27",
    huawei: "#7b4b9b",
  };
  const dates = [...new Set(rows.map((row) => row.event_date))];
  const width = 900;
  const height = 320;
  const pad = { top: 20, right: 28, bottom: 34, left: 56 };
  const maxGmv = Math.max(...rows.map((row) => Number(row.gmv || 0)));
  const x = scale(dates.map((_, index) => index), pad.left, width - pad.right);
  const y = scale([0, maxGmv], height - pad.bottom, pad.top);
  const series = brands.map((brand) => {
    const points = dates.map((date, index) => {
      const row = rows.find((item) => item.event_date === date && item.brand === brand);
      return { x: x(index), y: y(Number(row?.gmv || 0)) };
    });
    return `<path d="${linePath(points)}" fill="none" stroke="${colors[brand]}" stroke-width="3"></path>`;
  });

  document.getElementById("brandTrendChart").innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Smartphone brand GMV trend">
      <rect x="0" y="0" width="${width}" height="${height}" fill="#fbfcfa"></rect>
      <line x1="${pad.left}" y1="${height - pad.bottom}" x2="${width - pad.right}" y2="${height - pad.bottom}" stroke="#cbd4ce"></line>
      <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${height - pad.bottom}" stroke="#cbd4ce"></line>
      ${dates
        .map((date, index) => `<text x="${x(index)}" y="${height - 10}" text-anchor="middle" fill="#647067" font-size="12">${String(date).slice(5)}</text>`)
        .join("")}
      ${series.join("")}
      <g transform="translate(${width - 385}, 24)">
        ${brands
          .map((brand, index) => {
            const offset = index * 88;
            return `<circle cx="${offset}" cy="0" r="5" fill="${colors[brand]}"></circle><text x="${offset + 12}" y="4" fill="#17201b" font-size="13">${brand}</text>`;
          })
          .join("")}
      </g>
    </svg>
  `;
}

function formatMetricValue(metric, value) {
  if (metric === "estimated_gmv") return formatMoney.format(value);
  if (metric === "view_to_purchase_rate") return formatPct(value);
  return formatNumber.format(Math.round(value));
}

function renderBrief() {
  document.getElementById("briefSummary").innerHTML = state.brief.executive_summary
    .map((item) => `<article class="brief-card">${item}</article>`)
    .join("");
  document.getElementById("briefSafety").innerHTML = state.brief.safety_notes
    .map((item) => `<article class="note-card">${item}</article>`)
    .join("");
  document.getElementById("evidenceTable").innerHTML = state.brief.evidence_table
    .map(
      (item) => `
        <article class="evidence-card">
          <strong>${item.claim}</strong>
          <span>${item.evidence}</span>
        </article>
      `,
    )
    .join("");
}

function activateTab(tabName) {
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === tabName);
  });
  const labels = {
    overview: "Overview",
    funnel: "Funnel",
    retention: "Retention",
    profiles: "User Profile & Propensity",
    segments: "Segments",
    anomalies: "Anomalies",
    brief: "AI Brief",
    methodology: "Methodology",
  };
  document.getElementById("pageTitle").textContent = labels[tabName] || "Overview";
}

function bindTabs() {
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.addEventListener("click", () => activateTab(button.dataset.tab));
  });
}

function render() {
  renderMetadata();
  renderKpis();
  renderTrendChart();
  renderCategoryList();
  renderFunnel();
  renderRetention();
  renderUserProfiles();
  renderSegmentsTable();
  renderAnomalies();
  renderBrief();
}

async function init() {
  bindTabs();
  try {
    await loadData();
    render();
    setStatus("", false);
  } catch (error) {
    setStatus(error.message);
  }
}

init();
