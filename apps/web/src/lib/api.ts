export type ServiceCategory =
  | "society_move_in" | "internet" | "home_cleaning" | "utilities"
  | "furniture_appliances" | "local_essentials" | "documents";

export type RelocationIntake = {
  origin_city?: string;
  destination_city: string;
  destination_locality: string;
  move_date: string;
  accommodation_status: "secured" | "searching" | "temporary" | "other" | "unknown";
  household_type: "individual" | "couple" | "family" | "shared" | "other" | "unknown";
  employer_support: "none" | "partial" | "full" | "unknown";
  service_needs: ServiceCategory[];
  request_text?: string;
};

export type PlannedTask = {
  id: string;
  key: string;
  category: ServiceCategory;
  title: string;
  description: string;
  priority: "low" | "normal" | "high" | "urgent";
  requirement_level: "required" | "recommended" | "optional";
  due_date: string;
  offset_from_move_days: number;
  estimated_duration_minutes: number;
  dependencies: string[];
  rationale: string;
  origin: string;
  status: "not_started" | "in_progress" | "waiting_provider" | "blocked" | "completed" | "skipped";
};

export type PlanPreview = {
  relocation_id: string;
  plan_version: number;
  plan_title: string;
  summary: string;
  destination: string;
  move_date: string;
  planning_start_date: string;
  planning_end_date: string;
  tasks: PlannedTask[];
  agent_trace: { step: string; status: string; detail: string }[];
  llm_enhanced: boolean;
  warnings: string[];
};

export type RelocationListItem = {
  relocation_id: string;
  plan_title: string;
  destination: string;
  move_date: string;
  status: "not_started" | "in_progress" | "completed";
  plan_version: number;
  created_at: string;
};

export type RelocationListResponse = { items: RelocationListItem[] };
export type ReplanRequest = { move_date: string; expected_plan_version: number };
export type ReplanPreview = {
  relocation_id: string;
  current_plan_version: number;
  old_move_date: string;
  new_move_date: string;
  proposed_plan: PlanPreview;
  changes: {
    preserved_progress: string[];
    completed_tasks_retained: string[];
    new_tasks: string[];
    removed_tasks: string[];
    rescheduled_tasks: { task_key: string; old_due_date: string; new_due_date: string }[];
  };
  requires_confirmation: boolean;
};
export type TaskGuidanceResponse = {
  relocation_id: string;
  task_id: string;
  task_title: string;
  blocked_by: string[];
  overview: string;
  action_steps: string[];
  prepare_items: string[];
  questions_to_ask: string[];
  cautions: string[];
  mode: string;
};

export type NextActionResponse = {
  recommended_task: PlannedTask | null;
  explanation: string;
  blocked_tasks: { task_key: string; title: string; blocked_by: string[] }[];
  agent_trace: { step: string; status: string; detail: string }[];
};


const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8001";

async function parseError(response: Response): Promise<Error> {
  const payload = await response.json().catch(() => null) as { detail?: string } | null;
  return new Error(payload?.detail ?? `Request failed (${response.status}).`);
}

export async function createRelocation(relocation: RelocationIntake): Promise<PlanPreview> {
  const response = await fetch(`${API_BASE}/api/v1/relocations`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(relocation),
  });
  if (!response.ok) throw await parseError(response);
  return await response.json() as PlanPreview;
}

export async function listRelocations(): Promise<RelocationListItem[]> {
  const response = await fetch(`${API_BASE}/api/v1/relocations`);
  if (!response.ok) throw await parseError(response);
  const payload = await response.json() as RelocationListResponse;
  return payload.items;
}

export async function getRelocation(id: string): Promise<PlanPreview> {
  const response = await fetch(`${API_BASE}/api/v1/relocations/${id}`);
  if (!response.ok) throw await parseError(response);
  return await response.json() as PlanPreview;
}

export async function updateTaskStatus(
  id: string,
  status: PlannedTask["status"],
): Promise<PlannedTask> {
  const response = await fetch(`${API_BASE}/api/v1/tasks/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  if (!response.ok) throw await parseError(response);
  return await response.json() as PlannedTask;
}

export async function getNextAction(relocationId: string): Promise<NextActionResponse> {
  const response = await fetch(`${API_BASE}/api/v1/relocations/${relocationId}/next-action`);
  if (!response.ok) throw await parseError(response);
  return await response.json() as NextActionResponse;
}

export async function getTaskGuidance(
  relocationId: string,
  taskId: string,
): Promise<TaskGuidanceResponse> {
  const response = await fetch(
    `${API_BASE}/api/v1/relocations/${relocationId}/tasks/${taskId}/guidance`,
  );
  if (!response.ok) throw await parseError(response);
  return await response.json() as TaskGuidanceResponse;
}

export async function previewReplan(id: string, request: ReplanRequest): Promise<ReplanPreview> {
  const response = await fetch(`${API_BASE}/api/v1/relocations/${id}/replan/preview`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request),
  });
  if (!response.ok) throw await parseError(response);
  return await response.json() as ReplanPreview;
}

export async function applyReplan(id: string, request: ReplanRequest): Promise<{ plan: PlanPreview; message: string }> {
  const response = await fetch(`${API_BASE}/api/v1/relocations/${id}/replan/apply`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request),
  });
  if (!response.ok) throw await parseError(response);
  return await response.json() as { plan: PlanPreview; message: string };
}
