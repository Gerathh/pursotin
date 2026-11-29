"""Verify pickup access for the explicitly enabled localhost demo."""
import unittest
from unittest.mock import patch
import tilataulu as board


class PickupAccess(unittest.TestCase):
    def post(self, enabled, base="http://localhost:5000", **kwargs):
        with patch.object(board.os.path, "isfile", return_value=enabled):
            return board.app.test_client().post("/api/tulostin/999/noudettu", base_url=base, json={}, **kwargs)

    def test_demo_skips_challenge_but_checks_printer(self):
        response = self.post(True)
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("WWW-Authenticate", response.headers)

    def test_login_required_outside_local_demo(self):
        self.assertEqual(self.post(False).status_code, 401)
        self.assertEqual(self.post(True, "http://lab.example:5000").status_code, 401)
        self.assertEqual(self.post(True, environ_overrides={"REMOTE_ADDR":"192.0.2.7"}).status_code, 401)
        self.assertEqual(self.post(True, headers={"Origin":"http://other.example"}).status_code, 401)
