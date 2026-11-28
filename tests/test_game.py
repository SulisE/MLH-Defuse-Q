"""Automated tests for DEFUSE THE Q! game engine and HTTP API."""

import json
import sys
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
import main as game_mod  # noqa: E402


class TestBombEngine(unittest.TestCase):
    def setUp(self):
        self.engine = game_mod.BombGameEngine()

    def test_full_defusal_flow(self):
        self.engine.start_mission("standard", api_key="")
        self.assertEqual(self.engine.status, "ARMED")
        self.assertEqual(len(self.engine.modules), 4)

        for mod in list(self.engine.modules):
            if mod["timingRule"] == "EVEN":
                self.engine.end_time = time.time() + 40
            elif mod["timingRule"] == "ODD":
                self.engine.end_time = time.time() + 41
            res = self.engine.submit_action(mod["kind"], mod["expected"])
            self.assertTrue(res["ok"], f"Failed on module {mod['kind']}: {res}")

        self.assertEqual(self.engine.status, "DEFUSED")
        self.assertEqual(self.engine.hw["glyphId"], 6)  # CHECKMARK

    def test_three_strikes_causes_explosion(self):
        self.engine.start_mission("training", api_key="")
        for i in range(3):
            mod = self.engine.modules[0]
            wrong = "999" if mod["kind"] == "cipher_keypad" else "INVALID_COLOR"
            res = self.engine.submit_action(mod["kind"], wrong)
            self.assertTrue(res["ok"])
            self.assertEqual(self.engine.strikes, i + 1)

        self.assertEqual(self.engine.status, "EXPLODED")
        self.assertEqual(self.engine.hw["glyphId"], 7)  # BOOM

    def test_manual_sanitization_hides_expected_answer(self):
        self.engine.start_mission("chaos", api_key="")
        state = self.engine.get_state()
        self.assertEqual(state["totalModules"], 5)
        for m in state["manualModules"]:
            self.assertNotIn("expected", m)
            self.assertTrue(len(m["rules"]) >= 2)


class TestHttpServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        game_mod.GAME.reset()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), game_mod.DefuseHttpHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _req(self, path, method="GET", body=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_health_and_static_assets(self):
        code, raw = self._req("/api/health")
        self.assertEqual(code, 200)
        payload = json.loads(raw)
        self.assertTrue(payload["ok"])

        for asset in ("/index.html", "/styles.css", "/app.js", "/sound.js"):
            c, txt = self._req(asset)
            self.assertEqual(c, 200)
            self.assertGreater(len(txt), 50)

    def test_mission_lifecycle_over_http(self):
        code, raw = self._req("/api/mission/start", method="POST", body={"difficulty": "training"})
        self.assertEqual(code, 200)
        st = json.loads(raw)["state"]
        self.assertEqual(st["status"], "ARMED")
        self.assertEqual(st["totalModules"], 3)

        code2, raw2 = self._req("/api/mission/reset", method="POST", body={})
        self.assertEqual(code2, 200)
        self.assertEqual(json.loads(raw2)["state"]["status"], "IDLE")


if __name__ == "__main__":
    unittest.main()
