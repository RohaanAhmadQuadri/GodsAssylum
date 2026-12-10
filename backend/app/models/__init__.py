# app/models/__init__.py
# Import all models so SQLAlchemy's metadata is populated and
# Alembic can detect them for migrations.

from app.models.user import User  # noqa: F401
from app.models.invitation import Invitation  # noqa: F401
from app.models.session import Session  # noqa: F401
from app.models.security_log import SecurityLog  # noqa: F401
from app.models.recovery_code import RecoveryCode  # noqa: F401
from app.models.password_reset import PasswordResetToken  # noqa: F401
from app.models.chat import GroupMessage, PrivateConversation, PrivateMessage  # noqa: F401
from app.models.arena import ArenaMatch  # noqa: F401
from app.models.multiplayer import MultiplayerRoom, MultiplayerPlayer  # noqa: F401
from app.models.gallery import GalleryPhoto  # noqa: F401
from app.models.code_battle import (  # noqa: F401
    CodeBattleMatch,
    CodeBattleQueue,
    CodeProblem,
    CodeSubmission,
)
from app.models.code_golf import (  # noqa: F401
    CodeGolfMatch,
    CodeGolfProblem,
    CodeGolfSubmission,
)
from app.models.bug_hunter import (  # noqa: F401
    BugHunterAttempt,
    BugHunterBlitzSession,
    BugHunterBossMatch,
    BugHunterChallenge,
    BugHunterDailyEntry,
    BugHunterDuelMatch,
    BugHunterDuelQueue,
    BugHunterDuelSubmission,
    BugHunterSubmission,
    BugHunterUserStats,
)
