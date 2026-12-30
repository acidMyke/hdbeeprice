from hashlib import sha256

from sqlmodel import Session, col, select

from application.core.security import generate_session_token
from application.features.dev.models import DeveloperToken


def _hash_developer_token(token: str) -> str:
    # The token is 256 random bits, so it does not need a slow password hash
    return sha256(token.encode()).hexdigest()


def create_developer_token(session: Session, name: str) -> str:
    token = generate_session_token()
    session.add(DeveloperToken(name=name, hashed_token=_hash_developer_token(token)))
    session.commit()
    return token


def get_developer_token(session: Session, token: str) -> DeveloperToken | None:
    stmt = (
        select(DeveloperToken)
        .where(DeveloperToken.hashed_token == _hash_developer_token(token))
        .where(col(DeveloperToken.deleted_at).is_(None))
    )
    return session.exec(stmt).first()
