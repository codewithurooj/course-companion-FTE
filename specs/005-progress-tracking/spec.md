# Feature Specification: Progress Tracking System

**Feature Branch**: `005-progress-tracking`
**Created**: 2026-02-04
**Status**: Draft
**Input**: User description: "Create the Progress Tracking System for Course Companion FTE including progress model, API endpoints for progress summary, course-specific progress, chapter completion, streak tracking, quiz score history, and achievements. All tracking is deterministic database operations - no LLM calls."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - View Overall Learning Progress (Priority: P1)

A learner wants to see their complete learning journey at a glance - how many courses they've started, how far they've progressed, and their overall completion statistics across all enrolled content.

**Why this priority**: This is the core value proposition of progress tracking. Without knowing where they stand, learners cannot effectively plan their study time or feel motivated by their achievements.

**Independent Test**: Can be fully tested by creating a user with varied progress across multiple courses and verifying the summary correctly aggregates all progress data.

**Acceptance Scenarios**:

1. **Given** a user has completed chapters across multiple courses, **When** they request their overall progress, **Then** they see total chapters completed, courses in progress, and overall completion percentage.
2. **Given** a user has not started any courses, **When** they request their overall progress, **Then** they see zero progress with encouragement to start learning.
3. **Given** a user has completed all available content, **When** they request their overall progress, **Then** they see 100% completion with congratulatory messaging indicators.

---

### User Story 2 - Track Course-Specific Progress (Priority: P1)

A learner working through a specific course wants to see exactly which chapters they've completed, which are in progress, and what remains, along with their completion percentage for that course.

**Why this priority**: Course-level progress is essential for focused learning sessions. Learners need to know where they left off and what's next within a specific course context.

**Independent Test**: Can be fully tested by creating progress records for a single course and verifying the endpoint returns accurate chapter-by-chapter status.

**Acceptance Scenarios**:

1. **Given** a user has completed 5 of 10 chapters in a course, **When** they request course-specific progress, **Then** they see 50% completion with status for each chapter.
2. **Given** a user requests progress for a course they haven't started, **When** the request is processed, **Then** they see all chapters as "not_started" with 0% completion.
3. **Given** a user has some chapters completed and one in progress, **When** they request course progress, **Then** they see accurate status (completed/in_progress/not_started) for each chapter.

---

### User Story 3 - Update Chapter Completion Status (Priority: P1)

When a learner finishes reading a chapter or reaches a milestone within a chapter, the system needs to record this progress so they can resume later and track their advancement.

**Why this priority**: This is the write operation that enables all other progress features. Without recording completion, no tracking is possible.

**Independent Test**: Can be fully tested by updating a chapter status and verifying the change persists and is reflected in progress queries.

**Acceptance Scenarios**:

1. **Given** a user is starting a new chapter, **When** they mark it as in progress, **Then** the status updates to "in_progress" with a timestamp.
2. **Given** a user has finished reading a chapter, **When** they mark it as completed, **Then** the status updates to "completed" with completed_at timestamp.
3. **Given** a user tries to update progress for a non-existent chapter, **When** the request is processed, **Then** the system returns a clear error indicating the chapter was not found.
4. **Given** a user tries to regress status from completed to in_progress, **When** the request is processed, **Then** the system allows the change (supports re-studying).

---

### User Story 4 - Track Learning Streaks (Priority: P2)

A learner wants to see their consistency in studying - how many consecutive days they've engaged with the platform. This gamification element motivates continued engagement.

**Why this priority**: Streaks are a powerful motivation tool but are secondary to core progress tracking. The feature delivers value even without streak tracking.

**Independent Test**: Can be fully tested by simulating activity over multiple days and verifying streak calculation logic.

**Acceptance Scenarios**:

