import importlib
import os
import sys
import unittest
from pathlib import Path

from dotenv import dotenv_values


class TestConfigEnvironmentOverride(unittest.TestCase):
    def test_db_name_environment_value_wins_over_dotenv(self):
        root = Path(__file__).resolve().parent.parent
        module_name = "app.shared.config"
        environment_value = "snapandtrack_envtest"
        previous_environment_value = os.environ.get("DB_NAME")
        previous_module = sys.modules.get(module_name)

        try:
            os.environ["DB_NAME"] = environment_value
            sys.modules.pop(module_name, None)
            config = importlib.import_module(module_name)

            self.assertEqual(config.settings.db_name, environment_value)
            self.assertNotEqual(
                config.settings.db_name,
                dotenv_values(root / ".env").get("DB_NAME"),
            )
        finally:
            if previous_environment_value is None:
                os.environ.pop("DB_NAME", None)
            else:
                os.environ["DB_NAME"] = previous_environment_value
            sys.modules.pop(module_name, None)
            if previous_module is not None:
                sys.modules[module_name] = previous_module


if __name__ == "__main__":
    unittest.main()
