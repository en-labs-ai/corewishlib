"""
JWT token creation and verification helpers.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from loguru import logger

try:
    import jwt
except ImportError:
    jwt = None


@dataclass
class AuthClaims:
    sub: str
    username: str = ""
    roles: List[str] = field(default_factory=list)
    token_type: str = "access"
    jti: str = field(default_factory=lambda: str(uuid4()))


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    refresh_expires_in: int


class JWTManager:
    """Create and validate JWT access and refresh tokens.

    Tokens always carry ``exp``, ``iat``, ``nbf`` and a unique ``jti``; decoding
    rejects tokens without ``exp``. ``extra_claims`` can add claims but never
    override the registered ones (``sub``, ``exp``, ``token_type``, ...).

    Args:
        secret_key: Signing key. For HS256 use at least 32 random bytes.
        leeway_seconds: Clock-skew tolerance applied when validating exp/nbf/iat.
    """

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        issuer: Optional[str] = None,
        audience: Optional[str] = None,
        access_token_expire_minutes: int = 30,
        refresh_token_expire_days: int = 7,
        leeway_seconds: int = 0,
    ):
        if jwt is None:
            raise ImportError("PyJWT is not installed. Install with: pip install corewishlib[auth]")
        if not secret_key:
            raise ValueError("secret_key must not be empty")
        if algorithm.startswith("HS") and len(secret_key.encode("utf-8")) < 32:
            logger.warning("JWT secret is shorter than 32 bytes; use a longer random key in production")

        self.secret_key = secret_key
        self.algorithm = algorithm
        self.issuer = issuer
        self.audience = audience
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days
        self.leeway_seconds = leeway_seconds

    def create_access_token(
        self,
        subject: str,
        username: str = "",
        roles: Optional[List[str]] = None,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> str:
        claims = AuthClaims(
            sub=subject,
            username=username,
            roles=roles or [],
            token_type="access",
        )
        return self._encode(
            claims=claims,
            expires_delta=timedelta(minutes=self.access_token_expire_minutes),
            extra_claims=extra_claims,
        )

    def create_refresh_token(
        self,
        subject: str,
        username: str = "",
        roles: Optional[List[str]] = None,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> str:
        claims = AuthClaims(
            sub=subject,
            username=username,
            roles=roles or [],
            token_type="refresh",
        )
        return self._encode(
            claims=claims,
            expires_delta=timedelta(days=self.refresh_token_expire_days),
            extra_claims=extra_claims,
        )

    def create_token_pair(
        self,
        subject: str,
        username: str = "",
        roles: Optional[List[str]] = None,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> TokenPair:
        return TokenPair(
            access_token=self.create_access_token(subject, username=username, roles=roles, extra_claims=extra_claims),
            refresh_token=self.create_refresh_token(subject, username=username, roles=roles, extra_claims=extra_claims),
            token_type="bearer",
            expires_in=self.access_token_expire_minutes * 60,
            refresh_expires_in=self.refresh_token_expire_days * 24 * 60 * 60,
        )

    def decode_token(self, token: str) -> Dict[str, Any]:
        options = {"verify_aud": self.audience is not None, "require": ["exp"]}
        kwargs: Dict[str, Any] = {
            "algorithms": [self.algorithm],
            "options": options,
            "leeway": self.leeway_seconds,
        }
        if self.audience is not None:
            kwargs["audience"] = self.audience
        if self.issuer is not None:
            kwargs["issuer"] = self.issuer
        return jwt.decode(token, self.secret_key, **kwargs)

    def verify_token(self, token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
        payload = self.decode_token(token)
        if expected_type is not None and payload.get("token_type") != expected_type:
            raise ValueError(f"Expected a {expected_type} token")
        return payload

    def try_decode(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            return self.decode_token(token)
        except Exception as exc:
            logger.debug(f"JWT decode failed: {exc}")
            return None

    def _encode(
        self,
        claims: AuthClaims,
        expires_delta: timedelta,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        # Extra claims go in first so they can never override registered claims.
        payload: Dict[str, Any] = dict(extra_claims or {})
        payload.update({
            "sub": claims.sub,
            "username": claims.username,
            "roles": claims.roles,
            "token_type": claims.token_type,
            "jti": claims.jti,
            "iat": now,
            "nbf": now,
            "exp": now + expires_delta,
        })
        if self.issuer is not None:
            payload["iss"] = self.issuer
        if self.audience is not None:
            payload["aud"] = self.audience
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