1. **Given** a user has been active for 7 consecutive days, **When** they request streak info, **Then** they see current streak of 7 days and their longest streak.
2. **Given** a user missed yesterday but was active today, **When** they request streak info, **Then** they see current streak of 1 day (streak reset).
3. **Given** a user has never had any activity, **When** they request streak info, **Then** they see streak of 0 with encouragement to start.
4. **Given** a user's longest streak is 30 days but current is 5, **When** they request streak info, **Then** they see both current (5) and longest (30) streaks.

---

### User Story 5 - View Quiz Performance History (Priority: P2)

A learner wants to review their quiz attempts and scores to identify areas needing more study and track improvement over time.

**Why this priority**: Quiz history provides learning insights but depends on the quiz system (Feature 004) being in place first.

**Independent Test**: Can be fully tested by creating quiz attempt records and verifying the history endpoint returns accurate, chronologically ordered results.

**Acceptance Scenarios**:

1. **Given** a user has attempted a quiz 3 times, **When** they request quiz history, **Then** they see all attempts with scores, dates, and pass/fail status.
2. **Given** a user has never attempted any quizzes, **When** they request quiz history, **Then** they see an empty history with encouragement to test their knowledge.
3. **Given** a user has quizzes across multiple courses, **When** they request quiz history for a specific course, **Then** they see only quizzes from that course.

---

### User Story 6 - Earn and View Achievements (Priority: P3)

A learner wants recognition for milestones like completing their first chapter, finishing a course, or maintaining a long streak. These achievements provide additional motivation.

**Why this priority**: Achievements are a nice-to-have gamification feature that enhances engagement but isn't essential for core progress tracking.

**Independent Test**: Can be fully tested by triggering achievement conditions and verifying the achievement is awarded and visible.

**Acceptance Scenarios**:

1. **Given** a user completes their first chapter, **When** the completion is recorded, **Then** they earn the "First Steps" achievement.
2. **Given** a user completes all chapters in a course, **When** the completion is recorded, **Then** they earn the "Course Complete" achievement for that course.
3. **Given** a user requests their achievements, **When** the request is processed, **Then** they see all earned achievements with names, descriptions, and earned dates.
4. **Given** a user has no achievements yet, **When** they request achievements, **Then** they see available achievements they can work toward.

---

### Edge Cases

- What happens when a user has progress in a course that gets deleted? Progress data should be preserved but marked as orphaned.
- How does the system handle concurrent progress updates for the same chapter? Last-write-wins with timestamp validation.
- What happens when timezone differences affect streak calculation? All dates stored in UTC, streak calculated based on UTC day boundaries.
- What happens if a user completes a chapter multiple times? The first completion timestamp is preserved; subsequent completions update a "last_accessed" field.

## Requirements *(mandatory)*

### Functional Requirements

#### Progress Model & Storage

- **FR-001**: System MUST store progress records with user_id, chapter_id, status (not_started/in_progress/completed), and completed_at timestamp.
- **FR-002**: System MUST support three distinct status values: "not_started", "in_progress", "completed".
- **FR-003**: System MUST record completed_at timestamp only when status changes to "completed".
- **FR-004**: System MUST store all timestamps in UTC.

#### Progress Retrieval APIs

- **FR-005**: System MUST provide GET /users/{user_id}/progress endpoint returning overall progress summary including total chapters completed, courses in progress, and completion percentages.
- **FR-006**: System MUST provide GET /users/{user_id}/progress/{course_id} endpoint returning chapter-by-chapter status for a specific course.
- **FR-007**: System MUST calculate completion percentage as (completed_chapters / total_chapters * 100), rounded to one decimal place.

#### Progress Update API

- **FR-008**: System MUST provide PUT /users/{user_id}/progress/{chapter_id} endpoint to update chapter completion status.
- **FR-009**: System MUST validate that the chapter_id exists before allowing progress updates.
- **FR-010**: System MUST allow status transitions in any direction (supports re-studying content).
- **FR-011**: System MUST update the "last_activity" timestamp on any progress change.

