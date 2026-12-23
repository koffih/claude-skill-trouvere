#!/usr/bin/env python3
"""Offline checks of the two scripts: python3 tests/test_scripts.py"""
import os, sys, tempfile, unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import perplexity, scout


class Scout(unittest.TestCase):
    def test_bad_names_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("../x", "a/..", "-o/x", "https://evil/x", "a/b/c", "a b/c"):
                self.assertFalse(scout.clone_one(name, d)[1], name)
            self.assertEqual(os.listdir(d), [])

    def test_instruction_files_are_renamed(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sub", ".claude"))
            for f in ("CLAUDE.md", "sub/AGENTS.md", "sub/.claude/settings.json", "README.md"):
                open(os.path.join(d, f), "w").close()
            self.assertEqual(len(scout.neutralise(d)), 3)
            left = [f for _, dirs, files in os.walk(d) for f in dirs + files if f.lower() in scout.OBEYED]
            self.assertEqual(left, [])
            self.assertTrue(os.path.exists(os.path.join(d, "README.md")))

    def test_hostile_name_collision(self):
        with tempfile.TemporaryDirectory() as d:
            for f in (".claude/a", ".claude.untrusted/b", "sub/CLAUDE.md"):
                os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
                open(os.path.join(d, f), "w").close()
            scout.neutralise(d)
            left = [f for _, dirs, files in os.walk(d) for f in dirs + files if f.lower() in scout.OBEYED]
            self.assertEqual(left, [])
            self.assertTrue(os.path.exists(os.path.join(d, ".claude.untrusted", "b")))

    def test_failed_clone_leaves_nothing(self):
        def broken(name, part, dest):
            os.makedirs(part)
            raise OSError("boom")
        real, scout.fetch = scout.fetch, broken
        try:
            with tempfile.TemporaryDirectory() as d:
                self.assertFalse(scout.clone_one("a/b", d)[1])
                self.assertEqual(os.listdir(d), [])
        finally:
            scout.fetch = real

    def test_merge_ranks_repositories_found_by_several_queries(self):
        r = lambda n, s: {"fullName": n, "stargazersCount": s}
        got = scout.merge([[r("a/big", 900), r("a/both", 100), r("a/tiny", 1)], [r("a/both", 100)]], 50)
        self.assertEqual([d["fullName"] for d in got], ["a/both", "a/big"])


class Perplexity(unittest.TestCase):
    def test_render(self):
        text, sources, cost = perplexity.render({"output": [
            {"type": "search_results", "results": [{"url": "u"}, {"url": "u"}]},
            {"type": "message", "content": [{"text": "answer"}]}], "usage": {"cost": {"total_cost": 0.02}}})
        self.assertEqual((text, sources, cost), ("answer", ["u"], 0.02))

    def test_no_key_exits_2(self):
        os.environ.pop("PERPLEXITY_API_KEY", None)
        os.environ["PERPLEXITY_CLE_ENV"] = "/nonexistent"
        self.assertEqual(perplexity.main(["q"]), 2)
        self.assertEqual(perplexity.main(["q", "--effort"]), 1)


if __name__ == "__main__":
    unittest.main()
