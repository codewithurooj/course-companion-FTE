# Quickstart: ChatGPT App Integration

**Feature**: 007-chatgpt-app-integration | **Date**: 2026-02-08

## Prerequisites

- Backend running locally (`cd backend && uvicorn src.main:app --reload`)
- Python 3.11+, pip dependencies installed
- OpenAI ChatGPT Plus account (for Custom GPT creation)
- Backend deployed to public HTTPS URL (for ChatGPT to reach)

## Setup Steps

### 1. Add API Key to Backend

```bash
# Add to backend/.env
CHATGPT_API_KEY=your-secure-api-key-here
```

### 2. Add CORS Origins for ChatGPT

```bash
# Add to backend/.env (append to existing CORS origins)
CORS_ORIGINS_STR=http://localhost:3000,https://chat.openai.com,https://chatgpt.com
```

### 3. Run Tests

```bash
cd backend
pytest tests/ -v --cov=src --cov-report=term-missing
```

### 4. Deploy Backend

Deploy to Fly.io/Railway with HTTPS. Note the public URL.

### 5. Create Custom GPT

1. Go to https://chatgpt.com/gpts/editor
2. **Name**: "Course Companion"
3. **Description**: "24/7 AI-powered educational tutor for programming courses"
4. **Instructions**: Paste content from `contracts/system-prompt.md`
5. **Actions**: Import `contracts/chatgpt-openapi.yaml`
6. **Authentication**: API Key → Bearer → paste your key
7. **Conversation Starters**: Add the 4 starters from system-prompt.md

### 6. Test Conversations

Run through these test scenarios:

| # | User Says | Expected Behavior |
|---|-----------|-------------------|
| 1 | "What will I learn?" | Tutor introduces course, lists chapters |
| 2 | "Teach me about variables" | Calls `getChapterContent`, explains clearly |
| 3 | "Next chapter" | Calls `getNextChapter`, transitions smoothly |
| 4 | "Quiz me" | Calls `getChapterQuiz`, presents questions one by one |
| 5 | (Answer quiz questions) | Calls `submitQuiz`, shows results with feedback |
| 6 | "How am I doing?" | Calls `getUserProgress` + `getUserStreak`, celebrates |
| 7 | "Find info about recursion" | Calls `searchContent`, shows relevant chapters |
| 8 | (Access premium content as free user) | Calls `checkAccess`, shows upgrade prompt |
| 9 | "I'm stuck on this" | Enters Socratic mode, asks guiding questions |

## File Structure

```
chatgpt-app/
├── manifest.yaml                # App identity and config
├── openapi-chatgpt.yaml         # OpenAPI schema (copied from contracts/)
└── README.md                    # Setup instructions

specs/007-chatgpt-app-integration/
├── spec.md                      # Feature specification
├── plan.md                      # Implementation plan
├── research.md                  # Research findings
├── data-model.md                # Entity definitions
├── quickstart.md                # This file
├── skills/                      # Skill definitions (SKILL.md files)
│   ├── concept-explainer.SKILL.md
│   ├── quiz-master.SKILL.md
│   ├── socratic-tutor.SKILL.md
│   └── progress-motivator.SKILL.md
├── contracts/
│   ├── chatgpt-openapi.yaml     # OpenAPI schema for ChatGPT Actions
│   └── system-prompt.md         # System prompt contract
└── checklists/
    └── requirements.md          # Spec quality checklist

backend/src/
├── api/
│   └── router.py                # MODIFY: Serve ChatGPT-specific OpenAPI schema
├── middleware/
│   └── api_key_auth.py          # NEW: API key authentication middleware
└── config.py                    # MODIFY: Add CHATGPT_API_KEY setting
```
