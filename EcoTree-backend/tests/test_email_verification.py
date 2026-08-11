import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import insert, select, update

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
from auth import gerar_hash_senha  # noqa: E402
from routes import users  # noqa: E402
from schemas import (  # noqa: E402
    ResendVerificationRequest,
    UserCreate,
    UserLogin,
    VerifyEmailRequest,
)
from verification_service import (  # noqa: E402
    MAX_ATTEMPTS,
    create_verification,
    utc_now,
)


ORIGINAL_DATABASE_URL = database.DATABASE_URL
ORIGINAL_DATABASE_FILE = database.DATABASE_FILE
ORIGINAL_ENVIRONMENT = database.ENVIRONMENT


class EmailVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "verification.db"
        database.configurar_banco_para_testes(
            database_url="",
            database_file=str(self.db_path),
            environment="development",
        )
        self.env = patch.dict(
            os.environ,
            {"ECOTREE_VERIFICATION_SECRET": "test-secret-with-enough-entropy"},
        )
        self.env.start()
        database.criar_tabelas()

    def tearDown(self):
        self.env.stop()
        database.configurar_banco_para_testes(
            database_url=ORIGINAL_DATABASE_URL,
            database_file=ORIGINAL_DATABASE_FILE,
            environment=ORIGINAL_ENVIRONMENT,
        )
        self.temp_dir.cleanup()

    def _register(self, email="new@example.com"):
        with patch("routes.users.send_verification_email") as sender:
            response = users.cadastrar_usuario(UserCreate(
                nome="New User", email=email, senha="secret12"
            ))
        return response, sender

    def _user(self, email="new@example.com"):
        return database.executar_select_um(
            select(database.users_table).where(database.users_table.c.email == email)
        )

    def _latest_verification(self, user_id):
        return database.executar_select_um(
            select(database.email_verifications_table)
            .where(database.email_verifications_table.c.user_id == user_id)
            .order_by(database.email_verifications_table.c.id.desc())
        )

    def test_new_user_is_unverified_and_code_is_not_plaintext(self):
        response, sender = self._register()
        user = self._user()
        record = self._latest_verification(user["id"])
        sent_code = sender.call_args.args[1]
        self.assertFalse(user["email_verified"])
        self.assertTrue(response["requires_email_verification"])
        self.assertNotEqual(record["code_digest"], sent_code)
        self.assertNotIn(sent_code, str(record))

    def test_correct_code_verifies_then_login_returns_jwt(self):
        _, sender = self._register()
        code = sender.call_args.args[1]
        result = users.verificar_email(VerifyEmailRequest(
            email="new@example.com", code=code
        ))
        self.assertEqual(result["message"], "E-mail verificado com sucesso.")
        self.assertTrue(self._user()["email_verified"])
        login = users.login_usuario(UserLogin(
            email="new@example.com", senha="secret12"
        ))
        self.assertTrue(login["access_token"])

    def test_unverified_login_is_forbidden(self):
        self._register()
        with self.assertRaises(HTTPException) as raised:
            users.login_usuario(UserLogin(
                email="new@example.com", senha="secret12"
            ))
        self.assertEqual(raised.exception.status_code, 403)
        self.assertEqual(raised.exception.detail["code"], "EMAIL_NOT_VERIFIED")

    def test_wrong_code_increments_attempts(self):
        self._register()
        with self.assertRaises(HTTPException) as raised:
            users.verificar_email(VerifyEmailRequest(
                email="new@example.com", code="000000"
            ))
        self.assertEqual(raised.exception.detail["code"], "INVALID_CODE")
        record = self._latest_verification(self._user()["id"])
        self.assertEqual(record["attempts"], 1)

    def test_attempts_are_limited(self):
        self._register()
        for _ in range(MAX_ATTEMPTS):
            with self.assertRaises(HTTPException):
                users.verificar_email(VerifyEmailRequest(
                    email="new@example.com", code="000000"
                ))
        record = self._latest_verification(self._user()["id"])
        self.assertEqual(record["attempts"], MAX_ATTEMPTS)

    def test_expired_code_is_rejected(self):
        self._register()
        user = self._user()
        with database.transacao() as conn:
            conn.execute(
                update(database.email_verifications_table)
                .where(database.email_verifications_table.c.user_id == user["id"])
                .values(expires_at=utc_now() - timedelta(seconds=1))
            )
        with self.assertRaises(HTTPException) as raised:
            users.verificar_email(VerifyEmailRequest(
                email="new@example.com", code="000000"
            ))
        self.assertEqual(raised.exception.detail["code"], "CODE_EXPIRED")

    def test_used_code_is_idempotent_after_success(self):
        _, sender = self._register()
        payload = VerifyEmailRequest(
            email="new@example.com", code=sender.call_args.args[1]
        )
        users.verificar_email(payload)
        self.assertEqual(
            users.verificar_email(payload)["message"],
            "E-mail verificado com sucesso.",
        )

    def test_resend_cooldown_and_unknown_email_have_same_response(self):
        self._register()
        with patch("routes.users.send_verification_email") as sender:
            pending = users.reenviar_verificacao(
                ResendVerificationRequest(email="new@example.com")
            )
            unknown = users.reenviar_verificacao(
                ResendVerificationRequest(email="missing@example.com")
            )
        self.assertEqual(pending, unknown)
        sender.assert_not_called()

    def test_resend_invalidates_previous_code(self):
        self._register()
        user = self._user()
        with database.transacao() as conn:
            conn.execute(
                update(database.email_verifications_table)
                .where(database.email_verifications_table.c.user_id == user["id"])
                .values(created_at=utc_now() - timedelta(seconds=61))
            )
        with patch("routes.users.send_verification_email") as sender:
            users.reenviar_verificacao(
                ResendVerificationRequest(email="new@example.com")
            )
        self.assertEqual(sender.call_count, 1)
        conn = sqlite3.connect(self.db_path)
        invalidated = conn.execute(
            "SELECT invalidated_at FROM email_verifications ORDER BY id LIMIT 1"
        ).fetchone()[0]
        conn.close()
        self.assertIsNotNone(invalidated)

    def test_email_failure_keeps_recoverable_account(self):
        with patch(
            "routes.users.send_verification_email",
            side_effect=users.EmailDeliveryError("temporary failure"),
        ):
            with self.assertRaises(HTTPException) as raised:
                users.cadastrar_usuario(UserCreate(
                    nome="New User",
                    email="new@example.com",
                    senha="secret12",
                ))
        self.assertEqual(raised.exception.status_code, 503)
        self.assertIsNotNone(self._user())


