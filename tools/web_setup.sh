#!/usr/bin/env bash
# Set-up of a Claude Code on the web session (task 0031, 0471, CLAUDE.md section 4).
# Idempotent: skips what is there. Run as the environment's "Setup script":
#     bash fresing-render-dir/tools/web_setup.sh        (see CLAUDE.md section 4)
# Parts: venv ~/venv (pinned packages), Blender into ~/blender-<ver>, xvfb + ImageMagick (apt),
# Linux wheels for the packaged test into ~/linux-wheels. One line per part with its time.
# Versions are read from the repository (tools/requirements-dev.txt, the workflow, the installer);
# tests/test_web_setup.py checks they still agree with the paths in here.
#
# Task 0471: nothing here may wait for ever. Every download (`fetch`) fails when it stalls and is
# retried, pip and apt have time-outs, and every part runs under `timeout`: a hang becomes
# "[FAIL] <part> - timed out". Blender (download + check + unpack), apt and venv + wheels run side
# by side; the lines are printed in a fixed order at the end.
# Limits (env vars only so tests can shorten them): FR_SETUP_CONNECT_S 15 s to connect,
# FR_SETUP_STALL_S 20 s below FR_SETUP_SPEED 100000 B/s = stalled, 3 retries, FR_SETUP_PART_S 300 s per part.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
BLENDER_VERSION="5.2.3"
OCP_VERSION="8.0.1.1.0"
MANIFOLD_VERSION="3.5.4"
PDFIUM_VERSION="5.15.2"
VENV="$HOME/venv"
BLENDER_DIR="$HOME/blender-$BLENDER_VERSION"
WHEELS="$HOME/linux-wheels"
FR_SETUP_CONNECT_S="${FR_SETUP_CONNECT_S:-15}"
FR_SETUP_STALL_S="${FR_SETUP_STALL_S:-20}"
FR_SETUP_SPEED="${FR_SETUP_SPEED:-100000}"
FR_SETUP_PART_S="${FR_SETUP_PART_S:-300}"

# fetch URL FILE: a download that stalls (or fails to connect) fails and is retried, resuming (-C -).
fetch() {
    curl -sSfL --connect-timeout "$FR_SETUP_CONNECT_S" --speed-limit "$FR_SETUP_SPEED" --speed-time "$FR_SETUP_STALL_S" \
        --retry 3 --retry-delay 1 --retry-all-errors -C - -o "$2" "$1"
}

do_venv() {
    if [ -x "$VENV/bin/python" ] && "$VENV/bin/python" - "$REPO/tools/requirements-dev.txt" <<'PY'
import importlib.metadata as m, re, sys
for line in open(sys.argv[1]):
    line = line.split("#")[0].strip()
    if "==" in line:
        n, v = line.split("==")
        if m.version(n) != v: sys.exit(1)
PY
    then echo "already there"; return 0; fi
    PY=$(command -v python3.13 || command -v python3)
    [ -x "$VENV/bin/python" ] || "$PY" -m venv "$VENV" || return 1
    "$VENV/bin/pip" install -q --timeout 30 --retries 5 --progress-bar off -r "$REPO/tools/requirements-dev.txt"
}

blender_version_ok() {
    [ -x "$1" ] && "$1" --version | awk -v v="$BLENDER_VERSION" 'NR == 1 {ok = ($1 == "Blender" && $2 == v)} END {exit !ok}'
}

# Use only the archive pieces and the checked digest from the private branch.
# Never run a script from the download or accept a different file from its list.
blender_archive() {
    local base="https://download.blender.org/release/Blender${BLENDER_VERSION%.*}" f="$1"
    if fetch "$base/$f" "$f" && fetch "$base/blender-$BLENDER_VERSION.sha256" all.sha256 &&
       awk -v f="$f" '$2 == f {print $1 "  " f}' all.sha256 > blender.sha256 &&
       sha256sum -c blender.sha256; then
        return 0
    fi
    echo "Official download failed. Trying tools/blender-$BLENDER_VERSION."
    GIT_TERMINAL_PROMPT=0 git clone --quiet --single-branch --depth 1 -b "tools/blender-$BLENDER_VERSION" \
        https://github.com/Fresing-nl/fresing-render-clips.git clips &&
        cat clips/part-* > "$f" &&
        awk -v f="$f" '$2 == f {print $1 "  " f}' clips/blender.sha256 > blender.sha256 &&
        sha256sum -c blender.sha256
}

