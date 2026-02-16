# Research: LLM-Graded Assessment

**Feature**: 009-llm-graded-assessment | **Date**: 2026-02-13

## Research Tasks & Findings

### R1: LLM Provider & Model for Assessment Grading

**Decision**: Anthropic Claude Sonnet via `anthropic` Python SDK (reuse `llm_service.py` from 008)

**Rationale**:
- Spec FR-006 explicitly requires Claude Sonnet API
- 008-adaptive-learning-path already defines `llm_service.py` as a shared LLM abstraction
- Anthropic SDK provides async client, token counting in response, and structured output
- Claude Sonnet excels at rubric-based evaluation — educational assessment is a well-documented use case

**Alternatives Considered**:
- **OpenAI GPT-4o**: Capable but spec explicitly names Claude; deviation not justified
- **Local LLM**: Cannot match quality of rubric-based semantic evaluation; latency unacceptable

### R2: Assessment Prompt Design

**Decision**: System prompt defines grading role + JSON output schema; user message contains question, rubric, student answer, and max_points

**Prompt Structure**:
```
System: You are an educational assessment grader. Evaluate the student's answer
against the rubric. Return JSON with: score (integer 0-{max_points}),
feedback (constructive paragraph), strengths (array of strings),
areas_to_improve (array of strings), model_answer (ideal answer string).
Be encouraging but honest. Grade based on rubric criteria, not style.

User:
Question: {question}
Rubric: {rubric}
Max Points: {max_points}
Student Answer: {student_answer}
```

**Rationale**:
- System prompt sets consistent grading behavior across all assessments
- Rubric in user message allows per-question customization
- JSON schema in system prompt ensures parseable structured output
- Estimated ~800 input tokens + ~700 output tokens = ~1500 total ≈ $0.014/request

**Alternatives Considered**:
- **Tool Use / Function Calling**: More reliable JSON but adds unnecessary complexity for single-output evaluation
- **Free-text + parsing**: Fragile; rubric evaluation benefits from structured output

### R3: Rate Limiting Strategy

**Decision**: Database-backed daily counter using `assessment_logs` table with UTC date filtering

**Rationale**:
- Query `COUNT(*) FROM assessment_logs WHERE user_id = ? AND DATE(created_at AT TIME ZONE 'UTC') = CURRENT_DATE` gives daily usage
- No separate rate limit table needed — assessment logs serve dual purpose (cost tracking + rate limiting)
- UTC midnight reset is simple and predictable (spec assumption)
- Pro tier: 10/day, Team tier: 20/day — configurable via constants (not DB config for MVP)

**Alternatives Considered**:
- **Redis counters with TTL**: Faster reads but adds infrastructure dependency; PostgreSQL is sufficient for expected scale (<500 Pro users)
- **Separate rate_limits table**: Adds write complexity; query on assessment_logs is simpler and avoids sync issues
- **In-memory counter**: Lost on restart; unacceptable

### R4: Fallback Strategy on LLM Failure

**Decision**: Simplified rule-based keyword evaluation with clear "fallback" indicator

**Fallback Logic**:
1. Set 30-second timeout on LLM call (FR-010)
2. On timeout/error: generate simplified evaluation:
   - Score: proportional to answer length vs expected length (heuristic)
   - Feedback: "This assessment was evaluated using a simplified method due to temporary LLM unavailability. For a detailed evaluation, please resubmit."
   - Strengths: ["Answer was submitted"] (minimal)
   - Areas to improve: ["Resubmit for detailed LLM feedback"]
   - Model answer: "Please resubmit for a model answer."
   - evaluation_method: "rule-based-fallback"
3. No cost logged for fallback (no tokens consumed)

**Rationale**:
- Users get immediate feedback instead of error
- evaluation_method field clearly indicates fallback was used
- No cost tracking for failed LLM calls preserves billing accuracy

**Alternatives Considered**:
- **Queue for retry**: Adds async complexity; users want immediate feedback
- **Return error**: Poor UX; users would have to manually retry

### R5: Cost Estimation & Token Budget

**Decision**: Track actual tokens from API response; estimate cost using published rates

**Cost Model**:
| Component | Tokens | Rate | Cost |
|-----------|--------|------|------|
| Input (question + rubric + answer + system) | ~800 | $3/1M | $0.0024 |
| Output (score + feedback + strengths + model_answer) | ~700 | $15/1M | $0.0105 |
| **Total per assessment** | **~1500** | | **~$0.013** |

**Budget at scale**:
- 500 Pro users × 5 assessments/day × 30 days = 75,000 assessments/month
- 75,000 × $0.013 = $975/month (worst case)
- Realistic (2 assessments/day avg): $390/month

**Rationale**:
- Per-assessment cost ($0.013) is well under SC-007 budget ($0.02)
- Daily rate limits (10 Pro, 20 Team) cap per-user cost at ~$0.13/day Pro, $0.26/day Team
- Token counts from API response give exact tracking (within 5% accuracy per SC-004)

### R6: Assessment Log Schema Design

**Decision**: Single `assessment_logs` table serving cost tracking, rate limiting, and audit purposes

**Rationale**:
- One table for three purposes (rate limiting, cost tracking, audit) avoids data duplication
- Question hash (SHA-256) stored instead of full question text for analytics without PII concerns
- evaluation_method field distinguishes LLM vs fallback for accurate cost reporting
- Aligns with 008's `usage_records` pattern but assessment-specific

**Alternatives Considered**:
- **Reuse 008's usage_records table**: Possible but assessment logs have assessment-specific fields (question_hash, evaluation_method, score) that don't fit usage_records cleanly. Separate table is cleaner.
- **Two tables (logs + rate_limits)**: Over-engineered; single table with date queries handles both

### R7: Premium Route Reuse from 008

**Decision**: Add `assess.py` endpoint to existing `src/api/premium/` package created by 008

**Rationale**:
- 008 establishes the premium router namespace pattern
- Adding `assess.py` alongside `adaptive_path.py` is the intended expansion pattern
- Shared tier-checking dependency can be reused
- Premium router prefix (`/premium`) already configured in main router

**Alternatives Considered**:
- **Separate premium-assess router**: Fragments the premium namespace unnecessarily
- **Add to Phase 1 quiz router**: Violates Phase 1/2 isolation principle

### R8: Response Parsing & Validation

**Decision**: Parse LLM JSON response with Pydantic; fallback on parse failure

**Strategy**:
1. LLM returns JSON string
2. Parse with `AssessmentResult` Pydantic model
3. Validate score is within [0, max_points] range
4. If parsing fails: log error, return fallback evaluation
5. Clamp score to valid range if LLM exceeds bounds

**Rationale**:
- Pydantic validation catches malformed LLM output
- Clamping handles edge case where LLM returns score > max_points
- Fallback ensures user always gets a response
