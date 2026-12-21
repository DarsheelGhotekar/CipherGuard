import io
import unittest
import zipfile
import base64
from encryption import encrypt_file
from decryption import decrypt_file

PASSWORD = 'test-only passphrase 123'

class CryptoTests(unittest.TestCase):
    def roundtrip(self, name, data):
        encrypted = io.BytesIO()
        encrypt_file(io.BytesIO(data), encrypted, PASSWORD, name)
        restored = io.BytesIO()
        self.assertEqual(decrypt_file(encrypted, restored, PASSWORD), name)
        self.assertEqual(restored.getvalue(), data)
        return encrypted.getvalue()

    def test_pdf(self):
        self.roundtrip('sample.pdf', b'%PDF-1.4\n% sample PDF bytes\n%%EOF\n')

    def test_image(self):
        self.roundtrip('pixel.png', base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR1sAAAAASUVORK5CYII='))

    def test_zip(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('hello.txt', 'Hello CipherGuard')
        self.roundtrip('sample.zip', archive.getvalue())

    def test_wrong_password(self):
        data = self.roundtrip('a.txt', b'hello')
        with self.assertRaises(ValueError):
            decrypt_file(io.BytesIO(data), io.BytesIO(), 'wrong password')

    def test_corruption(self):
        data = bytearray(self.roundtrip('a.txt', b'hello'))
        data[-17] ^= 1
        output = io.BytesIO()
        with self.assertRaises(ValueError):
            decrypt_file(io.BytesIO(data), output, PASSWORD)
        self.assertEqual(output.getvalue(), b'')

    def test_empty(self):
        with self.assertRaises(ValueError):
            encrypt_file(io.BytesIO(), io.BytesIO(), PASSWORD, 'empty.txt')

    def test_randomness(self):
        self.assertNotEqual(self.roundtrip('a.txt', b'hello'), self.roundtrip('a.txt', b'hello'))

    def test_large(self):
        self.roundtrip('large.bin', b'x' * (3 * 1024 * 1024))

if __name__ == '__main__':
    unittest.main()
