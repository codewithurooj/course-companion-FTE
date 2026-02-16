# Course Companion - ChatGPT Custom GPT Setup

Step-by-step guide for creating the Course Companion Custom GPT in GPT Builder.

## Prerequisites

- ChatGPT Plus or Teams account (required for Custom GPTs)
- Backend deployed to a public HTTPS URL (e.g., `https://course-companion.fly.dev`)
- `CHATGPT_API_KEY` set in backend environment variables

## Setup Steps

### 1. Open GPT Builder

Go to https://chatgpt.com/gpts/editor

### 2. Configure Identity

- **Name**: `Course Companion`
- **Description**: `24/7 AI-powered educational tutor for programming courses`
- **Profile Picture**: Upload an educational/tutor-themed image

### 3. Paste System Prompt

Copy the entire contents of `system-prompt.txt` and paste into the **Instructions** field.

### 4. Import Actions (OpenAPI Schema)

1. Click **Create new action**
2. Select **Import from URL**
3. Enter: `https://<your-deployment-url>/openapi-chatgpt.json`
4. Alternatively, paste the contents of `openapi-chatgpt.yaml` directly

### 5. Configure Authentication

1. Under the Actions section, click **Authentication**
2. Select **API Key**
3. Auth Type: **Bearer**
4. Paste your `CHATGPT_API_KEY` value

### 6. Add Conversation Starters

Add these four starters:
1. `What will I learn in this course?`
2. `Quiz me on what I've learned`
3. `How am I doing so far?`
4. `Explain [concept] to me`

### 7. Save and Test

Click **Save** (or **Update**) and test with the scenarios below.

## Test Scenarios

| # | User Says | Expected Behavior |
|---|-----------|-------------------|
| 1 | "What will I learn?" | Tutor introduces course, lists chapters |
| 2 | "Teach me about variables" | Calls `getChapterContent`, explains clearly |
| 3 | "Next chapter" | Calls `getNextChapter`, transitions smoothly |
| 4 | "Quiz me" | Calls `getChapterQuiz`, presents questions one by one |
| 5 | (Answer quiz questions) | Calls `submitQuiz`, shows results with feedback |
| 6 | "How am I doing?" | Calls `getUserProgress` + `getUserStreak`, celebrates |
| 7 | "Find info about recursion" | Calls `searchContent`, shows relevant chapters |
| 8 | (Access premium as free user) | Calls `checkAccess`, shows upgrade prompt |
| 9 | "I'm stuck on this" | Enters Socratic mode, asks guiding questions |

## File Reference

| File | Purpose |
|------|---------|
| `manifest.yaml` | App identity, auth config, conversation starters |
| `system-prompt.txt` | Full tutor persona instructions (paste into GPT Builder) |
| `openapi-chatgpt.yaml` | OpenAPI 3.1.0 schema for ChatGPT Actions |

## Troubleshooting

- **Actions not working**: Verify the backend URL is publicly accessible over HTTPS
- **401 errors**: Check that the API key in GPT Builder matches `CHATGPT_API_KEY` on the backend
- **CORS errors**: Ensure `https://chat.openai.com` and `https://chatgpt.com` are in `CORS_ORIGINS_STR`
- **Schema import fails**: Try pasting the YAML contents directly instead of importing from URL
