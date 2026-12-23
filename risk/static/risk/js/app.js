const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const TEXTS = JSON.parse($('#texts').textContent);
const LANG = document.documentElement.lang;
const t = (text) => TEXTS[text] || text;
const esc = (value) => String(value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[c]));
const date = (value) => new Date(value).toLocaleDateString(LANG === 'ar' ? 'ar-u-nu-latn' : 'en-GB');
let current = null; // the assessment in the result panel

async function api(url, body) {
  const options = body === undefined ? {} : {
    method: 'POST', body: JSON.stringify(body),
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': $('[name=csrfmiddlewaretoken]').value },
  };
  const response = await fetch(url, options);
  if (response.status === 401) location.reload(); // logged out: go to the login page
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || t('The request failed.'));
  return data;
}

// ---------------------------------------------------------------- pages
function show(view) {
  $$('.view').forEach((item) => item.classList.toggle('hidden', item.id !== `${view}-view`));
  $$('.nav-link').forEach((item) => item.classList.toggle('active', item.dataset.view === view));
  window.scrollTo(0, 0);
}
$$('[data-go]').forEach((button) => button.addEventListener('click', () => show(button.dataset.go)));
$$('.nav-link').forEach((button) => button.addEventListener('click', () => show(button.dataset.view)));

// ---------------------------------------------------------------- overview and list
const badge = (band) => `<span class="badge ${esc(band)}">${esc(t(band))}</span>`;
const decision = (item) => t(item.officer_decision || 'waiting');

async function loadList() {
  const { items, stats } = await api('/api/assessments/recent');
  $('#stat-total').textContent = stats.total;
  $('#stat-average').textContent = stats.average_score;
  $('#stat-waiting').textContent = stats.waiting;
  $('#levels').innerHTML = ['low', 'medium', 'high'].map((band) =>
    `<div class="level">${badge(band)}<div class="track"><span class="${band}" style="width:${stats.total ? (stats[band] / stats.total) * 100 : 0}%"></span></div><strong>${stats[band]}</strong></div>`).join('');
  const none = `<p>${esc(t('No assessments yet.'))}</p>`;
  $('#activity').innerHTML = items.slice(0, 5).map((item) =>
    `<button class="row" data-open="${item.id}"><span><strong>${esc(item.customer_name)}</strong><small>${esc(item.customer_reference)}</small></span>${badge(item.risk_band)}</button>`).join('') || none;
  $('#table').innerHTML = items.map((item) =>
    `<tr><td><button class="link" data-open="${item.id}">${esc(item.customer_name)}</button></td><td>${esc(item.customer_reference)}</td><td>${item.risk_score}</td><td>${badge(item.risk_band)}</td><td>${esc(decision(item))}</td><td>${date(item.created_at)}</td></tr>`).join('') || `<tr><td colspan="6">${none}</td></tr>`;
}
document.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-open]');
  if (!button) return;
  try {
    const item = await api(`/api/assessments/${button.dataset.open}`);
    render(item);
    for (const [name, value] of Object.entries(item.application)) {
      const field = $('#assessment-form').elements[name];
      if (field) field.value = value;
    }
    show('assessment');
    $('#result-panel').scrollIntoView({ block: 'start' });
  } catch (error) { alert(error.message); }
});

