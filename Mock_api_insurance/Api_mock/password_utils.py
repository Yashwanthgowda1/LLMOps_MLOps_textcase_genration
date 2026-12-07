
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

password_hash = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Securely hash a user's password using Argon2."""
    return password_hash.hash(plain_password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """Verify a password against its stored hash."""
    try:
        return password_hash.verify(plain_password, hashed_password)
    except (HashVerificationError, UnknownHashError):
        return False


def is_password_hash(stored_password: str) -> bool:
    return isinstance(stored_password, str) and stored_password.startswith("$argon2")
