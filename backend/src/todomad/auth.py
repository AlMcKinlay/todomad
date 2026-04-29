"""Authentication seam — `current_user()` is the single source of user identity (NFR-A3).

V1 returns a hardcoded constant identity. V2 will replace this with real auth
lookup without touching call sites elsewhere in the codebase.
"""

from todomad.domain.models import User


def current_user() -> User:
    return User(id=1, name="self")
