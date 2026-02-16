# Feature Specification: Rule-Based Quiz System

**Feature Branch**: `004-rule-based-quiz`
**Created**: 2026-02-04
**Status**: Draft
**Input**: User description: "Create the Rule-Based Quiz System for Course Companion FTE including Quiz model, question types, grading endpoints, and progress tracking - NO LLM grading"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Student Takes a Chapter Quiz (Priority: P1)

A student completes reading a chapter and wants to test their understanding by taking the associated quiz. They retrieve the quiz, answer the questions, and submit for immediate grading with detailed feedback.

**Why this priority**: Core functionality - without quiz-taking capability, the entire feature has no value. This delivers the primary educational value of testing comprehension.

**Independent Test**: Can be fully tested by fetching a quiz for a chapter, submitting answers, and verifying graded results are returned with score, pass/fail status, and per-question feedback.

**Acceptance Scenarios**:

1. **Given** a chapter with an associated quiz exists, **When** a student requests the quiz for that chapter, **Then** the system returns the quiz with all questions, options, and metadata (excluding correct answers).

2. **Given** a student has a quiz loaded, **When** they submit their answers, **Then** the system returns a graded result including: total score, pass/fail status, feedback for each question, and the correct answers.

3. **Given** a student submits answers with some incorrect responses, **When** the system grades the submission, **Then** each question's feedback indicates whether the answer was correct and provides the explanation for the correct answer.

---

### User Story 2 - Quiz Attempt Tracking (Priority: P2)

A student's quiz attempts are recorded in the database so they can track their learning progress over time and the system can identify knowledge gaps.

**Why this priority**: Essential for progress tracking but depends on P1 (quiz submission) working first. Enables the broader learning analytics features.

**Independent Test**: Can be tested by submitting a quiz and verifying the attempt is persisted with timestamp, score, and answers.

**Acceptance Scenarios**:

1. **Given** a student submits a quiz, **When** grading completes, **Then** a quiz attempt record is stored with: user ID, quiz ID, submitted answers, score, pass/fail status, and timestamp.

2. **Given** a student has taken a quiz multiple times, **When** their attempts are queried, **Then** all historical attempts are available with their respective scores and timestamps.

---

### User Story 3 - Multiple Question Types Support (Priority: P3)

Quizzes support multiple choice, true/false, and fill-in-the-blank question types, each with appropriate input handling and grading logic.

**Why this priority**: Enriches the quiz experience but the system works with just one question type. Adds variety to assessments.

**Independent Test**: Can be tested by creating quizzes with each question type and verifying correct grading for each.

**Acceptance Scenarios**:

1. **Given** a quiz contains multiple choice questions, **When** answers are submitted, **Then** the system grades by exact match against the correct option identifier.

2. **Given** a quiz contains true/false questions, **When** answers are submitted, **Then** the system grades by exact match against the boolean correct answer.

3. **Given** a quiz contains fill-in-the-blank questions, **When** answers are submitted, **Then** the system grades by case-insensitive exact match against the correct answer text.

---

### Edge Cases

- What happens when a student requests a quiz for a chapter that has no quiz? → Return 404 with clear message.
- What happens when a student submits answers for questions not in the quiz? → Ignore extra answers, grade only valid question IDs.
- What happens when a student submits incomplete answers (missing some questions)? → Grade submitted answers, mark missing as incorrect.
- What happens when the same student submits the same quiz multiple times? → Allow unlimited retakes, store each attempt separately.
- What happens when quiz submission contains invalid question IDs? → Return 400 with validation error listing invalid IDs.
- How does fill-in-the-blank handle whitespace/punctuation? → Trim whitespace, exact match on trimmed text (case-insensitive).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a Quiz entity with: id, chapter_id, questions (JSON array), and passing_score (integer percentage 0-100).

- **FR-002**: System MUST support three question types: `multiple_choice`, `true_false`, and `fill_in_blank`.

- **FR-003**: Each question MUST have: prompt (string), options (array for multiple_choice, null for fill_in_blank), correct_answer (string), and explanation (string).

- **FR-004**: System MUST expose `GET /chapters/{chapter_id}/quiz` endpoint that returns the quiz for a chapter WITHOUT correct answers or explanations.

- **FR-005**: System MUST expose `POST /quizzes/{quiz_id}/submit` endpoint that accepts answers and returns graded results.

- **FR-006**: Grading MUST be purely rule-based using exact match against stored answer keys (NO LLM inference).

- **FR-007**: Quiz submission response MUST include: score (percentage), passed (boolean), per_question_feedback (array with correct/incorrect status and explanation for each), and correct_answers (object mapping question IDs to correct answers).

- **FR-008**: System MUST store each quiz attempt in the database with: attempt_id, user_id, quiz_id, submitted_answers (JSON), score, passed, and created_at timestamp.

- **FR-009**: For fill-in-the-blank questions, grading MUST be case-insensitive and trim leading/trailing whitespace before comparison.

- **FR-010**: System MUST return 404 if requested quiz or chapter does not exist.

- **FR-011**: System MUST return 400 with validation errors if submission format is invalid.

### Key Entities

- **Quiz**: Represents an assessment for a chapter. Contains the chapter reference, array of questions in JSON format, and the passing score threshold. One quiz per chapter.

- **Question**: Embedded within Quiz as JSON. Contains the question prompt, answer options (if applicable), the correct answer, and an explanation. Identified by a unique ID within the quiz.

- **QuizAttempt**: Represents a single submission of a quiz by a user. Tracks who took it, when, what answers they gave, and their score. Multiple attempts per user per quiz are allowed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Students can retrieve and complete a quiz for any chapter with an associated quiz.

- **SC-002**: Quiz grading returns results within 500ms for quizzes with up to 50 questions.

- **SC-003**: 100% of quiz submissions are graded deterministically (same answers always produce same score).

- **SC-004**: All quiz attempts are persisted and retrievable for progress tracking.

- **SC-005**: Students receive immediate, actionable feedback for every question answered.

- **SC-006**: System correctly handles all three question types with appropriate grading logic.

## Assumptions

- User authentication/identification is handled externally; user_id is provided in requests or extracted from session.
- Chapter entity already exists in the system from previous features.
- Database infrastructure (PostgreSQL via Neon/Supabase) is available.
- Quizzes are pre-authored and loaded into the database; quiz authoring is out of scope.
- One quiz per chapter maximum (chapter_id is unique in Quiz table).

## Out of Scope

- Quiz authoring/editing interface
- LLM-based grading or partial credit
- Adaptive question selection
- Time limits on quizzes
- Question randomization
- Analytics dashboards for quiz performance
- Freemium gating of quizzes (handled by separate access control feature)
