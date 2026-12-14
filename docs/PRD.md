# Product Requirements Document — SettleIn AI

**Version:** 0.1  
**Date:** 13 December 2026  
**Status:** MVP baseline for validation and implementation

## 1. Product summary

SettleIn AI is a responsive web application that helps working professionals organize the practical work of settling into a new Indian city. A user provides their move date, destination, accommodation status, and needs. An agentic workflow builds a personalized, dependency-aware plan; discovers relevant local service providers; prepares contact messages and calendar-ready actions; tracks what the user has completed; and replans when details change.

### Positioning

A self-service relocation project manager powered by AI—not a property marketplace, moving company, generic chatbot, or full-service concierge.

### Product promise

**Get the first 14 days in your new city organized.** The planning horizon begins 14 days before the move date and continues through 14 days after arrival (a configurable window, not a hard-coded period).

## 2. Problem statement

Professionals relocating for work often arrange accommodation and transport separately, then coordinate remaining tasks across multiple providers and channels: internet, cleaning, furniture/appliance setup, society move-in requirements, local essentials, appointments, documents and follow-ups. Information is fragmented, dependencies are easy to miss, and users repeatedly research providers and chase confirmations.

The product hypothesis is that a meaningful subset of independent movers will pay for a trustworthy coordination layer that reduces this planning and follow-up burden. This is not yet validated. Existing relocation companies, rental platforms and service marketplaces already cover parts of the journey; SettleIn must prove the value of cross-provider, user-controlled orchestration.

## 3. Target users

### Primary persona: independently relocating professional

- Moving to another Indian city for a new job or transfer.
- Has booked or is arranging accommodation.
- Does not receive comprehensive relocation support from their employer.
- Uses a smartphone and web services comfortably.
- Wants a reliable plan and relevant provider options, but wants control over bookings and payments.

### Secondary personas (not MVP focus)

- University students and their families.
- Families relocating for work.
- International arrivals settling in India.
- HR teams arranging employee relocation.

## 4. Jobs to be done

1. When I know my move date and destination, help me understand what must be arranged and when.
2. When I need a local service, show relevant providers with current source-backed details so I can compare them.
3. When tasks depend on one another, schedule them in a sensible order and flag conflicts.
4. When a provider is unavailable or my plan changes, update the plan without making me start over.
5. When I contact a provider or complete a task, keep my relocation status accurate.

## 5. MVP goals and non-goals

### Goals

- Onboard a user and create a relocation project.
- Generate a structured, editable relocation plan from a natural-language request and profile.
- Include task categories, priority, due windows, dependencies, rationale and required user inputs.
- Discover real local provider options for supported categories in the pilot city.
- Show provenance, freshness and attribution for external information.
- Create user-approved contact drafts and calendar exports; no unsupported claim that a booking was made.
- Track task states and produce a revised plan when the user reports a change.
- Provide a transparent agent activity trace: what it checked, which tools it used, what it decided and what needs approval.

### Non-goals for MVP

- Property listings, rent negotiation, or a landlord/tenant marketplace.
- Operating a packers-and-movers marketplace.
- Autonomous payments, purchases, or binding bookings.
- Submitting government forms or legal/immigration advice.
- Voice calling providers or autonomously negotiating with them.
- Storing sensitive identity documents such as Aadhaar, PAN, passport or employment contracts by default.
- Covering all Indian cities on day one.
- A general-purpose personal assistant unrelated to relocation.

## 6. MVP scope

### 6.1 Onboarding and relocation profile

Capture:
- Origin city (optional at first; useful for context).
- Destination city and locality/neighborhood.
- Move-in/arrival date and preferred planning window.
- Accommodation status: secured / searching / temporary / other.
- Household type: individual / couple / family / shared.
- Employer relocation support: none / partial / full / unknown.
- Optional budget bands and service preferences.
- Service needs selected by the user.

Do not infer sensitive characteristics. Allow skip/unknown for optional fields.

### 6.2 AI relocation planner

