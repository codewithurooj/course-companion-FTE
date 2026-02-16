# Feature Specification: Admin Dashboard

**Feature Branch**: `011-admin-dashboard`
**Created**: 2026-02-16
**Status**: Draft
**Input**: User description: "Create the Admin Dashboard for Course Companion FTE Phase 3"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin Authentication & Protected Area (Priority: P1)

An administrator navigates to the `/admin` area and is required to authenticate with admin credentials. Only users with admin privileges can access the dashboard. Unauthorized users are redirected with an appropriate message.

**Why this priority**: Security is foundational — no admin feature can function without a protected entry point. All other stories depend on this.

**Independent Test**: Can be fully tested by attempting admin access with valid/invalid credentials and verifying access control. Delivers secure admin entry point.

**Acceptance Scenarios**:

1. **Given** an authenticated admin user, **When** they navigate to `/admin`, **Then** they see the admin dashboard home page
2. **Given** a non-admin user, **When** they attempt to access `/admin`, **Then** they are denied access with an appropriate message
3. **Given** an unauthenticated visitor, **When** they attempt to access `/admin`, **Then** they are redirected to a login page
4. **Given** an admin session that has expired, **When** the admin performs any action, **Then** they are prompted to re-authenticate

---

### User Story 2 - Course & Chapter CRUD (Priority: P1)

An administrator creates, views, edits, and deletes courses and their chapters. Each course contains ordered chapters. The admin can reorder chapters, edit content, and publish or unpublish courses.

**Why this priority**: Content management is the core value of the admin dashboard — without it, no educational content can be managed.

**Independent Test**: Can be fully tested by creating a course with chapters, editing content, reordering chapters, and deleting a course. Delivers full content lifecycle management.

**Acceptance Scenarios**:

1. **Given** an authenticated admin, **When** they create a new course with title and description, **Then** the course appears in the course list
2. **Given** an existing course, **When** the admin adds a chapter with content, **Then** the chapter is associated with the course in the correct order
3. **Given** an existing course with chapters, **When** the admin reorders chapters, **Then** the new order is persisted and reflected
4. **Given** an existing course, **When** the admin edits course details or chapter content, **Then** changes are saved and visible
5. **Given** an existing course, **When** the admin deletes it, **Then** they are asked to confirm and the course and its chapters are removed

---

### User Story 3 - Quiz Builder with Answer Key Editor (Priority: P1)

An administrator builds quizzes associated with chapters. Each quiz contains questions with multiple-choice answers. The admin defines the correct answer(s) and passing score for each quiz.

**Why this priority**: Quizzes are central to assessment — the quiz builder enables admin control over all assessment content.

**Independent Test**: Can be fully tested by creating a quiz, adding questions with answer keys, setting a passing score, and previewing the quiz. Delivers quiz authoring capability.

**Acceptance Scenarios**:

1. **Given** an authenticated admin on a chapter page, **When** they create a new quiz, **Then** the quiz is associated with that chapter
2. **Given** a quiz in edit mode, **When** the admin adds a question with multiple-choice options and marks the correct answer, **Then** the question is saved with its answer key
3. **Given** a quiz with questions, **When** the admin sets the passing score, **Then** the score threshold is saved
4. **Given** a completed quiz, **When** the admin previews it, **Then** they see the quiz as a student would
5. **Given** a quiz with existing submissions, **When** the admin edits a question, **Then** they are warned that existing submissions may be affected

---

### User Story 4 - Content Upload to Cloudflare R2 (Priority: P2)

An administrator uploads course content files (documents, images, media) through the dashboard. Files are stored in Cloudflare R2 and linked to the appropriate course or chapter.

**Why this priority**: Content upload enables rich educational materials but is secondary to basic CRUD and quiz building.

**Independent Test**: Can be fully tested by uploading a file, verifying it appears in the content library, and confirming it is linked to a chapter. Delivers content asset management.

**Acceptance Scenarios**:

