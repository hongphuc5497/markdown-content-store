"""Smoke test: package and entry-point modules import with dummy env."""
import importlib
import os
import unittest

os.environ.setdefault("SUPABASE_URL", "http://localhost:54321")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "dummy")


class ImportSmoke(unittest.TestCase):
    def test_modules_import(self):
        for name in ("src", "src.models", "src.crud"):
            importlib.import_module(name)


if __name__ == "__main__":
    unittest.main()
