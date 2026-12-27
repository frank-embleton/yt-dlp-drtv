# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Install the plugin and its isolated keyring dependency."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

source = Path(__file__).resolve().parent
config = os.getenv('XDG_CONFIG_HOME') or os.getenv('APPDATA') or Path.home() / '.config'
target = Path(config).expanduser() / 'yt-dlp' / 'plugins' / 'yt-dlp-drtv'
env = target / '.venv'
python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
if sys.argv[1:] == ['--logout']:
    subprocess.run([str(python), '-I', str(target / 'credentials.py'), 'logout'], check=True)
    sys.exit(0)
if sys.argv[1:]:
    sys.exit('Usage: uv run install.py [--logout]')
target.mkdir(parents=True, exist_ok=True)
if target.is_symlink() and target.resolve() != source:
    sys.exit(f'Refusing to overwrite unrelated symlink: {target}')

if not python.exists():
    subprocess.run(['uv', 'venv', '--python', sys.executable, '--allow-existing', str(env)], check=True)
subprocess.run(['uv', 'pip', 'install', '--python', str(python), 'keyring>=25'], check=True)

if target.resolve() != source:
    for name in ('credentials.py', 'yt_dlp_plugins/extractor/drtv.py'):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target / name)

print(f'Installed in {target}')
print('Run uv run install.py --logout to forget your saved DR login.')
