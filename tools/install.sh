#!/usr/bin/env bash
# Install the pinned lint toolchain into ./.tools (git-ignored):
#   .tools/venv  Python tools from tools/requirements.txt
#   .tools/bin   actionlint and shellcheck, official release binaries verified by SHA-256
# Usage: tools/install.sh        (idempotent; safe to re-run)
set -euo pipefail

ACTIONLINT_VERSION="1.7.12"
SHELLCHECK_VERSION="v0.12.0"

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/.tools"
mkdir -p "$dest/bin"

# --- Python tools ----------------------------------------------------------
python3 -m venv "$dest/venv"
"$dest/venv/bin/pip" install --quiet --disable-pip-version-check --requirement "$root/tools/requirements.txt"

# --- Native binaries --------------------------------------------------------
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)   al_os=linux;  al_arch=amd64; sc_os=linux;  sc_arch=x86_64 ;;
  Linux-aarch64)  al_os=linux;  al_arch=arm64; sc_os=linux;  sc_arch=aarch64 ;;
  Darwin-x86_64)  al_os=darwin; al_arch=amd64; sc_os=darwin; sc_arch=x86_64 ;;
  Darwin-arm64)   al_os=darwin; al_arch=arm64; sc_os=darwin; sc_arch=aarch64 ;;
  *) echo "Unsupported platform: $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac

# SHA-256 of the release archives. Update together with the versions above.
case "$al_os-$al_arch" in
  linux-amd64)  al_sha=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8 ;;
  linux-arm64)  al_sha=325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6 ;;
  darwin-amd64) al_sha=5b44c3bc2255115c9b69e30efc0fecdf498fdb63c5d58e17084fd5f16324c644 ;;
  darwin-arm64) al_sha=aba9ced2dee8d27fecca3dc7feb1a7f9a52caefa1eb46f3271ea66b6e0e6953f ;;
esac
case "$sc_os-$sc_arch" in
  linux-x86_64)    sc_sha=28827970d4166f58329182a0593f506ea54b40e34f18414ff43392baff9dc754 ;;
  linux-aarch64)   sc_sha=ce1d8583a588c1065afc6808ee2d80746d463228323281e625300b3c5df35491 ;;
  darwin-x86_64)   sc_sha=31b90f7479ff233e612e5a30b8120bd16194bc7453e9dfdbec40328ad791850a ;;
  darwin-aarch64)  sc_sha=4ea9ce683eb2a3350fb87940161b0c2c15e5d98dff3f410860401c9c9664c11a ;;
esac

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

fetch_verified() { # url sha256 outfile
  curl --fail --silent --show-error --location --output "$3" "$1"
  if [ "$(sha256_of "$3")" != "$2" ]; then
    echo "Checksum mismatch for $1" >&2
    rm -f "$3"
    exit 1
  fi
}

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

al_installed="$("$dest/bin/actionlint" -version 2>/dev/null | head -n 1 || true)"
sc_installed="$("$dest/bin/shellcheck" --version 2>/dev/null | sed -n 's/^version: //p' || true)"

if [ "$al_installed" != "$ACTIONLINT_VERSION" ]; then
  archive="actionlint_${ACTIONLINT_VERSION}_${al_os}_${al_arch}.tar.gz"
  fetch_verified "https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/${archive}" "$al_sha" "$tmp/$archive"
  tar -xzf "$tmp/$archive" -C "$tmp" actionlint
  install -m 0755 "$tmp/actionlint" "$dest/bin/actionlint"
fi

if [ "$sc_installed" != "${SHELLCHECK_VERSION#v}" ]; then
  archive="shellcheck-${SHELLCHECK_VERSION}.${sc_os}.${sc_arch}.tar.xz"
  fetch_verified "https://github.com/koalaman/shellcheck/releases/download/${SHELLCHECK_VERSION}/${archive}" "$sc_sha" "$tmp/$archive"
  tar -xJf "$tmp/$archive" -C "$tmp"
  install -m 0755 "$tmp/shellcheck-${SHELLCHECK_VERSION}/shellcheck" "$dest/bin/shellcheck"
fi

echo "Tools ready in $dest"
