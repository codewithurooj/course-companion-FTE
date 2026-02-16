# Research: Adaptive Learning Path

**Feature**: 008-adaptive-learning-path | **Date**: 2026-02-13

## Research Tasks & Findings

### R1: LLM Provider Selection for Path Generation

**Decision**: Anthropic Claude Sonnet (via `anthropic` Python SDK)

**Rationale**:
- Spec assumption (A4) specifies Claude Sonnet with known pricing
- Anthropic Python SDK provides typed, async-ready client
- Structured output via system prompts avoids parsing complexity
- Token counting available in API response for cost tracking

**Alternatives Considered**:
- **OpenAI GPT-4o-mini**: Lower cost but spec explicitly names Claude; would require justifying deviation
- **Local LLM (Ollama)**: Eliminates API cost but adds infrastructure complexity; not suitable for production at scale

### R2: LLM Response Structuring Strategy

**Decision**: JSON-mode structured output via system prompt with schema instructions

**Rationale**:
- Claude Sonnet supports reliable JSON output when instructed in system prompt
- Response schema can be validated with Pydantic before returning to user
- Avoids dependency on tool-use/function-calling for simple output structure
- Fallback: if JSON parsing fails, return graceful error (not partial result)

**Alternatives Considered**:
- **Tool Use / Function Calling**: More reliable structured output but adds complexity; overkill for single-response generation
- **Free-text + Regex Parsing**: Fragile; would require complex parsing logic

### R3: LearningProfile Aggregation Strategy

**Decision**: Compute on-demand from existing Phase 1 tables (quiz_attempts, progress)

**Rationale**:
- Quiz attempts already store score, submitted_answers, user_id, quiz_id
- Progress records store chapter completion status, started_at, completed_at, last_accessed
- On-demand computation avoids data staleness from materialized views
- Query complexity is manageable: aggregate by user_id with JOINs to chapters/quizzes

**Alternatives Considered**:
- **Materialized View**: Better read performance but adds refresh complexity and staleness risk
- **Persisted LearningProfile Table**: Would require trigger/sync logic to keep in sync with source tables

### R4: Cost Tracking Granularity

**Decision**: Per-request logging with monthly aggregation via query filters

**Rationale**:
- Each LLM invocation logged as a `UsageRecord` with input_tokens, output_tokens, cost
- Monthly totals computed by filtering `WHERE created_at >= billing_cycle_start`
- Avoids batch jobs or cron-based reset mechanisms
- Billing cycle start derived from user's subscription start date (Assumption 5)

**Alternatives Considered**:
- **Redis Counters**: Fast but adds infrastructure dependency; PostgreSQL is sufficient for expected scale
- **Monthly Rollup Table**: Adds write complexity; query-based aggregation is simpler

### R5: Cost Ceiling Enforcement Strategy

**Decision**: Check-before-execute with optimistic locking

**Rationale**:
- Before each LLM call, query current month's usage total
- Compare against ceiling; reject if exceeded
- After LLM response, log actual tokens/cost
- Optimistic approach: slight overshoot possible on last request if concurrent, but acceptable (ceiling is a soft limit)
- Warning at 80% threshold included in response payload

**Alternatives Considered**:
- **Pre-debit/Reserve**: Lock funds before LLM call; complex, adds latency, overkill for this scale
- **Post-check Only**: Risk of exceeding ceiling by full request cost; worse UX

### R6: Premium Route Isolation Pattern

**Decision**: Dedicated `src/api/premium/` sub-package with its own APIRouter, mounted at `/premium` prefix

**Rationale**:
- FastAPI supports nested routers with prefix — clean namespace isolation
- Phase 1 `router.py` adds single include line; no changes to existing routes
- Each premium feature gets its own route file within the premium package
- Middleware/dependencies can be premium-specific (tier checking)

**Alternatives Considered**:
- **Separate FastAPI App**: Over-engineered for 2-3 premium endpoints
- **Same Route Files with Guards**: Mixes Phase 1 and 2 code; violates FR-016

### R7: Subscription Expiry Handling

**Decision**: Rely on existing `User.subscription_tier` field; expiry check delegated to auth/billing infrastructure (Assumption 1)

**Rationale**:
- Spec assumes auth infrastructure handles subscription verification (Assumption 1)
- For Phase 2 MVP, tier check on User model is sufficient
- Future: billing service integration can update tier to FREE on expiry
- Edge case (FR-008): if tier is FREE but was recently Pro, treat as expired

**Alternatives Considered**:
- **Add `subscription_expires_at` to User model**: More accurate but requires billing integration not yet built
- **External billing API call per request**: Adds latency and dependency; defer to Phase 3

**Decision for MVP**: Add `subscription_expires_at` (nullable DateTime) to User model. If set and past, deny access with renewal prompt. If null, treat subscription as perpetual (for testing/dev).

### R8: LLM Prompt Design for Adaptive Path

**Decision**: Structured system prompt with user data in user message

**Prompt Structure**:
```
System: You are an educational tutor analyzing student performance.
Return JSON with: recommended_chapters, focus_areas, estimated_study_time_minutes, reasoning.

User: Student performance data:
- Quiz results: [structured quiz data]
- Chapter progress: [structured progress data]
- Course structure: [chapter list with dependencies]
Generate a personalized learning path.
```

**Rationale**:
- System prompt defines role and output schema (consistent across requests)
- User message contains variable student data (changes per request)
- JSON output schema specified in system prompt for reliable parsing
- Keep prompt concise to minimize token cost (~500-800 input tokens)
