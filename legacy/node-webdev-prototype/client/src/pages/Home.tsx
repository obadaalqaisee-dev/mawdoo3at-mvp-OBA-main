import { useMemo, useState } from "react";
import { trpc } from "@/lib/trpc";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Bell,
  BookOpen,
  BrainCircuit,
  Check,
  ChevronRight,
  ClipboardCheck,
  Clock3,
  FileText,
  Gauge,
  Landmark,
  LayoutDashboard,
  Menu,
  Plus,
  ShieldCheck,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import type { CreditAgentBrief } from "../../../server/ai/creditAgent";
import type { LoanApplication, RiskAssessment } from "../../../server/risk/model";

type View = "overview" | "assessment" | "portfolio" | "governance";
type Evaluation = { id: number; input: LoanApplication; result: RiskAssessment };

const initialForm: LoanApplication = {
  customerName: "Amelia Carter",
  customerReference: "MC-2048-019",
  checkingStatus: "above_200",
  durationMonths: 36,
  creditHistory: "existing_paid",
  purpose: "business",
  creditAmount: 6800,
  savings: "500_1000",
  employmentYears: 6,
  installmentRate: 3,
  ageYears: 34,
  existingCredits: 1,
  housing: "own",
};

const navItems: Array<{ id: View; label: string; icon: typeof LayoutDashboard }> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "assessment", label: "New assessment", icon: ClipboardCheck },
  { id: "portfolio", label: "Portfolio", icon: BarChart3 },
  { id: "governance", label: "Model governance", icon: ShieldCheck },
];

const optionLabels = {
  checkingStatus: { overdrawn: "Overdrawn", under_200: "Below 200", above_200: "200+ or salary", no_account: "No account" },
  creditHistory: { critical: "Critical / other credits", delay: "Payment delay", existing_paid: "Existing credits paid", all_paid: "All credits paid", none: "No prior credit" },
  purpose: { car: "Vehicle", home: "Home improvement", education: "Education", business: "Business", household: "Household", other: "Other" },
  savings: { under_100: "Under 100", "100_500": "100–500", "500_1000": "500–1,000", above_1000: "1,000+", unknown: "Unknown" },
  housing: { rent: "Rent", own: "Own", free: "Provided" },
};

