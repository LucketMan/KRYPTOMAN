"""Run each component's built-in offline regression suite in a clean process."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


class ComponentSelfTests(unittest.TestCase):
    def _run_component(self, module, function, expected):
        code = (
            "import importlib,json; "
            f"m=importlib.import_module({module!r}); "
            f"r=m.{function}(); "
            "p=r.get('passed',0); f=r.get('failed',0); "
            "p=len(p) if isinstance(p,list) else int(p); "
            "f=len(f) if isinstance(f,list) else int(f); "
            "print(json.dumps({'passed':p,'failed':f,'failed_items':r.get('failed',[]),'ok':bool(r.get('ok',f==0))}))"
        )
        proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(result["ok"], proc.stdout + proc.stderr)
        self.assertEqual(result["failed"], 0, proc.stdout + proc.stderr)
        self.assertEqual(result["passed"], expected, proc.stdout + proc.stderr)

    def test_decisions_builtin_suite(self):
        self._run_component("decisions", "run_unified_self_tests", 12)

    def test_risk_builtin_suite(self):
        self._run_component("risk", "run_market_risk_self_tests", 13)

    @unittest.skip("Optional BLOCKCHAIN 26.9 has no built-in run_self_tests suite and is disabled by default.")
    def test_blockchain_builtin_suite(self):
        self._run_component("blockchain", "run_self_tests", 5)

    def test_orderbook_builtin_suite(self):
        proc = subprocess.run([sys.executable, "orderbook.py", "--self-test"],
                              cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        match = re.search(r"(\d+) passed, (\d+) failed", proc.stdout)
        self.assertIsNotNone(match, proc.stdout + proc.stderr)
        self.assertEqual((int(match.group(1)), int(match.group(2))), (41, 0))

    def test_memory_builtin_suite(self):
        self._run_component("memory", "run_self_tests", 23)

    def test_news_builtin_suite(self):
        self._run_component("news", "run_self_tests", 41)

    def test_telegram_builtin_suite(self):
        self._run_component("telegram", "self_test", 81)

    def test_main_temporal_builtin_suite(self):
        self._run_component("main", "_run_temporal_confirmation_self_tests", 23)

    def test_all_fifteen_runtime_modules_import_in_fresh_process(self):
        modules = ["adapter", "data_validator", "decisions", "fibonacci",
                   "main", "memory", "models", "emergency_risk", "microstructure", "news", "orderbook", "risk", "telegram", "whales"]
        if (ROOT / "blockchain.py").is_file():
            modules.insert(1, "blockchain")
        code = "import importlib; " + "; ".join(f"importlib.import_module({name!r})" for name in modules) + "; print('IMPORTS_OK')"
        proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("IMPORTS_OK", proc.stdout)

    def test_no_duplicate_literal_dictionary_keys_or_duplicate_top_level_definitions(self):
        for path in ROOT.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    seen = set()
                    for key in node.keys:
                        if isinstance(key, ast.Constant) and isinstance(key.value, (str, int, float, bytes)):
                            self.assertNotIn(key.value, seen, f"{path}:{node.lineno}: duplicate key {key.value!r}")
                            seen.add(key.value)
                if isinstance(node, (ast.Module, ast.ClassDef)):
                    names = set()
                    for child in node.body:
                        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                            self.assertNotIn(child.name, names, f"{path}:{child.lineno}: duplicate definition {child.name}")
                            names.add(child.name)

    def test_no_private_account_or_order_execution_endpoints_in_runtime_sources(self):
        forbidden = ("/v5/order/create", "/v5/position/list", "/v5/account/wallet-balance",
                     "BYBIT_API_SECRET", "BYBIT_API_KEY", "api_secret", "api_key",
                     "place_order(", "create_order(", "cancel_order(", "set_leverage(")
        source = "\n".join(path.read_text(encoding="utf-8") for path in ROOT.glob("*.py")
                              if not path.name.startswith("test_"))
        lowered = source.lower()
        for token in forbidden:
            self.assertNotIn(token.lower(), lowered, f"Forbidden private/trading interface found: {token}")


if __name__ == "__main__":
    unittest.main()