1. **Given** an authenticated admin on a chapter page, **When** they upload a file, **Then** the file is stored and linked to the chapter
2. **Given** a file upload in progress, **When** the upload completes, **Then** the admin sees a success confirmation with the file details
3. **Given** a file that exceeds the maximum allowed size, **When** the admin attempts to upload it, **Then** they receive a clear error message with the size limit
4. **Given** uploaded content, **When** the admin views the content library, **Then** they see all uploaded files with metadata (name, size, type, upload date)

---

### User Story 5 - User Management (Priority: P2)

An administrator views all registered users, filters and searches by name/email/tier, upgrades or downgrades user tiers, and disables user accounts. Disabled users cannot access the platform.

**Why this priority**: User management is essential for operations and monetization but requires the foundational admin area first.

**Independent Test**: Can be fully tested by viewing the user list, searching for a user, changing their tier, and disabling an account. Delivers user lifecycle management.

**Acceptance Scenarios**:

1. **Given** an authenticated admin, **When** they navigate to user management, **Then** they see a paginated list of all users with name, email, tier, and status
2. **Given** the user list, **When** the admin searches by name or email, **Then** matching users are displayed
3. **Given** a user record, **When** the admin upgrades their tier (e.g., FREE to PREMIUM), **Then** the tier change is applied immediately
4. **Given** a user record, **When** the admin disables the account, **Then** the user can no longer access the platform
5. **Given** a disabled user, **When** the admin re-enables the account, **Then** the user regains access

---

### User Story 6 - Analytics Dashboard (Priority: P2)

An administrator views platform analytics including active users (daily, weekly, monthly), course completion rates, quiz performance by chapter, popular search queries, and revenue by tier. Data is presented in visual charts and summary cards.

**Why this priority**: Analytics provide operational insight and support data-driven decisions, but the platform must be manageable first.

**Independent Test**: Can be fully tested by viewing the analytics page and verifying each metric category displays data with appropriate visualizations. Delivers operational visibility.

**Acceptance Scenarios**:

1. **Given** an authenticated admin on the analytics page, **When** they view active users, **Then** they see daily, weekly, and monthly active user counts with trend indicators
2. **Given** the analytics page, **When** they view course completion rates, **Then** they see completion percentages per course
3. **Given** the analytics page, **When** they view quiz performance, **Then** they see average scores and pass rates per chapter
4. **Given** the analytics page, **When** they view popular searches, **Then** they see a ranked list of search queries by frequency
5. **Given** the analytics page, **When** they view revenue, **Then** they see revenue breakdown by subscription tier

---

### User Story 7 - LLM Cost Tracking Dashboard (Priority: P3)

An administrator views LLM API usage and cost data including total usage, cost per user breakdown, usage trends over time, and budget alerts. The admin can set budget thresholds that trigger notifications.

**Why this priority**: Cost tracking is important for Phase 2 LLM features but depends on those features being active and generating usage data.

**Independent Test**: Can be fully tested by viewing the cost dashboard with usage data and configuring a budget alert. Delivers cost visibility and control.

**Acceptance Scenarios**:

1. **Given** an authenticated admin on the cost tracking page, **When** they view the overview, **Then** they see total LLM API usage and cost for the current period
2. **Given** the cost tracking page, **When** they view per-user breakdown, **Then** they see cost attributed to individual users sorted by usage
3. **Given** the cost tracking page, **When** they view trends, **Then** they see usage and cost plotted over time with projections
4. **Given** the cost tracking page, **When** they set a budget alert threshold, **Then** the system notifies admins when spending approaches or exceeds the threshold
5. **Given** a budget alert is triggered, **When** the admin views alerts, **Then** they see the alert details with current spend vs. budget

---

### User Story 8 - Team Tier Management (Priority: P3)

An administrator manages organizations for Team tier subscribers. This includes creating organizations, managing seats, sending bulk user invites, and viewing team progress reports.

**Why this priority**: Team features serve a subset of premium users and depend on foundational user management and analytics being in place.

**Independent Test**: Can be fully tested by creating an organization, inviting users, managing seats, and viewing a team progress report. Delivers team administration.