class ExistingUserMigrationTests(unittest.TestCase):
    def test_existing_user_is_backfilled_as_verified_idempotently(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "old.db"
            conn = sqlite3.connect(db_path)
            conn.execute(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, nome TEXT NOT NULL, "
                "email TEXT NOT NULL UNIQUE, senha TEXT NOT NULL, "
                "created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            conn.execute(
                "INSERT INTO users VALUES (1, 'Old', 'old@example.com', 'hash', "
                "CURRENT_TIMESTAMP)"
            )
            conn.commit()
            conn.close()
            database.configurar_banco_para_testes(
                database_url="", database_file=str(db_path), environment="development"
            )
            database.criar_tabelas()
            database.criar_tabelas()
            conn = sqlite3.connect(db_path)
            verified = conn.execute(
                "SELECT email_verified FROM users WHERE id = 1"
            ).fetchone()[0]
            migrations = conn.execute(
                "SELECT COUNT(*) FROM schema_migrations WHERE nome = ?",
                (database.MIGRATION_EMAIL_VERIFICATION,),
            ).fetchone()[0]
            conn.close()
            self.assertEqual(verified, 1)
            self.assertEqual(migrations, 1)
            database.configurar_banco_para_testes(
                database_url=ORIGINAL_DATABASE_URL,
                database_file=ORIGINAL_DATABASE_FILE,
                environment=ORIGINAL_ENVIRONMENT,
            )
