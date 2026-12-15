"""Generate an ephemeral signing key outside the checkout; never log private material."""
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization as enc
from cryptography.hazmat.primitives.asymmetric import rsa

key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
Path(os.environ["TEST_KEY"]).write_bytes(key.private_bytes(enc.Encoding.PEM,enc.PrivateFormat.PKCS8,enc.NoEncryption()))
print(key.public_key().public_bytes(enc.Encoding.PEM,enc.PublicFormat.SubjectPublicKeyInfo).decode().replace("\n","\\n"))
