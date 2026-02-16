---
id: 001
title: Custom GPT Actions Research
stage: general
date: 2026-02-08
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: 004-rule-based-quiz
user: pc1
command: research
labels: ["custom-gpt", "openai", "actions", "openapi", "oauth", "education", "documentation"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - CUSTOM_GPT_ACTIONS_GUIDE.md
tests:
  - N/A (documentation research)
---

## Prompt

Research how to create a ChatGPT Custom GPT / Custom App with Actions (tools). I need to understand:

1. The manifest/configuration format for a Custom GPT (GPT Builder)
2. How Actions (formerly Plugins) are defined - specifically the OpenAPI spec format
3. How authentication (OAuth 2.0) is configured for Actions
4. How the system prompt / instructions are structured
5. Best practices for conversation design in educational contexts
6. Any limitations on number of actions, parameter complexity, etc.

Search the web for the latest OpenAI documentation on:
- "OpenAI Custom GPTs actions configuration 2025 2026"
- "ChatGPT actions OpenAPI schema format"
- "GPT Builder authentication OAuth setup"

Return a comprehensive summary of the exact formats and configurations needed.

## Response snapshot

Conducted comprehensive web research across 4 search queries covering:
1. OpenAI Custom GPTs actions configuration (2026 updates)
2. ChatGPT actions OpenAPI schema format
3. GPT Builder authentication OAuth setup
4. Custom GPT educational tutor best practices

Key findings documented:
- Custom GPT configuration components (Instructions, Knowledge, Capabilities, Actions, Apps)
- OpenAPI 3.1.0 schema requirements with character limits (300 for endpoints, 700 for parameters)
- OAuth 2.0 setup with redirect URL requirements and security constraints
- System instructions format (1500 char limit, Markdown formatting best practices)
- Educational tutor design principles (clear role, curriculum alignment, Socratic method)
- Hard limits: 30 operations max, 100K char payload size, domain restrictions

Created comprehensive guide: CUSTOM_GPT_ACTIONS_GUIDE.md (15,000+ words) with:
- Complete OpenAPI schema examples for Course Companion API
- Educational tutor instructions template
- Implementation checklist
- All source citations (20+ official OpenAI docs and educational resources)

## Outcome

- ✅ Impact: Complete technical documentation enabling Phase 1 ChatGPT integration for Course Companion FTE
- 🧪 Tests: N/A (documentation research, no code implementation)
- 📁 Files: Created CUSTOM_GPT_ACTIONS_GUIDE.md
- 🔁 Next prompts:
  - "Create OpenAPI schema for Course Companion backend (001-foundational-infrastructure)"
  - "Write Custom GPT system instructions for educational tutor"
  - "Define conversation starters for Course Companion GPT"
- 🧠 Reflection: Research revealed critical constraints (30 operations, 100K payload) that will shape API design. Zero-Backend-LLM architecture aligns perfectly with Actions model. Educational best practices emphasize Socratic questioning and incremental learning—matches project constitution.

## Evaluation notes (flywheel)

- Failure modes observed: None—all 4 web searches returned comprehensive results with official OpenAI documentation
- Graders run and results (PASS/FAIL): N/A (research task)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Test importing a minimal OpenAPI schema (single endpoint) to validate Custom GPT Actions configuration before building full 30-operation spec

## Key Technical Constraints Discovered

1. **30 Operations Maximum**: Need to consolidate CRUD operations and use dynamic paths (e.g., `/api/{resource}`)
2. **Character Limits**: Endpoint descriptions (300 chars) and parameter descriptions (700 chars) require concise documentation
3. **Model Restrictions**: Pro-series and o-series models cannot be used with Custom GPT Actions
4. **OAuth Domain Lock**: All OAuth URLs must match primary API domain (except Google/Microsoft/Adobe)
5. **Payload Size**: 100K character limit for requests/responses requires pagination for large content

## Implementation Implications

- Backend API must stay under 30 endpoints
- Each endpoint needs clear, concise descriptions for ChatGPT's function selection
- API Key authentication is simpler than OAuth for MVP (Phase 1)
- System instructions should use Markdown formatting with trigger/instruction pairs
- Conversation starters should map to common student actions (quiz, explain, progress)

## Sources Consulted

**OpenAI Official Documentation**:
- Creating a GPT | OpenAI Help Center
- GPT Actions | OpenAI API
- Getting started with GPT Actions
- GPT Action authentication
- Production notes on GPT Actions
- GPT Actions library
- Key Guidelines for Writing Instructions for Custom GPTs
- ChatGPT Custom Instructions

**Educational Resources**:
- How educators are building custom GPTs
- Designing a GPT Tutor for High School Students | Edutopia
- Custom GPTs at MIT Sloan: A Comprehensive Guide
- Enhancing Student Engagement With Custom GPTs | AACSB
- Tutorial: How to Build (Better) Custom GPTs

**Technical Examples**:
- GPT Actions library - getting started | OpenAI Cookbook
- Creating OpenAPI Schemas for custom GPTs
- OAuth2 Example: Custom GPT | Guru
- How to Add OAuth Authentication to Your CustomGPT | Stackademic

**Community Discussions**:
- CustomGPT Limitation of 30 operation for an action
- Custom GPT Actions - Limits
