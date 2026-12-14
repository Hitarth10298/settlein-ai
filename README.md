# SettleIn AI — Product & Engineering Blueprint

**Version:** 0.1 (planning baseline)  
**Date:** 13 December 2026  
**Status:** Product foundation approved; pilot city and commercial assumptions still require validation.

SettleIn AI is a responsive, self-service relocation platform for professionals moving to a new Indian city without comprehensive employer-provided relocation support. It uses an agentic workflow to turn a relocation profile into a grounded, dependency-aware setup plan, discover local providers, prepare user-approved next steps, track progress, and replan when circumstances change.

## Decisions locked

- Product: SettleIn AI
- Platform: Responsive web application
- Initial audience: Professionals relocating for work
- Geographic model: One destination city for the pilot; city configurable, not hard-coded
- Brand: Modern, premium, minimal, trustworthy
- Business model hypothesis: Free/basic experience plus a one-time paid relocation plan or assisted premium tier; willingness to pay is unvalidated

## Important open decisions

1. Select the actual pilot destination city. Bengaluru is used only as an illustrative example in product scenarios; it is **not** locked.
2. Validate that independent professional movers experience a sufficiently painful coordination problem and will pay for software-led help.
3. Confirm provider-data sources, API budgets, and Google Maps Platform terms before production launch.
4. Confirm final identity/auth provider, LLM provider/model, hosting plan, and exact dependency versions during implementation.

## Documents

- [Product Requirements Document](docs/PRD.md)
- [Agentic AI Architecture & MCP Strategy](docs/AGENT_ARCHITECTURE.md)
- [Data Model](docs/DATA_MODEL.md)
- [API Specification](docs/API_SPEC.md)
- [Implementation & Release Plan](docs/IMPLEMENTATION_PLAN.md)
- [OpenAPI starter](api/openapi.yaml)
- [Initial PostgreSQL schema](db/schema.sql)

## MCP decision

MCP is not required for SettleIn to be agentic. The MVP starts with typed tools called from LangGraph. We add MCP only if a second independent MCP client, an interoperability requirement, or a separately operated tool gateway justifies the extra service and security boundary.

## Core product promise

**Get the first 14 days in your new city organized.** SettleIn AI creates a personalized plan covering pre-arrival setup and the first two weeks after move-in. It finds relevant local services, prepares next steps, tracks user-confirmed progress, and replans when delays or changes occur.

## What the MVP does not claim

The MVP does not autonomously book every provider, guarantee provider availability, submit government applications, make payments, or claim a task is complete without evidence or user confirmation. It does not store Google Places business content as its own directory. It stores permitted identifiers such as Place IDs and fetches current content when needed, subject to the applicable Google Maps Platform terms.
