"""Authenticate all ciphertext before releasing any plaintext to the caller."""
import struct
import tempfile
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from encryption import MAGIC, HEADER, CHUNK, LIMIT, derive_key


def decrypt_file(source, destination, password):
    source.seek(0, 2)
    size = source.tell()
    if not HEADER.size + 19 <= size <= LIMIT + HEADER.size + 1042:
        raise ValueError('Invalid encrypted file size.')
    source.seek(0)
    header = source.read(HEADER.size)
    magic, salt, nonce = HEADER.unpack(header)
    if magic != MAGIC:
        raise ValueError('Not a supported CipherGuard file.')
    source.seek(-16, 2)
    tag = source.read(16)
    source.seek(HEADER.size)
    ctx = Cipher(algorithms.AES(derive_key(password, salt)), modes.GCM(nonce, tag)).decryptor()
    ctx.authenticate_additional_data(header)
    remaining = size - HEADER.size - 16
    with tempfile.TemporaryFile() as verified:
        try:
            while remaining:
                chunk = source.read(min(CHUNK, remaining))
                if not chunk:
                    raise ValueError('Truncated encrypted file.')
                remaining -= len(chunk)
                verified.write(ctx.update(chunk))
            verified.write(ctx.finalize())
        except InvalidTag:
            raise ValueError('Incorrect password or modified encrypted file.') from None
        verified.seek(0)
        raw = verified.read(2)
        if len(raw) != 2:
            raise ValueError('Invalid file metadata.')
        length = struct.unpack('>H', raw)[0]
        if not 0 < length <= 1024:
            raise ValueError('Invalid file metadata.')
        name = verified.read(length)
        if len(name) != length:
            raise ValueError('Invalid file metadata.')
        filename = name.decode('utf-8')
        total = 0
        while chunk := verified.read(CHUNK):
            total += len(chunk)
            if total > LIMIT:
                raise ValueError('File exceeds 100 MiB.')
            destination.write(chunk)
        if not total:
            raise ValueError('Empty file.')
    destination.seek(0)
    return filename
