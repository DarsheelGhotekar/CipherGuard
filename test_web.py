import io
import unittest
from app import app

class WebTests(unittest.TestCase):
    def test_pages(self):
        with app.test_client() as client:
            for path in ('/', '/encrypt', '/decrypt', '/about'):
                self.assertEqual(client.get(path).status_code, 200)
            self.assertIn(b'name="confirm"', client.get('/encrypt').data)
            self.assertNotIn(b'name="confirm"', client.get('/decrypt').data)

    def test_roundtrip(self):
        with app.test_client() as client:
            password = 'test-only passphrase 123'
            data = b'example document'
            encrypted = client.post('/encrypt', data={'file': (io.BytesIO(data), 'sample.txt'), 'password': password, 'confirm': password})
            self.assertEqual(encrypted.status_code, 200)
            blob = encrypted.data
            encrypted.close()
            decrypted = client.post('/decrypt', data={'file': (io.BytesIO(blob), 'sample.txt.enc'), 'password': password})
            self.assertEqual(decrypted.status_code, 200)
            self.assertEqual(decrypted.data, data)
            decrypted.close()
            for bad in ('wrong',):
                response = client.post('/decrypt', data={'file': (io.BytesIO(blob), 'sample.txt.enc'), 'password': bad})
                self.assertEqual(response.status_code, 400)
            self.assertEqual(client.post('/encrypt', data={'file': (io.BytesIO(), 'empty.txt'), 'password': password, 'confirm': password}).status_code, 400)