**Acceptance Scenarios**:

1. **Given** an authenticated admin, **When** they create a new organization with a name and seat limit, **Then** the organization appears in the organization list
2. **Given** an existing organization, **When** the admin sends bulk invites via email list, **Then** invitations are sent and tracked (pending, accepted, expired)
3. **Given** an organization with members, **When** the admin views the team progress report, **Then** they see aggregated progress metrics for all team members
4. **Given** an organization at its seat limit, **When** the admin attempts to add another member, **Then** they are informed of the limit and offered to increase seats
5. **Given** an organization, **When** the admin removes a member, **Then** the seat is freed and the user loses team-tier access

---

### Edge Cases

- What happens when an admin deletes a course that has active enrolled students? System must warn and require confirmation; student progress data is archived, not lost.
- What happens when two admins edit the same course simultaneously? The system should detect conflicts and prevent overwriting (last-save-wins with notification or optimistic locking).
- What happens when a bulk invite contains invalid email addresses? Valid invites are sent; invalid entries are reported back to the admin with reasons.
- What happens when the LLM cost tracking has no usage data yet? The dashboard displays an empty state with a message indicating no data is available.
- What happens when an admin disables their own account? The system prevents self-disabling to avoid lockout.
- What happens when an organization's subscription lapses? Team members are downgraded to their individual tier; the admin is notified.
- What happens when file upload to R2 fails mid-upload? The system retries once, then reports failure to the admin with the option to retry manually.

## Requirements *(mandatory)*

### Functional Requirements

**Admin Authentication & Access**
- **FR-001**: System MUST provide a protected `/admin` area accessible only to users with admin privileges
- **FR-002**: System MUST authenticate admin users before granting dashboard access
- **FR-003**: System MUST redirect unauthorized users away from admin pages with an appropriate message
- **FR-004**: System MUST enforce session expiration for admin sessions

**Course & Chapter Management**
- **FR-005**: System MUST allow admins to create courses with title, description, and status (draft/published)
- **FR-006**: System MUST allow admins to add, edit, reorder, and delete chapters within a course
- **FR-007**: System MUST allow admins to edit course metadata and chapter content
- **FR-008**: System MUST require confirmation before deleting a course or chapter
- **FR-009**: System MUST preserve student progress data when a course is deleted (archive, not destroy)

**Quiz Builder**
- **FR-010**: System MUST allow admins to create quizzes associated with specific chapters
- **FR-011**: System MUST allow admins to add multiple-choice questions with answer options
- **FR-012**: System MUST allow admins to designate correct answer(s) for each question
- **FR-013**: System MUST allow admins to set a passing score threshold for each quiz
- **FR-014**: System MUST allow admins to preview a quiz as a student would see it
- **FR-015**: System MUST warn admins when editing a quiz that has existing student submissions

**Content Upload**
- **FR-016**: System MUST allow admins to upload files (documents, images, media) linked to courses or chapters
- **FR-017**: System MUST store uploaded files in Cloudflare R2
- **FR-018**: System MUST enforce a maximum file size limit and reject oversized uploads with a clear message
- **FR-019**: System MUST display a content library showing all uploaded files with metadata

**User Management**
- **FR-020**: System MUST display a paginated, searchable list of all registered users
- **FR-021**: System MUST allow admins to filter users by subscription tier and account status
- **FR-022**: System MUST allow admins to upgrade or downgrade a user's subscription tier
- **FR-023**: System MUST allow admins to disable and re-enable user accounts
- **FR-024**: System MUST prevent admins from disabling their own account

**Analytics**
- **FR-025**: System MUST display active user counts (daily, weekly, monthly) with trend indicators
- **FR-026**: System MUST display course completion rates per course
- **FR-027**: System MUST display quiz performance metrics (average score, pass rate) per chapter
- **FR-028**: System MUST display popular search queries ranked by frequency
- **FR-029**: System MUST display revenue breakdown by subscription tier

