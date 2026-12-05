"""Only synthetic cache input is used; never open a real credential cache."""
import importlib.util
import io
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('login_expiry_metadata', Path(__file__).parents[1] / 'login_expiry_metadata.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LoginExpiryMetadataTest(unittest.TestCase):
    def test_only_allowlisted_expiry_values_are_retained(self):
        raw = '{"accessToken":{"accessKeyId":"synthetic-key","secretAccessKey":"synthetic-secret","sessionToken":"synthetic-token","expiresAt":"2026-11-14T10:00:00Z"},"refreshToken":"synthetic-refresh","dpopKey":"synthetic-private"}'
        reader = module.ExpiryReader(io.StringIO(raw))
        reader.value()
        self.assertEqual(reader.expiries, {'accessToken.expiresAt': '2026-11-14T10:00:00+00:00'})
        self.assertTrue(reader.refresh_present)
        self.assertNotIn('synthetic', repr(reader.__dict__))

    def test_nested_refresh_expiry_is_recognized(self):
        reader = module.ExpiryReader(io.StringIO('{"refreshToken":{"value":"synthetic","expiresAt":"2026-11-15T00:00:00Z"}}'))
        reader.value()
        self.assertEqual(list(reader.expiries), ['refreshToken.expiresAt'])

    def test_secret_escapes_and_arrays_are_discarded(self):
        reader = module.ExpiryReader(io.StringIO('{"unknown":["synthetic\\\"value",true,null,42],"accessToken":{"expiresAt":"2026-11-14T10:00:00Z"}}'))
        reader.value()
        self.assertEqual(list(reader.expiries), ['accessToken.expiresAt'])


if __name__ == '__main__':
    unittest.main()
