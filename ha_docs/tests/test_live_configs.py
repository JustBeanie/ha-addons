import json
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

import check_anchors
import live_configs


BASE = "https://github.com/example/docs/blob/main"
GOOD = {"description": f"📖 Docs: {BASE}/docs/page.md#heading"}
BAD = {"description": f"📖 Docs: {BASE}/docs/page.md#nowhere"}


class FakeSocket:
    """Home Assistant's side of the exchange, answering newest request first."""

    def __init__(self, configs, auth="auth_ok", drop_after=None):
        self.configs = configs
        self.replies = [{"type": "auth_required"}]
        self.auth = auth
        self.drop_after = drop_after
        self.outstanding = self.peak = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def send(self, raw):
        message = json.loads(raw)
        if message["type"] == "auth":
            self.replies.append({"type": self.auth})
            return
        self.outstanding += 1
        self.peak = max(self.peak, self.outstanding)
        assert message["type"] == message["entity_id"].split(".")[0] + "/config"
        config = self.configs.get(message["entity_id"])
        if config is None:
            self.replies.append({"id": message["id"], "type": "result", "success": False,
                                 "error": {"code": "not_found"}})
        else:
            self.replies.append({"id": message["id"], "type": "result", "success": True,
                                 "result": {"config": config}})

    async def recv(self):
        reply = self.replies.pop()
        if "id" in reply:
            if self.drop_after == 0:
                raise ConnectionError("dropped")
            if self.drop_after is not None:
                self.drop_after -= 1
            self.outstanding -= 1
        return json.dumps(reply)


def read(socket, entity_ids):
    module = types.SimpleNamespace(connect=lambda *args, **kwargs: socket)
    with mock.patch.dict(sys.modules, {"websockets": module}):
        return live_configs.read_live_configs("ws://ha", "secret-token", entity_ids)


class ReadLiveConfigsTests(unittest.TestCase):
    def test_replies_are_matched_by_id_and_missing_entities_left_out(self):
        socket = FakeSocket({"automation.a": {"alias": "A"}, "script.b": {"alias": "B"}})
        self.assertEqual(
            read(socket, ["automation.a", "script.b", "script.gone"]),
            {"automation.a": {"alias": "A"}, "script.b": {"alias": "B"}},
        )

    def test_a_large_instance_is_read_in_bounded_windows(self):
        ids = [f"script.s{index}" for index in range(live_configs.WINDOW * 2 + 5)]
        socket = FakeSocket({entity_id: {"alias": entity_id} for entity_id in ids})
        found = read(socket, ids)
        self.assertEqual(found, {entity_id: {"alias": entity_id} for entity_id in ids})
        self.assertEqual(socket.peak, live_configs.WINDOW)

    def test_failures_are_logged_without_the_token_and_keep_what_arrived(self):
        ids = ["script.a", "script.b", "script.c"]
        socket = FakeSocket({entity_id: {"alias": entity_id} for entity_id in ids}, drop_after=1)
        with self.assertLogs(live_configs.LOGGER, "WARNING") as logs:
            self.assertEqual(len(read(socket, ids)), 1)
        self.assertNotIn("secret-token", "".join(logs.output))
        with self.assertLogs(live_configs.LOGGER, "WARNING"):
            self.assertEqual(read(FakeSocket({}, auth="auth_invalid"), ids), {})


class Api:
    def __init__(self, files, live):
        self.files, self.live = files, live
        self.file_reads, self.services = [], []

    def entity_ids(self):
        return sorted(self.files)

    def live_configs(self, entity_ids):
        return self.live

    def get_config(self, entity_id):
        self.file_reads.append(entity_id)
        if self.files[entity_id] is None:
            raise check_anchors.CoreApiError("GET", entity_id, 404, "not found")
        return self.files[entity_id]

    def call_service(self, domain, service, data):
        self.services.append((service, data["issue_id"]))


class ScanUsesLiveConfigsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = pathlib.Path(tmp.name)
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "page.md").write_text("# Heading\n", encoding="utf-8")

    def scan(self, files, live):
        api = Api(files, live)
        failures = check_anchors.check_ha(self.repo, api, BASE, True, self.repo / "audit.jsonl")
        self.assertEqual(failures, 0)
        return api

    def test_a_valid_running_link_needs_no_file_read(self):
        api = self.scan({"script.x": GOOD}, {"script.x": GOOD})
        self.assertEqual(api.file_reads, [])
        self.assertEqual(api.services, [("remove", "ha_docs_link_script_x")])

    def test_a_repair_is_only_ever_raised_from_the_file(self):
        # Fixed in the file, not reloaded yet: no Repair.
        api = self.scan({"script.x": GOOD}, {"script.x": BAD})
        self.assertEqual(api.file_reads, ["script.x"])
        self.assertEqual(api.services, [("remove", "ha_docs_link_script_x")])
        # Broken in both.
        api = self.scan({"script.x": BAD}, {"script.x": BAD})
        self.assertEqual(api.file_reads, ["script.x"])
        self.assertEqual(api.services, [("create", "ha_docs_link_script_x")])

    def test_entities_without_a_running_configuration_are_read_from_the_file(self):
        api = self.scan({"script.bad": BAD, "script.gone": None, "script.ok": GOOD}, {})
        self.assertEqual(sorted(api.file_reads), ["script.bad", "script.gone", "script.ok"])
        self.assertEqual(api.services, [
            ("create", "ha_docs_link_script_bad"),
            ("remove", "ha_docs_link_script_gone"),
            ("remove", "ha_docs_link_script_ok"),
        ])


if __name__ == "__main__":
    unittest.main()
