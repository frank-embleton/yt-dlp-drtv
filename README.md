# yt-dlp-drtv

DRTV on-demand extractor plugin for yt-dlp on macOS. Uses DR's device approval flow, opens the activation page in your default browser, and stores the account and refresh tokens in macOS Keychain. No changes to Homebrew's yt-dlp are required.

## Install

With yt-dlp and Apple's Swift compiler installed, run `./install.sh` from this checkout. It compiles the Keychain helper and links the checkout into `${XDG_CONFIG_HOME:-$HOME/.config}/yt-dlp/plugins`. Keep the checkout in place.

```sh
yt-dlp 'https://www.dr.dk/drtv/program/min-soesters-boern-vaelter-nordjylland_631340'
```

Confirm the code shown in Terminal on DR's site. If the browser doesn't open, use the printed link. Saved authorization is reused and refreshed when possible. Use `--no-cache-dir` to skip Keychain for one run or `./drtv-keychain logout` to remove the saved login. This does not sign you out of your browser.

To check plugin discovery, run `yt-dlp -v --simulate 'DRTV_URL'` and look for `device-login (DRTVIE)`. Use `--no-plugin-dirs` to run without plugins. To uninstall, run `./drtv-keychain logout` and remove the `yt-dlp-drtv` symlink from the plugins directory.

## Credits

Adapted from [yt-dlp's DRTV extractor](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/yt_dlp/extractor/drtv.py) and [almx's DRTV API and login patch](https://gist.github.com/almx/b5ffb6bc44a959ca28b1c020d3ccd6cd). This independent plugin overrides on-demand extraction only, not live TV or playlist discovery.
