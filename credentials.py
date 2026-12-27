"""Exchange login data with the plugin over stdin/stdout, never command arguments."""
import sys

import keyring

SERVICE = 'com.github.frank-embleton.yt-dlp-drtv'
ACCOUNT = 'DRTV'


def read():
    data = keyring.get_password(SERVICE, ACCOUNT)
    if not data:
        return ''
    if data.startswith('parts:'):
        return ''.join(keyring.get_password(f'{SERVICE}.{i}', ACCOUNT)
                       for i in range(int(data[6:])))
    return data


def logout():
    data = keyring.get_password(SERVICE, ACCOUNT)
    if data:
        if data.startswith('parts:'):
            for i in range(int(data[6:])):
                keyring.delete_password(f'{SERVICE}.{i}', ACCOUNT)
        keyring.delete_password(SERVICE, ACCOUNT)


def save(data):
    # Windows Credential Manager accepts at most 2560 bytes per UTF-16 blob.
    # The plugin sends ASCII JSON, so 1200 characters fit with room to spare.
    if sys.platform == 'win32':
        logout()
        if len(data) > 1200:
            parts = [data[i:i + 1200] for i in range(0, len(data), 1200)]
            for i, part in enumerate(parts):
                keyring.set_password(f'{SERVICE}.{i}', ACCOUNT, part)
            data = f'parts:{len(parts)}'
    keyring.set_password(SERVICE, ACCOUNT, data)


if __name__ == '__main__':
    operation, = sys.argv[1:]
    if operation == 'read':
        sys.stdout.write(read())
    elif operation == 'save':
        save(sys.stdin.read())
    elif operation == 'logout':
        logout()
    else:
        sys.exit('Expected read, save or logout')
