import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CliJsonTests(unittest.TestCase):
    def test_stub_generate_json_stdout(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "marvinos_music",
                "generate",
                "--backend",
                "stub",
                "--caption",
                "cli json",
                "--duration",
                "1",
                "--json",
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        path = Path(payload["path"])
        self.assertTrue(path.is_absolute())
        self.assertTrue(path.is_file())
        path.unlink()
        self.assertEqual(proc.stdout.strip().count("\n"), 0)


if __name__ == "__main__":
    unittest.main()
