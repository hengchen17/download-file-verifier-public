import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from file_verify import sign_file, verify_file


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class FileVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        private_key = Ed25519PrivateKey.generate()
        cls.public_key = private_key.public_key()
        cls.original = EXAMPLES / "hello.txt"
        cls.signature = sign_file(cls.original, private_key)

    def test_original_file_passes(self):
        self.assertTrue(verify_file(self.original, self.signature, self.public_key))

    def test_modified_file_fails(self):
        modified = EXAMPLES / "hello-modified.txt"
        self.assertFalse(verify_file(modified, self.signature, self.public_key))

    def test_wrong_public_key_fails(self):
        wrong_key = Ed25519PrivateKey.generate().public_key()
        self.assertFalse(verify_file(self.original, self.signature, wrong_key))
