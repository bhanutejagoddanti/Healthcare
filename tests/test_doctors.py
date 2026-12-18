from .base import AuthedAPITestCase


class DoctorTests(AuthedAPITestCase):
    def setUp(self):
        self.auth()

    def test_crud(self):
        res = self.client.post("/api/doctors/", self.doctor_payload(), format="json")
        self.assertEqual(res.status_code, 201, res.data)
        did = res.data["id"]
        self.assertEqual(self.client.get("/api/doctors/").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/doctors/{did}/").status_code, 200)
        res = self.client.put(f"/api/doctors/{did}/",
                              self.doctor_payload(specialization="Neurology"), format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["specialization"], "Neurology")
        self.assertEqual(self.client.delete(f"/api/doctors/{did}/").status_code, 204)

    def test_duplicate_email_and_bad_experience(self):
        self.client.post("/api/doctors/", self.doctor_payload(), format="json")
        res = self.client.post("/api/doctors/",
                               self.doctor_payload(email="JANE.SMITH@hospital.org", years_of_experience=99),
                               format="json")
        self.assertEqual(res.status_code, 400)
        self.assertTrue({"email", "years_of_experience"} <= set(res.data["errors"]))

    def test_all_users_see_doctors_but_only_creator_modifies(self):
        did = self.client.post("/api/doctors/", self.doctor_payload(), format="json").data["id"]
        self.auth("bob@example.com", "Bob")
        self.assertEqual(self.client.get("/api/doctors/").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/doctors/{did}/").status_code, 200)
        self.assertEqual(self.client.put(f"/api/doctors/{did}/", self.doctor_payload(),
                                         format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/doctors/{did}/").status_code, 403)

    def test_filters(self):
        self.client.post("/api/doctors/", self.doctor_payload(), format="json")
        self.client.post("/api/doctors/", self.doctor_payload(name="Raj", email="raj@x.org",
                                                              specialization="Dermatology"), format="json")
        self.assertEqual(self.client.get("/api/doctors/?specialization=derm").data["count"], 1)
        self.assertEqual(self.client.get("/api/doctors/?search=jane").data["count"], 1)
