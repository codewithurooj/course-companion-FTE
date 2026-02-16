# API Routes Contract: 010-web-frontend

**Date**: 2026-02-16

## Frontend Route → Backend API Mapping

### Public Routes (No Auth Required)

| Frontend Route | Page | Backend APIs Used |
|----------------|------|-------------------|
| `/` | Landing Page | `GET /courses` (featured courses) |
| `/courses` | Course Catalog | `GET /courses?offset=&limit=` |
| `/courses/[slug]` | Course Overview | `GET /courses/{course_id}`, `GET /courses/{course_id}/chapters` |

### Auth Routes

| Frontend Route | Page | Backend APIs Used |
|----------------|------|-------------------|
| `/login` | Login | `POST /auth/login` (NEW - needed) |
| `/register` | Register | `POST /auth/register` (NEW - needed) |

### Authenticated Routes (Auth Required)

| Frontend Route | Page | Backend APIs Used |
|----------------|------|-------------------|
| `/dashboard` | Dashboard | `GET /users/{id}/progress`, `GET /users/{id}/streak`, `GET /users/{id}/achievements` |
| `/profile` | Profile | `GET /users/{id}` (NEW - needed), `PUT /users/{id}` (NEW - needed) |
| `/courses/[slug]/chapters/[id]` | Chapter Viewer | `GET /chapters/{id}`, `GET /chapters/{id}/next`, `GET /chapters/{id}/previous`, `GET /courses/{course_id}/toc`, `PUT /users/{id}/progress/{chapter_id}`, `GET /access/check` |
| `/quizzes/[id]` | Quiz | `GET /chapters/{chapter_id}/quiz`, `POST /quizzes/{id}/submit`, `GET /users/{id}/quizzes/{id}/attempts` |
| `/search` | Search Results | `GET /search?q=&course_id=&page=&page_size=` |

## New Backend Endpoints Required

These endpoints do NOT exist yet and must be created before full frontend integration:

### Authentication (Priority: P0 — Blocks all auth flows)

```
POST /auth/register
  Request:  { email: string, password: string, display_name: string }
  Response: { access_token: string, refresh_token: string, user: User }
  Errors:   409 (email exists), 422 (validation)

POST /auth/login
  Request:  { email: string, password: string }
  Response: { access_token: string, refresh_token: string, user: User }
  Errors:   401 (invalid credentials)

POST /auth/refresh
  Request:  { refresh_token: string }
  Response: { access_token: string }
  Errors:   401 (expired/invalid token)

POST /auth/logout
  Request:  { refresh_token: string }
  Response: 204 No Content
```

### User Profile (Priority: P2 — Needed for profile page)

```
GET /users/me
  Headers:  Authorization: Bearer {token}
  Response: User object

PUT /users/me
  Headers:  Authorization: Bearer {token}
  Request:  { display_name?: string }
  Response: Updated User object
```

## Existing Backend Endpoints Used

### Courses
```
GET /courses?offset={n}&limit={n}
  → CoursesListResponse { courses[], total, offset, limit }

GET /courses/{course_id}
  → Course { id, title, description, slug, chapters[], ... }
```

### Chapters
```
GET /chapters/{chapter_id}
  Headers: X-User-Tier: {tier}
  → ChapterContent { id, title, content, ... }

GET /courses/{course_id}/chapters
  → ChapterListResponse { chapters[], total }
```

### Navigation
```
GET /chapters/{chapter_id}/next
  Headers: X-User-Tier: {tier}
  → NextChapterResponse | null

GET /chapters/{chapter_id}/previous
  Headers: X-User-Tier: {tier}
  → NextChapterResponse | null

GET /courses/{course_id}/toc
  Headers: X-User-Tier: {tier}, X-User-ID: {id}
  → TableOfContentsResponse
```

### Quiz
```
GET /chapters/{chapter_id}/quiz
  → QuizResponse { id, title, questions[] (no answers), passing_score }

POST /quizzes/{quiz_id}/submit
  Request: { user_id, answers: { q_id: answer } }
  → QuizResult { score, passed, feedback[] }

GET /users/{user_id}/quizzes/{quiz_id}/attempts
  → QuizAttempt[]
```

### Progress
```
GET /users/{user_id}/progress
  → OverallProgressResponse

GET /users/{user_id}/progress/{course_id}
  → CourseProgressResponse

PUT /users/{user_id}/progress/{chapter_id}
  Request: { status: 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED' }
  → Progress

GET /users/{user_id}/streak
  → StreakResponse

GET /users/{user_id}/achievements
  → AchievementsResponse
```

### Search
```
GET /search?q={query}&course_id={uuid}&page={n}&page_size={n}
  → SearchResponse { results[], total, page, page_size }
```

### Access Control
```
GET /access/check?user_id={uuid}&chapter_id={uuid}
  → AccessDecision { has_access, upgrade_prompt? }
```
