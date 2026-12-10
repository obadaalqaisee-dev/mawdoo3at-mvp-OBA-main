const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
let lastAssessment = null;

function csrfToken() { return document.querySelector('[name=csrfmiddlewaretoken]')?.value || ''; }
async function api(url, options = {}) {
  const response = await fetch(url, { ...options, headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken(), ...(options.headers || {}) } });
  let body = {};
  try { body = await response.json(); } catch { body = {}; }
  if (!response.ok) throw new Error(body.error || `Request failed (${response.status})`);
  return body;
}
function show(view) {
  $$('.view').forEach((item) => item.classList.toggle('hidden', item.id !== `${view}-view`));
  $$('.nav-link').forEach((item) => item.classList.toggle('active', item.dataset.view === view));
  $('#crumb').textContent = view[0].toUpperCase() + view.slice(1);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
$$('[data-go]').forEach((button) => button.addEventListener('click', () => show(button.dataset.go)));
$$('.nav-link').forEach((button) => button.addEventListener('click', () => show(button.dataset.view)));

function formData() { return Object.fromEntries(new FormData($('#assessment-form')).entries()); }
function escapeHtml(value) { return String(value).replace(/[&<>"']/g, (char) => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#039;' }[char])); }
function resultMarkup(payload) {
  const r = payload.result;
  const drivers = r.contributions.slice(0, 5).map((item) => `<div class="driver"><div class="driver-head"><span>${escapeHtml(item.label)}</span><strong>${item.value > 0 ? '+' : ''}${item.value}</strong></div><div class="driver-track"><span class="${item.direction === 'protective' ? 'protective' : ''}" style="width:${Math.min(100, Math.abs(item.value) * 4 + 12)}%"></span></div></div>`).join('');
  return `<div class="result-card"><div class="eyebrow">Model output · ${escapeHtml(r.model_version)}</div><div class="result-score"><strong>${r.risk_score}</strong><small>/ 100 risk score</small></div><span class="band ${r.risk_band}">${r.risk_band} risk · ${r.decision}</span><p style="color:#b4c4d3;font-size:12px;margin:18px 0 0">${(r.probability_of_default * 100).toFixed(1)}% modeled probability of default · ${r.confidence}% confidence</p></div><div class="card" style="margin-top:14px"><div class="card-head"><div><h2>Why this signal?</h2><p>Contribution values are directional, not causal proof.</p></div></div>${drivers}<div class="agent" id="agent"><h3>AI agent</h3><p>The agent is checking the application…</p></div><div class="brief" id="brief"><h3>AI analyst brief</h3><p>Waiting for the agent…</p></div><div class="result-actions"><button id="record-review">Record review</button><button id="record-approve">Record approval</button><button id="record-decline">Record decline</button></div></div>`;
}
function briefMarkup(b) {
  return `<h3>AI analyst brief <span style="float:right;color:#25816e;font-size:10px">${escapeHtml(b.generated_by)}</span></h3><p>${escapeHtml(b.summary)}</p><ul>${b.key_questions.map((question) => `<li>${escapeHtml(question)}</li>`).join('')}</ul><p><strong>Suggested next step:</strong> ${escapeHtml(b.suggested_next_step)}</p><p class="muted">${escapeHtml(b.governance_note)}</p>`;
}
function taskMarkup(t) {
  const done = t.status === 'done';
  return `<div class="agent-task${done ? ' done' : ''}"><div><strong>${escapeHtml(t.detail)}</strong>${t.reason ? `<small>${escapeHtml(t.reason)}</small>` : ''}</div><button data-task="${t.id}"${done ? ' disabled' : ''}>${done ? 'Done' : 'Mark done'}</button></div>`;
}
function agentMarkup(run) {
  const steps = run.steps.map((s) => `<li class="${s.problem ? 'problem' : ''}"><strong>${escapeHtml(s.title)}</strong><span>${escapeHtml(s.detail)}</span></li>`).join('');
  const tasks = run.tasks.length ? run.tasks.map(taskMarkup).join('') : '<p class="muted">No tasks.</p>';
  return `<h3>AI agent <span class="agent-planner">${escapeHtml(run.planner)}</span></h3><ol class="agent-steps">${steps}</ol><h4>Tasks for the officer</h4><div class="agent-tasks">${tasks}</div><p class="muted">The agent cannot approve or reject a loan. You make the decision.</p>`;
}
async function markTaskDone(button) {
  button.disabled = true;
  try {
    await api(`/api/agent/tasks/${button.dataset.task}/done`, { method: 'POST', body: '{}' });
    button.textContent = 'Done';
    button.closest('.agent-task').classList.add('done');
  } catch (error) {
    button.disabled = false;
    alert(`The task was not updated: ${error.message}`);
  }
}
async function loadActivity() {
  const data = await api('/api/assessments/recent', { method: 'GET' });
  const rows = data.items;
  $('#activity').innerHTML = rows.length ? rows.slice(0, 4).map((item) => `<div class="activity-row"><div class="avatar">${escapeHtml(item.customer_name.slice(0,2).toUpperCase())}</div><div><strong>${escapeHtml(item.customer_name)}</strong><small>${escapeHtml(item.customer_reference)}</small></div><span class="risk-label ${item.risk_band}">${item.risk_band}</span></div>`).join('') : '<p class="muted">Run the first assessment to populate this feed.</p>';
  $('#portfolio-table').innerHTML = rows.length ? rows.map((item) => `<tr><td><strong>${escapeHtml(item.customer_name)}</strong></td><td>${escapeHtml(item.customer_reference)}</td><td><span class="risk-label ${item.risk_band}">${item.risk_band}</span></td><td>${(item.probability_of_default * 100).toFixed(1)}%</td><td>${item.decision}</td><td>${new Date(item.created_at).toLocaleDateString()}</td></tr>`).join('') : '<tr><td colspan="6" class="muted">No persisted assessments yet.</td></tr>';
}
$('#assessment-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = $('#calculate'); button.disabled = true; button.textContent = 'Calculating…';
  try {
    lastAssessment = await api('/api/assessments/evaluate', { method: 'POST', body: JSON.stringify(formData()) });
    $('#result-panel').innerHTML = resultMarkup(lastAssessment);
    $('#record-review').addEventListener('click', () => recordEvent('human_review_requested', 'Credit officer requested a human review.'));
    $('#record-approve').addEventListener('click', () => recordEvent('human_decision_recorded', 'Credit officer recorded an approval decision.'));
    $('#record-decline').addEventListener('click', () => recordEvent('human_decline_recorded', 'Credit officer recorded a decline decision.'));
    try {
      const run = await api(`/api/agent/run/${lastAssessment.id}`, { method: 'POST', body: '{}' });
      $('#agent').innerHTML = agentMarkup(run);
      $$('#agent [data-task]').forEach((button) => button.addEventListener('click', () => markTaskDone(button)));
      $('#brief').innerHTML = briefMarkup(run.brief);
    } catch (error) {
      $('#agent').innerHTML = `<h3>AI agent</h3><p>The agent could not finish: ${escapeHtml(error.message)}. The score above is saved.</p>`;
      $('#brief').innerHTML = '<h3>AI analyst brief</h3><p>Not available.</p>';
    }
    await loadActivity().catch(() => {});
  } catch (error) { $('#result-panel').innerHTML = `<div class="empty-result"><h2>Could not calculate</h2><p>${escapeHtml(error.message)}</p></div>`; }
  button.disabled = false; button.textContent = '⌁ Calculate risk';
});
async function recordEvent(eventType, message) {
  if (!lastAssessment) return;
  try {
    await api(`/api/assessments/${lastAssessment.id}/events`, { method: 'POST', body: JSON.stringify({ event_type: eventType, message }) });
    alert('Decision event recorded in the audit trail.');
  } catch (error) {
    alert(`The decision was not saved: ${error.message}`);
  }
}
loadActivity().catch(() => {});
