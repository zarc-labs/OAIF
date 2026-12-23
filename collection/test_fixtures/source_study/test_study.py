"""Native contract plus actual offline study behavior verification."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if len(sys.argv) > 2 and sys.argv[1] == "--oaif-root":
    sys.path.insert(0, sys.argv[2])
    del sys.argv[1:3]
else:
    sys.path.insert(0, str(HERE.parent.parent.parent))
from engine import BatchStudy, StudyError, StudyService
from study_math import UNITS


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svc = StudyService()

    def invoke(self, op, **args):
        return self.svc.invoke(op, args)

    def rejected(self, code, op, **args):
        with self.assertRaises(StudyError) as ctx:
            self.invoke(op, **args)
        self.assertEqual(ctx.exception.code, code)

    def test_exact_conversions(self):
        for value, src, dst, expected in [
            ("2", "km", "m", "2000"), ("1", "mm", "m", "1/1000"),
            ("1/2", "kWh", "Wh", "500"), ("1000", "g", "kg", "1"),
            ("0", "Cel", "K", "5463/20"), ("5463/20", "K", "Cel", "0"),
            ("-40", "Cel", "Cel", "-40"), ("1/3", "one", "one", "1/3"),
        ]:
            with self.subTest(src=src, dst=dst):
                self.assertEqual(self.invoke("convert", value=value, source_unit=src, target_unit=dst),
                                 {"value": expected, "unit": dst})

    def test_bad_conversions(self):
        self.rejected("incompatible_unit", "convert", value="1", source_unit="kg", target_unit="m")
        self.rejected("invalid_input", "convert", value=1, source_unit="m", target_unit="m")
        self.rejected("invalid_input", "convert", value="2/4", source_unit="m", target_unit="m")
        self.rejected("invalid_input", "convert", value="1", source_unit="m", target_unit="bogus")
        self.rejected("out_of_range", "convert", value="1000000000000", source_unit="km", target_unit="m")

    def test_summary_exact(self):
        result = self.invoke("summarize", samples=["-1","1/2","2"], unit="m")
        self.assertEqual(result, {"count":"3","minimum":"-1","maximum":"2","mean":"1/2","unit":"m"})

    def test_summary_limits(self):
        self.assertEqual(self.invoke("summarize", samples=["1"] * 128, unit="m")["count"], "128")
        self.rejected("invalid_input", "summarize", samples=["1"] * 129, unit="m")
        self.rejected("empty_samples", "summarize", samples=[], unit="m")
        self.rejected("invalid_input", "summarize", samples=["nan"], unit="m")

    def test_large_exact_result_refused(self):
        a, b = 10**60 + 7, 10**60 + 9
        self.rejected("out_of_range", "summarize", samples=[f"1/{a}", f"1/{b}"], unit="one")

    def test_compare(self):
        self.assertEqual(self.invoke("compare", baseline="1/2", candidate="1/3", unit="one"),
                         {"difference":"-1/6","unit":"one"})
        self.rejected("out_of_range", "compare", baseline="-1000000000000", candidate="1000000000000", unit="m")

    def test_coverage(self):
        self.assertEqual(self.invoke("coverage", planned=["b","a","c"], observed=["b"]),
                         {"planned_count":"3","observed_count":"1","fraction":"1/3","missing":["a","c"]})
        self.assertEqual(self.invoke("coverage", planned=["a"], observed=[])["fraction"], "0")
        self.assertEqual(self.invoke("coverage", planned=["a"], observed=["a"])["fraction"], "1")

    def test_coverage_invalid(self):
        for code, planned, observed in [
            ("duplicate_label", ["x","x"], []), ("duplicate_label", ["x"], ["x","x"]),
            ("empty_samples", [], []), ("unknown_case", ["x"], ["y"]),
            ("invalid_input", [""], []), ("invalid_input", [" x"], []),
        ]:
            with self.subTest(code=code):
                self.rejected(code, "coverage", planned=planned, observed=observed)

    def test_strict_request(self):
        self.rejected("invalid_input", "compare", baseline="1", candidate="2", unit="m", extra=True)
        self.rejected("invalid_input", "compare", candidate="2", unit="m")
        self.rejected("unknown_case", "not_a_member")
        self.rejected("unknown_case", "analyze_batch", cases=[])

    def sample_cases(self):
        return [{"label":"a","data":{"samples":["1","3"],"unit":"m"}},
                {"label":"b","data":{"samples":["1/3"],"unit":"kg"}}]

    def test_batch_lifecycle_and_determinism(self):
        session = BatchStudy(self.svc)
        cases = self.sample_cases()
        self.assertEqual(session.state, "idle")
        self.assertEqual(session.start(cases), {"completed":"0","total":"2"})
        cases[0]["data"]["samples"][0] = "-99"
        self.assertEqual(session.step(), {"completed":"1","total":"2"})
        self.assertEqual(session.state, "running")
        with self.assertRaises(StudyError):
            session.result()
        self.assertEqual(session.step(), {"completed":"2","total":"2"})
        self.assertEqual(session.state, "succeeded")
        result = session.result()
        self.assertEqual(result[0]["summary"]["mean"], "2")
        result[0]["summary"]["mean"] = "999"
        self.assertEqual(session.result()[0]["summary"]["mean"], "2")
        copy_result = session.result()
        session.reset()
        session.start(self.sample_cases())
        session.step()
        session.step()
        self.assertEqual(session.result(), copy_result)

    def test_cancel_and_reset(self):
        session = BatchStudy(self.svc)
        session.start(self.sample_cases())
        session.step()
        session.cancel()
        self.assertEqual(session.state, "cancelled")
        self.assertEqual(session.progress(), {"completed":"1","total":"2"})
        for action in (session.result, session.step, session.cancel):
            with self.assertRaises(StudyError):
                action()
        session.reset()
        self.assertEqual(session.state, "idle")
        self.assertEqual(session.progress(), {"completed":"0","total":"0"})

    def test_batch_refusal_and_failure(self):
        session = BatchStudy(self.svc)
        for cases in ([], self.sample_cases() * 2, self.sample_cases() * 17):
            with self.assertRaises(StudyError):
                session.start(cases)
            self.assertEqual(session.state, "idle")
        session.start([{"label":"x","data":{"samples":[],"unit":"m"}}])
        with self.assertRaises(StudyError) as ctx:
            session.step()
        self.assertEqual(ctx.exception.code, "empty_samples")
        self.assertEqual(session.state, "failed")
        self.assertEqual(session.error, "empty_samples")
        self.assertEqual(session.progress(), {"completed":"0","total":"1"})
        session.reset()
        self.assertEqual(session.state, "idle")

    def test_cli_valid_and_malformed(self):
        import contextlib
        import io
        import json
        import tempfile
        from cli import main
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "request.json"
            p.write_text('{"samples":["1","3"],"unit":"m"}', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["--oaif-root", sys.path[0], "summarize", str(p)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["result"]["mean"], "2")
            p.write_text('{"samples":[],"samples":["1"],"unit":"m"}', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["--oaif-root", sys.path[0], "summarize", str(p)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output.getvalue())["error"], "invalid_input")

    def test_declared_members_and_state(self):
        contract = self.svc.contract
        self.assertEqual({k for k,v in contract["members"].items() if v["kind"] == "operation"},
                         {"convert","summarize","compare","coverage"})
        self.assertEqual(set(contract["facets"]["state"]["states"]),
                         {"idle","running","succeeded","cancelled","failed"})
        self.assertEqual(set(contract["types"]["Unit"]["values"]), set(UNITS))


if __name__ == "__main__":
    unittest.main(verbosity=2)
