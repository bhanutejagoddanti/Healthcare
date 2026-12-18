from .base import AuthedAPITestCase


class AuthTests(AuthedAPITestCase):
    def test_register_returns_user_and_tokens(self):
        data = self.register()
        self.assertEqual(data["user"]["email"], "alice@example.com")
        self.assertIn("access", data)
        self.assertNotIn("password", data["user"])

    def test_register_duplicate_email_case_insensitive(self):
        self.register()
        res = self.client.post("/api/auth/register/",
                               {"name": "A", "email": "ALICE@example.com", "password": self.password},
                               format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.data["errors"])

    def test_register_validation(self):
        res = self.client.post("/api/auth/register/",
                               {"name": "", "email": "bad", "password": "123"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.data["success"])
        self.assertTrue({"name", "email"} <= set(res.data["errors"]))

    def test_weak_password_rejected(self):
        res = self.client.post("/api/auth/register/",
                               {"name": "Bob", "email": "bob@example.com", "password": "password"},
                               format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.data["errors"])

    def test_login(self):
        self.register()
        res = self.client.post("/api/auth/login/",
                               {"email": "Alice@Example.com", "password": self.password}, format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_login_wrong_password(self):
        self.register()
        res = self.client.post("/api/auth/login/",
                               {"email": "alice@example.com", "password": "nope"}, format="json")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.data["message"], "Invalid email or password.")

    def test_protected_endpoints_require_token(self):
        for url in ("/api/patients/", "/api/doctors/", "/api/mappings/", "/api/mappings/1/"):
            self.assertEqual(self.client.get(url).status_code, 401, url)
