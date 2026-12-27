# yt-dlp-drtv

Download on-demand programmes from [DRTV](https://www.dr.dk/drtv/) with [yt-dlp](https://github.com/yt-dlp/yt-dlp) using your DR account.

Some programmes play in your browser but fail in yt-dlp with `HTTP Error 400: Bad Request` while fetching stream data. That can happen because yt-dlp’s built-in DRTV support requests the stream anonymously, even when you’re signed in on the website.

This plugin lets you approve yt-dlp in your browser. It then asks DR for the stream using your account. You keep using the normal `yt-dlp` command. The plugin only replaces the part that handles individual DRTV programmes, not live TV or series listings. It doesn’t unlock programmes your account can’t watch.

## Install

You need yt-dlp and Python 3.10 or newer with `venv` and `pip`. [FFmpeg](https://ffmpeg.org/) is recommended because DR can send video and audio separately.

[Download the ZIP](https://github.com/frank-embleton/yt-dlp-drtv/archive/refs/heads/main.zip), unzip it and open a terminal in the extracted folder. Run the command for your system:

| System | Command |
| --- | --- |
| macOS or Linux | `python3 install.py` |
| Windows | `py install.py` |

The installer puts the plugin in yt-dlp’s user plugins folder and installs [keyring](https://pypi.org/project/keyring/) in a separate Python environment. It doesn’t modify yt-dlp or your system Python. To update, run the installer again from the latest download.

## Download a programme

Copy the programme URL from your browser and run:

```sh
yt-dlp "https://www.dr.dk/drtv/program/min-soesters-boern-vaelter-nordjylland_631340"
```

On first use, the plugin opens DR’s activation page. Check that the code matches the one in your terminal, then approve it. If the browser doesn’t open, follow the link printed in the terminal. The download starts after approval.

To check that it works without downloading the video, add `--simulate -v` to the command. Look for `device-login (DRTVIE)` in the output.

## How your login is saved

You sign in on DR’s website. The plugin never asks for your password. It saves the tokens DR issues in macOS Keychain, Windows Credential Manager or a Linux keyring such as Secret Service or KWallet. It tries to renew your login automatically. If that fails, DR will ask you to approve access again.

- **No keyring available?** You can still approve each time. On Linux, make sure your desktop keyring is running and unlocked if you want to stay signed in.
- **Skip saved login for one run:** add `--no-cache-dir` to your yt-dlp command.
- **Forget the saved login:** run `python3 install.py --logout` (Windows: `py install.py --logout`). This won’t sign you out of your browser.
- **Uninstall:** forget the login first, then remove only the `yt-dlp-drtv` folder printed by the installer. To temporarily disable all plugins, use `--no-plugin-dirs`.

## Credits

Based on [yt-dlp’s DRTV extractor](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/yt_dlp/extractor/drtv.py) and [almx’s device login patch](https://gist.github.com/almx/b5ffb6bc44a959ca28b1c020d3ccd6cd). This is an independent plugin, not an official DR or yt-dlp project.
