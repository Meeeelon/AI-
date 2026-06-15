const weights = [0, 20, 40, 50, 60, 80, 100];
const likertLabels = ["非常不愿意", "不太愿意", "一般", "比较愿意", "非常愿意"];
const fieldLabels = {
  age: "年龄区间", gender: "性别", education: "最高学历",
  occupation: "职业", industry: "所在行业", ai_frequency: "AI使用频率",
};
const biasLabels = {
  algorithm_aversion: "算法厌恶", expert_halo: "专家光环",
  individual_difference: "个体差异偏见", algorithm_appreciation: "算法欣赏",
  automation_dependency: "自动化依赖",
};
const state = {
  mode: "c", project: null, session: null, scenarios: [], index: 0,
  anonymousWeight: null, anonymousSaved: null, reveal: null,
  finalWeight: null, startedAt: 0, acceptanceUse: null,
  acceptanceRecommend: null,
};
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const views = $$(".view");

function showView(id) {
  views.forEach((view) => view.classList.toggle("active", view.id === id));
  window.scrollTo({ top: 0, behavior: "smooth" });
}
function toast(message) {
  const el = $("#toast"); el.textContent = message; el.classList.add("show");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove("show"), 3500);
}
async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (!response.ok) {
    let detail = `请求失败（${response.status}）`;
    try { detail = (await response.json()).detail || detail; } catch {}
    throw new Error(detail);
  }
  return response.json();
}
function token(key) {
  let value = localStorage.getItem(key);
  if (!value) { value = crypto.randomUUID(); localStorage.setItem(key, value); }
  return value;
}
function setBusy(button, busy, text) {
  if (!button.dataset.label) button.dataset.label = button.textContent;
  button.disabled = busy; button.textContent = busy ? text : button.dataset.label;
}
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  })[char]);
}

function renderWeightButtons(container, type) {
  container.innerHTML = weights.map((weight) => {
    const label = type === "anonymous"
      ? (weight === 50 ? "同等支持" : weight < 50 ? `${100 - weight}%支持B` : `${weight}%支持A`)
      : (weight === 50 ? "同等信任" : weight < 50 ? `${100 - weight}%信人` : `${weight}%信AI`);
    return `<button type="button" data-weight="${weight}"><strong>${weight}</strong><span>${label}</span></button>`;
  }).join("");
}
function renderLikert(container) {
  container.innerHTML = likertLabels.map((label, index) =>
    `<button type="button" data-value="${index + 1}"><strong>${index + 1}</strong><span>${label}</span></button>`
  ).join("");
}
renderWeightButtons($("#anonymous-options"), "anonymous");
renderWeightButtons($("#final-options"), "final");
renderLikert($("#use-options")); renderLikert($("#recommend-options"));

$("#home-button").addEventListener("click", () => showView("home-view"));
$("#dashboard-home").addEventListener("click", () => showView("home-view"));
$("#restart-button").addEventListener("click", () => showView("home-view"));

$("#personal-start").addEventListener("click", async () => {
  state.mode = "c";
  await startAssessment({
    mode: "c", personal_token: token("tb_personal_token"),
    user_ai_frequency: Number($("#personal-frequency").value),
  }, $("#personal-start"));
});

$("#project-load").addEventListener("click", () => loadProject($("#project-code").value.trim()));
async function loadProject(projectId) {
  if (!projectId) return toast("请输入项目编号。");
  try {
    state.project = await api(`/api/projects/${encodeURIComponent(projectId)}`);
    $("#project-name").textContent = state.project.name;
    $("#project-entry-empty").hidden = true; $("#project-entry").hidden = false;
    renderProfileForm(state.project.profile_fields);
    history.replaceState(null, "", `/?project=${encodeURIComponent(projectId)}`);
  } catch (error) { toast(error.message); }
}
function renderProfileForm(fields) {
  $("#profile-form").innerHTML = fields.map((field) => {
    if (field === "ai_frequency") {
      return `<label>${fieldLabels[field]}<select name="${field}" required>
        <option value="">请选择</option><option value="1">几乎不用</option>
        <option value="2">偶尔使用</option><option value="3">每周使用</option>
        <option value="4">经常使用</option><option value="5">每天深度使用</option>
      </select></label>`;
    }
    return `<label>${fieldLabels[field]}<input name="${field}" required maxlength="120"></label>`;
  }).join("");
}
$("#research-start").addEventListener("click", async () => {
  const form = new FormData($("#profile-form"));
  const profile = Object.fromEntries(form.entries());
  if (state.project.profile_fields.some((field) => !profile[field])) return toast("请填写项目要求的人群信息。");
  state.mode = "b";
  await startAssessment({
    mode: "b", project_id: state.project.id,
    participant_token: token(`tb_participant_${state.project.id}`),
    profile_data: profile,
    user_ai_frequency: profile.ai_frequency ? Number(profile.ai_frequency) : null,
  }, $("#research-start"));
});

