# Feature Specification: LLM-Graded Assessment

**Feature Branch**: `009-llm-graded-assessment`
**Created**: 2026-02-04
**Status**: Draft
**Phase**: Phase 2 (Hybrid Intelligence)
**Input**: User description: "Create the LLM-Graded Assessment feature for Course Companion FTE Phase 2"

## Overview

This feature enables premium users (Pro tier and above) to submit free-form written answers for LLM-based evaluation. Unlike Phase 1 rule-based grading which handles multiple-choice and exact-match answers, this feature evaluates reasoning, explanations, and code logic that require semantic understanding.

**Business Justification**: Rule-based grading cannot evaluate:
- Reasoning and logical arguments
- Code explanations and algorithm walkthroughs
- Essay-style concept explanations
- Creative problem-solving approaches

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit Free-Form Answer for LLM Grading (Priority: P1)

A Pro-tier student completes a question requiring a written explanation (e.g., "Explain how recursion works with an example"). They submit their free-form answer and receive detailed feedback including a score, strengths, areas for improvement, and a model answer.

**Why this priority**: This is the core value proposition - enabling assessment of reasoning that rule-based systems cannot evaluate. Without this, the feature has no purpose.

**Independent Test**: Can be fully tested by a Pro user submitting any free-form answer and receiving a structured response with score, feedback, strengths, areas_to_improve, and model_answer.

**Acceptance Scenarios**:

1. **Given** a Pro-tier authenticated user with remaining daily assessments, **When** they submit a valid free-form answer with question, rubric, and max_points, **Then** they receive an LLM-evaluated response containing score (0 to max_points), feedback, strengths, areas_to_improve, and model_answer within 30 seconds.

2. **Given** a Pro-tier user, **When** they submit an answer with incomplete request fields (missing question, answer, rubric, or max_points), **Then** they receive a 422 validation error with clear field-level messages.

3. **Given** a Pro-tier user, **When** they submit an answer successfully, **Then** the assessment is logged with timestamp, user_id, token_count, and estimated_cost.

---

### User Story 2 - Premium Access Gating (Priority: P1)

Only Pro-tier (and above) users can access the LLM assessment endpoint. Free and Premium tier users receive a clear upgrade prompt when attempting to use this feature.

**Why this priority**: Without proper gating, the cost model breaks and non-paying users consume expensive LLM resources. Equally critical to core functionality.

**Independent Test**: Can be tested by attempting to access POST /premium/assess with different tier users and verifying appropriate responses.

**Acceptance Scenarios**:

1. **Given** a Free-tier authenticated user, **When** they attempt to POST /premium/assess, **Then** they receive a 403 response with message indicating Pro tier required and upgrade instructions.

2. **Given** a Premium-tier authenticated user, **When** they attempt to POST /premium/assess, **Then** they receive a 403 response with message indicating Pro tier required.

3. **Given** a Pro-tier authenticated user, **When** they attempt to POST /premium/assess, **Then** the request proceeds to processing.

4. **Given** a Team-tier authenticated user, **When** they attempt to POST /premium/assess, **Then** the request proceeds to processing.

---

### User Story 3 - Rate Limiting (Priority: P2)

Pro users are limited to 10 LLM assessments per day to control costs. Users see their remaining assessment count and receive clear feedback when limit is reached.

**Why this priority**: Critical for cost control but secondary to core functionality. The feature works without this (just costs more).

**Independent Test**: Can be tested by having a Pro user submit 11 assessments in one day and verifying the 11th is rejected with appropriate message.

**Acceptance Scenarios**:

1. **Given** a Pro-tier user who has used 9 assessments today, **When** they submit assessment #10, **Then** it succeeds and response includes remaining_assessments: 0.

2. **Given** a Pro-tier user who has used 10 assessments today, **When** they attempt assessment #11, **Then** they receive a 429 response with message indicating daily limit reached and reset time.

3. **Given** a Pro-tier user at limit, **When** the calendar day changes (midnight UTC), **Then** their assessment count resets to 0.

4. **Given** a Team-tier user, **When** they check their limit, **Then** they have 20 assessments per day (Team tier benefit).

---

### User Story 4 - Graceful Fallback (Priority: P2)

If the LLM service fails (timeout, error, unavailable), the system attempts a simplified rule-based evaluation and clearly indicates the fallback was used.

**Why this priority**: Ensures feature availability even during LLM outages, but users primarily want LLM grading.

**Independent Test**: Can be tested by simulating LLM service failure and verifying fallback response is returned.

**Acceptance Scenarios**:

1. **Given** LLM service is unavailable, **When** a Pro user submits an assessment, **Then** they receive a fallback response with evaluation_method: "rule-based-fallback" and a notice that full LLM evaluation was unavailable.

2. **Given** LLM service times out (>30 seconds), **When** processing an assessment, **Then** the system returns fallback evaluation and logs the timeout incident.

3. **Given** fallback evaluation is used, **When** the assessment completes, **Then** no cost is logged for that assessment (no LLM tokens used).

---

### User Story 5 - Cost Tracking and Logging (Priority: P3)

All LLM assessments are logged with token usage and cost for monitoring and billing reconciliation.

**Why this priority**: Important for operations and cost management but not user-facing functionality.

**Independent Test**: Can be tested by submitting an assessment and verifying log entry contains required cost tracking fields.

