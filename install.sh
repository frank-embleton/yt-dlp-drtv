#!/bin/sh
set -eu
cd "$(dirname "$0")"
plugins="${XDG_CONFIG_HOME:-$HOME/.config}/yt-dlp/plugins"
mkdir -p "$plugins"
swiftc Keychain.swift -o drtv-keychain
target="$plugins/yt-dlp-drtv"
if [ "$(readlink "$target" || :)" != "$PWD" ]; then
    ln -s "$PWD" "$target"
fi
