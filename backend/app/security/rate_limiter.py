from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

# Global limiter instance — used by all routers that need rate limiting
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

# Named rate limit strings used as decorators on specific endpoints
RATE_LOGIN = "5/minute"
RATE_REGISTER = "3/hour"
RATE_INVITATION_CREATE = "10/day"
RATE_MFA_VERIFY = "10/minute"
RATE_GENERAL_WRITE = "30/minute"
