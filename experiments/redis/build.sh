#!/usr/bin/env bash
# Build Redis 8.0.6 from the verified official tarball.
#   ./build.sh stock            -> build/stock/redis-server
#   ./build.sh patched <diff>   -> build/patched/redis-server (diff applied with `patch -p1`)
#   ./build.sh patched2 <diff>  -> build/patched2/... (any name starting with "patched")
set -euo pipefail
DIFF_ABS=${2:+$(realpath "$2")}
cd "$(dirname "$0")"

VERSION=8.0.6
URL="https://download.redis.io/releases/redis-${VERSION}.tar.gz"
# From https://github.com/redis/redis-hashes
SHA256=6d0a9913887a4972536f9da226f1575859c34d86354129163260a5f9c6bd4229
TARBALL="downloads/redis-${VERSION}.tar.gz"

variant=${1:?usage: build.sh stock|patched <diff>}
mkdir -p downloads build
[ -f "$TARBALL" ] || curl -sSL -o "$TARBALL" "$URL"
echo "${SHA256}  ${TARBALL}" | sha256sum -c -

dest="build/${variant}"
rm -rf "$dest"
mkdir -p "$dest"
tar -xzf "$TARBALL" -C "$dest" --strip-components=1

if [[ "$variant" == patched* ]]; then
    diff=${DIFF_ABS:?patched build needs a diff file}
    patch -d "$dest" -p1 --forward < "$diff"
    sha256sum "$diff" | cut -d' ' -f1 > "$dest/PATCH_SHA256"
elif [ "$variant" != stock ]; then
    echo "unknown variant $variant" >&2; exit 2
fi

make -C "$dest" -j"$(nproc)" BUILD_TLS=no MALLOC=jemalloc >"$dest/build.log" 2>&1 \
    || { tail -40 "$dest/build.log"; exit 1; }
echo "$SHA256" > "$dest/TARBALL_SHA256"
"$dest/src/redis-server" --version