// ---------------------------------------------------------------- result panel
function agentMarkup(run) {
  if (!run) return `<button class="secondary" id="run-agent">${esc(t('Run the agent'))}</button>`;
  const tasks = run.tasks.map((task) => {
    const done = task.status === 'done';
    return `<div class="task${done ? ' done' : ''}"><div><strong>${esc(task.detail)}</strong><small>${esc(task.reason)}</small></div><button class="secondary" data-task="${task.id}"${done ? ' disabled' : ''}>${esc(t(done ? 'Done' : 'Mark done'))}</button></div>`;
  }).join('');
  const steps = run.steps.map((step) => `<li class="${step.problem ? 'problem' : ''}"><strong>${esc(step.title)}:</strong> ${esc(step.detail)}</li>`).join('');
  return `<h3>${esc(t('Summary'))} <span class="tag">${esc(t(run.brief.generated_by))}</span></h3><p>${esc(run.brief.summary)}</p>
    <ul>${run.brief.key_questions.map((q) => `<li>${esc(q)}</li>`).join('')}</ul>
    <p><strong>${esc(t('Next step'))}:</strong> ${esc(run.brief.suggested_next_step)}</p>
    <h3>${esc(t('Tasks for the officer'))}</h3>${tasks || `<p>${esc(t('No tasks.'))}</p>`}
    <details><summary>${esc(t('How the agent worked'))} <span class="tag">${esc(t(run.planner))}</span></summary><ol>${steps}</ol></details>`;
}
function render(item, agentHtml) {
  current = item;
  const drivers = item.contributions.filter((c) => c.value !== 0).map((c) =>
    `<div class="driver"><div><span>${esc(c.label)}</span><strong dir="ltr">${c.value > 0 ? '+' : ''}${c.value}</strong></div><div class="track"><span class="${c.value > 0 ? 'high' : 'low'}" style="width:${Math.min(100, Math.abs(c.value) * 11)}%"></span></div><small>${esc(c.explanation)}</small></div>`).join('');
  const log = item.log.map((e) => `<li>${esc(e.actor)}: ${esc(e.text)} <small>${date(e.created_at)}</small></li>`).join('');
  $('#result-panel').innerHTML = `
    <div class="score"><small>${esc(item.customer_name)} · ${esc(item.customer_reference)}</small><strong>${item.risk_score}</strong>${badge(item.risk_band)}<p>${esc(t('of 100 similar customers do not repay (estimate)'))}</p></div>
    <div class="card"><h2>${esc(t('Why this score?'))}</h2>${drivers
      ? `<p>${esc(t('Plus raises the risk, minus lowers it.'))}</p>${drivers}`
      : `<p>${esc(t('This assessment was made with an older model, so the reasons are not available.'))}</p>`}</div>
    <div class="card"><h2>${esc(t('AI agent'))}</h2><div id="agent">${agentHtml || agentMarkup(item.run)}</div></div>
    <div class="card"><h2>${esc(t('Your decision'))}</h2>${item.officer_decision
      ? `<p class="final ${item.officer_decision}">${esc(decision(item))}</p>`
      : `<p>${esc(t('The agent cannot approve or reject a loan. You decide, and the decision is saved once.'))}</p><div class="decide">
          <button class="secondary" data-event="human_review_requested">${esc(t('Ask for review'))}</button>
          <button class="secondary" data-event="human_decision_recorded">${esc(t('Approve'))}</button>
          <button class="secondary" data-event="human_decline_recorded">${esc(t('Decline'))}</button></div>`}
      ${log ? `<ul class="log">${log}</ul>` : ''}</div>`;
}
async function runAgent() {
  const item = current;
  render(item, `<p>${esc(t('The agent is checking the application…'))}</p>`);
  try {
    item.run = await api(`/api/agent/run/${item.id}`, {});
    if (current?.id === item.id) $('#agent').innerHTML = agentMarkup(item.run);
  } catch (error) {
    if (current?.id === item.id) $('#agent').innerHTML = `<p class="error">${esc(t('The agent could not finish.'))}</p>${agentMarkup(null)}`;
  }
}
$('#result-panel').addEventListener('click', async (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled) return;
  if (button.id === 'run-agent') { runAgent(); return; }
  if (button.dataset.event && button.dataset.event !== 'human_review_requested' && !confirm(t('Save this final decision?'))) return;
  button.disabled = true;
  try {
    if (button.dataset.task) {
      await api(`/api/agent/tasks/${button.dataset.task}/done`, {});
      current.run.tasks.find((task) => String(task.id) === button.dataset.task).status = 'done';
      $('#agent').innerHTML = agentMarkup(current.run);
    } else if (button.dataset.event) {
      render(await api(`/api/assessments/${current.id}/events`, { event_type: button.dataset.event }));
      loadList();
    }
  } catch (error) { button.disabled = false; alert(error.message); }
});
$('#assessment-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = $('#calculate');
  button.disabled = true; button.textContent = t('Calculating…');
  try {
    render(await api('/api/assessments/evaluate', Object.fromEntries(new FormData(event.target))));
    $('#result-panel').scrollIntoView({ block: 'nearest' });
    runAgent();
    loadList();
  } catch (error) {
    current = null;
    $('#result-panel').innerHTML = `<div class="card empty"><h2>${esc(t('Could not calculate'))}</h2><p class="error">${esc(error.message)}</p></div>`;
  }
  button.disabled = false; button.textContent = t('Calculate risk');
});
loadList().catch(() => {});
