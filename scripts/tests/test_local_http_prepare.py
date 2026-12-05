"""New local HTTP-Prepare branch only. No AWS or database access."""
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("local_prepare_client", ROOT / "scripts/tlq_client.py")
CLIENT = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(CLIENT)


class LocalHttpPrepareTests(unittest.TestCase):
    def test_loopback_preparation_uses_no_aws_and_requires_local_database_ack(self):
        for database, success in (("tcss562_round_it", True), ("tcss562_sync_v2", False)):
            with self.subTest(database=database), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary); (directory / "responses").mkdir()
                csv = directory / "input.csv"; csv.touch()
                jar = directory / "input.jar"; jar.touch()
                CLIENT.write_json(directory / "run.json", {"runId": "run-local-http"})
                args = types.SimpleNamespace(round_mode=True, auth="none", profile="", csv=str(csv), jar=str(jar),
                    java="DO_NOT_CALL_JAVA", query_file="", batch_size="200", timeout="60",
                    prepare_url="http://127.0.0.1:12345/prepare", prepare_region="")
                for stage in ("transform", "load", "query"):
                    setattr(args, stage + "_url", "http://127.0.0.1:12345/" + stage)
                    setattr(args, stage + "_region", "")
                calls = []
                class Response:
                    code = 200
                    def __enter__(self): return self
                    def __exit__(self, *unused): pass
                    def read(self, limit):
                        return json.dumps(dict(status="PASSED", stage="COMPLETE", runId="run-local-http",
                            database=database, rulesVersion="teammate-payment-aggregates-v1", ddlElapsedMs=1)).encode()
                class Opener:
                    def open(self, request, timeout):
                        calls.append(request)
                        assert request.get_header("Authorization") is None
                        return Response()
                with patch.object(CLIENT, "aws_json", side_effect=AssertionError("AWS is forbidden")):
                    CLIENT.prepare(args, directory)
                    self.assertTrue(CLIENT.read_config(directory)["httpPreparation"])
                    self.assertFalse(CLIENT.read_config(directory)["cloudRoundMode"])
                    CLIENT.round_clock(types.SimpleNamespace(boundary="preparation-start"), directory)
                    request_args = types.SimpleNamespace(stage="prepare-round", batch_index=None, expected_count=None,
                        input=str(directory / "prepare-round-request.json"), query_name="")
                    with patch.object(CLIENT.urllib.request, "build_opener", return_value=Opener()):
                        if success:
                            CLIENT.request(request_args, directory)
                            CLIENT.round_clock(types.SimpleNamespace(boundary="tlq-start"), directory)
                        else:
                            with self.assertRaises(CLIENT.Failure): CLIENT.request(request_args, directory)
                            self.assertFalse((directory / "preparation.json").exists())
                self.assertEqual(1, len(calls))


if __name__ == "__main__": unittest.main()