The agent should:
- Convert natural-language requests into a validated relocation context.
- Ask targeted questions only when missing details affect the plan.
- Select applicable tasks from a versioned, human-reviewed task-template catalogue.
- Generate task descriptions, suggested time windows, priority, dependency edges and rationale.
- Mark uncertainty and distinguish required, recommended and optional tasks.
- Validate that task dates are feasible relative to the move date.
- Let users edit, remove, add or defer tasks.

LLM-generated tasks must be constrained by structured schemas and deterministic validation. Templates and official sources, not model memory, should ground local process guidance.

### 6.3 Provider discovery

Initial candidate service categories:
- Home cleaning.
- Broadband/internet installation.
- Furniture/appliance rental or purchase discovery.
- Appliance installation/repair (where relevant).
- Local packers/movers only if the user asks for it.
- Other local essentials as an explicitly extensible category.

Discovery should return options with source, retrieval time, relevant fields and a clear link to the provider. Search and ranking may use distance, service fit, availability signals, user preferences and price information only when supplied by a trustworthy source. Do not invent prices, opening hours, ratings or appointment availability.

For Google Places content, follow the current Google Maps Platform terms and attribution requirements. Store Place IDs where permitted; do not copy business names, addresses, reviews or other restricted content into our own persistent provider directory. Fetch current data when needed and use field masks.

### 6.4 Task coordination and execution

MVP-supported actions:
- Generate a provider-specific contact message for the user to review/copy.
- Open a provider's official contact or booking page when a verified URL is available.
- Generate an `.ics` calendar file or provide a calendar-export action for a user-approved time slot.
- Create reminders inside SettleIn.
- Record the user's report of an appointment, response or completed task.

Not supported in MVP: send messages without user action, create external bookings, cancel bookings, or make payments.

### 6.5 Progress and replanning

Users can mark tasks as not started, in progress, waiting for provider, completed, skipped or blocked. A change event (e.g., provider unavailable, appointment postponed, move date changed) triggers a graph run that evaluates affected dependencies and proposes a revised plan. The agent must preserve completed work unless the user explicitly reopens it.

## 7. Core user journeys

### Journey A: Create relocation project
1. User signs up and starts a relocation.
2. Enters destination, move date, accommodation status and needs.
3. Agent validates information and asks clarifying questions if required.
4. User reviews a draft plan and edits it.
5. User confirms the plan; tasks are saved.

### Journey B: Discover a provider
1. User opens a task such as broadband setup.
2. Agent calls the local discovery tool with the destination area and task context.
3. User sees sourced candidates, freshness timestamp and applicable attribution.
4. User shortlists a candidate.
5. SettleIn stores the permitted place identifier and user notes; live details are fetched on demand.

### Journey C: Replan after a disruption
1. User reports that a provider cannot visit until a later date.
2. Agent inspects affected tasks and dependencies.
3. Agent proposes a revised schedule and alternatives.
4. User approves the change.
5. Tasks and reminders are updated and an audit event is written.

## 8. UX principles

- Premium, minimal, calm, trustworthy; avoid a cluttered chatbot-first interface.
- The dashboard is the primary workspace; chat is an input and explanation surface, not the entire product.
- Every AI-generated task shows why it exists and whether it is required, recommended or optional.
- Provider details show their source and when they were retrieved.
- The user can always edit the plan and see pending approvals.
- No fake progress indicators or fabricated booking confirmations.
- Mobile-first responsive layout with accessible keyboard navigation and readable contrast.

## 9. Requirements and acceptance criteria

### P0 — required for MVP

**REL-001: Create relocation**
- Given a signed-in user, when valid destination and move date are submitted, a relocation project is created.
- The project stores a city reference and locality text separately; city is selected from configuration, not hard-coded in application logic.

**REL-002: Generate plan**
- Given a complete profile, the agent returns schema-valid tasks with title, category, priority, status, suggested date/window, rationale, source/template provenance and dependencies.
- All dependencies reference tasks in the same relocation project.
- Tasks outside the configured planning window are flagged, not silently scheduled.