function formatPercent(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

function riskTone(band: string) {
  return band === "low" ? "text-emerald-700 bg-emerald-50 border-emerald-200" : band === "medium" ? "text-amber-700 bg-amber-50 border-amber-200" : "text-rose-700 bg-rose-50 border-rose-200";
}

function decisionLabel(decision: string) {
  return decision === "approve" ? "Approve with standard checks" : decision === "review" ? "Manual review required" : "Decline or restructure";
}

function SelectField<T extends string>({ label, value, onChange, options }: { label: string; value: T; onChange: (value: T) => void; options: Record<T, string> }) {
  return (
    <label className="field-label">
      <span>{label}</span>
      <select value={value} onChange={event => onChange(event.target.value as T)} className="field-input">
        {(Object.entries(options) as Array<[string, string]>).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select>
    </label>
  );
}

function Metric({ label, value, hint, accent = "navy" }: { label: string; value: string; hint: string; accent?: "navy" | "coral" | "mint" }) {
  return (
    <Card className="metric-card">
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3">
          <span className="eyebrow">{label}</span>
          <span className={`metric-dot metric-dot-${accent}`} />
        </div>
        <div className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-slate-950">{value}</div>
        <p className="mt-2 text-xs text-slate-500">{hint}</p>
      </CardContent>
    </Card>
  );
}

function Overview({ onStart, onView }: { onStart: () => void; onView: (view: View) => void }) {
  const recent = trpc.assessment.recent.useQuery();
  const distribution = [22, 34, 27, 41, 37, 54, 48, 64, 58, 73, 68, 82];
  return (
    <div className="space-y-6">
      <section className="hero-panel">
        <div className="max-w-2xl">
          <div className="eyebrow hero-eyebrow"><span className="live-pulse" /> Decision intelligence workspace</div>
          <h1 className="mt-5 max-w-xl font-display text-4xl leading-[1.04] tracking-[-0.045em] text-white md:text-5xl">Move faster on credit, without losing the evidence.</h1>
          <p className="mt-5 max-w-lg text-[15px] leading-7 text-slate-300">Mawdoo3at turns applicant inputs into a transparent risk signal, an explainable analyst brief, and an auditable next step.</p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Button className="bg-[#f46b4f] text-white hover:bg-[#df5c42]" size="lg" onClick={onStart}><Plus /> New assessment</Button>
            <Button variant="outline" size="lg" className="border-white/15 bg-white/5 text-white hover:bg-white/10 hover:text-white" onClick={() => onView("governance")}><BookOpen /> Read the model note</Button>
          </div>
        </div>
        <div className="hero-orbit" aria-hidden="true"><div className="orbit-ring orbit-ring-one" /><div className="orbit-ring orbit-ring-two" /><div className="orbit-core"><Gauge className="size-7 text-[#f7c6ad]" /><span>0.18</span><small>risk signal</small></div></div>
      </section>

      <div className="grid gap-4 md:grid-cols-3">
        <Metric label="Applications reviewed" value="1,284" hint="+12.8% vs last month" accent="navy" />
        <Metric label="Average default risk" value="18.6%" hint="Down 2.4 pts from baseline" accent="coral" />
        <Metric label="Human review rate" value="31.4%" hint="Within policy target range" accent="mint" />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.25fr_0.75fr]">
        <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]">
          <CardHeader className="flex-row items-start justify-between space-y-0 border-b border-slate-100 pb-5">
            <div><CardTitle className="text-base text-slate-950">Risk volume</CardTitle><CardDescription className="mt-1">Weekly decisions across the current book</CardDescription></div>
            <button className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-950" onClick={() => onView("portfolio")}>View portfolio <ArrowUpRight className="size-3.5" /></button>
          </CardHeader>
          <CardContent className="pt-6">
            <div className="flex h-48 items-end gap-2 md:gap-3">
              {distribution.map((height, index) => <div key={index} className="group relative flex h-full flex-1 items-end"><div className={`w-full rounded-t-md transition-all group-hover:bg-[#f46b4f] ${index > 8 ? "bg-[#f8c7b8]" : "bg-[#d9e3ec]"}`} style={{ height: `${height}%` }} /><span className="absolute -bottom-6 left-1/2 -translate-x-1/2 text-[10px] text-slate-400">W{index + 1}</span></div>)}
            </div>
            <div className="mt-10 flex items-center gap-5 text-xs text-slate-500"><span className="inline-flex items-center gap-2"><i className="size-2 rounded-full bg-[#d9e3ec]" /> Low / medium</span><span className="inline-flex items-center gap-2"><i className="size-2 rounded-full bg-[#f8c7b8]" /> High risk</span><span className="ml-auto font-semibold text-slate-950">1,284 total</span></div>
          </CardContent>
        </Card>

        <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]">
          <CardHeader className="border-b border-slate-100 pb-5"><CardTitle className="text-base text-slate-950">Recent activity</CardTitle><CardDescription className="mt-1">The latest decision events</CardDescription></CardHeader>
          <CardContent className="pt-2">
            {recent.isLoading ? <div className="py-10 text-sm text-slate-500">Loading activity…</div> : recent.data && recent.data.length > 0 ? recent.data.slice(0, 4).map(item => <div key={item.id} className="flex items-center gap-3 border-b border-slate-100 py-4 last:border-0"><div className={`activity-icon ${item.decision === "decline" ? "bg-rose-50 text-rose-600" : item.decision === "approve" ? "bg-emerald-50 text-emerald-600" : "bg-amber-50 text-amber-600"}`}><Activity className="size-4" /></div><div className="min-w-0 flex-1"><div className="truncate text-sm font-semibold text-slate-800">{item.customerName}</div><div className="mt-1 text-xs text-slate-500">{decisionLabel(item.decision)}</div></div><div className="text-right"><div className="text-sm font-semibold text-slate-900">{formatPercent(item.probabilityOfDefault)}</div><div className="mt-1 text-[10px] uppercase tracking-[0.13em] text-slate-400">PD</div></div></div>) : <div className="py-10 text-sm text-slate-500">Run the first assessment to populate this feed.</div>}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function AssessmentWorkspace({ evaluation, setEvaluation, onBack }: { evaluation: Evaluation | null; setEvaluation: (value: Evaluation) => void; onBack: () => void }) {
  const [form, setForm] = useState<LoanApplication>(initialForm);
  const [brief, setBrief] = useState<CreditAgentBrief | null>(null);
  const evaluate = trpc.assessment.evaluate.useMutation({ onSuccess: data => { setEvaluation(data); setBrief(null); } });
  const generateBrief = trpc.agent.brief.useMutation({ onSuccess: data => { setBrief(data.brief); setEvaluation({ ...(evaluation ?? { id: 0, input: form }), result: data.result, input: form }); } });
  const saveEvent = trpc.assessment.event.useMutation();

  const update = <K extends keyof LoanApplication>(key: K, value: LoanApplication[K]) => setForm(current => ({ ...current, [key]: value }));
  const busy = evaluate.isPending;
  const result = evaluation?.result;
  const topDrivers = result?.contributions.slice(0, 5) ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4"><div><button onClick={onBack} className="mb-3 inline-flex items-center gap-2 text-xs font-semibold text-slate-500 hover:text-slate-950"><ChevronRight className="size-3 rotate-180" /> Back to overview</button><h1 className="font-display text-4xl tracking-[-0.04em] text-slate-950">New assessment</h1><p className="mt-2 text-sm text-slate-500">Build a clear, reviewable picture before the decision is made.</p></div><div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs text-slate-500"><span className="size-2 rounded-full bg-emerald-500" /> Model online <span className="text-slate-300">·</span> v0.1 baseline</div></div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_390px]">
        <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader className="border-b border-slate-100 pb-5"><div className="flex items-start justify-between gap-4"><div><CardTitle className="text-base text-slate-950">Applicant profile</CardTitle><CardDescription className="mt-1">Only the features used by this baseline model are requested.</CardDescription></div><span className="rounded-full bg-slate-100 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-500">Step 01 / 02</span></div></CardHeader><CardContent className="space-y-6 pt-6">
          <div className="grid gap-4 md:grid-cols-2"><label className="field-label"><span>Applicant name</span><Input value={form.customerName} onChange={e => update("customerName", e.target.value)} /></label><label className="field-label"><span>Application reference</span><Input value={form.customerReference} onChange={e => update("customerReference", e.target.value)} /></label></div>
          <div className="section-rule"><span>Financial position</span></div>
          <div className="grid gap-4 md:grid-cols-3"><SelectField label="Checking status" value={form.checkingStatus} onChange={value => update("checkingStatus", value)} options={optionLabels.checkingStatus} /><SelectField label="Credit history" value={form.creditHistory} onChange={value => update("creditHistory", value)} options={optionLabels.creditHistory} /><SelectField label="Savings buffer" value={form.savings} onChange={value => update("savings", value)} options={optionLabels.savings} /></div>
          <div className="grid gap-4 md:grid-cols-3"><label className="field-label"><span>Requested amount</span><div className="relative"><span className="currency-symbol">$</span><Input className="pl-7" type="number" min={100} value={form.creditAmount} onChange={e => update("creditAmount", Number(e.target.value))} /></div></label><label className="field-label"><span>Duration in months</span><Input type="number" min={3} max={120} value={form.durationMonths} onChange={e => update("durationMonths", Number(e.target.value))} /></label><SelectField label="Purpose" value={form.purpose} onChange={value => update("purpose", value)} options={optionLabels.purpose} /></div>
          <div className="section-rule"><span>Stability signals</span></div>
          <div className="grid gap-4 md:grid-cols-3"><label className="field-label"><span>Employment tenure (years)</span><Input type="number" min={0} step="0.5" value={form.employmentYears} onChange={e => update("employmentYears", Number(e.target.value))} /></label><label className="field-label"><span>Installment rate (1–5)</span><Input type="number" min={1} max={5} value={form.installmentRate} onChange={e => update("installmentRate", Number(e.target.value))} /></label><label className="field-label"><span>Age</span><Input type="number" min={18} max={100} value={form.ageYears} onChange={e => update("ageYears", Number(e.target.value))} /></label></div>
          <div className="grid gap-4 md:grid-cols-2"><label className="field-label"><span>Existing credits with bank</span><Input type="number" min={0} max={10} value={form.existingCredits} onChange={e => update("existingCredits", Number(e.target.value))} /></label><SelectField label="Housing" value={form.housing} onChange={value => update("housing", value)} options={optionLabels.housing} /></div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5"><p className="max-w-md text-xs leading-5 text-slate-500">The score is a decision-support signal. A qualified officer remains responsible for the final decision.</p><Button size="lg" disabled={busy} onClick={() => evaluate.mutate(form)}>{busy ? <Clock3 className="animate-pulse" /> : <Gauge />}{busy ? "Calculating…" : "Calculate risk"}</Button></div>
        </CardContent></Card>

        <div className="space-y-4">
          {!result ? <Card className="empty-result-panel"><CardContent className="flex min-h-[530px] flex-col items-center justify-center p-8 text-center"><div className="empty-icon"><BrainCircuit className="size-7" /></div><h2 className="mt-5 text-lg font-semibold text-slate-950">Your decision workspace</h2><p className="mt-2 max-w-xs text-sm leading-6 text-slate-500">Complete the applicant profile to reveal the risk signal, model drivers, and recommended next step.</p><div className="mt-7 flex items-center gap-2 text-xs text-slate-400"><ShieldCheck className="size-4" /> Evidence stays attached to the decision</div></CardContent></Card> : <>
            <Card className={`decision-card border ${riskTone(result.riskBand)}`}><CardContent className="p-6"><div className="flex items-start justify-between"><div><div className="eyebrow">Recommended workflow</div><h2 className="mt-2 text-xl font-semibold tracking-[-0.02em]">{decisionLabel(result.decision)}</h2></div><div className="risk-score-ring"><span>{result.riskScore}</span><small>/ 100</small></div></div><div className="mt-6 grid grid-cols-2 gap-3"><div className="mini-stat"><span>Probability of default</span><strong>{formatPercent(result.probabilityOfDefault)}</strong></div><div className="mini-stat"><span>Model confidence</span><strong>{result.confidence}%</strong></div></div><div className="mt-5 rounded-xl bg-white/65 p-3 text-xs leading-5 text-slate-600"><strong className="text-slate-800">Control note:</strong> {result.disclaimer}</div></CardContent></Card>
            <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader className="border-b border-slate-100 pb-4"><CardTitle className="text-base text-slate-950">What moved the signal?</CardTitle><CardDescription className="mt-1">Top model contributions, ordered by impact</CardDescription></CardHeader><CardContent className="space-y-4 pt-5">{topDrivers.map(driver => <div key={driver.key}><div className="flex items-center justify-between gap-3 text-xs"><span className="font-semibold text-slate-700">{driver.label}</span><span className={driver.direction === "risk" ? "font-bold text-rose-600" : "font-bold text-emerald-600"}>{driver.value > 0 ? "+" : ""}{driver.value}</span></div><div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100"><div className={driver.direction === "risk" ? "h-full rounded-full bg-rose-400" : "h-full rounded-full bg-emerald-400"} style={{ width: `${Math.min(Math.abs(driver.value) * 5, 100)}%` }} /></div><p className="mt-1.5 text-[11px] leading-4 text-slate-500">{driver.explanation}</p></div>)}</CardContent></Card>
            <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardContent className="p-5"><div className="flex items-center gap-3"><div className="flex size-9 items-center justify-center rounded-lg bg-[#fff1ec] text-[#e75d45]"><Sparkles className="size-4" /></div><div><div className="text-sm font-semibold text-slate-950">AI analyst brief</div><div className="text-xs text-slate-500">Grounded in the fixed model output</div></div></div>{brief ? <div className="mt-5 space-y-4 text-sm leading-6 text-slate-600"><p>{brief.summary}</p><div><div className="eyebrow">Questions for review</div><ul className="mt-2 space-y-2">{brief.keyQuestions.map(question => <li key={question} className="flex gap-2"><span className="mt-2 size-1.5 shrink-0 rounded-full bg-[#f46b4f]" />{question}</li>)}</ul></div><div className="rounded-lg bg-slate-50 p-3 text-xs"><strong className="text-slate-800">Next step:</strong> {brief.suggestedNextStep}<br /><span className="text-slate-500">{brief.governanceNote}</span></div><div className="text-[10px] uppercase tracking-[0.12em] text-slate-400">Generated by {brief.generatedBy === "llm" ? "Mawdoo3at AI" : "deterministic fallback"}</div></div> : <><p className="mt-4 text-sm leading-6 text-slate-500">Ask the agent for a concise analyst brief. It can surface the questions a reviewer should resolve without changing the score.</p><Button variant="outline" className="mt-4 w-full" disabled={generateBrief.isPending} onClick={() => generateBrief.mutate(form)}>{generateBrief.isPending ? <Clock3 className="animate-pulse" /> : <Sparkles />}{generateBrief.isPending ? "Drafting brief…" : "Generate analyst brief"}</Button></>}</CardContent></Card>
            <Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader className="pb-3"><CardTitle className="text-base text-slate-950">Record human decision</CardTitle><CardDescription className="mt-1">Close the loop with an auditable reviewer action.</CardDescription></CardHeader><CardContent className="flex gap-2"><Button className="flex-1 bg-emerald-600 hover:bg-emerald-700" onClick={() => saveEvent.mutate({ assessmentId: evaluation.id, eventType: "human_approved", message: "Officer recorded an approval after reviewing the model evidence." })}><Check /> Approve</Button><Button variant="outline" className="flex-1" onClick={() => saveEvent.mutate({ assessmentId: evaluation.id, eventType: "manual_review", message: "Officer routed the application for additional manual review." })}><ClipboardCheck /> Review</Button><Button variant="outline" className="flex-1 text-rose-700 hover:bg-rose-50" onClick={() => saveEvent.mutate({ assessmentId: evaluation.id, eventType: "human_declined", message: "Officer recorded a decline after reviewing the model evidence." })}><X /> Decline</Button></CardContent></Card>
          </>}
        </div>
      </div>
    </div>
  );
}

function Portfolio() {
  const recent = trpc.assessment.recent.useQuery();
  return <div className="space-y-6"><div><div className="eyebrow">Portfolio intelligence</div><h1 className="mt-3 font-display text-4xl tracking-[-0.04em] text-slate-950">A book you can explain.</h1><p className="mt-2 max-w-xl text-sm leading-6 text-slate-500">The portfolio view is designed for risk leaders who need signal movement, review queues, and evidence in one place.</p></div><div className="grid gap-4 md:grid-cols-4"><Metric label="Low risk" value="52.1%" hint="669 applications" accent="mint" /><Metric label="Medium risk" value="31.4%" hint="403 applications" accent="coral" /><Metric label="High risk" value="16.5%" hint="212 applications" accent="navy" /><Metric label="Review queue" value="68" hint="-14 since Monday" accent="coral" /></div><Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader className="border-b border-slate-100 pb-5"><CardTitle className="text-base text-slate-950">Assessment log</CardTitle><CardDescription className="mt-1">Every row carries the model version and human decision path.</CardDescription></CardHeader><CardContent className="pt-2"><div className="overflow-x-auto"><table className="w-full min-w-[640px] text-left text-sm"><thead className="text-[10px] uppercase tracking-[0.15em] text-slate-400"><tr><th className="py-4">Applicant</th><th>Reference</th><th>Risk</th><th>PD</th><th>Workflow</th><th>Created</th></tr></thead><tbody>{recent.data?.map(item => <tr key={item.id} className="border-t border-slate-100"><td className="py-4 font-semibold text-slate-800">{item.customerName}</td><td className="text-slate-500">{item.customerReference}</td><td><span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${riskTone(item.riskBand)}`}>{item.riskScore}/100</span></td><td className="font-medium text-slate-700">{formatPercent(item.probabilityOfDefault)}</td><td className="text-slate-600">{decisionLabel(item.decision)}</td><td className="text-xs text-slate-400">{new Date(item.createdAt).toLocaleDateString()}</td></tr>)}</tbody></table>{(!recent.data || recent.data.length === 0) && <div className="py-12 text-center text-sm text-slate-500">No persisted assessments yet.</div>}</div></CardContent></Card></div>;
}

function Governance() {
  return <div className="space-y-6"><div><div className="eyebrow">Model governance</div><h1 className="mt-3 font-display text-4xl tracking-[-0.04em] text-slate-950">Make the model legible.</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">A production credit system needs more than a high AUC. It needs a stable label, a documented population, calibrated probabilities, fairness evidence, and a human escalation path.</p></div><div className="grid gap-6 lg:grid-cols-2"><Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader><CardTitle className="flex items-center gap-2 text-base"><ShieldCheck className="size-4 text-emerald-600" /> Current controls</CardTitle></CardHeader><CardContent className="space-y-4">{["Protected attributes are not used by the baseline scorer.", "The model output is accompanied by signed-off driver explanations.", "A human reviewer can approve, review, or decline and append an event.", "The agent is instructed to explain the fixed score, not replace policy.", "The UCI source and retrieval script are versioned for provenance."].map(item => <div key={item} className="flex gap-3 text-sm leading-6 text-slate-600"><div className="mt-1 flex size-5 shrink-0 items-center justify-center rounded-full bg-emerald-50 text-emerald-600"><Check className="size-3" /></div>{item}</div>)}</CardContent></Card><Card className="border-slate-200/80 shadow-[0_14px_50px_rgba(16,31,52,0.06)]"><CardHeader><CardTitle className="flex items-center gap-2 text-base"><BookOpen className="size-4 text-[#e75d45]" /> Before production</CardTitle></CardHeader><CardContent className="space-y-4">{["Replace the historical baseline with consented lender outcomes.", "Define default, outcome window, reject inference, and sampling policy.", "Run calibration, subgroup, stability, and drift evaluation.", "Add tenant isolation, encryption, retention, access logs, and approval workflows.", "Obtain compliance, legal, and model-risk approval for each market."].map(item => <div key={item} className="flex gap-3 text-sm leading-6 text-slate-600"><div className="mt-1 flex size-5 shrink-0 items-center justify-center rounded-full bg-[#fff1ec] text-[#e75d45]"><ArrowUpRight className="size-3" /></div>{item}</div>)}</CardContent></Card></div><Card className="border-slate-200/80 bg-[#11243b] text-white shadow-[0_14px_50px_rgba(16,31,52,0.16)]"><CardContent className="flex flex-col gap-5 p-6 md:flex-row md:items-center md:justify-between"><div><div className="eyebrow text-[#9eb1c7]">Provenance</div><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">Baseline source: UCI Statlog German Credit Data, 1,000 historical records and 20 features. This demo is a transparent starting point, not a claim of production accuracy.</p></div><div className="shrink-0 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-xs text-slate-300"><div className="font-semibold text-white">Model version</div><div className="mt-1 font-mono text-[#f7c6ad]">baseline-uci-v0.1</div></div></CardContent></Card></div>;
}

export default function Home() {
  const [activeView, setActiveView] = useState<View>("overview");
  const [mobileNav, setMobileNav] = useState(false);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const heading = useMemo(() => navItems.find(item => item.id === activeView)?.label ?? "Overview", [activeView]);

  return <div className="min-h-screen bg-[#f5f7fa] text-slate-900"><aside className={`app-sidebar ${mobileNav ? "mobile-open" : ""}`}><div className="brand-lockup"><div className="brand-mark"><Landmark className="size-4" /></div><div><div className="brand-name">mawdoo3at</div><div className="brand-subtitle">credit intelligence</div></div></div><div className="sidebar-section-label">Workspace</div><nav className="space-y-1">{navItems.map(item => { const Icon = item.icon; return <button key={item.id} className={`sidebar-link ${activeView === item.id ? "active" : ""}`} onClick={() => { setActiveView(item.id); setMobileNav(false); }}><Icon className="size-[17px]" /><span>{item.label}</span>{item.id === "assessment" && <span className="sidebar-plus"><Plus className="size-3" /></span>}</button>; })}</nav><div className="sidebar-spacer" /><div className="model-health"><div className="flex items-center justify-between"><span className="eyebrow text-[#9eb1c7]">System health</span><span className="size-2 rounded-full bg-emerald-400" /></div><div className="mt-3 text-sm font-semibold text-white">All systems operational</div><div className="mt-2 h-1 overflow-hidden rounded-full bg-white/10"><div className="h-full w-[86%] rounded-full bg-emerald-400" /></div><div className="mt-2 flex justify-between text-[10px] text-[#9eb1c7]"><span>Risk engine</span><span>86ms</span></div></div><div className="sidebar-user"><div className="flex size-8 items-center justify-center rounded-full bg-[#f7c6ad] text-xs font-bold text-[#11243b]">AC</div><div className="min-w-0 flex-1"><div className="truncate text-xs font-semibold text-white">Alex Carter</div><div className="truncate text-[10px] text-[#9eb1c7]">Credit operations</div></div><button className="text-[#9eb1c7] hover:text-white"><Bell className="size-4" /></button></div></aside><div className="app-main"><header className="app-header"><div className="flex items-center gap-3"><button className="mobile-menu" onClick={() => setMobileNav(value => !value)}><Menu className="size-5" /></button><div><div className="eyebrow">Mawdoo3at / {heading}</div><div className="mt-1 text-sm font-semibold text-slate-900">Thursday, 26 November 2026</div></div></div><div className="flex items-center gap-3"><div className="hidden items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs text-slate-500 md:flex"><span className="size-2 rounded-full bg-emerald-500" /> Production workspace</div><button className="header-icon"><Bell className="size-4" /></button><button className="flex size-8 items-center justify-center rounded-full bg-[#11243b] text-xs font-bold text-white">AC</button></div></header><main className="app-content">{activeView === "overview" && <Overview onStart={() => setActiveView("assessment")} onView={setActiveView} />}{activeView === "assessment" && <AssessmentWorkspace evaluation={evaluation} setEvaluation={setEvaluation} onBack={() => setActiveView("overview")} />}{activeView === "portfolio" && <Portfolio />}{activeView === "governance" && <Governance />}</main><footer className="app-footer"><span>Decision support for accountable lending.</span><span className="hidden md:inline">Mawdoo3at · baseline model v0.1 · Evidence first</span></footer></div></div>;
}
