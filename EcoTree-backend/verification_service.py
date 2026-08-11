import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import insert, select, update

from database import email_verifications_table, users_table


PURPOSE_VERIFY_EMAIL = "verify_email"
CODE_TTL = timedelta(minutes=10)
RESEND_COOLDOWN = timedelta(seconds=60)
MAX_ATTEMPTS = 5


class VerificationError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _secret() -> bytes:
    value = os.getenv("ECOTREE_VERIFICATION_SECRET", "").strip()
    if not value:
        raise VerificationError(
            "VERIFICATION_NOT_CONFIGURED",
            "A verificação de e-mail não está configurada no servidor.",
        )
    return value.encode("utf-8")


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def digest_code(code: str) -> str:
    return hmac.new(_secret(), code.encode("ascii"), hashlib.sha256).hexdigest()


def create_verification(conn, user_id: int, *, now: datetime | None = None):
    now = now or utc_now()
    code = generate_code()
    conn.execute(
        update(email_verifications_table)
        .where(
            email_verifications_table.c.user_id == user_id,
            email_verifications_table.c.purpose == PURPOSE_VERIFY_EMAIL,
            email_verifications_table.c.used_at.is_(None),
            email_verifications_table.c.invalidated_at.is_(None),
        )
        .values(invalidated_at=now)
    )
    result = conn.execute(insert(email_verifications_table).values(
        user_id=user_id,
        purpose=PURPOSE_VERIFY_EMAIL,
        code_digest=digest_code(code),
        created_at=now,
        expires_at=now + CODE_TTL,
        attempts=0,
    ))
    return result.inserted_primary_key[0], code


def may_resend(conn, user_id: int, *, now: datetime | None = None) -> bool:
    now = now or utc_now()
    latest = conn.execute(
        select(email_verifications_table.c.created_at)
        .where(
            email_verifications_table.c.user_id == user_id,
            email_verifications_table.c.purpose == PURPOSE_VERIFY_EMAIL,
        )
        .order_by(email_verifications_table.c.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    return latest is None or now - _aware(latest) >= RESEND_COOLDOWN


def verify_email(conn, user: dict, code: str, *, now: datetime | None = None):
    now = now or utc_now()
    if user["email_verified"]:
        return

    row = conn.execute(
        select(email_verifications_table)
        .where(
            email_verifications_table.c.user_id == user["id"],
            email_verifications_table.c.purpose == PURPOSE_VERIFY_EMAIL,
        )
        .order_by(email_verifications_table.c.created_at.desc())
        .limit(1)
    ).mappings().first()
    if row is None:
        raise VerificationError("CODE_NOT_FOUND", "Código de verificação inválido.")
    if row["used_at"] is not None:
        raise VerificationError("CODE_ALREADY_USED", "Este código já foi utilizado.")
    if row["invalidated_at"] is not None:
        raise VerificationError("CODE_INVALIDATED", "Este código não é mais válido.")
    if _aware(row["expires_at"]) <= now:
        raise VerificationError("CODE_EXPIRED", "Este código expirou. Solicite um novo.")
    if row["attempts"] >= MAX_ATTEMPTS:
        raise VerificationError(
            "TOO_MANY_ATTEMPTS",
            "Limite de tentativas excedido. Solicite um novo código.",
        )

    matches = hmac.compare_digest(row["code_digest"], digest_code(code))
    if not matches:
        attempts = row["attempts"] + 1
        conn.execute(
            update(email_verifications_table)
            .where(email_verifications_table.c.id == row["id"])
            .values(attempts=attempts)
        )
        if attempts >= MAX_ATTEMPTS:
            raise VerificationError(
                "TOO_MANY_ATTEMPTS",
                "Limite de tentativas excedido. Solicite um novo código.",
            )
        raise VerificationError("INVALID_CODE", "Código de verificação inválido.")

    conn.execute(
        update(email_verifications_table)
        .where(email_verifications_table.c.id == row["id"])
        .values(used_at=now)
    )
    conn.execute(
        update(users_table)
        .where(users_table.c.id == user["id"])
        .values(email_verified=True)
    )
