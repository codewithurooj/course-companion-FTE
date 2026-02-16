"""
Models package — re-exports all models for convenient access and Alembic discovery.
"""
from src.models.base import Base
from src.models.user import User, SubscriptionTier
from src.models.course import Course
from src.models.chapter import Chapter
from src.models.content_version import ContentVersion
from src.models.quiz import Quiz, QuizType
from src.models.quiz_attempt import QuizAttempt
from src.models.user_position import UserPosition
from src.models.progress import Progress, ProgressStatus
from src.models.streak import Streak
from src.models.achievement import Achievement, AchievementConditionType, UserAchievement
from src.models.assessment_log import AssessmentLog

__all__ = [
    "Base",
    "User",
    "SubscriptionTier",
    "Course",
    "Chapter",
    "ContentVersion",
    "Quiz",
    "QuizType",
    "QuizAttempt",
    "UserPosition",
    "Progress",
    "ProgressStatus",
    "Streak",
    "Achievement",
    "AchievementConditionType",
    "UserAchievement",
    "AssessmentLog",
]
