# Data Model: 010-web-frontend

**Date**: 2026-02-16 | **Feature**: Web Frontend for Course Companion FTE

## Overview

The frontend data model mirrors the backend Pydantic schemas, translated to TypeScript interfaces. The backend is the source of truth for all data — the frontend performs no data mutations outside of API calls.

## TypeScript Interfaces

### User & Auth

```typescript
// Auth
interface LoginRequest {
  email: string;
  password: string;
}

interface RegisterRequest {
  email: string;
  password: string;
  displayName: string;
}

interface AuthResponse {
  accessToken: string;
  refreshToken: string;
  user: User;
}

// User
interface User {
  id: string;               // UUID
  email: string;
  displayName: string;
  subscriptionTier: SubscriptionTier;
  subscriptionExpiresAt: string | null;  // ISO datetime
  createdAt: string;
}

type SubscriptionTier = 'FREE' | 'PREMIUM' | 'PRO' | 'TEAM';
```

### Course & Chapter

```typescript
interface Course {
  id: string;
  title: string;
  description: string | null;
  slug: string;
  thumbnailUrl: string | null;
  isPublished: boolean;
  chapterCount: number;
  freeChapterCount: number;
  totalDurationMinutes: number;
  chapters?: ChapterPreview[];
}

interface CoursesListResponse {
  courses: Course[];
  total: number;
  offset: number;
  limit: number;
}

interface ChapterPreview {
  id: string;
  title: string;
  order: number;
  estimatedMinutes: number;
  isPremium: boolean;
}

interface ChapterContent {
  id: string;
  title: string;
  courseId: string;
  order: number;
  estimatedMinutes: number;
  isPremium: boolean;
  content: string;          // Markdown content
  contentType: string;
  currentVersion: number;
}

interface ChapterListResponse {
  courseId: string;
  chapters: ChapterPreview[];
  total: number;
}
```

### Navigation

```typescript
interface NextChapterResponse {
  chapterId: string;
  title: string;
  order: number;
  isPremium: boolean;
  isLocked: boolean;
}

interface TableOfContentsEntry {
  id: string;
  title: string;
  order: number;
  isPremium: boolean;
  isLocked: boolean;
  isCompleted: boolean;
}

interface TableOfContentsResponse {
  courseId: string;
  chapters: TableOfContentsEntry[];
  completedCount: number;
  totalCount: number;
}

interface UserPosition {
  courseId: string;
  chapterId: string;
  chapterTitle: string;
  chapterOrder: number;
}
```

### Quiz

```typescript
interface Quiz {
  id: string;
  chapterId: string;
  title: string;
  questions: QuizQuestion[];
  passingScore: number;      // 0-100
  quizType: 'PRACTICE' | 'GRADED';
}

interface QuizQuestion {
  id: string;
  questionType: 'multiple_choice' | 'true_false' | 'fill_in_blank';
  prompt: string;
  options?: QuizOption[];    // null for fill_in_blank
}

interface QuizOption {
  id: string;
  text: string;
}

interface QuizSubmission {
  answers: Record<string, string>;  // questionId → answer
}

interface QuizResult {
  quizId: string;
  score: number;
  passed: boolean;
  totalQuestions: number;
  correctCount: number;
  feedback: QuestionFeedback[];
}

interface QuestionFeedback {
  questionId: string;
  submittedAnswer: string;
  correctAnswer: string;
  isCorrect: boolean;
  explanation: string;
}

interface QuizAttempt {
  id: string;
  quizId: string;
  score: number;
  passed: boolean;
  createdAt: string;
}
```

### Progress & Streaks

```typescript
interface OverallProgress {
  userId: string;
  coursesEnrolled: number;
  totalChaptersCompleted: number;
  totalQuizzesPassed: number;
  courses: CourseProgressSummary[];
}

interface CourseProgressSummary {
  courseId: string;
  courseTitle: string;
  completedChapters: number;
  totalChapters: number;
  completionPercentage: number;
  lastAccessed: string | null;
}

interface CourseProgress {
  courseId: string;
  userId: string;
  chapters: ChapterProgress[];
  completionPercentage: number;
}

interface ChapterProgress {
  chapterId: string;
  chapterTitle: string;
  order: number;
  status: 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED';
  startedAt: string | null;
  completedAt: string | null;
  lastAccessed: string | null;
}

interface Streak {
  userId: string;
  currentStreak: number;
  longestStreak: number;
  lastActivityDate: string | null;
}

interface QuizHistoryResponse {
  attempts: QuizAttempt[];
  total: number;
  offset: number;
  limit: number;
}
```

### Search

```typescript
interface SearchRequest {
  q: string;
  courseId?: string;
  chapterId?: string;
  contentType?: 'text' | 'quiz' | 'example';
  page?: number;
  pageSize?: number;
}

interface SearchResponse {
  results: SearchResult[];
  total: number;
  page: number;
  pageSize: number;
  query: string;
}

interface SearchResult {
  chapterId: string;
  chapterTitle: string;
  courseId: string;
  courseTitle: string;
  contentType: string;
  snippet: string;           // Highlighted excerpt
  relevanceScore: number;
}
```

### Access Control

```typescript
interface AccessDecision {
  hasAccess: boolean;
  chapterId: string;
  userTier: SubscriptionTier;
  requiredTier: SubscriptionTier;
  upgradePrompt?: UpgradePrompt;
}

interface UpgradePrompt {
  message: string;
  benefits: string[];
  pricing: TierPricing[];
  ctaText: string;
  ctaUrl: string;
}

interface TierPricing {
  tier: SubscriptionTier;
  price: string;
  features: string[];
}
```

### Achievements

```typescript
interface Achievement {
  id: string;
  slug: string;
  title: string;
  description: string;
  conditionType: 'QUIZZES_PASSED' | 'CHAPTERS_COMPLETED' | 'STREAK_DAYS';
  conditionValue: number;
  iconUrl: string | null;
}

interface AchievementsResponse {
  earned: EarnedAchievement[];
  available: Achievement[];
}

interface EarnedAchievement extends Achievement {
  awardedAt: string;
}
```

## Client-Side State

### UI State (React Context / Zustand)

```typescript
interface UIState {
  sidebarOpen: boolean;
  theme: 'light' | 'dark' | 'system';
}
```

### Quiz State (Component-local)

```typescript
interface QuizState {
  currentQuestionIndex: number;
  answers: Record<string, string>;
  isSubmitted: boolean;
  result: QuizResult | null;
}
```

## Data Flow

```
Backend API (snake_case JSON)
    ↓ fetch + transform
API Client Layer (camelCase TypeScript)
    ↓ TanStack Query
React Query Cache
    ↓ useQuery / useMutation
React Components
```

## Key Relationships

```
User ──< Progress >── Chapter ──< Course
User ──< QuizAttempt >── Quiz ── Chapter
User ── Streak
User ──< UserAchievement >── Achievement
```