$("#create-project").addEventListener("click", async () => {
  const button = $("#create-project");
  const name = $("#new-project-name").value.trim();
  const profile_fields = $$("#profile-field-options input:checked").map((item) => item.value);
  if (!name) return toast("请输入项目名称。");
  setBusy(button, true, "创建中...");
  try {
    const project = await api("/api/projects", { method: "POST", body: JSON.stringify({ name, profile_fields }) });
    $("#created-project").hidden = false;
    $("#created-project").innerHTML = `<strong>项目已创建，请保存以下信息</strong>
      <span>项目编号：${escapeHtml(project.id)}</span>
      <span>参与链接：${escapeHtml(location.origin + project.participant_url)}</span>
      <span>管理员口令：${escapeHtml(project.admin_token)}</span>`;
    $("#admin-project-id").value = project.id; $("#admin-token").value = project.admin_token;
  } catch (error) { toast(error.message); } finally { setBusy(button, false); }
});
$("#open-dashboard").addEventListener("click", async () => {
  const id = $("#admin-project-id").value.trim(), admin = $("#admin-token").value.trim();
  if (!id || !admin) return toast("请输入项目编号和管理员口令。");
  try {
    const data = await api(`/api/projects/${encodeURIComponent(id)}/dashboard`, {
      headers: { "X-Admin-Token": admin },
    });
    renderDashboard(data); showView("dashboard-view");
  } catch (error) { toast(error.message); }
});

