from rest_framework.test import APITestCase


class AuthedAPITestCase(APITestCase):
    password = "S3cure-Passw0rd!"

    def register(self, email="alice@example.com", name="Alice"):
        res = self.client.post(
            "/api/auth/register/",
            {"name": name, "email": email, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.data)
        return res.data

    def auth(self, email="alice@example.com", name="Alice"):
        data = self.register(email, name)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {data['access']}")
        return data["user"]

    def patient_payload(self, **kw):
        return {"name": "John Doe", "date_of_birth": "1990-05-01", "gender": "male", **kw}

    def doctor_payload(self, **kw):
        return {"name": "Jane Smith", "specialization": "Cardiology",
                "email": "jane.smith@hospital.org", "years_of_experience": 10, **kw}
