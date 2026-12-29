import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "tools" / "token-meter" / "token_meter.py"
FIXTURE_HOME = pathlib.Path(__file__).resolve().parent / "fixtures" / "codex-home"


spec = importlib.util.spec_from_file_location("token_meter", MODULE_PATH)
token_meter = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = token_meter
spec.loader.exec_module(token_meter)


class TokenMeterTests(unittest.TestCase):
    def test_repeated_counter_does_not_recount_last_usage(self):
        previous = token_meter.TokenTotals(input=8, output=2, total=10)
        last = {"input_tokens": 8, "output_tokens": 2, "total_tokens": 10}
        info = {"last_token_usage": last, "total_token_usage": last}
        self.assertEqual(token_meter.usage_from_info(info, previous).total, 0)
        info["total_token_usage"] = {"total_tokens": 20}
        self.assertEqual(token_meter.usage_from_info(info, previous).total, 10)
        self.assertEqual(token_meter.usage_from_info({"last_token_usage": last}, previous).total, 10)

    @unittest.skipUnless(sys.version_info >= (3, 14), "stdlib Zstandard needs Python 3.14")
    def test_compressed_session_and_plain_copy_count_once(self):
        from compression import zstd
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "archived_sessions"
            root.mkdir()
            data = next(FIXTURE_HOME.rglob("sample.jsonl")).read_bytes()
            (root / "old.jsonl.zst").write_bytes(zstd.compress(data))
            args = token_meter.parse_args(["--codex-home", tmp, "--include-cwd", "oss-supporter"])
            self.assertEqual(token_meter.build_report(args)["tokens"]["total"], 175)
            (root / "copy.jsonl").write_bytes(data)
            report = token_meter.build_report(args)
            self.assertEqual(report["tokens"]["total"], 175)
            self.assertEqual(report["scan"]["sessions_matched"], 1)

    def test_unreadable_archive_is_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "sessions"
            root.mkdir()
            (root / "old.jsonl.zst").write_bytes(b"bad archive")
            report = token_meter.build_report(token_meter.parse_args(["--codex-home", tmp]))
            self.assertEqual(report["scan"]["warnings"], 1)
            self.assertEqual(report["tokens"]["total"], 0)

    def test_cwd_filters_never_appear_in_exports(self):
        args = token_meter.parse_args([
            "--codex-home", str(FIXTURE_HOME),
            "--include-cwd", "/work/oss-supporter",
            "--include-cwd-regex", "secret-project.*",
            "--since", "2026-05-20",
        ])
        report = token_meter.build_report(args)
        self.assertEqual(report["tokens"]["total"], 65)
        self.assertEqual(report["filters"], {
            "since": "2026-05-20", "until": None,
            "include_cwd_count": 1, "include_cwd_regex_count": 1,
        })
        for output in (json.dumps(report), token_meter.render_markdown(report), token_meter.render_console(report)):
            self.assertNotIn("/work/oss-supporter", output)
            self.assertNotIn("secret-project", output)

    def test_filters_by_cwd_and_aggregates_last_or_total_delta(self):
        args = token_meter.parse_args([
            "--codex-home",
            str(FIXTURE_HOME),
            "--include-cwd",
            "oss-supporter",
        ])

        report = token_meter.build_report(args)

        self.assertEqual(report["scan"]["sessions_matched"], 1)
        self.assertEqual(report["tokens"]["input"], 160)
        self.assertEqual(report["tokens"]["cached_input"], 40)
        self.assertEqual(report["tokens"]["output"], 15)
        self.assertEqual(report["tokens"]["reasoning_output"], 5)
        self.assertEqual(report["tokens"]["total"], 175)
        self.assertEqual(report["by_model"]["gpt-test"]["total"], 110)
        self.assertEqual(report["by_model"]["gpt-next"]["total"], 65)

    def test_date_filter_excludes_rows(self):
        args = token_meter.parse_args([
            "--codex-home",
            str(FIXTURE_HOME),
            "--include-cwd",
            "oss-supporter",
            "--since",
            "2026-05-21",
        ])

        report = token_meter.build_report(args)

        self.assertEqual(report["scan"]["sessions_matched"], 1)
        self.assertEqual(report["tokens"]["total"], 0)

    def test_date_filter_keeps_cumulative_delta_baseline(self):
        args = token_meter.parse_args([
            "--codex-home",
            str(FIXTURE_HOME),
            "--include-cwd",
            "oss-supporter",
            "--since",
            "2026-05-20",
        ])

        report = token_meter.build_report(args)

        self.assertEqual(report["scan"]["sessions_matched"], 1)
        self.assertEqual(report["tokens"]["input"], 60)
        self.assertEqual(report["tokens"]["cached_input"], 20)
        self.assertEqual(report["tokens"]["output"], 5)
        self.assertEqual(report["tokens"]["reasoning_output"], 1)
        self.assertEqual(report["tokens"]["total"], 65)


if __name__ == "__main__":
    unittest.main()
