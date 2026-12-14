import os
import sys
import time
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from fastapi.testclient import TestClient

from app.main import app
from app.shared import auth, db


class TestP55RateLimit(unittest.TestCase):
    def setUp(self):
        stamp = "{}-{}".format(int(time.time() * 1000000), id(self))
        self.login_email = "p55-login-{}@example.invalid".format(stamp)
        self.register_email = "p55-register-{}@example.invalid".format(stamp)
        self.login_user_id = auth.create_user("p5.5 test", self.login_email, "correct-password")
        self.client = TestClient(app, client=("198.51.100.55", 12345))

    def tearDown(self):
        db.execute("DELETE FROM users WHERE user_id = %s", (self.login_user_id,))
        db.execute("DELETE FROM users WHERE email = %s", (self.register_email,))
        self.client.close()

    def test_login_and_register_allow_normal_attempts_then_refuse_n_plus_one(self):
        login_token = self.client.get("/login").text.split('name="csrf_token" value="')[1].split('"')[0]
        login = self.client.post(
            "/login",
            data={"email": self.login_email, "password": "correct-password", "csrf_token": login_token},
            follow_redirects=False,
        )
        self.assertEqual(login.status_code, 303)

        for _ in range(4):
            response = self.client.post(
                "/login",
                data={"email": "missing@example.invalid", "password": "wrong", "csrf_token": login_token},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 401)
        limited_login = self.client.post(
            "/login",
            data={"email": "missing@example.invalid", "password": "wrong", "csrf_token": login_token},
            follow_redirects=False,
        )
        self.assertEqual(limited_login.status_code, 429)

        register_client = TestClient(app, client=("198.51.100.56", 12345))
        try:
            register_token = register_client.get("/register").text.split('name="csrf_token" value="')[1].split('"')[0]
            registration = register_client.post(
                "/register",
                data={
                    "name": "p5.5 test",
                    "email": self.register_email,
                    "password": "correct-password",
                    "password_confirm": "correct-password",
                    "csrf_token": register_token,
                },
                follow_redirects=False,
            )
            self.assertEqual(registration.status_code, 303)

            for _ in range(4):
                response = register_client.post(
                    "/register",
                    data={
                        "name": "p5.5 test",
                        "email": "invalid@example.invalid",
                        "password": "wrong",
                        "password_confirm": "mismatch",
                        "csrf_token": register_token,
                    },
                    follow_redirects=False,
                )
                self.assertEqual(response.status_code, 400)
            limited_register = register_client.post(
                "/register",
                data={
                    "name": "p5.5 test",
                    "email": "invalid@example.invalid",
                    "password": "wrong",
                    "password_confirm": "mismatch",
                    "csrf_token": register_token,
                },
                follow_redirects=False,
            )
            self.assertEqual(limited_register.status_code, 429)
        finally:
            register_client.close()
