"""DRTV on-demand extractor, adapted from yt-dlp and almx's device-login patch."""
import json
import os
import subprocess
import time
import webbrowser
from pathlib import Path

from yt_dlp.extractor.drtv import DRTVIE
from yt_dlp.utils import (
    ExtractorError, int_or_none, mimetype2ext, parse_iso8601, try_call,
    url_or_none, urlencode_postdata,
)
from yt_dlp.utils.traversal import require, traverse_obj


class DRTVLoginIE(DRTVIE, plugin_name='device-login'):
    _API_BASE = 'https://api.drtv-platform.dr.dk/api'
    _OIDC_BASE = 'https://login.dr.dk/oidc'
    _CLIENT_ID = '65c09e7c9e45093875c29879'

    def _keyring(self, operation, data=None):
        if not self.cache.enabled:
            return {}
        root = Path(__file__).resolve().parents[2]
        python = root / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        try:
            result = subprocess.run(
                [str(python), '-I', str(root / 'credentials.py'), operation],
                input=json.dumps(data).encode() if data else b'',
                capture_output=True, check=True)
            return json.loads(result.stdout or b'{}')
        except (OSError, ValueError, subprocess.CalledProcessError):
            self.report_warning('System keyring unavailable; continuing without saved login')
            return {}

    def _oidc_token(self, data, note):
        return self._download_json(
            f'{self._OIDC_BASE}/token', None, note=note, expected_status=400,
            headers={'Accept': 'application/json'},
            data=urlencode_postdata({**data, 'client_id': self._CLIENT_ID}))

    def _device_login(self):
        device = self._download_json(
            f'{self._OIDC_BASE}/device/authorize', None, 'Requesting login code',
            headers={'Accept': 'application/json'}, data=urlencode_postdata({
                'client_id': self._CLIENT_ID,
                'scope': 'openid profile tracking roles offline_access',
            }))
        activation = device['verification_uri_complete']
        if not activation.startswith('https://www.dr.dk/aktiver?'):
            raise ExtractorError('Unexpected DR activation URL', expected=True)
        self._downloader.to_stderr(
            f'[drtv] Confirm {device["user_code"]} in your browser. If needed, open {activation}')
        try:
            webbrowser.open(activation)
        except (OSError, webbrowser.Error):
            pass

        interval = int_or_none(device.get('interval')) or 5
        deadline = time.time() + (int_or_none(device.get('expires_in')) or 600)
        while time.time() < deadline:
            time.sleep(interval)
            response = self._oidc_token({
                'grant_type': 'urn:ietf:params:oauth:grant-type:device_code',
                'device_code': device['device_code'],
            }, False)
            if response.get('access_token'):
                return response
            error = response.get('error')
            if error == 'slow_down':
                interval += 5
            elif error not in ('authorization_pending', 'invalid_grant'):
                raise ExtractorError(f'Login failed: {error}', expected=True)
        raise ExtractorError('The login code expired before it was approved', expected=True)

    def _real_initialize(self):
        cached = self._keyring('read')
        if (parse_iso8601(cached.get('expires')) or 0) > time.time() + 300:
            self._TOKEN = cached['token']
            return

        oidc = {}
        if cached.get('refresh_token'):
            oidc = self._oidc_token({
                'grant_type': 'refresh_token',
                'refresh_token': cached['refresh_token'],
            }, 'Refreshing login')
            if not (oidc.get('access_token') and oidc.get('id_token')):
                oidc = {}
                cached = {}
                self.report_warning('The saved DR login is no longer valid; you need to log in again')
        if not oidc.get('access_token'):
            oidc = self._device_login()

        account = traverse_obj(self._download_json(
            f'{self._API_BASE}/authorization/exchange', None, 'Downloading account token',
            headers={'Content-Type': 'application/json'}, data=json.dumps({
                'accessToken': oidc['access_token'],
                'identityToken': oidc['id_token'],
                'scopes': ['Catalog'],
                'device': 'hbbtv',
            }).encode()), (lambda _, v: v['TokenType'] == 'UserAccount' and v['Token'], any, {require('account token')}))

        self._TOKEN = account['Token']
        self._keyring('save', {
            'token': self._TOKEN,
            'expires': account.get('Expires'),
            'refresh_token': oidc.get('refresh_token') or cached.get('refresh_token'),
        })

    def _real_extract(self, url):
        url_slug = self._match_id(url)
        webpage = self._download_webpage(url, url_slug)

        json_data = self._search_json(
            r'window\.__data\s*=', webpage, 'data', url_slug, fatal=False) or {}
        item = traverse_obj(
            json_data, ('cache', 'page', ..., (None, ('entries', 0)), 'item', {dict}), get_all=False)
        if not item:
            item = traverse_obj(self._download_json(
                f'{self._API_BASE}/page', url_slug, 'Attempting to download backup item data', query={
                    'device': 'web_browser',
                    'item_detail_expand': 'all',
                    'lang': 'da',
                    'max_list_prefetch': '3',
                    'path': f'/episode/{url_slug}',
                }), (('item', ('entries', 0, 'item')), {dict}, any, {require('item data')}))
        item_id = item['id']

        video_id = try_call(lambda: item['customId'].rsplit(':', 1)[-1]) or item_id
        for candidate in dict.fromkeys((item_id, url_slug.rsplit('_', 1)[-1])):
            stream_data = self._download_json(
                f'{self._API_BASE}/account/items/{candidate}/videos', video_id,
                note=f'Downloading stream data for {candidate}', expected_status=400, query={
                    'delivery': 'stream',
                    'device': 'web_browser',
                    'ff': 'idp,ldp,rpt',
                    'geoLocation': 'dk',
                    'lang': 'da',
                    'resolution': 'HD-1080',
                    'sub': 'Registered',
                }, headers={'authorization': f'Bearer {self._TOKEN}'})
            if not isinstance(stream_data, dict) or 'message' not in stream_data:
                break
            message = str(stream_data['message'])[:180]
            if 'item was not found' not in message.lower():
                raise ExtractorError(message, expected=True)
            self.report_warning(message)
        else:
            raise ExtractorError('DR could not find the programme under either ID', expected=True)

        formats = []
        subtitles = {}
        for stream in traverse_obj(stream_data, (lambda _, x: x['url'])):
            format_id = stream.get('format', 'na')
            access_service = stream.get('accessService')
            preference = None
            subtitle_suffix = ''
            if access_service in ('SpokenSubtitles', 'SignLanguage', 'VisuallyInterpreted'):
                preference = -1
                format_id += f'-{access_service}'
                subtitle_suffix = f'-{access_service}'
            elif access_service == 'StandardVideo':
                preference = 1
            fmts, subs = self._extract_m3u8_formats_and_subtitles(
                stream.get('url'), video_id, ext='mp4', preference=preference, m3u8_id=format_id, fatal=False)
            formats.extend(fmts)

            api_subtitles = traverse_obj(stream, ('subtitles', lambda _, v: url_or_none(v['link']), {dict}))
            if not api_subtitles:
                self._merge_subtitles(subs, target=subtitles)

            for sub_track in api_subtitles:
                lang = sub_track.get('language') or 'da'
                subtitles.setdefault(self.SUBTITLE_LANGS.get(lang, lang) + subtitle_suffix, []).append({
                    'url': sub_track['link'],
                    'ext': mimetype2ext(sub_track.get('format')) or 'vtt',
                })

        if not formats and traverse_obj(item, ((None, 'season'), 'customFields', 'IsGeoRestricted', {bool}, any)):
            self.raise_geo_restricted(countries=self._GEO_COUNTRIES)

        return {
            'id': video_id,
            'formats': formats,
            'subtitles': subtitles,
            **traverse_obj(item, {
                'title': 'title',
                'alt_title': 'contextualTitle',
                'description': 'description',
                'thumbnail': ('images', 'wallpaper'),
                'timestamp': ('customFields', 'AvailableFrom', {parse_iso8601}),
                'duration': ('duration', {int_or_none}),
                'series': ('season', 'show', 'title'),
                'season': ('season', 'title'),
                'season_number': ('season', 'seasonNumber', {int_or_none}),
                'season_id': ((('season', 'path', {self._ID_RE.search}, 1), ('seasonId', {str})), any),
                'episode': 'episodeName',
                'episode_number': ('episodeNumber', {int_or_none}),
                'release_year': ('releaseYear', {int_or_none}),
            }),
        }
