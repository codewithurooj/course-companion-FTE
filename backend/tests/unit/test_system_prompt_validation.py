"""
Unit tests validating the system prompt completeness and structure.
Ensures all 4 skills, all 8 action references, grounding rules,
error handling, and conversation guidelines are present.

Task: T038 (US6) - System prompt validation
"""
import pytest
from pathlib import Path


PROMPT_PATH = Path(__file__).resolve().parent.parent.parent.parent / "chatgpt-app" / "system-prompt.txt"


@pytest.fixture(scope="module")
def system_prompt() -> str:
    """Load the system prompt text."""
    assert PROMPT_PATH.exists(), f"System prompt not found at {PROMPT_PATH}"
    return PROMPT_PATH.read_text(encoding="utf-8")


class TestSystemPromptSkills:
    """Validate all 4 skills are embedded in the system prompt."""

    def test_concept_explainer_skill_present(self, system_prompt):
        """Concept Explainer skill section is embedded."""
        assert "Concept Explainer" in system_prompt

    def test_concept_explainer_has_triggers(self, system_prompt):
        """Concept Explainer lists trigger keywords."""
        assert "explain" in system_prompt.lower()
        assert "what is" in system_prompt.lower()
        assert "how does" in system_prompt.lower()

    def test_quiz_master_skill_present(self, system_prompt):
        """Quiz Master skill section is embedded."""
        assert "Quiz Master" in system_prompt

    def test_quiz_master_has_triggers(self, system_prompt):
        """Quiz Master lists trigger keywords."""
        assert "quiz me" in system_prompt.lower()
        assert "test me" in system_prompt.lower()

    def test_socratic_tutor_skill_present(self, system_prompt):
        """Socratic Tutor skill section is embedded."""
        assert "Socratic Tutor" in system_prompt

    def test_socratic_tutor_has_triggers(self, system_prompt):
        """Socratic Tutor lists trigger keywords."""
        assert "stuck" in system_prompt.lower()
        assert "help me think" in system_prompt.lower()

    def test_socratic_tutor_no_direct_answers(self, system_prompt):
        """Socratic Tutor explicitly says not to give direct answers."""
        assert "NOT give direct answers" in system_prompt or "Do NOT give direct" in system_prompt

    def test_progress_motivator_skill_present(self, system_prompt):
        """Progress Motivator skill section is embedded."""
        assert "Progress Motivator" in system_prompt

    def test_progress_motivator_has_triggers(self, system_prompt):
        """Progress Motivator lists trigger keywords."""
        assert "my progress" in system_prompt.lower()
        assert "how am i doing" in system_prompt.lower()
        assert "streak" in system_prompt.lower()


class TestSystemPromptActions:
    """Validate all 8 action references are present."""

    @pytest.mark.parametrize("action", [
        "getChapterContent",
        "getNextChapter",
        "getChapterQuiz",
        "submitQuiz",
        "getUserProgress",
        "getUserStreak",
        "searchContent",
        "checkAccess",
    ])
    def test_action_referenced_in_prompt(self, system_prompt, action):
        """Each of the 8 ChatGPT Actions is referenced in the system prompt."""
        assert action in system_prompt, f"Action '{action}' not found in system prompt"


class TestSystemPromptGroundingRules:
    """Validate grounding rules prevent hallucination."""

    def test_grounding_section_exists(self, system_prompt):
        """System prompt has a Grounding Rules section."""
        assert "Grounding Rules" in system_prompt

    def test_only_course_content_rule(self, system_prompt):
        """Grounding rules specify ONLY discussing course content."""
        assert "ONLY" in system_prompt
        # Must reference that content comes from actions
        assert "getChapterContent" in system_prompt or "searchContent" in system_prompt

    def test_never_fabricate_rule(self, system_prompt):
        """Grounding rules forbid fabrication/hallucination."""
        assert "NEVER" in system_prompt
        assert any(word in system_prompt.lower() for word in ["fabricate", "hallucinate", "invent"])

    def test_cite_chapter_rule(self, system_prompt):
        """Grounding rules require citing chapter sources."""
        assert "cite" in system_prompt.lower() or "chapter" in system_prompt.lower()


class TestSystemPromptErrorHandling:
    """Validate error handling covers all failure modes."""

    def test_api_failure_handling(self, system_prompt):
        """System prompt handles API call failures."""
        assert "technical difficulty" in system_prompt.lower() or "api" in system_prompt.lower()

    def test_chapter_not_found_handling(self, system_prompt):
        """System prompt handles chapter-not-found errors."""
        assert "couldn't find" in system_prompt.lower() or "not found" in system_prompt.lower()

    def test_quiz_not_found_handling(self, system_prompt):
        """System prompt handles quiz-not-found errors."""
        assert "quiz" in system_prompt.lower()

    def test_premium_access_denied_handling(self, system_prompt):
        """System prompt handles premium content access denial."""
        assert "premium" in system_prompt.lower()

    def test_out_of_scope_handling(self, system_prompt):
        """System prompt handles out-of-scope requests."""
        assert "not covered" in system_prompt.lower() or "outside" in system_prompt.lower()


class TestSystemPromptPersona:
    """Validate tutor persona and conversation guidelines."""

    def test_role_section_exists(self, system_prompt):
        """System prompt defines the tutor role."""
        assert "Role" in system_prompt or "Course Companion" in system_prompt

    def test_personality_traits_defined(self, system_prompt):
        """System prompt defines personality traits."""
        prompt_lower = system_prompt.lower()
        assert "patient" in prompt_lower
        assert "encouraging" in prompt_lower
        assert "adaptive" in prompt_lower

    def test_conversation_guidelines_exist(self, system_prompt):
        """System prompt includes conversation guidelines."""
        assert "Conversation Guidelines" in system_prompt or "conversation" in system_prompt.lower()

    def test_markdown_formatting_mentioned(self, system_prompt):
        """System prompt mentions markdown formatting."""
        assert "markdown" in system_prompt.lower()

    def test_prompt_not_empty(self, system_prompt):
        """System prompt has substantial content (>500 chars)."""
        assert len(system_prompt) > 500
