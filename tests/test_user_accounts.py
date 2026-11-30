"""Unit tests for CRISP account validation, password storage, and access control."""

import os
import tempfile
import unittest
from unittest.mock import patch

from components import user_accounts


class UserAccountsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(dir=os.path.join(user_accounts.BASE_DIR, "tmp"))
        self.database_patch = patch.object(
            user_accounts, "DATABASE_PATH", os.path.join(self.temp_dir.name, "accounts.sqlite3")
        )
        self.database_patch.start()
        self.legacy_patch = patch.object(user_accounts, "_legacy_credentials", return_value=None)
        self.legacy_patch.start()
        user_accounts.initialize_accounts()

    def tearDown(self):
        self.legacy_patch.stop()
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def register(self, username="researcher", email="researcher@example.org"):
        return user_accounts.register_user(
            "Test Researcher", email, username, "StrongPass123", "StrongPass123",
            "Example Institute", "Researcher", True,
        )

    def test_registration_hashes_password_and_authenticates(self):
        ok, message = self.register()
        self.assertTrue(ok, message)
        user = user_accounts.authenticate("researcher", "StrongPass123")
        self.assertIsNotNone(user)
        self.assertEqual(user["access_role"], "user")
        with user_accounts._db() as db:
            row = db.execute("SELECT password_hash FROM users WHERE username='researcher'").fetchone()
        self.assertNotEqual(row["password_hash"], "StrongPass123")
        self.assertTrue(row["password_hash"].startswith("scrypt$"))
        self.assertIsNone(user_accounts.authenticate("researcher", "wrong-password"))

    def test_duplicate_username_and_email_are_rejected(self):
        self.assertTrue(self.register()[0])
        self.assertIn("username is already registered", self.register(email="other@example.org")[1])
        self.assertIn("email address is already registered", self.register(username="another")[1])

    def test_registration_rejects_weak_or_unconfirmed_password(self):
        weak = user_accounts.register_user("Name", "a@example.org", "person", "weak", "weak", "Institute", "Role", True)
        unconfirmed = user_accounts.register_user("Name", "b@example.org", "person2", "StrongPass123", "Different123", "Institute", "Role", True)
        self.assertIn("at least 10 characters", weak[1])
        self.assertIn("do not match", unconfirmed[1])

    def test_existing_secrets_account_is_seeded_as_admin_without_overwriting(self):
        self.legacy_patch.stop()
        self.legacy_patch = patch.object(
            user_accounts, "_legacy_credentials", return_value=("legacy-admin", "LegacyPass123")
        )
        self.legacy_patch.start()
        user_accounts.initialize_accounts()
        admin = user_accounts.authenticate("legacy-admin", "LegacyPass123")
        self.assertIsNotNone(admin)
        self.assertEqual(admin["access_role"], "admin")

        self.legacy_patch.stop()
        self.legacy_patch = patch.object(
            user_accounts, "_legacy_credentials", return_value=("legacy-admin", "ChangedSecret123")
        )
        self.legacy_patch.start()
        user_accounts.initialize_accounts()
        self.assertIsNotNone(user_accounts.authenticate("legacy-admin", "LegacyPass123"))
        self.assertIsNone(user_accounts.authenticate("legacy-admin", "ChangedSecret123"))

    def test_deactivation_revokes_existing_sessions(self):
        self.assertTrue(self.register(username="administrator")[0])
        self.assertTrue(self.register(username="target", email="target@example.org")[0])
        admin = user_accounts.authenticate("administrator", "StrongPass123")
        target = user_accounts.authenticate("target", "StrongPass123")
        with user_accounts._db() as db:
            db.execute("UPDATE users SET access_role='admin' WHERE id=?", (admin["id"],))
        admin = user_accounts.authenticate("administrator", "StrongPass123")
        token = user_accounts.create_session(target["id"])
        ok, _ = user_accounts.update_user_access(admin["id"], target["id"], "user", False)
        self.assertTrue(ok)
        self.assertIsNone(user_accounts.session_user(token))
        ok, message = user_accounts.update_user_access(admin["id"], admin["id"], "user", True)
        self.assertFalse(ok)
        self.assertIn("cannot remove your own", message)


if __name__ == "__main__":
    unittest.main()
