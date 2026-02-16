# Feature Specification: Chapter Navigation System

**Feature Branch**: `003-chapter-navigation`
**Created**: 2026-02-04
**Status**: Draft
**Input**: User description: "Create the Navigation System for Course Companion FTE with next/previous chapter navigation, table of contents, current position tracking, and premium content gating. All navigation is deterministic - no LLM calls."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Navigate to Next Chapter (Priority: P1)

As a learner, I want to easily move to the next chapter after completing the current one so that I can continue my learning journey without interruption.

**Why this priority**: Sequential navigation is the primary way learners progress through courses. This is the most frequently used navigation action.

**Independent Test**: Can be fully tested by requesting the next chapter endpoint and verifying correct chapter metadata is returned based on ordering.

**Acceptance Scenarios**:

1. **Given** a user is viewing chapter 3 of a 10-chapter course, **When** they request the next chapter, **Then** they receive metadata for chapter 4 (not full content)
2. **Given** a user is viewing the last chapter of a course, **When** they request the next chapter, **Then** they receive a response indicating no next chapter exists
3. **Given** a user requests next chapter and the next is premium, **When** the user is not authorized, **Then** they receive metadata with `is_locked: true`
4. **Given** a user requests next chapter and the next is premium, **When** the user is authorized, **Then** they receive metadata with `is_locked: false`

---

### User Story 2 - Navigate to Previous Chapter (Priority: P1)

As a learner, I want to go back to the previous chapter so that I can review material I may have missed or forgotten.

**Why this priority**: Essential for learning reinforcement - learners frequently need to revisit previous content.

**Independent Test**: Can be fully tested by requesting the previous chapter endpoint and verifying correct chapter metadata is returned.

**Acceptance Scenarios**:

1. **Given** a user is viewing chapter 5, **When** they request the previous chapter, **Then** they receive metadata for chapter 4
2. **Given** a user is viewing the first chapter, **When** they request the previous chapter, **Then** they receive a response indicating no previous chapter exists
3. **Given** a user requests previous chapter that is premium, **When** the user is not authorized, **Then** they receive metadata with `is_locked: true`

---

### User Story 3 - View Course Table of Contents (Priority: P1)

As a learner, I want to see the complete table of contents for a course so that I can understand the course structure and jump to specific topics.

**Why this priority**: Enables non-linear learning and gives learners a sense of course scope and progress. Critical for course overview.

**Independent Test**: Can be fully tested by requesting the TOC endpoint and verifying all chapters are listed with correct metadata and completion status.

**Acceptance Scenarios**:

1. **Given** a course with 10 chapters, **When** a user requests the table of contents, **Then** they receive a list of all chapters with: id, title, order, is_locked, is_completed status
2. **Given** a user has completed chapters 1-3, **When** they view the TOC, **Then** chapters 1-3 show `is_completed: true` and chapters 4-10 show `is_completed: false`
3. **Given** chapters 8-10 are premium and user is not authorized, **When** they view the TOC, **Then** those chapters show `is_locked: true`
4. **Given** no user is authenticated, **When** requesting TOC, **Then** completion status is omitted but lock status is shown

---

### User Story 4 - Resume Learning Position (Priority: P2)

As a learner, I want to quickly return to where I left off so that I can continue learning without searching for my place.

**Why this priority**: Important for user experience but requires user authentication. Builds on basic navigation.

**Independent Test**: Can be fully tested by requesting current chapter endpoint for a user and verifying correct chapter is returned.

**Acceptance Scenarios**:

1. **Given** a user last viewed chapter 7, **When** they request their current chapter, **Then** they receive metadata for chapter 7
2. **Given** a new user with no history, **When** they request their current chapter, **Then** they receive metadata for chapter 1 (the first chapter)
3. **Given** an invalid user ID, **When** requesting current chapter, **Then** they receive a 404 error

---

### Edge Cases

- What happens when a chapter is deleted from a course? Navigation skips to the next available chapter; TOC reflects current state
- How does navigation handle courses with only one chapter? Next returns "no next chapter"; previous returns "no previous chapter"
- What happens when user's current chapter becomes premium after they started? User still sees their position but chapter shows `is_locked: true` if not authorized
- How does the system handle chapter reordering? Navigation always follows current `order` field values

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide `GET /chapters/{chapter_id}/next` endpoint returning metadata for the next chapter in sequence
- **FR-002**: System MUST provide `GET /chapters/{chapter_id}/previous` endpoint returning metadata for the previous chapter in sequence
- **FR-003**: System MUST provide `GET /courses/{course_id}/toc` endpoint returning table of contents with all chapter metadata
- **FR-004**: System MUST provide `GET /users/{user_id}/current-chapter` endpoint returning the user's current learning position
- **FR-005**: Navigation MUST respect the `order` field to determine chapter sequence (ascending order)
- **FR-006**: All navigation responses MUST return chapter metadata only (id, title, order, is_locked) - NOT full content
- **FR-007**: System MUST include `is_locked` flag in all chapter metadata based on premium status and user authorization
- **FR-008**: Table of contents MUST include `is_completed` status for each chapter when user is authenticated
- **FR-009**: System MUST return appropriate indicators when no next/previous chapter exists (first/last chapter scenarios)
- **FR-010**: All navigation endpoints MUST be deterministic with zero LLM calls
- **FR-011**: System MUST return 404 for invalid chapter_id, course_id, or user_id
- **FR-012**: Navigation MUST handle courses with prerequisites by respecting chapter ordering

### Key Entities

- **ChapterMetadata**: Lightweight chapter information for navigation. Attributes: id, course_id, title, order, is_locked, is_completed (when authenticated)
- **TableOfContents**: Ordered collection of ChapterMetadata for a course, representing the complete course structure
- **UserPosition**: Tracks user's current chapter in a course. Attributes: user_id, course_id, current_chapter_id, last_accessed
- **NavigationResponse**: Standard response format for next/previous endpoints containing ChapterMetadata or null indicator

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can navigate to next/previous chapter in under 100ms response time
- **SC-002**: Table of contents loads completely in under 200ms for courses with up to 50 chapters
- **SC-003**: System correctly identifies locked chapters with 100% accuracy based on user authorization
- **SC-004**: Current chapter position is accurately tracked for 100% of authenticated users
- **SC-005**: Navigation returns correct chapter order 100% of the time (no out-of-sequence results)
- **SC-006**: System handles 500 concurrent navigation requests without degradation
- **SC-007**: Zero LLM API calls made during any navigation operation
- **SC-008**: Completion status in TOC correctly reflects user progress with 100% accuracy

## Assumptions

- User authentication and authorization is handled by a separate system that provides user tier (free/premium) information
- Chapter ordering is pre-defined in the content management system via the `order` field
- Progress tracking system (separate feature) updates the user's current chapter position
- Courses have at least one chapter; empty courses are not supported
- Chapter IDs are globally unique across all courses
- Premium content gating rules are defined elsewhere; this feature only reads the `is_premium` flag

## Out of Scope

- Full chapter content delivery (handled by Content Management System)
- Progress calculation/completion tracking logic (separate feature)
- User authentication/authorization system
- Admin functionality to reorder chapters
- Prerequisite enforcement beyond chapter ordering
- LLM-based navigation suggestions or recommendations

## Dependencies

- **002-content-management**: Provides chapter data and `is_premium` flag
- User authentication system: Provides user identity and tier information
- Progress tracking system: Provides completion status data
