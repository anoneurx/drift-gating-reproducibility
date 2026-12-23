#!/usr/bin/env bash
# Build the K1-K3 guest kernel: Linux $KVER (6.6 longterm), x86_64 defconfig + kernel.config.fragment.
# 6.6.1 (the plan's first choice) does not build with gcc 16 (C23 default breaks arch/x86/realmode);
# the plan allows a newer stable release, so the current 6.6 longterm is used.
# Host tools missing on the build machine (libelf headers for objtool, bison for kconfig) are built
# from verified tarballs into build/out/tools, so no root access is needed.
# Output: build/out/bzImage, build/out/kernel.config, build/out/BUILD_INFO
set -euo pipefail
cd "$(dirname "$0")"
KDIR=$(pwd)
# ./build_kernel.sh        -> out/bzImage (no swap; used by K1-K3)
# ./build_kernel.sh swap   -> out/bzImage-swap (swap and zram; used by the R5 kernel experiments)
# ./build_kernel.sh swap-mglrufix -> out/bzImage-swap-mglrufix (as swap, plus mglru-switch-fix.patch)
# ./build_kernel.sh swap-618 -> out/bzImage-swap-618 (as swap, Linux 6.18 longterm, unmodified; R11)
VAR=${1:+-$1}
FRAG=kernel${VAR%-mglrufix}.config.fragment
FRAG=${FRAG/-618/}
DL=../downloads
OUT=out
TOOLS=$KDIR/$OUT/tools
mkdir -p "$DL" "$OUT" "$TOOLS"

fetch() {  # url file sha256
    [ -f "$DL/$2" ] || curl -sSL -o "$DL/$2" "$1"
    echo "$3  $DL/$2" | sha256sum -c -
}
# Kernel hash from https://cdn.kernel.org/pub/linux/kernel/v6.x/sha256sums.asc
KVER=6.6.165
KSHA=d843e7bf83dda952fd3630f3eca90130898c96727af8801eaf12b5b27d6b4d08
if [[ $VAR == *-618 ]]; then
    KVER=6.18.70
    KSHA=92226180b2aebb92a50e71842f84d94d032ac5bbca38adbb9fd975ddeba4c31c
fi
fetch https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-$KVER.tar.xz linux-$KVER.tar.xz $KSHA
# elfutils: SHA-512 published at https://sourceware.org/elfutils/ftp/0.191/sha512.sum (checked
# 2026-12-18); SHA-256 of the same file pinned here.
fetch https://sourceware.org/elfutils/ftp/0.191/elfutils-0.191.tar.bz2 elfutils-0.191.tar.bz2 \
    df76db71366d1d708365fc7a6c60ca48398f14367eb2b8954efc8897147ad871
# bison: GNU publishes only a signature; SHA-256 pinned at first download (2026-12-18).
fetch https://ftp.gnu.org/gnu/bison/bison-3.8.2.tar.xz bison-3.8.2.tar.xz \
    9bba0214ccf7f1079c5d59210045227bcf619519840ebfa80cd3849cff5a5bf2

J=$(nproc)
if [ ! -x "$TOOLS/bin/bison" ]; then
    rm -rf "$OUT/bison-3.8.2"; tar -xJf "$DL/bison-3.8.2.tar.xz" -C "$OUT"
    (cd "$OUT/bison-3.8.2" && ./configure --prefix="$TOOLS" >/dev/null && make -j"$J" >/dev/null && make install >/dev/null)
fi
if [ ! -f "$TOOLS/include/gelf.h" ]; then
    rm -rf "$OUT/elfutils-0.191"; tar -xjf "$DL/elfutils-0.191.tar.bz2" -C "$OUT"
    # objtool needs only libelf. Build just lib/ and libelf/ (the rest of elfutils 0.191 does not
    # compile warning-free with this host's newer gcc/glibc, and its Makefiles use -Werror).
    (cd "$OUT/elfutils-0.191" && ./configure --prefix="$TOOLS" --disable-debuginfod \
        --disable-libdebuginfod --disable-nls CFLAGS="-O2 -Wno-error" >/dev/null \
        && make -C lib -j"$J" >/dev/null && make -C libelf -j"$J" >/dev/null \
        && make -C libelf install >/dev/null && make -C config install >/dev/null)
fi
export PATH="$TOOLS/bin:$PATH"
export PKG_CONFIG_PATH="$TOOLS/lib/pkgconfig"
export LD_LIBRARY_PATH="$TOOLS/lib"
HOSTFLAGS=(HOSTCFLAGS="-I$TOOLS/include" HOSTLDFLAGS="-L$TOOLS/lib -Wl,-rpath,$TOOLS/lib")

SRC=$OUT/linux-$KVER
[ -d "$SRC" ] || tar -xJf "$DL/linux-$KVER.tar.xz" -C "$OUT"
PATCH=
if [[ $VAR == *-mglrufix ]]; then
    PATCH=mglru-switch-fix.patch
    SRC=$OUT/linux-$KVER-mglrufix
    rm -rf "$SRC"; mkdir -p "$SRC"
    tar -xJf "$DL/linux-$KVER.tar.xz" -C "$SRC" --strip-components=1
    patch -d "$SRC" -p1 < "$PATCH"
fi
OBJ=$KDIR/$OUT/kobj-$KVER$VAR
mkdir -p "$OBJ"
make -C "$SRC" O="$OBJ" "${HOSTFLAGS[@]}" defconfig >/dev/null
"$SRC/scripts/kconfig/merge_config.sh" -m -O "$OBJ" "$OBJ/.config" "$FRAG" >/dev/null
make -C "$SRC" O="$OBJ" "${HOSTFLAGS[@]}" olddefconfig >/dev/null

# Every line of the fragment must have survived olddefconfig.
fail=0
while IFS= read -r line; do
    case "$line" in ''|'#'*) continue;; esac
    key=${line%%=*}; val=${line#*=}
    if [ "$val" = n ]; then
        grep -q "^$key=" "$OBJ/.config" && { echo "config: $key should be off"; fail=1; }
    else
        grep -qx "$line" "$OBJ/.config" || { echo "config: $line missing"; fail=1; }
    fi
done < "$FRAG"
[ $fail = 0 ] || exit 1

make -C "$SRC" O="$OBJ" "${HOSTFLAGS[@]}" -j"$J" bzImage > "$OUT/kernel-build$VAR.log" 2>&1 \
    || { tail -40 "$OUT/kernel-build$VAR.log"; exit 1; }
cp "$OBJ/arch/x86/boot/bzImage" "$OUT/bzImage$VAR"
cp "$OBJ/.config" "$OUT/kernel$VAR.config"
{
  echo "kernel=$KVER sha256=$KSHA"
  echo "fragment_sha256=$(sha256sum "$FRAG" | cut -d' ' -f1)"
  [ -z "$PATCH" ] || echo "patch=$PATCH sha256=$(sha256sum "$PATCH" | cut -d' ' -f1)"
  echo "bzImage_sha256=$(sha256sum "$OUT/bzImage$VAR" | cut -d' ' -f1)"
  echo "gcc=$(gcc --version | head -1)"
  echo "built=$(date -u +%FT%TZ)"
  grep -E '^CONFIG_LRU_GEN' "$OUT/kernel$VAR.config"
} > "$OUT/BUILD_INFO$VAR"
cat "$OUT/BUILD_INFO$VAR"
