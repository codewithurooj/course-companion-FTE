"""
Assessment service — grading orchestration, rate limiting, fallback, and cost logging.
"""
import asyncio
import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from fastapi import HTTPException

from src.models.user import User, SubscriptionTier
from src.schemas.assessment import AssessmentRequest, AssessmentResult
from src.services.llm_service import get_llm_service, LLMServiceError

logger = logging.getLogger(__name__)

# ─── Constants ────────────────────────────────────────────────────────────────

# Tiers allowed to use LLM assessment
ASSESSMENT_TIERS: set[SubscriptionTier] = {
    SubscriptionTier.PRO,
    SubscriptionTier.TEAM,
}

# Daily rate limits per tier
DAILY_LIMIT_PRO = 10
DAILY_LIMIT_TEAM = 20

# LLM timeout in seconds
LLM_TIMEOUT_SECONDS = 30

# Cost rates (Claude Sonnet: $3/1M input, $15/1M output)
INPUT_TOKEN_COST_PER_MILLION = Decimal("3")
OUTPUT_TOKEN_COST_PER_MILLION = Decimal("15")


# ─── Tier Checking (US2) ─────────────────────────────────────────────────────


def check_assessment_access(user: User) -> None:
    """
    Verify user has Pro or Team tier for LLM assessment.
    Raises HTTPException(403) with INSUFFICIENT_TIER if denied.
    """
    if user.subscription_tier not in ASSESSMENT_TIERS:
        raise HTTPException(
            status_code=403,
            detail={
                "error": {
                    "code": "INSUFFICIENT_TIER",
                    "message": (
                        "LLM-graded assessments require a Pro subscription ($19.99/mo). "
                        "Upgrade to access AI-powered evaluation."
                    ),
                    "details": {
                        "required_tier": "pro",
                        "current_tier": user.subscription_tier.value,
                        "upgrade_url": "/upgrade",
                    },
                }
            },
        )


# ─── Rate Limiting (US3) ─────────────────────────────────────────────────────


def get_tier_daily_limit(tier: SubscriptionTier) -> int:
    """Return daily assessment limit for the given tier."""
    if tier == SubscriptionTier.TEAM:
        return DAILY_LIMIT_TEAM
    return DAILY_LIMIT_PRO


async def get_daily_usage_count(user_id, db=None) -> int:
    """
    Count assessments submitted by user today (UTC).
    Placeholder — returns 0 until DB integration.
    """
    # TODO: Query assessment_logs table in Phase 5 (US3)
    return 0


def check_rate_limit(user: User, usage_count: int) -> int:
    """
    Check if user is within daily rate limit.
    Returns remaining assessments if under limit.
    Raises HTTPException(429) if limit reached.
    """
    limit = get_tier_daily_limit(user.subscription_tier)
    if usage_count >= limit:
        # Calculate next midnight UTC
        now = datetime.now(timezone.utc)
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        raise HTTPException(
            status_code=429,
            detail={
                "error": {
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": f"Daily assessment limit reached ({usage_count}/{limit}). Limit resets at midnight UTC.",
                    "details": {
                        "daily_limit": limit,
                        "used_today": usage_count,
                        "resets_at": tomorrow.isoformat().replace("+00:00", "Z"),
                    },
                }
            },
        )
    return limit - usage_count


# ─── Prompt Building (US1) ───────────────────────────────────────────────────


def build_assessment_prompt(
    question: str, rubric: str, max_points: int, student_answer: str
) -> tuple[str, str]:
    """
    Build system prompt and user message for LLM assessment grading.
    Returns (system_prompt, user_message).
    """
    system_prompt = (
        "You are an educational assessment grader. Evaluate the student's answer "
        "against the rubric. Return ONLY valid JSON with these fields:\n"
        f"- score: integer 0-{max_points}\n"
        "- feedback: constructive paragraph\n"
        "- strengths: array of strings\n"
        "- areas_to_improve: array of strings\n"
        "- model_answer: ideal answer string\n\n"
        "Be encouraging but honest. Grade based on rubric criteria, not style."
    )
    user_message = (
        f"Question: {question}\n"
        f"Rubric: {rubric}\n"
        f"Max Points: {max_points}\n"
        f"Student Answer: {student_answer}"
    )
    return system_prompt, user_message


# ─── Response Parsing (US1) ──────────────────────────────────────────────────


def parse_llm_response(raw_json: str, max_points: int) -> dict:
    """
    Parse LLM JSON response into assessment result dict.
    Clamps score to [0, max_points].
    Raises ValueError on unparseable input.
    """
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse LLM response as JSON: {e}") from e

    # Validate required fields
    required = {"score", "feedback", "strengths", "areas_to_improve", "model_answer"}
    missing = required - set(data.keys())
    if missing:
        raise ValueError(f"LLM response missing required fields: {missing}")

    # Clamp score to valid range
    score = data["score"]
    if not isinstance(score, (int, float)):
        raise ValueError(f"Score must be numeric, got {type(score).__name__}")
    data["score"] = max(0, min(int(score), max_points))

    return data


