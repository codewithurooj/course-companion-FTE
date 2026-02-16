# Component Tree Contract: 010-web-frontend

**Date**: 2026-02-16

## Layout Hierarchy

```
RootLayout (providers: QueryClient, ThemeProvider)
├── (marketing) Layout (SiteHeader + SiteFooter)
│   ├── LandingPage
│   │   ├── HeroSection
│   │   ├── FeatureGrid
│   │   └── CourseCatalog (preview, 3-6 cards)
│   │       └── CourseCard[]
│   ├── CoursesCatalogPage
│   │   ├── SearchBar
│   │   └── CourseGrid
│   │       └── CourseCard[]
│   └── CourseOverviewPage
│       ├── CourseHeader (title, description, thumbnail)
│       ├── CourseStats (chapters, duration, quizzes)
│       ├── ChapterList
│       │   └── ChapterListItem[] (title, duration, lock icon)
│       └── EnrollCTA
│
├── (auth) Layout (centered card)
│   ├── LoginPage
│   │   └── LoginForm (email, password, submit)
│   └── RegisterPage
│       └── RegisterForm (name, email, password, submit)
│
└── (app) Layout (AppSidebar + AppHeader)
    ├── DashboardPage
    │   ├── ProgressOverview
    │   │   └── CourseProgressCard[] (ring chart, %)
    │   ├── StreakCalendar (heatmap grid)
    │   ├── RecentActivity
    │   │   └── ActivityItem[] (chapter/quiz + timestamp)
    │   └── AchievementsBadges
    │       └── AchievementBadge[]
    │
    ├── ChapterViewerPage
    │   ├── ChapterBreadcrumb (Course > Chapter X)
    │   ├── TableOfContents (sidebar/sheet)
    │   │   └── TOCItem[] (title, status icon, lock)
    │   ├── ChapterContent (rendered markdown)
    │   ├── ChapterNavigation (prev/next buttons)
    │   └── UpgradePrompt (conditional, for locked chapters)
    │
    ├── QuizPage
    │   ├── QuizHeader (title, question count, progress bar)
    │   ├── QuizQuestion
    │   │   ├── QuestionPrompt
    │   │   └── AnswerOption[] (RadioGroup items)
    │   ├── QuizNavigation (prev/next question, submit)
    │   └── QuizResults (conditional, post-submit)
    │       ├── ScoreSummary (score, pass/fail badge)
    │       ├── QuestionReview[]
    │       │   └── FeedbackCard (correct/wrong, explanation)
    │       └── RetakeButton (if failed)
    │
    ├── ProfilePage
    │   ├── ProfileHeader (avatar, name, tier badge)
    │   ├── ProfileForm (display name edit)
    │   └── SubscriptionCard (tier, expiry, upgrade CTA)
    │
    └── SearchResultsPage
        ├── SearchInput
        ├── SearchFilters (course, content type)
        └── SearchResultList
            └── SearchResultItem[] (title, snippet, link)
```

## Component Props Contracts

### CourseCard
```typescript
interface CourseCardProps {
  course: Course;
  onClick?: (courseId: string) => void;
}
```

### ChapterListItem
```typescript
interface ChapterListItemProps {
  chapter: ChapterPreview;
  isLocked: boolean;
  isCompleted: boolean;
  isCurrent: boolean;
}
```

### QuizQuestion
```typescript
interface QuizQuestionProps {
  question: QuizQuestion;
  selectedAnswer: string | null;
  onSelect: (questionId: string, answer: string) => void;
  showFeedback: boolean;
  feedback?: QuestionFeedback;
}
```

### StreakCalendar
```typescript
interface StreakCalendarProps {
  currentStreak: number;
  longestStreak: number;
  lastActivityDate: string | null;
  // Activity data would come from a separate endpoint or computed client-side
}
```

### UpgradePrompt
```typescript
interface UpgradePromptProps {
  prompt: UpgradePrompt;
  onUpgrade: () => void;
  onDismiss: () => void;
}
```
