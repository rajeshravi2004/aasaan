"""End-to-end test of the server wrapper and the pilot run, against a fake llama-server."""
import sys
import tempfile
import unittest
from pathlib import Path

from aasaan import pilot, runtime
from aasaan.serving import Server

FAKE = Path(__file__).with_name("fake_llama_server.py")


class FakeServer(Server):
    """Runs the fake server script instead of llama-server."""

    def command(self):
        # The base interpreter, not the venv launcher: on Windows the launcher starts Python as a
        # child process, and stopping the launcher would leave that child running.
        python = getattr(sys, "_base_executable", sys.executable)
        return [python, str(FAKE), "--port", str(self.port)]


class ServingTest(unittest.TestCase):
    def test_picks_a_free_port_when_another_program_has_8080(self):
        # Colab runs its own server on 8080; a fixed port made every model fail to start there.
        with tempfile.TemporaryDirectory() as tmp:
            server = FakeServer("fake", "no-model", parallel=1, log_path=str(Path(tmp) / "s.log")).start(timeout=60)
            try:
                self.assertNotIn(server.port, (0, 8080))
                self.assertEqual(server.chat([{"role": "user", "content": "hi"}]).error, "")
            finally:
                server.stop()

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = FakeServer("fake", "no-model", parallel=4, port=8099,
                                log_path=str(Path(cls.tmp.name) / "server.log"))
        cls.server.start(timeout=60)

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        cls.tmp.cleanup()

    def test_chat(self):
        reply = self.server.chat([{"role": "user", "content": "hi"}])
        self.assertIn("**Answer:** 820", reply.text)
        self.assertEqual((reply.completion_tokens, reply.tokens_per_second), (60, 42.0))
        self.assertEqual(reply.error, "")

    def test_pilot_run_scores_every_question(self):
        rows, summary = pilot.run(self.server, "fake", "student", speed_rounds=1)
        self.assertEqual(len(rows), len(pilot.PILOT))
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(by_id["ta-ap-sum"]["correct"])          # fake answer is 820
        self.assertFalse(by_id["en-tower"]["correct"])
        self.assertTrue(by_id["en-tower"]["arithmetic_ok"])
        self.assertFalse(by_id["ta-ap-sum"]["in_language"])     # English answer to a Tamil question
        self.assertEqual(summary["errors"], 0)
        self.assertEqual(summary["single_stream_tokens_per_second"], 42.0)
        self.assertGreater(summary["parallel_tokens_per_second"], 0)
        self.assertIn("tokens_per_100_chars_tamil", summary)


class ColabTest(unittest.TestCase):
    def test_results_are_kept_and_read_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "s.jsonl")
            self.assertEqual(runtime.read_jsonl(path), [])
            runtime.append_jsonl(path, [{"model": "a", "text": "விடை"}])
            runtime.append_jsonl(path, [{"model": "b"}])
            self.assertEqual([r["model"] for r in runtime.read_jsonl(path)], ["a", "b"])

    def test_llama_cpp_fits_big_models_on_one_gpu(self):
        command = Server("llama-server", "m.gguf").command()
        self.assertEqual(command[command.index("-ngl") + 1], "auto")


if __name__ == "__main__":
    unittest.main()
