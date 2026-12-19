export type ServiceCategory =
  | "society_move_in"
  | "internet"
  | "home_cleaning"
  | "utilities"
  | "furniture_appliances"
  | "local_essentials"
  | "documents";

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
};

export type PlanPreview = {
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

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function generatePlan(relocation: RelocationIntake): Promise<PlanPreview> {
  const response = await fetch(`${API_BASE}/api/v1/agent/plan-preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ relocation }),
  });

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? `Plan generation failed (${response.status}).`);
  }
  return (await response.json()) as PlanPreview;
}