do_blender() {
    local rel="blender-$BLENDER_VERSION-linux-x64/blender"
    blender_version_ok "$BLENDER_DIR/$rel" && { echo "already there"; return 0; }
    local f="blender-$BLENDER_VERSION-linux-x64.tar.xz" tmp stage="$BLENDER_DIR.partial.$$"
    tmp=$(mktemp -d) || return 1
    rm -rf "$HOME"/blender-"$BLENDER_VERSION".partial.* 2>/dev/null
    # unpack into a folder of its own and move it into place at the end: a part-unpacked Blender never looks "there"
    ( cd "$tmp" &&
      blender_archive "$f" &&
      mkdir -p "$stage" && tar -xJf "$f" -C "$stage" &&
      blender_version_ok "$stage/$rel" &&
      { [ ! -e "$BLENDER_DIR" ] || rm -rf "$BLENDER_DIR"; } &&
      mv "$stage" "$BLENDER_DIR" ) || {
        echo "Could not install verified Blender $BLENDER_VERSION from Blender or the clips branch." >&2
        rm -rf "$tmp" "$stage"; return 1
    }
    rm -rf "$tmp"
}

# Cloud Desktop on Debian 13 has the libraries but no root access or Xvfb.
# Keep the signed package lists local and leave system sources untouched.
local_xvfb() (
    local tmp
    tmp=$(mktemp -d) || exit 1
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp" || exit 1
    echo 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main' > trixie.list
    local opts=(-o Dir::State::lists="$tmp/lists" -o Dir::Etc::sourcelist="$tmp/trixie.list"
                -o Dir::Etc::sourceparts=- -o Acquire::Languages=none -o Acquire::https::Timeout=20 -o Acquire::Retries=3)
    mkdir -p lists/partial "$HOME/.local/bin" &&
        apt-get "${opts[@]}" update --error-on=any &&
        apt-get "${opts[@]}" download xvfb &&
        dpkg-deb -x xvfb_*.deb unpack &&
        install unpack/usr/bin/{Xvfb,xvfb-run} "$HOME/.local/bin/" &&
        PATH="$HOME/.local/bin:$PATH" xvfb-run -a true
)

do_apt() {
    if command -v xvfb-run >/dev/null && command -v import >/dev/null && command -v convert >/dev/null; then
        echo "already there"; fi
    # libraries real Blender needs (same list as the workflow)
    local pk="xvfb xauth imagemagick libgl1 libglx-mesa0 libgl1-mesa-dri libegl1 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libvulkan1"
    local missing=""
    for p in $pk; do dpkg -s "$p" >/dev/null 2>&1 || missing="$missing $p"; done
    if [ "$missing" = " xvfb" ] && [ "$EUID" != 0 ] && grep -qx 'VERSION_CODENAME=trixie' /etc/os-release; then
        if command -v xvfb-run >/dev/null && command -v Xvfb >/dev/null; then return 0; fi
        local_xvfb
        return
    fi
    [ -z "$missing" ] && return 0
    local o="-o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::Retries=3"
    ( apt-get $o update -q && apt-get $o install -y -q --no-install-recommends $missing )
}