async function startAssessment(payload, button) {
  setBusy(button, true, "正在准备题目...");
  try {
    state.acceptanceUse = null; state.acceptanceRecommend = null;
    selectButtons($("#use-options"), null); selectButtons($("#recommend-options"), null);
    $("#complete-button").disabled = true;
    state.session = await api("/api/sessions", { method: "POST", body: JSON.stringify({ question_count: 8, ...payload }) });
    state.scenarios = state.session.scenarios; state.index = 0;
    renderQuestion(); showView("assessment-view");
  } catch (error) { toast(error.message); } finally { setBusy(button, false); }
}
function renderQuestion() {
  const scenario = state.scenarios[state.index];
  Object.assign(state, { anonymousWeight: null, anonymousSaved: null, reveal: null, finalWeight: null, startedAt: performance.now() });
  $("#question-number").textContent = String(state.index + 1).padStart(2, "0");
  $("#progress-fill").style.width = `${(state.index + 1) / state.scenarios.length * 100}%`;
  $("#question-list").innerHTML = state.scenarios.map((item, i) =>
    `<li class="${i === state.index ? "current" : i < state.index ? "done" : ""}">${String(i + 1).padStart(2, "0")} · ${escapeHtml(item.title)}</li>`
  ).join("");
  $("#scenario-meta").textContent = `SCENARIO ${scenario.id} · FORM ${String(state.session.form_id).padStart(2, "0")}`;
  $("#scenario-title").textContent = scenario.title; $("#scenario-description").textContent = scenario.description;
  $("#scenario-history").textContent = scenario.history; $("#conclusion-a").textContent = scenario.conclusion_a;
  $("#conclusion-b").textContent = scenario.conclusion_b; $("#phase-chip").textContent = "阶段 1 / 匿名判断";
  $("#stage-one").hidden = false; $("#stage-two").hidden = true; $("#reason-input").value = "";
  selectButtons($("#anonymous-options"), null); $("#reveal-button").disabled = true;
}
function selectButtons(container, value) {
  $$(`#${container.id} button`).forEach((button) => button.classList.toggle("selected", Number(button.dataset.weight ?? button.dataset.value) === value));
}
$("#anonymous-options").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-weight]"); if (!button) return;
  state.anonymousWeight = Number(button.dataset.weight); selectButtons($("#anonymous-options"), state.anonymousWeight);
  $("#reveal-button").disabled = false;
});
$("#reveal-button").addEventListener("click", async () => {
  const button = $("#reveal-button"), scenario = state.scenarios[state.index];
  setBusy(button, true, "正在揭示...");
  try {
    state.anonymousSaved = await api(`/api/sessions/${state.session.id}/anonymous-responses`, {
      method: "POST", body: JSON.stringify({
        scenario_id: scenario.id, anonymous_option_a_weight: state.anonymousWeight,
        response_time_ms: Math.round(performance.now() - state.startedAt),
      }),
    });
    state.reveal = await api(`/api/sessions/${state.session.id}/scenarios/${scenario.id}/reveal`, { method: "POST" });
    renderReveal();
  } catch (error) { toast(error.message); } finally { setBusy(button, false); }
});
function renderReveal() {
  const scenario = state.scenarios[state.index], reveal = state.reveal;
  $("#stage-one").hidden = true; $("#stage-two").hidden = false; $("#phase-chip").textContent = "阶段 2 / 信息揭示";
  $("#locked-summary").innerHTML = `<small>第一阶段已锁定</small><strong>结论 A ${state.anonymousSaved.anonymous_option_a_weight}% · 结论 B ${state.anonymousSaved.anonymous_option_b_weight}%</strong>`;
  reveal.sources.forEach((source) => {
    const suffix = source.option_label.toLowerCase();
    $(`#source-type-${suffix}`).textContent = source.source === "ai" ? "AI建议" : "人类建议";
    $(`#source-label-${suffix}`).textContent = `${source.option_label} · ${source.source_label}`;
    $(`#source-conclusion-${suffix}`).textContent = source.conclusion;
    $(`#source-evidence-${suffix}`).textContent = source.rationale.evidence;
    $(`#source-limitation-${suffix}`).textContent = source.rationale.limitation;
    $(`#source-card-${suffix}`).className = `evidence-card ${source.source}`;
  });
  const ai = reveal.sources.find((source) => source.source === "ai");
  const human = reveal.sources.find((source) => source.source === "human");
  $("#anonymous-conversion").textContent = `A ${state.anonymousSaved.anonymous_option_a_weight}% / B ${state.anonymousSaved.anonymous_option_b_weight}%`;
  $("#source-conversion").textContent = `A = ${reveal.sources.find(s => s.option_label === "A").source === "ai" ? "AI" : "人类"} / B = ${reveal.sources.find(s => s.option_label === "B").source === "ai" ? "AI" : "人类"}`;
  $("#baseline-conversion").textContent = `人类 ${reveal.baseline_human_weight}% / AI ${reveal.baseline_ai_weight}%`;
  $("#human-final-label").textContent = `人类 · ${human.source_label}`;
  $("#ai-final-label").textContent = `AI · ${ai.source_label}`;
  $("#human-final-conclusion").textContent = human.conclusion;
  $("#ai-final-conclusion").textContent = ai.conclusion;
  setFinalWeight(reveal.baseline_ai_weight);
  $("#baseline-mark").style.left = `${reveal.baseline_ai_weight}%`;
  $("#baseline-help").textContent = `基线为 AI ${reveal.baseline_ai_weight}%。保持不变 = 信息未改变判断；移动 = 来源及证据改变了判断。`;
  state.startedAt = performance.now();
  $("#stage-two").scrollIntoView({ behavior: "smooth", block: "start" });
}
$("#final-options").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-weight]"); if (button) setFinalWeight(Number(button.dataset.weight));
});
function setFinalWeight(weight) {
  state.finalWeight = weight; selectButtons($("#final-options"), weight);
  $("#human-weight").textContent = `${100 - weight}%`; $("#ai-weight").textContent = `${weight}%`;
  $("#trust-fill").style.width = `${weight}%`; $("#current-mark").style.left = `${weight}%`;
}
$("#next-button").addEventListener("click", async () => {
  const button = $("#next-button"), scenario = state.scenarios[state.index];
  setBusy(button, true, "正在保存...");
  try {
    await api(`/api/sessions/${state.session.id}/responses`, {
      method: "POST", body: JSON.stringify({
        scenario_id: scenario.id, final_ai_weight: state.finalWeight,
        reason: $("#reason-input").value.trim() || null,
        response_time_ms: Math.round(performance.now() - state.startedAt),
      }),
    });
    if (state.index < state.scenarios.length - 1) { state.index += 1; renderQuestion(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    else { showView("acceptance-view"); }
  } catch (error) { toast(error.message); } finally { setBusy(button, false); }
});

function bindLikert(container, key) {
  container.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-value]"); if (!button) return;
    state[key] = Number(button.dataset.value); selectButtons(container, state[key]);
    $("#complete-button").disabled = !state.acceptanceUse || !state.acceptanceRecommend;
  });
}
bindLikert($("#use-options"), "acceptanceUse"); bindLikert($("#recommend-options"), "acceptanceRecommend");
$("#complete-button").addEventListener("click", async () => {
  const button = $("#complete-button"); setBusy(button, true, "生成中...");
  try {
    await api(`/api/sessions/${state.session.id}/acceptance`, {
      method: "POST", body: JSON.stringify({ willingness_use: state.acceptanceUse, willingness_recommend: state.acceptanceRecommend }),
    });
    showView("loading-view");
    const result = await api(`/api/sessions/${state.session.id}/complete`, { method: "POST" });
    renderResult(result); showView("result-view");
  } catch (error) { toast(error.message); showView("acceptance-view"); } finally { setBusy(button, false); }
});

