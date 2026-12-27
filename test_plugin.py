"""Exercise the installed plugin without a DR account or a desktop session."""
import sys
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL


class PluginTests(unittest.TestCase):
    def setUp(self):
        downloader = self.enterContext(YoutubeDL({'quiet': True}))
        self.ie = downloader.get_info_extractor('DRTV')
        self.assertEqual(self.ie.PLUGIN_NAME, 'device-login')

    def test_login_reuse_refresh(self):
        device = {'verification_uri_complete': 'https://www.dr.dk/aktiver?code=test',
                  'user_code': 'test', 'device_code': 'mock'}
        tokens = {'access_token': 'access', 'id_token': 'id', 'refresh_token': 'refresh'}
        account = [{'TokenType': 'UserAccount', 'Token': 'account', 'Expires': '2099-01-01T00:00:00Z'}]
        with (patch.object(self.ie, '_keyring', return_value={}) as storage,
              patch.object(self.ie, '_download_json', side_effect=[
                  device, tokens, account, tokens, account]) as request,
              patch('webbrowser.open') as browser, patch('time.sleep')):
            self.ie._real_initialize()
            storage.return_value = storage.call_args.args[1]
            self.ie._real_initialize()
            self.assertEqual(request.call_count, 3)
            storage.return_value['expires'] = None
            self.ie._real_initialize()
            self.assertEqual(request.call_count, 5)
            self.assertEqual(self.ie._TOKEN, 'account')
            browser.assert_called_once_with(device['verification_uri_complete'])

    def test_id_fallback(self):
        self.ie._TOKEN = 'mock'
        page = 'window.__data = {"cache":{"page":{"a":{"item":{"id":"uuid","title":"Test"}}}}};'
        with (patch.object(self.ie, '_download_webpage', return_value=page),
              patch.object(self.ie, '_download_json', side_effect=[
                  {'message': 'Item was not found'}, [{'url': 'https://example.org/test.m3u8'}]]) as api,
              patch.object(self.ie, '_extract_m3u8_formats_and_subtitles', return_value=([{}], {}))):
            result = self.ie._real_extract('https://www.dr.dk/drtv/program/test_123456')
            self.assertEqual(result['title'], 'Test')
            self.assertIn('/uuid/videos', api.call_args_list[0].args[0])
            self.assertIn('/123456/videos', api.call_args_list[1].args[0])

    def test_keyring_helper(self):
        # Use a memory-only backend in the installed helper's own Python environment.
        import importlib
        from pathlib import Path
        import subprocess
        root = Path(importlib.import_module(type(self.ie).__module__).__file__).resolve().parents[2]
        python = root / '.venv' / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
        subprocess.run([str(python), '-c', """
import credentials as c
store = {}
c.keyring.get_password = lambda service, user: store.get(service)
c.keyring.set_password = lambda service, user, value: store.update({service: value})
c.keyring.delete_password = lambda service, user: store.pop(service)
for value in ('a' * 6000, 'b' * 3200, 'short'):
    c.save(value)
    assert c.read() == value
c.logout()
assert not store
"""], check=True, cwd=root)


if __name__ == '__main__':
    unittest.main()
