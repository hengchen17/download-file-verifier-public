import argparse
import hashlib
import os
import sys
from pathlib import Path

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey,
    MLDSA65PublicKey,
)


ED25519 = "ed25519"
ML_DSA_65 = "ml-dsa-65"
ALGORITHMS = (ED25519, ML_DSA_65)
PrivateKey = Ed25519PrivateKey | MLDSA65PrivateKey
PublicKey = Ed25519PublicKey | MLDSA65PublicKey
PUBLIC_KEY_TYPES = {ED25519: Ed25519PublicKey, ML_DSA_65: MLDSA65PublicKey}


def sign_file(path: str | Path, private_key: PrivateKey) -> bytes:
    return private_key.sign(Path(path).read_bytes())


def verify_file(
    path: str | Path, signature: bytes, public_key: PublicKey
) -> bool:
    data = Path(path).read_bytes()
    try:
        public_key.verify(signature, data)
    except InvalidSignature:
        return False
    return True


def load_public_key(path: Path, algorithm: str) -> PublicKey:
    return PUBLIC_KEY_TYPES[algorithm].from_public_bytes(path.read_bytes())


def load_private_key(path: Path, algorithm: str) -> PrivateKey:
    data = path.read_bytes()
    if algorithm == ED25519:
        return Ed25519PrivateKey.from_private_bytes(data)
    try:
        private_key = serialization.load_pem_private_key(data, password=None)
    except TypeError as exc:
        raise ValueError("Expected an unencrypted ML-DSA-65 private key.") from exc
    if not isinstance(private_key, MLDSA65PrivateKey):
        raise ValueError("Expected an ML-DSA-65 private key.")
    return private_key


def write_new(path: Path, data: bytes, mode: int = 0o666) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(data)
    except OSError:
        path.unlink()
        raise


def generate_keypair(
    private_path: Path, public_path: Path, algorithm: str = ED25519
) -> None:
    if algorithm == ED25519:
        private_key = Ed25519PrivateKey.generate()
        private_bytes = private_key.private_bytes_raw()
    else:
        private_key = MLDSA65PrivateKey.generate()
        private_bytes = private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    public_bytes = private_key.public_key().public_bytes_raw()
    write_new(private_path, private_bytes, mode=0o600)
    try:
        write_new(public_path, public_bytes)
    except OSError:
        private_path.unlink()
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sign and verify files with Ed25519 or ML-DSA-65.")
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser("keygen", help="create a new key pair")
    keygen.add_argument("private_key", type=Path)
    keygen.add_argument("public_key", type=Path)

    sign = commands.add_parser("sign", help="sign a file with a private key")
    sign.add_argument("file", type=Path)
    sign.add_argument("private_key", type=Path)
    sign.add_argument("signature", type=Path, nargs="?", help="defaults to FILE.sig")

    fingerprint = commands.add_parser("fingerprint", help="show a public key's SHA-256 fingerprint")
    fingerprint.add_argument("public_key", type=Path)

    verify = commands.add_parser("verify", help="verify a file with a trusted local public key")
    verify.add_argument("file", type=Path)
    verify.add_argument("signature", type=Path)
    verify.add_argument("public_key", type=Path)

    for command in (keygen, sign, fingerprint, verify):
        command.add_argument(
            "--algorithm", choices=ALGORITHMS, default=ED25519, help="defaults to ed25519"
        )

    args = parser.parse_args(argv)
    try:
        if args.command == "keygen":
            generate_keypair(args.private_key, args.public_key, args.algorithm)
        elif args.command == "sign":
            private_key = load_private_key(args.private_key, args.algorithm)
            signature_path = args.signature or args.file.with_name(args.file.name + ".sig")
            write_new(signature_path, sign_file(args.file, private_key))
        else:
            public_key = load_public_key(args.public_key, args.algorithm)
            if args.command == "fingerprint":
                print(hashlib.sha256(public_key.public_bytes_raw()).hexdigest())
            elif verify_file(args.file, args.signature.read_bytes(), public_key):
                print("Signature valid.")
            else:
                print("Signature invalid.", file=sys.stderr)
                return 1
    except (OSError, ValueError, UnsupportedAlgorithm) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