do_wheels() {
    ls "$WHEELS"/cadquery_ocp_novtk-"$OCP_VERSION"*.whl "$WHEELS"/cadquery_ocp_proxy-"$OCP_VERSION"*.whl \
       "$WHEELS"/manifold3d-"$MANIFOLD_VERSION"*.whl "$WHEELS"/pypdfium2-"$PDFIUM_VERSION"*.whl >/dev/null 2>&1 && { echo "already there"; return 0; }
    # the system pip runs beside the venv's install; the venv's pip is the fallback
    local pip="python3 -m pip"
    python3 -m pip --version >/dev/null 2>&1 || pip="$VENV/bin/pip"   # (main then runs this after the venv)
    $pip download -q --timeout 30 --retries 5 --progress-bar off \
        "cadquery-ocp-novtk==$OCP_VERSION" "cadquery-ocp-proxy==$OCP_VERSION" "manifold3d==$MANIFOLD_VERSION" "pypdfium2==$PDFIUM_VERSION" \
        --no-deps --only-binary=:all: --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64 --python-version 3.13 -d "$WHEELS"
}

# part NAME LOGNAME FUNCTION: runs FUNCTION under `timeout`, writes its result line to $STATUS/NAME
# (FAIL marker file when it failed) - so parts can run side by side and be printed in a fixed order.
part() {
    local name="$1" log="/tmp/web_setup_${1// /_}.log" fn="$2" t rc
    t=$(date +%s)
    timeout -k 5 "$FR_SETUP_PART_S" bash -c "$fn" >"$log" 2>&1
    rc=$?
    if [ $rc = 0 ]; then
        echo "[ok]   $name ($(( $(date +%s) - t )) s)" > "$STATUS/$name"
    else
        local why="see $log"; [ $rc = 124 ] || [ $rc = 137 ] && why="timed out after ${FR_SETUP_PART_S} s - see $log"
        { echo "[FAIL] $name ($(( $(date +%s) - t )) s) - $why"; tail -5 "$log" | sed 's/^/         /'; } > "$STATUS/$name"
        : > "$STATUS/$name.failed"
    fi
}

main() {
    local T0 FAIL=0 n
    T0=$(date +%s)
    STATUS=$(mktemp -d) || exit 1
    export -f fetch blender_version_ok blender_archive local_xvfb do_venv do_blender do_apt do_wheels
    export BLENDER_VERSION OCP_VERSION MANIFOLD_VERSION PDFIUM_VERSION VENV BLENDER_DIR WHEELS REPO \
           FR_SETUP_CONNECT_S FR_SETUP_STALL_S FR_SETUP_SPEED FR_SETUP_PART_S
    # three lanes at once: Blender | apt | venv, then (wheels use the system pip, so beside the venv)
    part "Blender $BLENDER_VERSION" do_blender &
    part "system packages (apt)" do_apt &
    if python3 -m pip --version >/dev/null 2>&1; then
        part "python venv" do_venv &
        part "linux wheels" do_wheels &
    else   # no system pip: the wheels need the venv's pip, so they follow the venv
        ( part "python venv" do_venv; [ -e "$STATUS/python venv.failed" ] || part "linux wheels" do_wheels ) &
    fi
    wait
    # task 0584a: git settles the one-line counts of the "everybody appends" files (.gitattributes) with this driver
    python3 "$REPO/tools/merge_train.py" --install-driver >/dev/null 2>&1 || echo "[warn] merge driver not installed (git merges as before)"
    for n in "system packages (apt)" "python venv" "Blender $BLENDER_VERSION" "linux wheels"; do
        cat "$STATUS/$n" 2>/dev/null || { echo "[FAIL] $n - no result"; FAIL=1; }
        [ -e "$STATUS/$n.failed" ] && FAIL=1
    done
    rm -rf "$STATUS"
    echo "Blender: $BLENDER_DIR/blender-$BLENDER_VERSION-linux-x64/blender   wheels: $WHEELS   python: $VENV/bin/python"
    if [ "$FAIL" = 1 ]; then
        echo "Setup failed after $(( $(date +%s) - T0 )) s"
    else
        echo "ready in $(( $(date +%s) - T0 )) s"
    fi
    exit $FAIL
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then main; fi