# ─── Question Hash (US1) ─────────────────────────────────────────────────────


def compute_question_hash(question: str) -> str:
    """Return SHA-256 hex digest of question text."""
    return hashlib.sha256(question.encode("utf-8")).hexdigest()


# ─── Fallback Evaluation (US4) ───────────────────────────────────────────────


def generate_fallback_evaluation(student_answer: str, max_points: int) -> dict:
    """
    Generate simplified rule-based evaluation when LLM is unavailable.
    Heuristic score proportional to answer length.
    """
    # Heuristic: score based on answer length (assumes ~500 chars is a good answer)
    answer_len = len(student_answer.strip())
    score_ratio = min(answer_len / 500.0, 1.0)
    score = max(1, min(int(score_ratio * max_points), max_points))

    return {
        "score": score,
        "feedback": (
            "This assessment was evaluated using a simplified method due to temporary "
            "LLM unavailability. For a detailed evaluation, please resubmit."
        ),
        "strengths": ["Answer was submitted"],
        "areas_to_improve": ["Resubmit for detailed LLM feedback"],
        "model_answer": "Please resubmit for a model answer.",
        "evaluation_method": "rule-based-fallback",
    }


# ─── Cost Calculation (US5) ──────────────────────────────────────────────────


def calculate_estimated_cost(input_tokens: int, output_tokens: int) -> Decimal:
    """Calculate estimated cost: (input_tokens * 3 + output_tokens * 15) / 1_000_000."""
    return (
        Decimal(input_tokens) * INPUT_TOKEN_COST_PER_MILLION
        + Decimal(output_tokens) * OUTPUT_TOKEN_COST_PER_MILLION
    ) / Decimal("1000000")


async def log_assessment(
    user_id,
    question: str,
    input_tokens: int,
    output_tokens: int,
    estimated_cost: Decimal,
    model_used: str,
    evaluation_method: str,
    score: int | None,
    max_points: int,
    db=None,
) -> None:
    """
    Log assessment to assessment_logs table.
    Placeholder — DB write implemented in Phase 7 (US5).
    """
    logger.info(
        "Assessment logged: user=%s method=%s tokens=%d cost=%s",
        user_id,
        evaluation_method,
        input_tokens + output_tokens,
        estimated_cost,
    )


# ─── Orchestrator (US1) ──────────────────────────────────────────────────────


async def grade_assessment(user: User, request: AssessmentRequest) -> AssessmentResult:
    """
    Full assessment grading orchestrator.
    1. Check tier access
    2. Check rate limit
    3. Build prompt and call LLM
    4. Parse response (or fallback)
    5. Log assessment
    6. Return result
    """
    # 1. Check tier
    check_assessment_access(user)

    # 2. Check rate limit
    usage_count = await get_daily_usage_count(user.id)
    remaining = check_rate_limit(user, usage_count)

    # 3. Build prompt and call LLM
    system_prompt, user_message = build_assessment_prompt(
        request.question, request.rubric, request.max_points, request.student_answer
    )

    evaluation_method = "llm"
    input_tokens = 0
    output_tokens = 0
    result_data = None

    try:
        llm_service = get_llm_service()
        llm_response = await asyncio.wait_for(
            llm_service.generate(system_prompt, user_message),
            timeout=LLM_TIMEOUT_SECONDS,
        )
        input_tokens = llm_response.input_tokens
        output_tokens = llm_response.output_tokens

        # 4. Parse response
        result_data = parse_llm_response(llm_response.text, request.max_points)
        result_data["evaluation_method"] = "llm"

    except (asyncio.TimeoutError, LLMServiceError, ValueError) as e:
        logger.warning("LLM assessment failed, using fallback: %s", str(e))
        result_data = generate_fallback_evaluation(request.student_answer, request.max_points)
        evaluation_method = "rule-based-fallback"
        input_tokens = 0
        output_tokens = 0

    # Remaining assessments (subtract 1 for the current one)
    remaining_after = max(0, remaining - 1)
    result_data["remaining_assessments"] = remaining_after

    # 5. Log assessment
    estimated_cost = calculate_estimated_cost(input_tokens, output_tokens)
    await log_assessment(
        user_id=user.id,
        question=request.question,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost=estimated_cost,
        model_used="claude-sonnet",
        evaluation_method=evaluation_method,
        score=result_data["score"],
        max_points=request.max_points,
    )

    # 6. Return result
    return AssessmentResult(**result_data)