**Cost Tracking**
- **FR-030**: System MUST display total LLM API usage and cost for configurable time periods
- **FR-031**: System MUST display cost per user breakdown sorted by usage
- **FR-032**: System MUST display usage trends over time with projections
- **FR-033**: System MUST allow admins to set budget alert thresholds
- **FR-034**: System MUST notify admins when spending approaches or exceeds budget thresholds

**Team Tier Management**
- **FR-035**: System MUST allow admins to create and manage organizations with seat limits
- **FR-036**: System MUST allow admins to send bulk invitations via email
- **FR-037**: System MUST track invitation status (pending, accepted, expired)
- **FR-038**: System MUST display team progress reports with aggregated member metrics
- **FR-039**: System MUST enforce seat limits and inform admins when limits are reached
- **FR-040**: System MUST downgrade team members when an organization's subscription lapses

### Key Entities

- **Admin User**: A user with elevated privileges who can access the admin dashboard. Attributes: user ID, role, permissions, last login.
- **Course**: An educational offering containing ordered chapters. Attributes: title, description, status (draft/published), creation date, chapter count.
- **Chapter**: A unit of content within a course. Attributes: title, content, order position, associated course, associated quiz.
- **Quiz**: An assessment linked to a chapter. Attributes: chapter association, questions, passing score, submission count.
- **Question**: A quiz item with multiple-choice options. Attributes: prompt text, answer options, correct answer(s), order position.
- **Content Asset**: A file uploaded and stored in R2. Attributes: filename, file type, file size, upload date, linked course/chapter, storage URL.
- **Organization**: A group entity for Team tier subscribers. Attributes: name, seat limit, current seat count, subscription status, creation date.
- **Analytics Event**: A recorded platform activity used for reporting. Attributes: event type, user ID, timestamp, metadata.
- **Cost Record**: A log of LLM API usage and associated cost. Attributes: user ID, timestamp, token count, cost amount, feature used.
- **Budget Alert**: A configurable spending threshold. Attributes: threshold amount, period, notification recipients, current status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Admins can create a course with chapters and a quiz in under 10 minutes
- **SC-002**: Admins can find and modify any user account in under 30 seconds using search
- **SC-003**: Analytics dashboard loads all metrics within 3 seconds
- **SC-004**: File uploads up to 50MB complete successfully with progress indication
- **SC-005**: Bulk invitations of up to 100 email addresses are processed within 1 minute
- **SC-006**: Budget alerts are triggered within 5 minutes of threshold being reached
- **SC-007**: All admin actions are reflected in the UI without requiring a page refresh
- **SC-008**: 95% of admin tasks can be completed without consulting documentation
- **SC-009**: Team progress reports accurately reflect all member activity within a 15-minute data freshness window
- **SC-010**: The admin dashboard supports at least 10 concurrent admin users without degradation

## Assumptions

- Admin role assignment is managed outside this feature (e.g., via database or a super-admin)
- Cloudflare R2 is already provisioned and accessible via API credentials
- LLM usage data from Phase 2 features (008, 009) is already being logged and available for querying
- The subscription tier model (FREE, PREMIUM, PRO, TEAM) from the existing system is reused
- Email delivery for bulk invites uses an external email service (e.g., SendGrid, SES) — the specific provider is out of scope for this spec
- Revenue data is derived from subscription records already in the database

## Dependencies

- **001-foundational-infrastructure**: Database, authentication, and API framework
- **004-rule-based-quiz**: Existing quiz model and grading logic
- **005-progress-tracking**: Student progress data for analytics
- **006-search-access**: Search query logs for popular searches analytics
- **008-adaptive-learning-path**: LLM usage data for cost tracking
- **009-llm-graded-assessment**: LLM usage data for cost tracking
- **010-web-frontend**: Web frontend framework (Phase 3)

## Out of Scope

- Super-admin role management (creating/removing admin privileges)
- Email template customization for invitations
- Real-time collaborative editing of course content
- Mobile-specific admin interface
- Automated content migration from external platforms
- A/B testing of course content
