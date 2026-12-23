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

    def test_hindi_filename(self):
        from werkzeug.http import parse_options_header
        name = 'मेरी फ़ाइल १.txt'
        password = 'unique field notes 123'
        data = 'नमस्ते'.encode()
        with app.test_client() as client:
            for route, expected in (('/encrypt', name + '.enc'), ('/decrypt', name)):
                response = client.post(route, data={
                    'file': (io.BytesIO(data), name if route == '/encrypt' else name + '.enc'),
                    'password': password, 'confirm': password})
                with response:
                    self.assertEqual(response.status_code, 200)
                    options = parse_options_header(response.headers['Content-Disposition'])[1]
                    self.assertEqual(options['filename'], expected)
                    data = response.data
        self.assertEqual(data, 'नमस्ते'.encode())

    def test_attachment_names(self):
        from app import download_name
        self.assertEqual(download_name(r'..\..\नोट्स.pdf'), 'नोट्स.pdf')
        self.assertEqual(download_name('../CON.txt'), '_CON.txt')
        self.assertEqual(download_name('x\r\n.txt'), 'x__.txt')
        self.assertEqual(download_name('..'), 'file')

    def test_weak_encryption_and_legacy_recovery(self):
        from encryption import encrypt_file
        password = 'aaaaaaaaaaaa'
        old = io.BytesIO()
        encrypt_file(io.BytesIO(b'old'), old, password, 'old.txt')
        with app.test_client() as client:
            res = client.post('/encrypt', data={'file': (io.BytesIO(b'x'), 'x.txt'),
                              'password': password, 'confirm': password})
            self.assertEqual(res.status_code, 400)
            self.assertIn('stronger', res.json['error'])
            with client.post('/decrypt', data={'file': (old, 'old.txt.enc'),
                             'password': password}) as res:
                self.assertEqual(res.data, b'old')