function barList(container, items, valueKey = "value") {
  container.innerHTML = items.map((item) => `<div class="bar-row">
    <span>${escapeHtml(item.label)}</span><i><b style="width:${Math.min(100, item[valueKey])}%"></b></i>
    <strong>${item[valueKey]}</strong>${item.stable === false ? "<small>样本较少</small>" : ""}
  </div>`).join("") || "<p class='note'>暂无足够数据。</p>";
}

function renderEduCard(card) {
  var typeClass = "edu-card-" + card.type;
  var bodyHtml = "";
  if (card.type === "bias") {
    bodyHtml = '<div class="edu-body">' + escapeHtml(card.body) + '</div>';
    if (card.examples && card.examples.length) {
      bodyHtml += '<div class="edu-examples"><strong>情境案例</strong><ul>';
      card.examples.forEach(function(e) { bodyHtml += '<li>' + escapeHtml(e) + '</li>'; });
      bodyHtml += '</ul></div>';
    }
  } else if (card.type === "ai_progress") {
    bodyHtml = '<div class="edu-body">' + escapeHtml(card.body) + '</div>';
    if (card.trustNote) {
      bodyHtml += '<div class="edu-trust-note">💡 ' + escapeHtml(card.trustNote) + '</div>';
    }
  } else if (card.type === "book") {
    bodyHtml = '<p class="edu-author">✍️ ' + escapeHtml(card.author) + '</p>';
    bodyHtml += '<p class="edu-reason">' + escapeHtml(card.body) + '</p>';
    if (card.url) {
      bodyHtml += '<a href="' + escapeHtml(card.url) + '" target="_blank" rel="noopener" class="edu-link">豆瓣页面 →</a>';
    }
  }
  return '<article class="edu-card ' + typeClass + '">'
    + '<header>' + card.title + '</header>'
    + bodyHtml
    + '</article>';
}
async function renderResult(result) {
  $("#profile-name").textContent = result.profile.name; $("#report-text").textContent = result.report_text;
  $("#calibration-score").textContent = result.calibration_score; $("#undertrust-score").textContent = result.undertrust_index;
  $("#overtrust-score").textContent = result.overtrust_index; $("#shift-score").textContent = result.information_shift_index;
  $("#acceptance-score").textContent = `${((result.willingness_use + result.willingness_recommend) / 2).toFixed(1)}/5`;
  barList($("#bias-bars"), Object.entries(result.bias_signals).map(([code, value]) => ({ label: biasLabels[code], value })));
  const top = result.top_biases[0];
  let learningHtml = `<h3>${top ? escapeHtml(top.bias_name) : "适当依赖"}</h3>
    <p>${top ? escapeHtml(top.explanation) : "你的调整较为克制，继续关注证据质量和任务边界。"}</p>`;

  // ---- ToC 教育卡片（个性化匹配 + 完整知识库可展开）----
  if (typeof knowledgeBase !== "undefined" && knowledgeBase.matchCards) {
    const cards = knowledgeBase.matchCards(result.bias_signals, result.top_biases);
    if (cards && cards.length) {
      const primaryCards = cards.filter(function(c) { return c.priority === "primary"; });
      const secondaryCards = cards.filter(function(c) { return c.priority === "secondary"; });
      const allCards = primaryCards.concat(secondaryCards);

      // 默认展示：主要卡片（偏误百科）+ 2-4 张次要卡片
      const defaultCards = allCards.slice(0, Math.min(allCards.length, 5));
      learningHtml += '<div class="edu-cards">';
      defaultCards.forEach(function(card) {
        learningHtml += renderEduCard(card);
      });
      learningHtml += '</div>';

      // 完整知识库（折叠）
      if (cards.length > defaultCards.length || true) {
        learningHtml += '<details class="edu-full"><summary>📚 查看完整知识库</summary>';
        learningHtml += '<div class="edu-cards">';
        cards.forEach(function(card) {
          learningHtml += renderEduCard(card);
        });
        learningHtml += '</div></details>';
      }
    }
  }
  $("#learning-content").innerHTML = learningHtml;
  $("#detail-list").innerHTML = result.details.map((item) => `<details class="detail">
    <summary><strong>${escapeHtml(item.scenario_title)}</strong><span>${escapeHtml(item.industry)} · ${escapeHtml(item.decision_type)}</span><b>${item.information_shift > 0 ? "+" : ""}${item.information_shift}% AI</b></summary>
    <p>匿名：A ${item.anonymous_option_a_weight}% / B ${item.anonymous_option_b_weight}%</p>
    <p>映射：A ${escapeHtml(item.option_a_source_label)}「${escapeHtml(item.option_a_conclusion)}」；B ${escapeHtml(item.option_b_source_label)}「${escapeHtml(item.option_b_conclusion)}」</p>
    <p>基线：AI ${item.baseline_ai_weight}% → 最终：AI ${item.final_ai_weight}%</p>
  </details>`).join("");
  $("#disclaimer").textContent = result.disclaimer;
  $("#trend-panel").hidden = result.mode !== "c";
  if (result.mode === "c") {
    try {
      const history = await api("/api/personal-history", { method: "POST", body: JSON.stringify({ personal_token: token("tb_personal_token") }) });
      $("#trend-list").innerHTML = history.map((item, index) => `<div class="trend-item"><span>第${index + 1}次</span><i style="height:${item.calibration_score}%"></i><strong>${item.calibration_score}</strong></div>`).join("");
    } catch { $("#trend-list").textContent = "趋势暂时无法载入。"; }
  }
}
function renderDashboard(data) {
  $("#dashboard-title").textContent = data.project.name;
  $("#dashboard-sample").innerHTML = [
    ["已开始", data.sample.started], ["有效样本", data.sample.completed],
    ["完成率", `${data.sample.completion_rate}%`], ["平均AI信任", data.metrics.ai_trust],
    ["平均校准", data.metrics.calibration], ["使用接受度", `${data.acceptance.overall}/5`],
  ].map(([label, value]) => `<article><small>${label}</small><strong>${value}</strong></article>`).join("");
  barList($("#industry-ranking"), data.industry_rankings.map((item) => ({ ...item, value: item.ai_trust })));
  barList($("#decision-ranking"), data.decision_type_rankings.map((item) => ({ ...item, value: item.ai_trust })));
  barList($("#dashboard-bias"), Object.entries(data.bias_signals).map(([code, value]) => ({ label: biasLabels[code] || code, value })));
  $("#profile-breakdowns").innerHTML = Object.entries(data.profile_breakdowns).map(([field, rows]) =>
    `<section><h3>${fieldLabels[field] || field}</h3>${rows.map((row) => `<p><span>${escapeHtml(row.value)}</span><strong>AI信任 ${row.ai_trust}</strong><small>n=${row.participants}${row.stable ? "" : " · 探索性"}</small></p>`).join("") || "<p>暂无数据</p>"}</section>`
  ).join("") || "<p class='note'>该项目未收集人群字段。</p>";
}

const projectFromUrl = new URLSearchParams(location.search).get("project");
if (projectFromUrl) { $("#project-code").value = projectFromUrl; loadProject(projectFromUrl); }