#### Streak Tracking

- **FR-012**: System MUST track consecutive days of user activity based on UTC day boundaries.
- **FR-013**: System MUST provide GET /users/{user_id}/streak endpoint returning current streak and longest streak.
- **FR-014**: System MUST consider any progress update or quiz attempt as "activity" for streak purposes.
- **FR-015**: System MUST reset current streak to 1 if user has activity today but missed yesterday.

#### Quiz Score History

- **FR-016**: System MUST store quiz attempts with quiz_id, user_id, score, passed status, and attempt_timestamp.
- **FR-017**: System MUST support retrieval of quiz history with optional course_id filter.
- **FR-018**: System MUST return quiz history in reverse chronological order (most recent first).

#### Achievements

- **FR-019**: System MUST provide GET /users/{user_id}/achievements endpoint returning earned achievements.
- **FR-020**: System MUST automatically award achievements when conditions are met (deterministic rules).
- **FR-021**: System MUST store achievement records with user_id, achievement_id, and earned_at timestamp.
- **FR-022**: System MUST not award duplicate achievements (each achievement earned once per user).

#### Phase 1 Compliance

- **FR-023**: All progress tracking operations MUST be deterministic database operations with NO LLM inference.
- **FR-024**: Achievement awarding MUST follow rule-based logic only (e.g., "if chapters_completed >= 1, award 'First Steps'").

### Key Entities

- **Progress**: Represents a user's status on a specific chapter (user_id, chapter_id, status, started_at, completed_at, last_accessed)
- **Streak**: Represents a user's activity consistency (user_id, current_streak, longest_streak, last_activity_date)
- **QuizAttempt**: Represents a single quiz submission (user_id, quiz_id, score, passed, attempt_timestamp, answers_snapshot)
- **Achievement**: Represents an unlockable badge/milestone (achievement_id, name, description, icon, condition_type)
- **UserAchievement**: Represents an earned achievement (user_id, achievement_id, earned_at)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can view their complete progress summary within 2 seconds of request.
- **SC-002**: Progress updates are persisted and reflected in subsequent queries with 100% consistency.
- **SC-003**: Streak calculations are accurate to the UTC day for 100% of users regardless of their local timezone.
- **SC-004**: System correctly calculates completion percentages for courses with any number of chapters (1 to 1000+).
- **SC-005**: Quiz history retrieval returns results within 2 seconds for users with up to 1000 quiz attempts.
- **SC-006**: Achievement awarding occurs automatically within the same request that triggers the condition.
- **SC-007**: 95% of users can easily find and understand their progress information on first attempt.
- **SC-008**: All progress operations complete without any LLM API calls (verified by absence of LLM-related costs in Phase 1).

## Scope Boundaries

### In Scope

- Progress storage and retrieval for chapters
- Course-level and overall progress aggregation
- Streak tracking based on daily activity
- Quiz attempt history storage and retrieval
- Basic achievement system with rule-based awarding
- All deterministic database operations

### Out of Scope

- Adaptive learning path recommendations (Phase 2 feature)
- LLM-generated progress insights or suggestions
- Social features (comparing progress with others)
- Gamification beyond basic achievements (points, leaderboards)
- Progress export/import functionality
- Detailed analytics dashboards (Phase 3 feature)

## Assumptions

- User authentication and user_id validation is handled by a separate auth system.
- Chapter and course data exists and is managed by the Content Management feature (002).
- Quiz data structure is defined by the Rule-Based Quiz feature (004).
- Database supports efficient queries for aggregation operations.
- UTC timezone is acceptable for all date/time operations.
- Achievement conditions will be predefined and not user-configurable.

## Dependencies

- **Feature 002 - Content Management**: Required for chapter and course data.
- **Feature 004 - Rule-Based Quiz**: Required for quiz attempt integration.
- **Database**: PostgreSQL (Neon/Supabase) for persistent storage.
