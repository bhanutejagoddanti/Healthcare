from .base import AuthedAPITestCase


class PatientTests(AuthedAPITestCase):
    def setUp(self):
        self.user = self.auth()

    def test_crud(self):
        res = self.client.post("/api/patients/", self.patient_payload(), format="json")
        self.assertEqual(res.status_code, 201, res.data)
        pid = res.data["id"]
        self.assertEqual(res.data["created_by"], self.user["id"])

        res = self.client.get("/api/patients/")
        self.assertEqual(res.data["count"], 1)

        res = self.client.get(f"/api/patients/{pid}/")
        self.assertEqual(res.data["name"], "John Doe")

        res = self.client.put(f"/api/patients/{pid}/",
                              self.patient_payload(name="John Updated", phone="+1 555 123 4567"),
                              format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["name"], "John Updated")

        self.assertEqual(self.client.delete(f"/api/patients/{pid}/").status_code, 204)
        self.assertEqual(self.client.get(f"/api/patients/{pid}/").status_code, 404)

    def test_validation(self):
        res = self.client.post("/api/patients/",
                               self.patient_payload(date_of_birth="2999-01-01", gender="x", phone="abc"),
                               format="json")
        self.assertEqual(res.status_code, 400)
        self.assertTrue({"date_of_birth", "gender", "phone"} <= set(res.data["errors"]))

    def test_users_only_see_their_own_patients(self):
        pid = self.client.post("/api/patients/", self.patient_payload(), format="json").data["id"]
        self.auth("bob@example.com", "Bob")
        self.assertEqual(self.client.get("/api/patients/").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/patients/{pid}/").status_code, 404)
        self.assertEqual(self.client.put(f"/api/patients/{pid}/", self.patient_payload(),
                                         format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/patients/{pid}/").status_code, 404)
