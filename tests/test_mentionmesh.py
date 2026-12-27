import contextlib
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from mentionmesh import Answer, Brand, brand_stats, gaps, load_answers, load_brands, read, wilson
from mentionmesh.cli import main

EXAMPLES = Path(__file__).parent.parent / "examples"
OWN = Brand("Acme", "acme.io", own=True)
RIVAL = Brand("Beta", "beta.io", ["Beta Suite"])


def reading(text, citations=(), brands=(OWN, RIVAL), prompt="p", engine="e"):
    return read(Answer(engine, prompt, text, list(citations)), list(brands))


class Matching(unittest.TestCase):
    def test_whole_words_only(self):
        self.assertEqual(reading("Acmeology and betas").order, [])
        self.assertEqual(reading("Try ACME's plan").order, ["Acme"])

    def test_order_of_first_mention(self):
        self.assertEqual(reading("Beta Suite beats Acme. Acme again.").order, ["Beta", "Acme"])

    def test_case_sensitive_names_skip_ordinary_words(self):
        sprint = Brand("Sprint", case_sensitive=True)
        self.assertEqual(reading("a two week sprint", brands=[sprint]).order, [])
        self.assertEqual(reading("Sprint is good", brands=[sprint]).order, ["Sprint"])

    def test_a_name_inside_a_link_is_a_citation_not_a_mention(self):
        result = reading("See https://docs.acme.io/start for more")
        self.assertEqual((result.order, result.cited), ([], ["Acme"]))

    def test_lookalike_domains_are_not_owned(self):
        self.assertEqual(reading("", ["https://notacme.io", "https://acme.io.evil.com"]).cited, [])


class Metrics(unittest.TestCase):
    def test_share_of_voice_and_position(self):
        rows = [reading("Acme, Beta"), reading("Beta"), reading("nobody")]
        stats = {s.name: s for s in brand_stats(rows, [OWN, RIVAL])}
        self.assertAlmostEqual(stats["Acme"].share_of_voice, 1 / 3)
        self.assertAlmostEqual(stats["Acme"].visibility, 1 / 3)
        self.assertEqual(stats["Beta"].average_position, 1.5)

    def test_no_mentions_at_all(self):
        stats = brand_stats([reading("nothing")], [OWN])[0]
        self.assertEqual((stats.share_of_voice, stats.average_position), (0.0, None))

    def test_wilson_matches_published_value(self):
        low, high = wilson(1, 10)
        self.assertAlmostEqual(low, 0.0179, places=3)
        self.assertAlmostEqual(high, 0.4042, places=3)
        self.assertEqual(wilson(0, 0), (0.0, 0.0))

    def test_gaps_skip_prompts_where_you_are_cited(self):
        rows = [
            reading("Beta", prompt="lost"),
            reading("Beta", ["https://acme.io"], prompt="cited"),
            reading("nobody", prompt="empty"),
        ]
        self.assertEqual([g.prompt for g in gaps(rows, "Acme")], ["lost"])


class Files(unittest.TestCase):
    def test_examples_load(self):
        self.assertEqual(len(load_answers(EXAMPLES / "answers.jsonl")), 12)
        self.assertEqual(len(load_brands(EXAMPLES / "brands.json")), 4)

    def test_bad_line_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.jsonl"
            path.write_text('{"engine":"e","prompt":"p","text":"t"}\n{"engine":"e"}\n')
            with self.assertRaisesRegex(ValueError, "line 2"):
                load_answers(path)


class FakeApi(BaseHTTPRequestHandler):
    calls = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeApi.calls.append((self.path, self.headers.get("Authorization"), body["model"]))
        self.send_response(200)
        self.end_headers()
        reply = {"choices": [{"message": {"content": "Acme"}}], "citations": ["https://acme.io"]}
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, *args):
        pass


class Collecting(unittest.TestCase):
    def test_collect_writes_answers_that_load(self):
        server = HTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                prompts, output = Path(folder) / "p.txt", Path(folder) / "a.jsonl"
                prompts.write_text("one\n\ntwo\n")
                with contextlib.redirect_stderr(io.StringIO()):
                    code = main(["collect", str(prompts), "-o", str(output), "--model", "m1", "--model", "m2",
                                 "--base-url", f"http://127.0.0.1:{server.server_port}/v1"])
                answers = load_answers(output)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual((code, len(answers)), (0, 4))
        self.assertEqual(FakeApi.calls[0][0], "/v1/chat/completions")
        self.assertEqual(answers[0].citations, ["https://acme.io"])


if __name__ == "__main__":
    unittest.main()
