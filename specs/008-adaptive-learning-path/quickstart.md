# Quickstart: Adaptive Learning Path Implementation

**Feature**: 008-adaptive-learning-path | **Date**: 2026-02-13

## Prerequisites

- Phase 1 backend running with existing models: User, QuizAttempt, Progress, Chapter, Quiz
- PostgreSQL database with existing schema
- Python 3.11+ environment with existing dependencies

## New Dependencies

```bash
pip install anthropic  # Anthropic Python SDK for Claude API
```

Add to `requirements.txt`:
```
anthropic>=0.40.0
```

## Environment Variables

Add to `.env`:
```env
# Anthropic API (Phase 2 premium features)
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-sonnet-4-5-20250929

# Cost ceiling defaults (USD)
DEFAULT_PRO_MONTHLY_LIMIT=5.00
DEFAULT_TEAM_MONTHLY_LIMIT=20.00

# Token pricing (USD per token — Claude Sonnet)
LLM_INPUT_TOKEN_COST=0.000003
LLM_OUTPUT_TOKEN_COST=0.000015
```

## Implementation Order (TDD)

### Phase A: Foundation (Models + Config)

1. **Add `subscription_expires_at` to User model**
   - Alembic migration: `ALTER TABLE users ADD COLUMN subscription_expires_at TIMESTAMPTZ`
   - Nullable; null = perpetual subscription

2. **Create `UsageRecord` model** (`src/models/usage_record.py`)
   - Fields: user_id, feature, input_tokens, output_tokens, cost_usd, model_id, request_metadata
   - Composite index on (user_id, created_at)

3. **Create `CostCeiling` model** (`src/models/cost_ceiling.py`)
   - Fields: tier (unique), monthly_limit_usd, warning_threshold_pct
   - Seed Pro and Team defaults

4. **Update Settings** (`src/config.py`)
   - Add: anthropic_api_key, anthropic_model, llm_input_token_cost, llm_output_token_cost

### Phase B: Services

5. **Create `LLMService`** (`src/services/llm_service.py`)
   - Thin wrapper around `anthropic.AsyncAnthropic`
   - Method: `generate(system_prompt, user_message) → LLMResponse(text, input_tokens, output_tokens)`
   - Handles API errors → raises `LLMServiceError`

6. **Create `UsageService`** (`src/services/usage_service.py`)
   - `check_ceiling(user_id, tier) → CeilingStatus` (ok/warning/blocked)
   - `log_usage(user_id, feature, tokens, cost) → UsageRecord`
   - `get_summary(user_id) → UsageSummary`
   - `get_details(user_id, page, per_page) → list[UsageRecord]`

7. **Create `AdaptivePathService`** (`src/services/adaptive_path_service.py`)
   - `build_learning_profile(user_id) → LearningProfile`
   - `generate_path(user_id, focus_preference) → AdaptivePath`
   - Orchestrates: tier check → ceiling check → profile build → LLM call → log usage → return

### Phase C: API Layer

8. **Create premium schemas** (`src/schemas/premium.py`, `src/schemas/usage.py`)
   - Pydantic models matching OpenAPI contract

9. **Create premium router** (`src/api/premium/`)
   - `POST /premium/adaptive-path` → calls AdaptivePathService
   - `GET /premium/usage` → calls UsageService.get_summary
   - `GET /premium/usage/details` → calls UsageService.get_details
   - Tier-checking dependency for all premium routes

10. **Register premium router** in `src/api/router.py`
    - Single line: `api_router.include_router(premium_router, prefix="/premium", tags=["Premium"])`

### Phase D: Testing

Tests are written BEFORE implementation (TDD), but listed here for reference:

- **Contract tests**: Validate all request/response schemas match OpenAPI
- **Integration tests**: Full endpoint flows with mocked LLM, real DB
- **Unit tests**: LearningProfile aggregation, ceiling logic, prompt construction

## Key Patterns to Follow

### Existing Pattern: Service Singletons
```python
# Follow existing pattern from access_service.py
_service: AdaptivePathService | None = None

def get_adaptive_path_service() -> AdaptivePathService:
    global _service
    if _service is None:
        _service = AdaptivePathService()
    return _service
```

### Existing Pattern: Router Structure
```python
# Follow existing pattern from quiz.py
router = APIRouter(prefix="/premium", tags=["Premium"])

@router.post("/adaptive-path", response_model=AdaptivePathResponse)
async def generate_adaptive_path(
    request: AdaptivePathRequest = AdaptivePathRequest(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ...
```

### LLM Mocking in Tests
```python
# All tests mock the LLM service — zero real API calls
@pytest.fixture
def mock_llm_service(mocker):
    mock = mocker.patch("src.services.llm_service.LLMService.generate")
    mock.return_value = LLMResponse(
        text='{"recommended_chapters": [...], "reasoning": "..."}',
        input_tokens=800,
        output_tokens=400,
    )
    return mock
```

## Database Migrations

```bash
# After creating models
alembic revision --autogenerate -m "Add usage_records and cost_ceilings tables"
alembic revision --autogenerate -m "Add subscription_expires_at to users"
alembic upgrade head
```

## Verification Checklist

- [ ] `POST /premium/adaptive-path` returns 200 for Pro user with data
- [ ] `POST /premium/adaptive-path` returns 403 for Free/Premium users
- [ ] `POST /premium/adaptive-path` returns 422 for users with < 2 quizzes
- [ ] `POST /premium/adaptive-path` returns 429 when ceiling reached
- [ ] `POST /premium/adaptive-path` returns 503 when LLM unavailable
- [ ] `GET /premium/usage` returns usage summary for Pro users
- [ ] `GET /premium/usage/details` returns paginated usage records
- [ ] Phase 1 APIs (`/chapters/*`, `/quizzes/*`, `/progress/*`) unaffected
- [ ] All tests pass with mocked LLM (zero real API calls in tests)
- [ ] Coverage >= 80%
