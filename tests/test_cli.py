import hashlib
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parents[1]
ORIGINAL = PROJECT / "examples" / "hello.txt"
MODIFIED = PROJECT / "examples" / "hello-modified.txt"


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(PROJECT / "file_verify.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def test_default_verifies_v1_fixtures(self):
        signature = ORIGINAL.with_suffix(".txt.sig")
        public = ORIGINAL.with_name("publisher.pub")
        self.run_cli("verify", ORIGINAL, signature, public)
        self.run_cli("verify", MODIFIED, signature, public, status=1)

    def test_mldsa_cli_round_trip(self):
        algorithm = ("--algorithm", "ml-dsa-65")
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            private = folder / "publisher.key"
            public = folder / "publisher.pub"
            signature = folder / "hello.txt.sig"
            self.run_cli("keygen", private, public, *algorithm)
            self.run_cli("sign", ORIGINAL, private, signature, *algorithm)

            fingerprint = self.run_cli("fingerprint", public, *algorithm)
            self.assertEqual(fingerprint.stdout.strip(), hashlib.sha256(public.read_bytes()).hexdigest())
            self.run_cli("verify", ORIGINAL, signature, public, *algorithm)
            self.run_cli("verify", MODIFIED, signature, public, *algorithm, status=1)

            wrong_public = folder / "wrong.pub"
            self.run_cli("keygen", folder / "wrong.key", wrong_public, *algorithm)
            self.run_cli("verify", ORIGINAL, signature, wrong_public, *algorithm, status=1)
            self.run_cli("verify", ORIGINAL, signature, public, status=2)
            self.run_cli("verify", ORIGINAL, signature, ORIGINAL.with_name("publisher.pub"), *algorithm, status=2)
            self.run_cli("sign", ORIGINAL, private, folder / "wrong.sig", status=2)

            signature.write_bytes(signature.read_bytes()[:-1])
            self.run_cli("verify", ORIGINAL, signature, public, *algorithm, status=1)
