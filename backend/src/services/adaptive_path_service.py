"""
AdaptivePathService — orchestrates learning profile aggregation and LLM-powered
path generation. FR-004: Explicit user initiation only.
"""
import json
import logging
from datetime import datetime, timezone
from uuid import UUID

from src.schemas.learning_profile import (
    ChapterProgressEntry,
    LearningProfile,
    QuizScoreEntry,
)
from src.schemas.premium import (
    AdaptivePathResponse,
    FocusPreference,
    RecommendedChapter,
)
from src.services.llm_service import LLMService, LLMServiceError, get_llm_service

logger = logging.getLogger(__name__)

MINIMUM_QUIZZES = 2
MASTERY_THRESHOLD = 90


class AdaptivePathService:
    """
    Builds a LearningProfile from quiz + progress data, then calls the LLM
    to generate a personalized learning path.
    """

    def __init__(self, llm_service: LLMService | None = None):
        self._llm = llm_service or get_llm_service()

    async def build_learning_profile(
        self,
        user_id: UUID,
        quiz_attempts: list,
        progress_records: list,
        chapters: list,
    ) -> LearningProfile:
        """
        Aggregate quiz_attempts and progress into a LearningProfile.
        Computed on-demand — not persisted (design decision D4).
        """
        # Build quiz scores: group by quiz_id, take best score
        quiz_scores_map: dict[UUID, dict] = {}
        for attempt in quiz_attempts:
            qid = attempt.quiz_id
            if qid not in quiz_scores_map:
                quiz_scores_map[qid] = {
                    "quiz_id": qid,
                    "chapter_id": attempt.quiz.chapter_id if hasattr(attempt, "quiz") and attempt.quiz else qid,
                    "chapter_title": attempt.quiz.chapter.title if hasattr(attempt, "quiz") and attempt.quiz and hasattr(attempt.quiz, "chapter") and attempt.quiz.chapter else "Unknown",
                    "best_score": attempt.score,
                    "attempts": 0,
                    "last_attempt_at": attempt.created_at,
                }
            entry = quiz_scores_map[qid]
            entry["attempts"] += 1
            if attempt.score > entry["best_score"]:
                entry["best_score"] = attempt.score
            if attempt.created_at > entry["last_attempt_at"]:
                entry["last_attempt_at"] = attempt.created_at

        quiz_scores = [QuizScoreEntry(**v) for v in quiz_scores_map.values()]

        # Build chapter progress
        chapter_map = {ch.id: ch for ch in chapters}
        chapter_progress = []
        time_spent: dict[str, float] = {}
        for prog in progress_records:
            ch = chapter_map.get(prog.chapter_id)
            title = ch.title if ch else "Unknown"
            # Estimate time spent from started_at → completed_at or last_accessed
            minutes = 0.0
            if prog.started_at:
                end = prog.completed_at or prog.last_accessed
                if end:
                    diff = (end - prog.started_at).total_seconds() / 60.0
                    minutes = max(0.0, diff)
            chapter_progress.append(ChapterProgressEntry(
                chapter_id=prog.chapter_id,
                chapter_title=title,
                status=prog.status.value if hasattr(prog.status, "value") else str(prog.status),
                time_spent_minutes=round(minutes, 1),
            ))
            time_spent[str(prog.chapter_id)] = round(minutes, 1)

        # Compute aggregates
        all_scores = [qs.best_score for qs in quiz_scores]
        average_score = sum(all_scores) / len(all_scores) if all_scores else 0.0
        struggle_areas = [qs.chapter_title for qs in quiz_scores if qs.best_score < 70]
        strengths = [qs.chapter_title for qs in quiz_scores if qs.best_score >= 90]

        return LearningProfile(
            user_id=user_id,
            quiz_scores=quiz_scores,
            chapter_progress=chapter_progress,
            total_quizzes_taken=len(quiz_attempts),
            average_score=round(average_score, 1),
            struggle_areas=struggle_areas,
            strengths=strengths,
            time_spent=time_spent,
        )

    def _build_system_prompt(self) -> str:
        """Structured system prompt for the LLM (research.md R8)."""
        return (
            "You are an educational tutor analyzing student performance data. "
            "Based on the student's quiz results, chapter progress, and course structure, "
            "generate a personalized learning path.\n\n"
            "Return ONLY valid JSON with this exact schema:\n"
            "{\n"
            '  "recommended_chapters": [{"chapter_id": "uuid", "chapter_title": "string", "priority": int, "reason": "string"}],\n'
            '  "focus_areas": ["string"],\n'
            '  "estimated_study_time_minutes": int,\n'
            '  "reasoning": "string"\n'
            "}\n\n"
            "Guidelines:\n"
            "- Prioritize chapters where the student scored below 70%\n"
            "- Consider prerequisite dependencies between chapters\n"
            "- Estimate study time based on chapter difficulty and student performance\n"
            "- Provide clear, encouraging reasoning\n"
            "- If all scores are 90%+, congratulate and suggest advanced challenges"
        )

    def _build_user_message(
        self, profile: LearningProfile, focus_preference: FocusPreference
    ) -> str:
        """Build user message with student data."""
        quiz_data = [
            {
                "chapter": qs.chapter_title,
                "best_score": qs.best_score,
                "attempts": qs.attempts,
            }
            for qs in profile.quiz_scores
        ]
        progress_data = [
            {
                "chapter": cp.chapter_title,
                "status": cp.status,
                "time_spent_minutes": cp.time_spent_minutes,
            }
            for cp in profile.chapter_progress
        ]
        return (
            f"Student performance data:\n"
            f"- Focus preference: {focus_preference.value}\n"
            f"- Average score: {profile.average_score}%\n"
            f"- Quiz results: {json.dumps(quiz_data)}\n"
            f"- Chapter progress: {json.dumps(progress_data)}\n"
            f"- Struggle areas: {profile.struggle_areas}\n"
            f"- Strengths: {profile.strengths}\n\n"
            f"Generate a personalized learning path."
        )

    async def generate_path(
        self,
        user_id: UUID,
        focus_preference: FocusPreference = FocusPreference.WEAKEST_AREAS,
        quiz_attempts: list | None = None,
        progress_records: list | None = None,
        chapters: list | None = None,
    ) -> AdaptivePathResponse:
        """
        Orchestrate: validate data → build profile → check mastery → LLM call → return.

        Raises:
            LLMServiceError: If LLM call fails.
            ValueError: If insufficient quiz data (caller should handle → 422).
        """
        quiz_attempts = quiz_attempts or []
        progress_records = progress_records or []
        chapters = chapters or []

        # Validate minimum quiz data
        unique_quizzes = {a.quiz_id for a in quiz_attempts}
        if len(unique_quizzes) < MINIMUM_QUIZZES:
            raise ValueError(
                f"Insufficient quiz data: {len(unique_quizzes)} quizzes completed, "
                f"minimum {MINIMUM_QUIZZES} required."
            )

        # Build learning profile
        profile = await self.build_learning_profile(
            user_id, quiz_attempts, progress_records, chapters
        )

        # Check mastery — all scores 90%+
        if profile.quiz_scores and all(
            qs.best_score >= MASTERY_THRESHOLD for qs in profile.quiz_scores
        ):
            return AdaptivePathResponse(
                recommended_chapters=[],
                focus_areas=[],
                estimated_study_time_minutes=0,
                reasoning=(
                    "Congratulations! You've mastered all assessed content with scores of 90% or above. "
                    "Consider exploring advanced topics or helping fellow students."
                ),
                generated_at=datetime.now(timezone.utc),
            )

        # Call LLM
        system_prompt = self._build_system_prompt()
        user_message = self._build_user_message(profile, focus_preference)
        llm_response = await self._llm.generate(system_prompt, user_message)

        # Parse LLM JSON response
        try:
            path_data = json.loads(llm_response.text)
        except json.JSONDecodeError as e:
            raise LLMServiceError(
                message=f"Failed to parse AI response: {str(e)}"
            ) from e

        # Build response
        recommended_chapters = [
            RecommendedChapter(**ch) for ch in path_data.get("recommended_chapters", [])
        ]

        return AdaptivePathResponse(
            recommended_chapters=recommended_chapters,
            focus_areas=path_data.get("focus_areas", []),
            estimated_study_time_minutes=path_data.get("estimated_study_time_minutes", 0),
            reasoning=path_data.get("reasoning", ""),
            generated_at=datetime.now(timezone.utc),
        )


# Singleton
_service: AdaptivePathService | None = None


def get_adaptive_path_service() -> AdaptivePathService:
    """Get or create singleton AdaptivePathService instance."""
    global _service
    if _service is None:
        _service = AdaptivePathService()
    return _service
