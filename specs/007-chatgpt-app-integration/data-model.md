# Data Model: ChatGPT App Integration

**Feature**: 007-chatgpt-app-integration | **Date**: 2026-02-08

## Overview

This feature introduces NO new database entities. It creates static configuration artifacts (manifest, OpenAPI schema, system prompt, skills) and a lightweight API key authentication middleware. All data models are already defined in features 001-006.

## Entities

### App Manifest (Static Configuration)

Not a database entity—a YAML/JSON configuration file.

```yaml
name: "Course Companion"
description: "24/7 AI-powered educational tutor"
auth:
  type: api_key
  verification_token: <env_var>
actions:
  schema_url: "{BASE_URL}/openapi-chatgpt.json"
conversation_starters:
  - "What will I learn in this course?"
  - "Quiz me on what I've learned"
  - "How am I doing so far?"
  - "Explain [concept] to me"
```

### API Key (New - Lightweight)

**Storage**: Environment variable (`CHATGPT_API_KEY`)
**Validation**: Middleware compares `Authorization: Bearer <key>` against env var
**No database table needed** for Phase 1 (single shared key)

### OpenAPI Schema for ChatGPT (Static Configuration)

A filtered OpenAPI 3.1.0 schema exposing only the 8 endpoints ChatGPT needs, with descriptions optimized for LLM consumption (concise, action-oriented).

## Existing Models Referenced

| Model | Feature | Usage in This Feature |
|-------|---------|----------------------|
| User | 001 | `user_id` passed via `X-User-ID` header |
| Chapter | 002 | Content retrieval via `getChapterContent` |
| Quiz | 004 | Quiz retrieval and submission |
| Progress | 005 | Progress tracking display |
| Streak | 005 | Streak data for motivation |
| Course | 002 | Course listing for navigation |

## Schema Changes

**None.** No database migrations required for this feature.

## New Pydantic Schemas

### ChatGPT-Specific Error Response

```python
class ChatGPTErrorResponse(BaseModel):
    """Error response formatted for ChatGPT consumption."""
    error: str          # Human-readable error type
    message: str        # Actionable message ChatGPT can relay to user
    suggestion: str     # What the user should do next
```

This wraps existing `ErrorDetail` responses into ChatGPT-friendly format when served through the ChatGPT-specific OpenAPI schema.

## State Transitions

No new state machines. Existing transitions (Progress: not_started → in_progress → completed) remain unchanged.

## Validation Rules

| Field | Rule | Source |
|-------|------|--------|
| API Key | Must match `CHATGPT_API_KEY` env var | FR-002 |
| X-User-ID header | Valid UUID format | Existing validation |
| X-User-Tier header | One of: free, premium, pro, team | Existing validation |
