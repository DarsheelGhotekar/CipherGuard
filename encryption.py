"""Versioned authenticated file format; processes one explicitly selected file."""
import os
import struct
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAGIC = b'CG01'
ITERATIONS = 600_000
CHUNK = 1024 * 1024
LIMIT = 100 * CHUNK
HEADER = struct.Struct('>4s16s12s')


def derive_key(password, salt):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                     iterations=ITERATIONS).derive(password.encode('utf-8'))


def encrypt_file(source, destination, password, filename):
    """Encrypt into a private temporary stream, including the original name."""
    name = filename.encode('utf-8')
    if not 0 < len(name) <= 1024:
        raise ValueError('Invalid filename.')
    salt, nonce = os.urandom(16), os.urandom(12)
    header = HEADER.pack(MAGIC, salt, nonce)
    ctx = Cipher(algorithms.AES(derive_key(password, salt)), modes.GCM(nonce)).encryptor()
    ctx.authenticate_additional_data(header)
    destination.write(header)
    destination.write(ctx.update(struct.pack('>H', len(name)) + name))
    total = 0
    while chunk := source.read(CHUNK):
        total += len(chunk)
        if total > LIMIT:
            raise ValueError('File exceeds 100 MiB.')
        destination.write(ctx.update(chunk))
    if not total:
        raise ValueError('Empty files are not supported.')
    destination.write(ctx.finalize())
    destination.write(ctx.tag)
    destination.seek(0)
