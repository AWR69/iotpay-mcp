import asyncio
import json
import os
import subprocess
import sys
import unittest

from iotpay_mcp_server.eudamed import verify_eudamed_udi_device_logic, verify_gs1_gtin_check_digit
from iotpay_mcp_server.gleif import validate_dora_ict_provider_logic, verify_iso17442_lei_mod97


class TestIotpayOpenCoreServer(unittest.TestCase):
    def test_deterministic_validators(self):
        self.assertTrue(verify_iso17442_lei_mod97("529900T8BM49AURSDO55"))
        self.assertFalse(verify_iso17442_lei_mod97("529900T8BM49AURSDO99"))
        self.assertTrue(verify_gs1_gtin_check_digit("04012345678901"))
        self.assertFalse(verify_gs1_gtin_check_digit("04012345678909"))

    def test_offline_tool_execution(self):
        os.environ["GLEIF_LIVE_LOOKUP_ENABLED"] = "false"
        os.environ["EUDAMED_LIVE_LOOKUP_ENABLED"] = "false"
        try:
            dora = asyncio.run(validate_dora_ict_provider_logic("529900T8BM49AURSDO55", ict_service_code="S17"))
            self.assertTrue(dora["isRoIReady"])
            self.assertEqual(dora["verificationMode"], "OFFLINE_MOD97_FALLBACK")

            eudamed = asyncio.run(verify_eudamed_udi_device_logic("04012345678901", actor_srn="DE-MF-000038894"))
            self.assertTrue(eudamed["isCompliantForProcurement"])
            self.assertEqual(eudamed["verificationMode"], "OFFLINE_SYNTAX_FALLBACK")
        finally:
            os.environ.pop("GLEIF_LIVE_LOOKUP_ENABLED", None)
            os.environ.pop("EUDAMED_LIVE_LOOKUP_ENABLED", None)

    def test_stdio_mcp_introspection(self):
        init_req = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "glama-test", "version": "1.0.0"},
            },
        })
        initialized_notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        list_req = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        stdin_payload = f"{init_req}\n{initialized_notif}\n{list_req}\n"

        proc = subprocess.run(
            [sys.executable, "-m", "iotpay_mcp_server.server"],
            input=stdin_payload,
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        tools_resp = next(m for m in lines if m.get("id") == 2)
        tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
        self.assertEqual(tool_names, {"validate_dora_ict_provider", "verify_eudamed_udi_device"})


if __name__ == "__main__":
    unittest.main()
