import unittest
from unittest.mock import patch

import tilataulu as board


class DemoRoster(unittest.TestCase):
    def test_live_cards_use_demo_names_without_inventing_availability(self):
        with patch.dict(board.tilat, {"2":{"tila":"vapaa","nimi":"Custom","seen":1},
                                    "901":{"tila":"valmis","nimi":"Säde","seen":1}}, clear=True):
            devices = board.app.test_client().get("/api/tilat?simulator").get_json()
        self.assertEqual(set(devices), {"1","2","3","4"})
        self.assertEqual(devices["1"], {"nimi":"Säde","stale":False,"tila":"waiting"})
        self.assertEqual(devices["2"]["nimi"], "Custom")
        self.assertTrue(devices["2"]["stale"])
        self.assertEqual(devices["3"]["nimi"], "Loimu")
        self.assertEqual(devices["4"]["nimi"], "Usva")
