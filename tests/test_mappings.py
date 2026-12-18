from .base import AuthedAPITestCase


class MappingTests(AuthedAPITestCase):
    def setUp(self):
        self.auth()
        self.pid = self.client.post("/api/patients/", self.patient_payload(), format="json").data["id"]
        self.did = self.client.post("/api/doctors/", self.doctor_payload(), format="json").data["id"]
        self.did2 = self.client.post("/api/doctors/", self.doctor_payload(name="Raj", email="raj@x.org"),
                                     format="json").data["id"]

    def assign(self, doctor):
        return self.client.post("/api/mappings/", {"patient": self.pid, "doctor": doctor}, format="json")

    def test_assign_list_get_delete(self):
        res = self.assign(self.did)
        self.assertEqual(res.status_code, 201, res.data)
        mid = res.data["id"]
        self.assign(self.did2)

        self.assertEqual(self.client.get("/api/mappings/").data["count"], 2)

        res = self.client.get(f"/api/mappings/{self.pid}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 2)
        self.assertEqual({d["id"] for d in res.data["doctors"]}, {self.did, self.did2})

        self.assertEqual(self.client.delete(f"/api/mappings/{mid}/").status_code, 204)
        self.assertEqual(self.client.get(f"/api/mappings/{self.pid}/").data["count"], 1)

    def test_duplicate_assignment_rejected(self):
        self.assign(self.did)
        res = self.assign(self.did)
        self.assertEqual(res.status_code, 400)
        self.assertIn("already assigned", res.data["message"])

    def test_invalid_ids(self):
        res = self.client.post("/api/mappings/", {"patient": 9999, "doctor": 9999}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertTrue({"patient", "doctor"} <= set(res.data["errors"]))
        self.assertEqual(self.client.get("/api/mappings/9999/").status_code, 404)
        self.assertEqual(self.client.delete("/api/mappings/9999/").status_code, 404)

    def test_cannot_touch_other_users_patients(self):
        mid = self.assign(self.did).data["id"]
        self.auth("bob@example.com", "Bob")
        self.assertEqual(self.client.get("/api/mappings/").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/mappings/{self.pid}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/mappings/{mid}/").status_code, 404)
        self.assertEqual(self.client.post("/api/mappings/", {"patient": self.pid, "doctor": self.did2},
                                          format="json").status_code, 400)