**Acceptance Scenarios**:

1. **Given** a successful LLM assessment, **When** the response is returned, **Then** a log entry is created with: user_id, timestamp, question_hash, input_tokens, output_tokens, total_tokens, estimated_cost, model_used.

2. **Given** cost tracking is enabled, **When** querying assessment logs for a user, **Then** admins can see total assessments and cumulative cost for any time period.

---

### Edge Cases

- **Empty answer**: User submits blank or whitespace-only answer → Return 422 with "Answer cannot be empty"
- **Extremely long answer**: User submits answer exceeding 4000 characters → Return 422 with character limit message
- **Malformed rubric**: Rubric is empty or unparseable → Return 422 with rubric format guidance
- **Invalid max_points**: max_points is 0, negative, or >100 → Return 422 with valid range message
- **Concurrent requests**: Same user submits multiple assessments simultaneously → Process all but count each against daily limit
- **LLM returns malformed response**: Claude returns unparseable output → Log error, return fallback evaluation
- **Profanity/inappropriate content**: Student submits offensive answer → LLM evaluates academically (no filtering, educational context)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST expose POST /premium/assess endpoint under the premium router namespace
- **FR-002**: System MUST validate request contains: question (string, 1-2000 chars), student_answer (string, 1-4000 chars), rubric (string, 1-2000 chars), max_points (integer, 1-100)
- **FR-003**: System MUST verify user subscription tier is Pro or Team before processing assessment
- **FR-004**: System MUST enforce rate limit of 10 assessments per calendar day (UTC) for Pro-tier users
- **FR-005**: System MUST enforce rate limit of 20 assessments per calendar day (UTC) for Team-tier users
- **FR-006**: System MUST call Claude Sonnet API to evaluate the student answer against the rubric
- **FR-007**: System MUST return response containing: score (integer 0 to max_points), feedback (string), strengths (array of strings), areas_to_improve (array of strings), model_answer (string)
- **FR-008**: System MUST include remaining_assessments count in successful responses
- **FR-009**: System MUST log every assessment attempt with: user_id, timestamp, input_tokens, output_tokens, estimated_cost, evaluation_method
- **FR-010**: System MUST implement 30-second timeout for LLM calls with fallback to simplified evaluation
- **FR-011**: System MUST NOT affect existing Phase 1 rule-based quiz grading (complete isolation)
- **FR-012**: System MUST return 403 for unauthorized tiers, 429 for rate limit exceeded, 422 for validation errors
- **FR-013**: System MUST estimate cost at ~$0.014 per assessment (~1500 tokens at Claude Sonnet rates)

### Key Entities

- **Assessment Request**: Contains question, student_answer, rubric, max_points submitted by user
- **Assessment Result**: Contains score, feedback, strengths, areas_to_improve, model_answer, remaining_assessments, evaluation_method
- **Assessment Log**: Contains user_id, timestamp, question_hash, token_counts, estimated_cost, model_used, evaluation_method
- **User Rate Limit**: Tracks assessments_used_today, tier_limit, last_reset_date per user

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Pro-tier users can submit free-form answers and receive LLM evaluation within 30 seconds (95th percentile)
- **SC-002**: 100% of non-Pro/Team tier users receive appropriate access denied response
- **SC-003**: Rate limiting correctly blocks users after their daily limit (10 for Pro, 20 for Team) with zero bypass incidents
- **SC-004**: Cost tracking captures 100% of LLM assessments with token count accuracy within 5%
- **SC-005**: Fallback mechanism activates within 35 seconds of LLM failure and returns valid response
- **SC-006**: Feature operates with complete isolation - zero impact on Phase 1 rule-based quiz endpoints during deployment and operation
- **SC-007**: Average estimated cost per assessment remains at or below $0.02 (budget buffer above $0.014 estimate)

## Assumptions

- Claude Sonnet API remains available with consistent pricing (~$3/1M input tokens, ~$15/1M output tokens)
- User authentication and tier verification are handled by existing auth middleware
- UTC timezone is used for daily rate limit resets
- Assessment logs are stored in the primary database alongside other application data
- Team tier has 2x the daily assessment limit of Pro tier (20 vs 10)
- Question hash is used in logs for analytics without storing full question text
- Character limits (4000 for answers, 2000 for questions/rubrics) accommodate typical educational responses while controlling token costs

## Constraints

- This feature is Phase 2 only - backend WILL make LLM API calls (exception to Phase 1 zero-backend-LLM rule)
- Must be behind /premium/* router to maintain clear separation
- Cost must be tracked per assessment for billing reconciliation
- Cannot modify or interfere with POST /quizzes/{id}/submit (Phase 1 rule-based grading)

## Dependencies

- User authentication system (existing)
- User tier/subscription system (existing - from 008-adaptive-learning-path or prior)
- Anthropic/Claude API access (new dependency for this feature)
- Assessment logging table (new - to be created)
- Rate limiting storage (new - could use existing cache or database)

## Out of Scope

- Batch assessment of multiple answers in single request
- Historical assessment review/dashboard for students
- Admin dashboard for assessment analytics (separate feature)
- Assessment caching/deduplication (same question+answer combo)
- Async/webhook-based assessment for very long processing
- Multi-language rubric/answer support
- Custom model selection (always uses Claude Sonnet)
