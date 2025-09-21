import bcrypt
import hashlib
import hmac


def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())


def verify_password(plain_password: str, hash: bytes) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hash)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def verify_token_hash(hash: bytes, token: str) -> bool:
    token_hash = hash_token(token)
    return hmac.compare_digest(hash, token_hash)
