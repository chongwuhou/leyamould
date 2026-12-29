import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "content" / "publish_mould_api_batch.py"
SPEC = importlib.util.spec_from_file_location("publish_mould_api_batch_under_test", MODULE_PATH)
publisher = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(publisher)


PLAN = {
    "mode": "reviewed-editorial-fields-v1",
    "action": "plan",
    "slug": "cap-mould-repeat-trial-decision-checklist",
    "locale": "es",
    "field": "faq.question",
    "index": 2,
    "expectedQuestion": "old",
    "replacementQuestion": "new",
}


class ReviewedEditorialPublisherTests(unittest.TestCase):
    def test_plan_uses_path_token_payload_order_without_leaking_token(self):
        calls = []

        def fake_request(path, token, payload):
            calls.append((path, token, payload))
            return {"success": True, "action": "plan", "changed": 0, "publishRevision": 74}

        previous = publisher.request_json
        publisher.request_json = fake_request
        try:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                publisher.reviewed_editorial_fields_mode(dict(PLAN), "secret-token")
        finally:
            publisher.request_json = previous

        self.assertEqual(calls, [("/api/admin/blog-batch", "secret-token", PLAN)])
        self.assertNotIn("secret-token", output.getvalue())

    def test_approval_receipt_is_shaped_as_exact_apply_payload(self):
        receipt = {
            "approval": {
                "mode": "reviewed-editorial-fields-v1",
                "slug": PLAN["slug"],
                "locale": "es",
                "field": "faq.question",
                "index": 2,
                "expectedPublishRevision": 74,
                "expectedQuestion": PLAN["expectedQuestion"],
                "replacementQuestion": PLAN["replacementQuestion"],
                "postSha256": "a" * 64,
                "overrideSha256": "b" * 64,
            },
            "approvalDigest": "c" * 64,
        }
        applied = publisher.apply_reviewed_editorial_approval(
            dict(PLAN), json.dumps(receipt, ensure_ascii=False)
        )
        self.assertEqual(applied["action"], "apply")
        self.assertEqual(applied["approval"], receipt["approval"])
        self.assertEqual(applied["approvalDigest"], receipt["approvalDigest"])

    def test_main_plan_and_apply_route_through_separate_editorial_input(self):
        calls = []
        previous_request = publisher.request_json
        previous_argv = sys.argv[:]
        previous_env = dict(os.environ)
        try:
            def fake_request(path, token, payload):
                calls.append((path, token, payload))
                action = payload["action"]
                if action == "plan":
                    return {"success": True, "action": "plan", "changed": 0, "publishRevision": 74}
                return {"success": True, "action": "apply", "changed": 1, "publishRevision": 75}

            publisher.request_json = fake_request
            with tempfile.TemporaryDirectory() as temp:
                batch = Path(temp) / "plan.json"
                batch.write_text(json.dumps(PLAN), encoding="utf-8")
                output_file = Path(temp) / "github-output"
                os.environ["CLOUDFLARE_API_TOKEN"] = "secret-token"
                os.environ["GITHUB_OUTPUT"] = str(output_file)
                os.environ.pop("LEYA_REVIEWED_MEDIA_APPROVAL", None)
                os.environ.pop("LEYA_REVIEWED_EDITORIAL_APPROVAL", None)
                sys.argv = ["publish_mould_api_batch.py", str(batch)]
                with contextlib.redirect_stdout(io.StringIO()):
                    publisher.main()

                receipt = {
                    "approval": {
                        "mode": "reviewed-editorial-fields-v1",
                        "slug": PLAN["slug"],
                        "locale": "es",
                        "field": "faq.question",
                        "index": 2,
                        "expectedPublishRevision": 74,
                        "expectedQuestion": PLAN["expectedQuestion"],
                        "replacementQuestion": PLAN["replacementQuestion"],
                        "postSha256": "a" * 64,
                        "overrideSha256": "b" * 64,
                    },
                    "approvalDigest": "c" * 64,
                }
                os.environ["LEYA_REVIEWED_EDITORIAL_APPROVAL"] = json.dumps(receipt)
                with contextlib.redirect_stdout(io.StringIO()):
                    publisher.main()

                self.assertIn("build_required=true", output_file.read_text(encoding="utf-8"))
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][1], "secret-token")
            self.assertEqual(calls[0][2]["action"], "plan")
            self.assertEqual(calls[1][2]["action"], "apply")
            self.assertEqual(calls[1][2]["approvalDigest"], "c" * 64)
        finally:
            publisher.request_json = previous_request
            sys.argv = previous_argv
            os.environ.clear()
            os.environ.update(previous_env)


if __name__ == "__main__":
    unittest.main()
