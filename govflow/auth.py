"""OIDC bearer token validation; explicit, isolated development mode."""
import os
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)
ISSUER = "govflow-local"
AUDIENCE = "govflow-local-api"


@dataclass(frozen=True)
class Principal:
    subject: str
    roles: frozenset[str]


@lru_cache(maxsize=4)
def jwks_client(url: str):
    return jwt.PyJWKClient(url, timeout=5)


def principal(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Principal:
    if credentials is None:
        raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    token = credentials.credentials
    try:
        mode = os.getenv("GOVFLOW_AUTH_MODE", "oidc")
        if mode == "local":
            secret = os.environ["GOVFLOW_LOCAL_SECRET"]
            if len(secret) < 32 or secret.startswith("replace-with"):
                raise ValueError("Configure a strong local secret")
            claims = jwt.decode(token, secret, algorithms=["HS256"], issuer=ISSUER,
                                audience=AUDIENCE, options={"require": ["exp", "sub", "iss", "aud"]})
        elif mode == "oidc":
            url = os.environ["GOVFLOW_OIDC_JWKS_URL"]
            issuer = os.environ["GOVFLOW_OIDC_ISSUER"]
            if not (url.startswith("https://") and issuer.startswith("https://")):
                raise ValueError("OIDC requires HTTPS")
            key = jwks_client(url).get_signing_key_from_jwt(token).key
            claims = jwt.decode(token, key, algorithms=["RS256"], issuer=issuer,
                                audience=os.environ["GOVFLOW_OIDC_AUDIENCE"],
                                options={"require": ["exp", "sub", "iss", "aud"]})
        else:
            raise ValueError("Unsupported authentication mode")
        roles = claims.get("roles", [])
        if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
            raise ValueError("Invalid role claims")
        return Principal(claims["sub"], frozenset(roles))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Invalid or unconfigured bearer authentication",
                            headers={"WWW-Authenticate": "Bearer"}) from None


def require(*roles: str):
    def dependency(user: Principal = Depends(principal)) -> Principal:
        if not user.roles.intersection(roles):
            raise HTTPException(403, "Insufficient role")
        return user
    return dependency