**REL-003: Review and edit plan**
- User can accept, edit, remove or add tasks before activating the plan.
- No external side effect occurs during plan generation.

**REL-004: Discover providers**
- A provider search returns real results from a configured source or an explicit empty state.
- Each result has source metadata and retrieval time.
- The system never invents a provider, rating, price, opening time, phone number or availability.

**REL-005: Human approval**
- Any external action with side effects requires an explicit, unexpired approval record tied to the exact action payload.
- Approval is project/user scoped and idempotent.

**REL-006: Progress tracking**
- Task status changes are persisted and audited.
- Only user confirmation or a trusted integration event can mark a task complete.

**REL-007: Replanning**
- A changed move date or blocked task triggers impact analysis.
- Completed tasks remain completed unless explicitly reopened.
- User sees the proposed changes before they are applied when those changes materially alter the plan.

**REL-008: Agent transparency**
- User can inspect plan summary, tool activity, sources used, assumptions and pending approvals.
- Sensitive prompts, secrets and full personal documents are not displayed in traces.

### P1 — after first pilot

- Calendar OAuth integration.
- Email connection for reading relocation-related messages with explicit scopes and consent.
- Partner/affiliate provider integrations.
- Multi-city launch configuration and regional task-template packs.
- Paid checkout and subscription/one-time product packaging.

## 10. Success metrics

### Activation and value
- Onboarding completion rate.
- Percentage of generated plans accepted with minor edits.
- Median time from onboarding to approved plan.
- Number of tasks completed or user-confirmed per relocation.
- Percentage of users returning during their relocation window.

### Quality and safety
- Task-plan completeness on a human-reviewed test set.
- Provider factuality: every displayed provider attribute traceable to a source.
- Zero unauthorized external side effects.
- Replanning correctness for blocked/dependent tasks.
- Rate of user edits to AI-generated tasks and dates.

### Commercial validation
- Paid-pilot conversion, refund rate and effective support time per relocation.
- Willingness to pay for a one-time plan vs assisted add-on.
- Referral intent and provider click/contact conversion.

Initial pilot thresholds (hypotheses, not industry benchmarks): interview 15–20 recent/planned movers; recruit 6 pilot users; obtain at least 3 paid commitments; have at least 70% of pilot users complete one or more coordinated tasks. Reassess thresholds after user research.

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Competitors already offer broad relocation help | Focus on self-service, cross-provider coordination and measurable time saved; validate before scaling |
| Provider data stale or inaccurate | Live retrieval, source labels, retrieval time, no fabricated availability, user confirmation |
| City-specific rules vary | Configurable, versioned city packs; cite official sources; avoid legal claims |
| AI creates irrelevant tasks | Curated templates, structured outputs, deterministic validators, user editing |
| Agent takes unintended actions | Read-only tools by default, explicit approval for side effects, idempotency and audit logs |
| API cost increases | Field masks, request limits, caching only where permitted, quotas and cost monitoring |
| Sensitive personal data exposure | Data minimization, encryption, access controls, short retention, no identity-document storage in MVP |
| Low repeat usage | One-time pricing hypothesis and referral/partner model; do not force an inappropriate monthly subscription |

## 12. Assumptions to validate

- Independent professionals experience enough coordination friction to seek a dedicated product.
- A user will trust an AI-created relocation plan if tasks are explainable and editable.
- Local service discovery and planning are valuable even without direct provider booking.
- One-time pricing is more natural than recurring subscription for many movers.
- The pilot city has sufficient provider data quality and coverage.

## 13. Release definition

MVP is launch-ready only when a new user can create a relocation, generate and edit a grounded plan, discover local providers, shortlist one, prepare a contact action, track tasks, trigger a replan, and inspect an audit trail in a deployed environment. Tests must cover provider API failures, missing information, stale/empty results, conflicting dates, prompt injection in retrieved content and approval replay attempts.
