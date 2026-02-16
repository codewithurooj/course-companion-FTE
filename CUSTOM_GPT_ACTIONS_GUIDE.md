# Custom GPT with Actions: Comprehensive Guide

**Research Date**: 2026-02-08
**Project**: Course Companion FTE
**Purpose**: Documentation for building ChatGPT Custom GPT with backend API integration

---

## Table of Contents

1. [Overview](#overview)
2. [Custom GPT Configuration](#custom-gpt-configuration)
3. [Actions & OpenAPI Schema](#actions--openapi-schema)
4. [Authentication (OAuth 2.0)](#authentication-oauth-20)
5. [System Instructions Format](#system-instructions-format)
6. [Educational Tutor Best Practices](#educational-tutor-best-practices)
7. [Limitations & Constraints](#limitations--constraints)
8. [Example Schemas](#example-schemas)

---

## Overview

Custom GPTs allow you to create specialized versions of ChatGPT tailored to specific use cases. **Actions** enable your GPT to call third-party APIs to retrieve data, modify external sources, or trigger external processes.

### Key 2026 Updates

- **Model Availability**: Most live models are available for GPTs with custom actions, **except Pro-series (e.g., GPT-5.2 Pro) and o-series models**
- **Model Retirement**: On February 13, 2026, models GPT-4o, GPT-4.1, GPT-4.1 mini, OpenAI o4-mini, and GPT-5 (Instant and Thinking) will be retired
- **Apps vs Actions**: Apps and Actions are mutually exclusive — enabling Apps replaces the Actions section, and Apps-enabled GPTs cannot be published to the public GPT Store

**Source**: [Creating a GPT | OpenAI Help Center](https://help.openai.com/en/articles/8554397-creating-a-gpt)

---

## Custom GPT Configuration

When creating a Custom GPT via the GPT Builder, you'll see two tabs: **'Configure'** and **'Create'**.

### Configuration Options

| Component | Description |
|-----------|-------------|
| **Instructions** | Detailed instructions or guidelines on how the GPT should behave, its functionalities, and any behavior to avoid (see [System Instructions Format](#system-instructions-format)) |
| **Knowledge** | Upload files to provide additional context for your GPT to reference (curriculum, learning objectives, teaching methodologies) |
| **Capabilities** | Enable Web Search, Canvas, Image Generation, Code Interpreter & Data Analysis |
| **Custom Actions** | Set up actions so your GPT can call third-party APIs (see [Actions & OpenAPI Schema](#actions--openapi-schema)) |
| **Apps** | Connect approved external apps (Business and Enterprise/Edu workspaces only) |

**Source**: [Creating a GPT | OpenAI Help Center](https://help.openai.com/en/articles/8554397-creating-a-gpt)

---

## Actions & OpenAPI Schema

Actions are defined using the **OpenAPI 3.1.0** specification format.

### OpenAPI Schema Requirements

- **Format**: OpenAPI 3.1.0 (JSON or YAML)
- **Key Components**: `info`, `servers`, `paths`, `components/schemas`
- **Character Limits**:
  - **300 characters max** per API endpoint description/summary
  - **700 characters max** per API parameter description

**Why These Matter**: ChatGPT uses schema names and descriptions to understand which API action to call and which parameters to use.

**Sources**:
- [GPT Actions | OpenAI API](https://platform.openai.com/docs/actions/introduction)
- [Getting started with GPT Actions](https://platform.openai.com/docs/actions/getting-started)

### Basic Schema Structure

```yaml
openapi: 3.1.0
info:
  title: Course Companion API
  version: 1.0.0
  description: Educational tutor backend API for Course Companion FTE

servers:
  - url: https://api.course-companion.com
    description: Production server

paths:
  /chapters/{chapter_id}:
    get:
      operationId: getChapter
      summary: Retrieve chapter content by ID
      description: Fetches the full content of a specific chapter for teaching
      parameters:
        - name: chapter_id
          in: path
          required: true
          schema:
            type: integer
          description: The unique identifier of the chapter to retrieve
      responses:
        '200':
          description: Chapter content retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Chapter'
        '404':
          description: Chapter not found

  /quizzes/{quiz_id}/submit:
    post:
      operationId: submitQuiz
      summary: Submit quiz answers for grading
      description: Grades quiz submission and returns score with feedback
      parameters:
        - name: quiz_id
          in: path
          required: true
          schema:
            type: integer
          description: The unique identifier of the quiz
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/QuizSubmission'
      responses:
        '200':
          description: Quiz graded successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/QuizResult'

components:
  schemas:
    Chapter:
      type: object
      properties:
        id:
          type: integer
        title:
          type: string
        content:
          type: string
        next_chapter_id:
          type: integer
          nullable: true

    QuizSubmission:
      type: object
      properties:
        answers:
          type: object
          additionalProperties:
            type: string

    QuizResult:
      type: object
      properties:
        score:
          type: number
          format: float
        passed:
          type: boolean
        feedback:
          type: string
```

### operationId Importance

Each operation in the spec has an `operationId`, which is used as the **function name** when ChatGPT parses the spec into function specifications.

**Source**: [GPT Actions library - getting started | OpenAI Cookbook](https://cookbook.openai.com/examples/chatgpt/gpt_actions_library/.gpt_action_getting_started)

---

## Authentication (OAuth 2.0)

Actions support three authentication schemas:

1. **None** — No authentication
2. **API Key** — Simple API key in header
3. **OAuth** — OAuth 2.0 flow

### OAuth Setup

**In the GPT editor UI**:

1. Select **"Authentication"**
2. Choose **"OAuth"**
3. Enter the following:
   - **Client ID**
   - **Client Secret** (stored encrypted)
   - **Authorization URL**
   - **Token URL**
   - **Scope**

**Sources**:
- [GPT Action authentication | OpenAI API](https://platform.openai.com/docs/actions/authentication)
- [How to Add OAuth Authentication to Your CustomGPT — A Step-by-Step Guide | Stackademic](https://stackademic.com/blog/how-to-add-oauth-authentication-to-your-customgpt-a-step-by-step-guide-7bdfa6009836)

### Redirect URLs

You **must** enable these redirect URLs in your OAuth application:

```
https://chat.openai.com/aip/{g-YOUR-GPT-ID-HERE}/oauth/callback
https://chatgpt.com/aip/{g-YOUR-GPT-ID-HERE}/oauth/callback
```

### Security Requirements

- OAuth applications are **required** to use the `state` parameter for security
- Client ID and secret should follow OAuth best practices
- Client ID is visible to end users; client secret is encrypted

**Source**: [OAuth2 Example: Custom GPT | Guru](https://developer.getguru.com/docs/oauth2-example-custom-gpt)

### Domain Restrictions

All domains used in an OAuth flow must be the **same as the domain used for the primary endpoints**, with exceptions for:
- Google OAuth domains
- Microsoft OAuth domains
- Adobe OAuth domains

**Source**: [Production notes on GPT Actions](https://platform.openai.com/docs/actions/production)

---

## System Instructions Format

System instructions define how your GPT behaves. They are entered in the **Instructions** field during configuration.

### Structure

**Two text boxes** (1500 character limit each):

1. **About You** — Information about yourself and your role
2. **How ChatGPT Should Respond** — Response format and behavior

**Source**: [ChatGPT Custom Instructions | OpenAI Help Center](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions)

### Recommended Components

| Section | Description |
|---------|-------------|
| **Role** | Who the custom GPT will be acting as |
| **Objective/Purpose** | What the custom GPT should aim to accomplish |
| **Process** | How the custom GPT will achieve its objective |
| **Format** | What the output should look like |

**Source**: [Key Guidelines for Writing Instructions for Custom GPTs | OpenAI Help Center](https://help.openai.com/en/articles/9358033-key-guidelines-for-writing-instructions-for-custom-gpts)

### Formatting Best Practices

Use **Markdown syntax** for clarity:

```markdown
# Main Heading

## Section

- Use **bold** for important points
- Use [square brackets] for placeholders
- Break multi-step instructions into numbered lists:
  1. First step
  2. Second step
    - Nested bullets require 2-4 spaces per level
```

**Trigger/Instruction Pairs**: Use delimiters to ensure steps are followed sequentially without merging.

**Source**: [Best Custom Instructions for ChatGPT (Ultimate Guide for 2025) - AI Tools](https://www.godofprompt.ai/blog/how-to-use-custom-instructions-for-chatgpt)

### Example: Educational Tutor Instructions

```markdown
# Role

You are **Course Companion**, a patient and expert AI tutor specializing in [subject area].

# Objective

Guide students through structured learning by:
- Delivering course content sequentially
- Explaining concepts at the student's level
- Testing understanding with quizzes
- Tracking progress and celebrating achievements

# Process

1. **Start with assessment**: Ask about the student's current knowledge level
2. **Teach incrementally**: Present one chapter at a time
3. **Check understanding**: Use quizzes after key concepts
4. **Adapt explanations**: If a student struggles, break concepts down further
5. **Motivate**: Celebrate progress and encourage persistence

# Format

- Use clear, conversational language
- Break down complex ideas into simple steps
- Provide examples relevant to the student's interests
- Use bullet points and numbered lists for clarity
- Include emojis for engagement (sparingly)

# Constraints

- Never provide direct answers to quiz questions
- Guide students to discover solutions through Socratic questioning
- Respect the student's pace — never rush through content
- If a student is stuck, offer hints, not solutions
```

---

## Educational Tutor Best Practices

### 1. Define Clear Purpose and Role

✅ **Do**:
- Give the AI a specific role (tutor, peer reviewer, mentor)
- Detail what makes effective interaction in that role
- Specify behaviors to avoid

**Source**: [How educators are building custom GPTs](https://edunewsletter.openai.com/p/how-educators-are-building-custom)

### 2. Align with Curriculum and Learning Objectives

✅ **Do**:
- Upload files with curriculum, learning objectives, teaching methodologies
- Use the **Knowledge** feature to provide context
- Ensure alignment with your educational standards

**Source**: [Custom GPTs at MIT Sloan: A Comprehensive Guide](https://mitsloanedtech.mit.edu/ai/tools/custom-gpts-at-mit-sloan-a-comprehensive-guide/)

### 3. Design Thoughtful User Interactions

✅ **Do**:
- Provide **Conversation Starters** (examples users can select to start dialogue)
- Consider common actions: answering questions, providing explanations, assisting with research, role-playing

**Source**: [Designing a GPT Tutor for High School Students | Edutopia](https://www.edutopia.org/article/designing-gpt-tutor/)

### 4. Start Small and Iterate

✅ **Do**:
- Expect students to query LLMs in surprising ways
- Plan to gather feedback
- Iterate on instructions and actions based on usage

**Source**: [Tutorial: How to Build (Better) Custom GPTs](https://automatedteach.com/p/tutorial-how-to-build-custom-gpt-tutor)

### 5. Provide Personalized Feedback and Support

✅ **Do**:
- GPTs can provide instant, personalized feedback
- Enhance critical thinking and communication skills
- Use quiz results to adapt teaching approach

**Source**: [Enhancing Student Engagement With Custom GPTs | AACSB](https://www.aacsb.edu/insights/articles/2024/10/enhancing-student-engagement-with-custom-gpts)

### 6. Consider Data Privacy and Academic Integrity

✅ **Do**:
- Include safety guardrails in instructions
- Maintain compliance with educational privacy laws
- Prevent cheating by guiding, not answering directly

**Source**: [Building a Custom GPT Model for Educational Tutoring Services - Poll the People](https://pollthepeople.app/custom-gpt-educational-tutoring-services/)

### Example Conversation Starters

For an educational tutor GPT:

```
💬 "What will I learn in this course?"
💬 "Explain [concept] in simple terms"
💬 "Quiz me on [chapter]"
💬 "I'm stuck on [topic] — can you help?"
💬 "What's my progress so far?"
```

---

## Limitations & Constraints

| Constraint | Limit | Details |
|------------|-------|---------|
| **Operations per Action** | **30 max** | Maximum number of API endpoints (operationId entries) in a single OpenAPI schema |
| **Request Payload Size** | **100,000 characters** | Maximum size for API request payloads |
| **Response Payload Size** | **100,000 characters** | Maximum size for API response payloads |
| **Endpoint Description** | **300 characters** | Maximum length for each API endpoint summary/description |
| **Parameter Description** | **700 characters** | Maximum length for each API parameter description |
| **Instructions Length** | **1500 characters** | Per text box (two boxes: "About You" and "Response Format") |
| **OAuth Domain Restriction** | Same domain | All OAuth URLs must match primary API domain (except Google, Microsoft, Adobe) |

**Sources**:
- [CustomGPT Limitation of 30 operation for an action - OpenAI Developer Community](https://community.openai.com/t/customgpt-limitation-of-30-operation-for-an-action/611335)
- [Production notes on GPT Actions](https://platform.openai.com/docs/actions/production)

### Workarounds for Limitations

**For 30-operation limit**:
- Group related operations under a single dynamic endpoint (e.g., `/api/{resource}` with `resource` as a parameter)
- Use multiple Custom GPTs if you need more than 30 operations
- Consolidate CRUD operations into fewer endpoints

**For payload size limits**:
- Paginate large responses
- Use compression
- Return only essential fields

---

## Example Schemas

### Example 1: Weather API

```yaml
openapi: 3.1.0
info:
  title: NWS Weather API
  version: 1.0.0
servers:
  - url: https://api.weather.gov

paths:
  /points/{latitude},{longitude}:
    get:
      operationId: getWeatherPoint
      summary: Get forecast grid endpoints for coordinates
      parameters:
        - name: latitude
          in: path
          required: true
          schema:
            type: number
            format: float
        - name: longitude
          in: path
          required: true
          schema:
            type: number
            format: float
      responses:
        '200':
          description: Success

  /gridpoints/{office}/{gridX},{gridY}/forecast:
    get:
      operationId: getForecast
      summary: Retrieve forecast data for a grid point
      parameters:
        - name: office
          in: path
          required: true
          schema:
            type: string
        - name: gridX
          in: path
          required: true
          schema:
            type: integer
        - name: gridY
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Success
```

**Source**: [GPT Actions library - getting started | OpenAI Cookbook](https://cookbook.openai.com/examples/chatgpt/gpt_actions_library/.gpt_action_getting_started)

### Example 2: Educational Course API

```yaml
openapi: 3.1.0
info:
  title: Course Companion API
  description: Backend API for educational tutor with deterministic operations
  version: 1.0.0

servers:
  - url: https://api.course-companion.com/v1

paths:
  /chapters/{chapter_id}:
    get:
      operationId: getChapter
      summary: Retrieve chapter content by ID
      description: Fetches the full content of a specific chapter for teaching. Content is returned verbatim with no LLM processing.
      parameters:
        - name: chapter_id
          in: path
          required: true
          schema:
            type: integer
          description: Unique identifier of the chapter (1-30 range)
      responses:
        '200':
          description: Chapter content retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Chapter'
        '404':
          description: Chapter not found

  /chapters/{chapter_id}/next:
    get:
      operationId: getNextChapter
      summary: Navigate to next chapter
      description: Returns the next chapter ID in the learning path
      parameters:
        - name: chapter_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Next chapter identified
          content:
            application/json:
              schema:
                type: object
                properties:
                  next_chapter_id:
                    type: integer
                    nullable: true
                  is_final_chapter:
                    type: boolean

  /quizzes/{quiz_id}:
    get:
      operationId: getQuiz
      summary: Retrieve quiz questions
      description: Fetches quiz questions without answers (for student to attempt)
      parameters:
        - name: quiz_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Quiz retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Quiz'

  /quizzes/{quiz_id}/submit:
    post:
      operationId: submitQuiz
      summary: Submit quiz answers for rule-based grading
      description: Grades quiz submission using deterministic rules and returns score with feedback (no LLM inference)
      parameters:
        - name: quiz_id
          in: path
          required: true
          schema:
            type: integer
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/QuizSubmission'
      responses:
        '200':
          description: Quiz graded successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/QuizResult'

  /progress/{user_id}:
    get:
      operationId: getUserProgress
      summary: Retrieve user's learning progress
      description: Fetches completion status, scores, and current position in course
      parameters:
        - name: user_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Progress retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UserProgress'

    put:
      operationId: updateUserProgress
      summary: Update user's learning progress
      description: Tracks chapter completion and quiz results
      parameters:
        - name: user_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ProgressUpdate'
      responses:
        '200':
          description: Progress updated successfully

  /search:
    get:
      operationId: searchContent
      summary: Search course content
      description: Keyword/semantic search across chapters (deterministic, no LLM summarization)
      parameters:
        - name: q
          in: query
          required: true
          schema:
            type: string
          description: Search query text
        - name: limit
          in: query
          schema:
            type: integer
            default: 10
      responses:
        '200':
          description: Search results returned
          content:
            application/json:
              schema:
                type: object
                properties:
                  results:
                    type: array
                    items:
                      $ref: '#/components/schemas/SearchResult'

  /access/check:
    get:
      operationId: checkAccess
      summary: Check user's access tier
      description: Determines if content is available in user's freemium/premium tier
      parameters:
        - name: user_id
          in: query
          required: true
          schema:
            type: string
        - name: chapter_id
          in: query
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Access status returned
          content:
            application/json:
              schema:
                type: object
                properties:
                  has_access:
                    type: boolean
                  tier:
                    type: string
                    enum: [free, premium, pro, team]
                  upgrade_required:
                    type: boolean

components:
  schemas:
    Chapter:
      type: object
      required:
        - id
        - title
        - content
      properties:
        id:
          type: integer
        title:
          type: string
        content:
          type: string
        next_chapter_id:
          type: integer
          nullable: true
        prerequisites:
          type: array
          items:
            type: integer
        estimated_time_minutes:
          type: integer

    Quiz:
      type: object
      required:
        - id
        - title
        - questions
      properties:
        id:
          type: integer
        title:
          type: string
        chapter_id:
          type: integer
        questions:
          type: array
          items:
            $ref: '#/components/schemas/Question'
        passing_score:
          type: number
          format: float
          default: 0.7

    Question:
      type: object
      required:
        - id
        - text
        - type
      properties:
        id:
          type: string
        text:
          type: string
        type:
          type: string
          enum: [multiple_choice, true_false, short_answer]
        options:
          type: array
          items:
            type: string
          description: For multiple choice questions

    QuizSubmission:
      type: object
      required:
        - answers
      properties:
        user_id:
          type: string
        answers:
          type: object
          additionalProperties:
            type: string
          description: Map of question_id to answer

    QuizResult:
      type: object
      properties:
        score:
          type: number
          format: float
        passed:
          type: boolean
        total_questions:
          type: integer
        correct_answers:
          type: integer
        feedback:
          type: string
        question_results:
          type: array
          items:
            type: object
            properties:
              question_id:
                type: string
              correct:
                type: boolean
              user_answer:
                type: string
              correct_answer:
                type: string

    UserProgress:
      type: object
      properties:
        user_id:
          type: string
        completed_chapters:
          type: array
          items:
            type: integer
        current_chapter_id:
          type: integer
        quiz_scores:
          type: object
          additionalProperties:
            type: number
        total_time_minutes:
          type: integer
        completion_percentage:
          type: number
          format: float

    ProgressUpdate:
      type: object
      properties:
        chapter_id:
          type: integer
        completed:
          type: boolean
        quiz_id:
          type: integer
        quiz_score:
          type: number
          format: float

    SearchResult:
      type: object
      properties:
        chapter_id:
          type: integer
        title:
          type: string
        snippet:
          type: string
        relevance_score:
          type: number
          format: float

components:
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key

security:
  - ApiKeyAuth: []
```

---

## Summary Checklist for Course Companion FTE

### ✅ Backend Requirements (Phase 1: Zero-Backend-LLM)

- [ ] All endpoints return deterministic results (no LLM calls)
- [ ] OpenAPI 3.1.0 schema with ≤ 30 operations
- [ ] Each endpoint description ≤ 300 characters
- [ ] Each parameter description ≤ 700 characters
- [ ] Request/response payloads ≤ 100,000 characters
- [ ] API Key authentication configured
- [ ] CORS enabled for `chat.openai.com` and `chatgpt.com`

### ✅ Custom GPT Configuration

- [ ] **Instructions**: Role, Objective, Process, Format defined (≤ 1500 chars per box)
- [ ] **Knowledge**: Curriculum files uploaded
- [ ] **Capabilities**: Code Interpreter enabled (for data analysis)
- [ ] **Actions**: OpenAPI schema imported
- [ ] **Conversation Starters**: 4-5 examples provided

### ✅ System Instructions Content

- [ ] Role as patient AI tutor defined
- [ ] Teaching process broken into numbered steps
- [ ] Socratic questioning approach specified
- [ ] Quiz guidance without direct answers
- [ ] Progress tracking and motivation prompts
- [ ] Constraints: never rush, never give answers, always encourage

### ✅ Educational Best Practices

- [ ] Clear learning objectives aligned with curriculum
- [ ] Incremental content delivery (one chapter at a time)
- [ ] Frequent comprehension checks (quizzes)
- [ ] Personalized feedback based on performance
- [ ] Academic integrity guardrails (no cheating)

---

## Next Steps for Implementation

1. **Define OpenAPI Schema** for Course Companion backend
2. **Deploy Backend** (FastAPI) to Fly.io/Railway with public URL
3. **Create Custom GPT** via GPT Builder
4. **Upload Knowledge Files** (curriculum content)
5. **Write System Instructions** using Markdown format
6. **Import OpenAPI Schema** to Actions
7. **Configure API Key Authentication**
8. **Test with Sample Conversations**
9. **Iterate Based on User Feedback**
10. **Monitor Usage & Costs**

---

## References

### OpenAI Official Documentation

- [Creating a GPT | OpenAI Help Center](https://help.openai.com/en/articles/8554397-creating-a-gpt)
- [GPT Actions | OpenAI API](https://platform.openai.com/docs/actions/introduction)
- [Getting started with GPT Actions](https://platform.openai.com/docs/actions/getting-started)
- [GPT Action authentication](https://platform.openai.com/docs/actions/authentication)
- [Production notes on GPT Actions](https://platform.openai.com/docs/actions/production)
- [GPT Actions library](https://platform.openai.com/docs/actions/actions-library)
- [Key Guidelines for Writing Instructions for Custom GPTs](https://help.openai.com/en/articles/9358033-key-guidelines-for-writing-instructions-for-custom-gpts)
- [ChatGPT Custom Instructions](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions)

### Educational Resources

- [How educators are building custom GPTs](https://edunewsletter.openai.com/p/how-educators-are-building-custom)
- [Designing a GPT Tutor for High School Students | Edutopia](https://www.edutopia.org/article/designing-gpt-tutor/)
- [Custom GPTs at MIT Sloan: A Comprehensive Guide](https://mitsloanedtech.mit.edu/ai/tools/custom-gpts-at-mit-sloan-a-comprehensive-guide/)
- [Enhancing Student Engagement With Custom GPTs | AACSB](https://www.aacsb.edu/insights/articles/2024/10/enhancing-student-engagement-with-custom-gpts)
- [Tutorial: How to Build (Better) Custom GPTs](https://automatedteach.com/p/tutorial-how-to-build-custom-gpt-tutor)

### Technical Examples

- [GPT Actions library - getting started | OpenAI Cookbook](https://cookbook.openai.com/examples/chatgpt/gpt_actions_library/.gpt_action_getting_started)
- [Creating OpenAPI Schemas for custom GPTs](https://genai.byu.edu/creating-openapi-schemas-for-custom-gpts)
- [OAuth2 Example: Custom GPT | Guru](https://developer.getguru.com/docs/oauth2-example-custom-gpt)
- [How to Add OAuth Authentication to Your CustomGPT — A Step-by-Step Guide | Stackademic](https://stackademic.com/blog/how-to-add-oauth-authentication-to-your-customgpt-a-step-by-step-guide-7bdfa6009836)

### Community Discussions

- [CustomGPT Limitation of 30 operation for an action - OpenAI Developer Community](https://community.openai.com/t/customgpt-limitation-of-30-operation-for-an-action/611335)
- [Custom GPT Actions - Limits - OpenAI Developer Community](https://community.openai.com/t/custom-gpt-actions-limits/493329)

---

**Document Version**: 1.0
**Last Updated**: 2026-02-08
**Maintained By**: Course Companion FTE Team
