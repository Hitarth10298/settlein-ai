"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import { applyReplan, createRelocation, getNextAction, getRelocation, getTaskGuidance, listRelocations, previewReplan, updateTaskStatus, type NextActionResponse, type PlanPreview, type ReplanPreview, type RelocationIntake, type RelocationListItem, type ServiceCategory, type TaskGuidanceResponse } from "@/lib/api";

const services: { value: ServiceCategory; label: string; icon: string }[] = [
  { value: "internet", label: "Internet connection", icon: "⌁" },
  { value: "home_cleaning", label: "Home cleaning", icon: "✧" },
  { value: "utilities", label: "Utilities", icon: "⚡" },
  { value: "furniture_appliances", label: "Furniture & appliances", icon: "⌂" },
  { value: "society_move_in", label: "Society move-in", icon: "▦" },
  { value: "local_essentials", label: "Nearby essentials", icon: "⌖" },
  { value: "documents", label: "Address & documents", icon: "▤" },
];

function prettyDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" })
    .format(new Date(`${value}T00:00:00`));
}

export default function HomePage() {
  const [origin, setOrigin] = useState("");
  const [city, setCity] = useState("");
  const [locality, setLocality] = useState("");
  const [moveDate, setMoveDate] = useState("");
  const [accommodation, setAccommodation] = useState<RelocationIntake["accommodation_status"]>("secured");
  const [needs, setNeeds] = useState<ServiceCategory[]>(["internet", "home_cleaning", "utilities", "local_essentials"]);
  const [notes, setNotes] = useState("");
  const [plan, setPlan] = useState<PlanPreview | null>(null);
  const [completed, setCompleted] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [restoring, setRestoring] = useState(true);
  const [history, setHistory] = useState<RelocationListItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [openingId, setOpeningId] = useState<string | null>(null);
  const [nextAction, setNextAction] = useState<NextActionResponse | null>(null);
  const [nextActionLoading, setNextActionLoading] = useState(false);
  const [nextActionError, setNextActionError] = useState<string | null>(null);
  const [taskGuidance, setTaskGuidance] = useState<Record<string, TaskGuidanceResponse>>({});
  const [guidanceLoadingId, setGuidanceLoadingId] = useState<string | null>(null);
  const [guidanceErrors, setGuidanceErrors] = useState<Record<string, string>>({});
  const [replanDate, setReplanDate] = useState("");
  const [replanPreview, setReplanPreview] = useState<ReplanPreview | null>(null);
  const [replanLoading, setReplanLoading] = useState(false);
  const [replanError, setReplanError] = useState<string | null>(null);

  async function refreshHistory() {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      setHistory(await listRelocations());
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not load saved plans.");
    } finally {
      setHistoryLoading(false);
    }
  }

  async function requestReplanPreview() {
    if (!plan || !replanDate) return;
    setReplanLoading(true); setReplanError(null); setReplanPreview(null);
    try {
      setReplanPreview(await previewReplan(plan.relocation_id, {
        move_date: replanDate, expected_plan_version: plan.plan_version,
      }));
    } catch (err) {
      setReplanError(err instanceof Error ? err.message : "Could not prepare the revised plan.");
    } finally { setReplanLoading(false); }
  }

  async function confirmReplan() {
    if (!plan || !replanPreview) return;
    setReplanLoading(true); setReplanError(null);
    try {
      const result = await applyReplan(plan.relocation_id, {
        move_date: replanPreview.new_move_date,
        expected_plan_version: replanPreview.current_plan_version,
      });
      setPlan(result.plan);
      setCompleted(result.plan.tasks.filter((task) => task.status === "completed").map((task) => task.key));
      setReplanPreview(null); setReplanDate("");
      void refreshNextAction(result.plan.relocation_id);
      void refreshHistory();
    } catch (err) {
      setReplanError(err instanceof Error ? err.message : "Could not apply the revised plan.");
    } finally { setReplanLoading(false); }
  }

  async function loadTaskGuidance(taskId: string) {
    if (!plan) return;
    setGuidanceLoadingId(taskId);
    setGuidanceErrors((current) => ({ ...current, [taskId]: "" }));
    try {
      const result = await getTaskGuidance(plan.relocation_id, taskId);
      setTaskGuidance((current) => ({ ...current, [taskId]: result }));
    } catch (err) {
      setGuidanceErrors((current) => ({
        ...current,
        [taskId]: err instanceof Error ? err.message : "Could not prepare task guidance.",
      }));
    } finally {
      setGuidanceLoadingId(null);
    }
  }

  async function refreshNextAction(id: string) {
    setNextActionLoading(true);
    setNextActionError(null);
    try {
      setNextAction(await getNextAction(id));
    } catch (err) {
      setNextActionError(err instanceof Error ? err.message : "Could not generate the next-step recommendation.");
    } finally {
      setNextActionLoading(false);
    }
  }

  async function openSavedPlan(id: string) {
    setOpeningId(id);
    setError(null);
    try {
      const savedPlan = await getRelocation(id);
      setPlan(savedPlan);
      setCompleted(savedPlan.tasks.filter((task) => task.status === "completed").map((task) => task.key));
      void refreshNextAction(id);
      window.localStorage.setItem("settlein:last-relocation-id", id);
      window.setTimeout(() => {
        document.getElementById("plan-results")?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 0);
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not open this plan.");
    } finally {
      setOpeningId(null);
    }
  }

  useEffect(() => {
    listRelocations()
      .then(setHistory)
      .catch((err) => setHistoryError(err instanceof Error ? err.message : "Could not load saved plans."))
      .finally(() => setHistoryLoading(false));
    const savedId = window.localStorage.getItem("settlein:last-relocation-id");
    if (!savedId) { setRestoring(false); return; }
    getRelocation(savedId)
      .then((savedPlan) => {
        setPlan(savedPlan);
        setCompleted(savedPlan.tasks.filter((task) => task.status === "completed").map((task) => task.key));
        void refreshNextAction(savedId);
      })
      .catch(() => window.localStorage.removeItem("settlein:last-relocation-id"))
      .finally(() => setRestoring(false));
  }, []);

  const progress = useMemo(
    () => plan?.tasks.length ? Math.round(completed.length / plan.tasks.length * 100) : 0,
    [completed.length, plan],
  );

  function toggleNeed(value: ServiceCategory) {
    setNeeds((current) => current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value]);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setPlan(null);
    setCompleted([]);
    const payload: RelocationIntake = {
      origin_city: origin || undefined,
      destination_city: city,
      destination_locality: locality,
      move_date: moveDate,
      accommodation_status: accommodation,
      household_type: "individual",
      employer_support: "none",
      service_needs: needs,
      request_text: notes || undefined,
    };
    try {
      const savedPlan = await createRelocation(payload);
      setPlan(savedPlan);
      setCompleted(savedPlan.tasks.filter((task) => task.status === "completed").map((task) => task.key));
      void refreshNextAction(savedPlan.relocation_id);
      window.localStorage.setItem("settlein:last-relocation-id", savedPlan.relocation_id);
      void refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "We couldn't create your plan. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function toggleTask(key: string) {
    if (!plan) return;
    const task = plan.tasks.find((item) => item.key === key);
    if (!task) return;
    const nextStatus = task.status === "completed" ? "not_started" : "completed";
    try {
      const savedTask = await updateTaskStatus(task.id, nextStatus);
      setPlan((current) => current ? {
        ...current,
        tasks: current.tasks.map((item) => item.id === savedTask.id
          ? { ...item, status: savedTask.status }
          : item),
      } : current);
      setCompleted((current) => nextStatus === "completed"
        ? [...current.filter((item) => item !== key), key]
        : current.filter((item) => item !== key));
      void refreshHistory();
      void refreshNextAction(plan.relocation_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Task update failed. Please try again.");
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#top"><span className="brand-symbol">s</span><span>settlein<span className="brand-accent">.ai</span></span></a>
        <div className="topbar-center"><span className="live-dot" /> Your move, thoughtfully organized</div>
        <nav className="topbar-actions"><a className="topbar-link" href="#history">My plans</a><a className="topbar-link" href="#planner">Create your plan <span>↗</span></a></nav>
      </header>

      <section className="hero" id="top">
        <div className="hero-copy">
          <div className="eyebrow"><span /> A CALMER WAY TO START SOMEWHERE NEW</div>
          <h1>A new city.<br /><em>A fresh start.</em></h1>
          <p className="hero-lede">The little things that make a place feel like home, organized into one clear plan. Let your AI relocation companion help you decide what to do, when to do it, and what needs your attention next.</p>
          <div className="hero-benefits">
            <div><b>✓</b> A plan shaped around your move</div>
            <div><b>✓</b> Priorities and dependencies, made clear</div>
            <div><b>✓</b> You stay in control of every action</div>
          </div>
        </div>
        <div className="hero-illustration" aria-label="Illustration of a welcoming new home">
          <div className="sun" /><div className="window"><i /><i /><i /><i /></div>
          <div className="plant"><i /><i /><i /><b /></div>
          <div className="floor" /><div className="moving-box box-a"><span>HOME</span></div>
          <div className="moving-box box-b"><span>NEW</span></div><div className="key">✳</div>
          <div className="illustration-note"><span /> YOUR NEXT CHAPTER, IN MOTION</div>
        </div>
      </section>

      <section className="workspace" id="planner">
        <div className="section-heading">
          <div>
            <div className="eyebrow"><span /> YOUR RELOCATION WORKSPACE</div>
            <h2>Let&apos;s make the move manageable.</h2>
            <p>Start with a few details. Your AI planner will turn them into a practical first draft.</p>
          </div>
          <div className="window-label"><span>◷</span><div><strong>14 days before</strong><br />through 14 days after move-in</div></div>
        </div>

        <div className="planner-grid">
          <form className="intake-card" onSubmit={submit}>
            <div className="card-heading"><span className="step">01</span><span className="kicker">YOUR MOVE DETAILS</span><span className="required-note">* Required</span></div>
            <div className="field-grid">
              <label>Moving from <small>Optional</small><input value={origin} onChange={(e) => setOrigin(e.target.value)} maxLength={120} placeholder="e.g. Ahmedabad" /></label>
              <label>Moving to <b>*</b><input required value={city} onChange={(e) => setCity(e.target.value)} maxLength={120} placeholder="e.g. Bengaluru" /></label>
              <label>Neighbourhood / locality <b>*</b><input required value={locality} onChange={(e) => setLocality(e.target.value)} maxLength={120} placeholder="e.g. Whitefield" /></label>
              <label>Move-in date <b>*</b><input required type="date" value={moveDate} onChange={(e) => setMoveDate(e.target.value)} /></label>
            </div>
            <label className="full-field">Accommodation status
              <select value={accommodation} onChange={(e) => setAccommodation(e.target.value as RelocationIntake["accommodation_status"])}>
                <option value="secured">I&apos;ve secured a place</option><option value="temporary">I have temporary accommodation</option>
                <option value="searching">I&apos;m still looking</option><option value="unknown">Not sure yet</option>
              </select>
            </label>
            <div className="section-rule" />
            <div className="service-heading"><div><span className="kicker">WHAT WOULD YOU LIKE HELP WITH?</span><p>Choose the things you want to organize.</p></div><span className="count-pill">{needs.length} selected</span></div>
            <div className="service-grid">
              {services.map((service) => (
                <label className={`service-chip ${needs.includes(service.value) ? "selected" : ""}`} key={service.value}>
                  <input type="checkbox" checked={needs.includes(service.value)} onChange={() => toggleNeed(service.value)} />
                  <span className="service-icon">{service.icon}</span><span>{service.label}</span>
                  <span className="chip-check">{needs.includes(service.value) ? "✓" : "+"}</span>
                </label>
              ))}
            </div>
            <label className="full-field notes-field">Anything else we should know? <small>Optional</small>
              <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} maxLength={4000} placeholder="For example: I work from home, need internet before I arrive, and would prefer rental furniture." />
            </label>
            {error && <div className="error-box" role="alert">{error}</div>}
            <button className="primary-button" disabled={restoring || loading || !moveDate || !city.trim() || !locality.trim()} type="submit">
              {loading ? <><span className="spinner" /> Building your plan…</> : <>Create my relocation plan <span>→</span></>}
            </button>
            <p className="privacy-note">♢ Your plan is a draft. Nothing is booked or contacted without your approval.</p>
          </form>

          <aside className="trust-card">
            <div className="trust-icon">✳</div>
            <h3>More clarity.<br /><em>Less to remember.</em></h3>
            <p>SettleIn turns moving-related decisions into manageable next steps, so you can focus on settling into your new routine.</p>
            <div className="trust-row"><strong>01</strong><span>Understand what matters for your move</span></div>
            <div className="trust-row"><strong>02</strong><span>Organize tasks in a sensible order</span></div>
            <div className="trust-row"><strong>03</strong><span>Keep track as things get done</span></div>
            <div className="trust-foot">BUILT AROUND YOUR MOVE, NOT A GENERIC CHECKLIST</div>
          </aside>
        </div>

        <section className="history-section" id="history">
          <div className="history-heading">
            <div><div className="eyebrow"><span /> YOUR SAVED WORK</div><h2>Your relocation plans</h2><p>Pick up where you left off. Your saved tasks and progress stay in sync.</p></div>
            <button type="button" className="secondary-button" onClick={() => void refreshHistory()} disabled={historyLoading}>{historyLoading ? "Refreshing…" : "↻ Refresh"}</button>
          </div>
          {historyError && <div className="error-box" role="alert">{historyError}</div>}
          {historyLoading && history.length === 0 ? <p className="history-empty">Loading your saved plans…</p> :
            history.length === 0 ? <div className="history-empty">No saved plans yet. Create your first relocation plan above.</div> :
            <div className="history-grid">
              {history.map((item) => <article className="history-card" key={item.relocation_id}>
                <div className="history-card-top"><span className={`history-status ${item.status}`}>{item.status.replaceAll("_", " ")}</span><span className="history-version">Plan v{item.plan_version}</span></div>
                <h3>{item.plan_title}</h3><p className="history-destination">⌖ {item.destination}</p>
                <div className="history-date">Move-in {prettyDate(item.move_date)}</div>
                <button type="button" className="history-open" onClick={() => void openSavedPlan(item.relocation_id)} disabled={openingId !== null}>
                  {openingId === item.relocation_id ? "Opening…" : "Open plan →"}
                </button>
              </article>)}
            </div>}
        </section>

        {plan && (
          <section className="results" id="plan-results" aria-live="polite">
            <div className="results-heading">
              <div><div className="eyebrow"><span /> YOUR RELOCATION PLAN</div><h2>{plan.plan_title}</h2><p>{plan.summary}</p></div>
              <span className="agent-badge"><i /> Agent workflow complete</span>
            </div>
            <div className="meta-row"><span>⌖ {plan.destination}</span><span>Move-in {prettyDate(plan.move_date)}</span><span>{prettyDate(plan.planning_start_date)} — {prettyDate(plan.planning_end_date)}</span><span className={plan.llm_enhanced ? "ai-pill live" : "ai-pill"}>{plan.llm_enhanced ? "AI-assisted selection" : "Curated planning mode"}</span></div>
            <div className="progress-card"><div><strong>Your plan progress</strong><span>{completed.length} of {plan.tasks.length} tasks completed</span></div><div className="progress-track"><span style={{ width: `${progress}%` }} /></div></div>
            <section className="replan-card">
              <div className="eyebrow"><span /> SMART REPLANNING</div>
              <h3>Has your move-in date changed?</h3>
              <p>Set a new date to preview revised deadlines and task changes. Your completed work stays recorded.</p>
              <div className="replan-controls">
                <label>New move-in date<input type="date" min={new Date().toISOString().slice(0, 10)} value={replanDate} onChange={(event) => { setReplanDate(event.target.value); setReplanPreview(null); }} /></label>
                <button type="button" className="secondary-button" onClick={() => void requestReplanPreview()} disabled={!replanDate || replanLoading || replanDate === plan.move_date}>
                  {replanLoading ? "Preparing…" : "Preview changes"}
                </button>
              </div>
              {replanError && <div className="error-box" role="alert">{replanError}</div>}
              {replanPreview && <div className="replan-preview">
                <strong>Review proposed changes</strong>
                <p>Move date: {prettyDate(replanPreview.old_move_date)} → {prettyDate(replanPreview.new_move_date)}</p>
                <ul>
                  <li>{replanPreview.changes.rescheduled_tasks.length} task deadlines rescheduled</li>
                  <li>{replanPreview.changes.preserved_progress.length} task statuses preserved</li>
                  <li>{replanPreview.changes.completed_tasks_retained.length} completed tasks retained even if no longer in the template</li>
                  <li>{replanPreview.changes.new_tasks.length} new tasks · {replanPreview.changes.removed_tasks.length} unfinished tasks removed</li>
                </ul>
                {replanPreview.changes.rescheduled_tasks.length > 0 && <details><summary>See deadline changes</summary>{replanPreview.changes.rescheduled_tasks.map((item) => <p key={item.task_key}>{item.task_key.replaceAll("_", " ")}: {prettyDate(item.old_due_date)} → {prettyDate(item.new_due_date)}</p>)}</details>}
                <div className="replan-actions">
                  <button type="button" className="primary-button" onClick={() => void confirmReplan()} disabled={replanLoading}>Confirm and apply revised plan →</button>
                  <button type="button" className="secondary-button" onClick={() => setReplanPreview(null)} disabled={replanLoading}>Cancel</button>
                </div>
              </div>}
              <small>Nothing changes until you confirm. Completed tasks are preserved; matching in-progress tasks retain their status.</small>
            </section>
            <section className="next-action-card" aria-live="polite">
              <div className="next-action-top"><span className="next-action-icon">✳</span><div><div className="eyebrow"><span /> YOUR NEXT BEST ACTION</div><h3>{nextActionLoading ? "Reviewing your relocation…" : nextAction?.recommended_task?.title ?? "You're all caught up"}</h3></div></div>
              {nextActionError ? <div className="error-box" role="alert">{nextActionError}</div> :
                <p>{nextActionLoading ? "Checking priorities, due dates and task dependencies." : nextAction?.explanation ?? "Your next-step recommendation will appear here."}</p>}
              {nextAction?.recommended_task && <div className="next-action-meta"><span>{nextAction.recommended_task.priority} priority</span><span>Target: {prettyDate(nextAction.recommended_task.due_date)}</span><span>{nextAction.recommended_task.estimated_duration_minutes} min</span></div>}
              {nextAction?.blocked_tasks?.length ? <details className="blocked-details"><summary>{nextAction.blocked_tasks.length} task(s) waiting on dependencies</summary>{nextAction.blocked_tasks.map((item) => <p key={item.task_key}><strong>{item.title}</strong> — waiting for {item.blocked_by.join(", ").replaceAll("_", " ")}</p>)}</details> : null}
              <div className="next-action-footer">Recommendation only · No task status or external action is changed automatically.</div>
            </section>
            <div className="task-list">
              {plan.tasks.map((task, index) => {
                const done = completed.includes(task.key);
                return <article className={`task-card ${done ? "done" : ""}`} key={task.key}>
                  <button type="button" className="task-check" aria-label={`Mark ${task.title} ${done ? "incomplete" : "complete"}`} onClick={() => toggleTask(task.key)}>{done ? "✓" : String(index + 1).padStart(2, "0")}</button>
                  <div className="task-body">
                    <div className="task-tags"><span>{task.category.replaceAll("_", " ")}</span><span className={`priority ${task.priority}`}>{task.priority}</span><span>{task.requirement_level}</span></div>
                    <h3>{task.title}</h3><p>{task.description}</p>
                    <div className="task-meta"><span>Target: {prettyDate(task.due_date)}</span><span>{task.estimated_duration_minutes} min</span>{task.dependencies.length > 0 && <span>Depends on: {task.dependencies.join(", ").replaceAll("_", " ")}</span>}</div>
                    <div className="rationale">Why this matters: {task.rationale}</div>
                    <div className="task-guidance-actions">
                      <button type="button" className="secondary-button" onClick={() => void loadTaskGuidance(task.id)} disabled={guidanceLoadingId === task.id}>
                        {guidanceLoadingId === task.id ? "Preparing steps…" : taskGuidance[task.id] ? "Refresh task guidance" : "Help me complete this task →"}
                      </button>
                    </div>
                    {guidanceErrors[task.id] && <div className="error-box" role="alert">{guidanceErrors[task.id]}</div>}
                    {taskGuidance[task.id] && <section className="task-guidance" aria-live="polite">
                      <div className="task-guidance-heading"><strong>Task coach</strong><span>{taskGuidance[task.id].mode}</span></div>
                      <p>{taskGuidance[task.id].overview}</p>
                      <h4>What to do</h4>
                      <ol>{taskGuidance[task.id].action_steps.map((step, stepIndex) => <li key={stepIndex}>{step}</li>)}</ol>
                      {taskGuidance[task.id].prepare_items.length > 0 && <><h4>Have these ready</h4><ul>{taskGuidance[task.id].prepare_items.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul></>}
                      {taskGuidance[task.id].questions_to_ask.length > 0 && <><h4>Questions to ask</h4><ul>{taskGuidance[task.id].questions_to_ask.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul></>}
                      {taskGuidance[task.id].cautions.length > 0 && <div className="task-guidance-caution"><strong>Keep in mind</strong><ul>{taskGuidance[task.id].cautions.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul></div>}
                      {taskGuidance[task.id].blocked_by.length > 0 && <p className="task-guidance-blocked">Prerequisites still open: {taskGuidance[task.id].blocked_by.join("; ")}.</p>}
                      <small>Guidance only. Verify current details with the relevant provider or official source. SettleIn has not contacted or booked anyone.</small>
                    </section>}
                  </div>
                </article>;
              })}
            </div>
            <div className="agent-trace">
              <div className="trace-heading"><span>✳</span><div><strong>How your AI planner worked</strong><p>A transparent summary of the agent workflow.</p></div></div>
              {plan.agent_trace.map((step) => <div className="trace-step" key={step.step}><b>✓</b><div><strong>{step.step.replaceAll("_", " ")}</strong><p>{step.detail}</p></div></div>)}
            </div>
            {plan.warnings.map((warning) => <div className="warning-box" key={warning}>{warning}</div>)}
          </section>
        )}
      </section>
      <footer className="footer"><a className="brand" href="#top"><span className="brand-symbol">s</span><span>settlein<span className="brand-accent">.ai</span></span></a><span>A thoughtful start to your next chapter.</span><span>Early product preview</span></footer>
    </main>
  );
}
