#!/usr/bin/env bash
# step2blend runtime setup — portable Blender + OpenCASCADE (cadquery-ocp) in Blender's bundled Python.
# No root needed. Linux: downloads a Blender tarball into $PREFIX. macOS: uses /Applications/Blender.app.
#
#   PREFIX=$HOME/opt BLENDER_VERSION=5.0.1 bash setup_runtime.sh
#
# Afterwards:  export STEP2BLEND_BLENDER=<printed path>
set -euo pipefail

BLENDER_VERSION="${BLENDER_VERSION:-5.0.1}"
PREFIX="${PREFIX:-$HOME/opt}"
OCP_SPEC="${OCP_SPEC:-cadquery-ocp==7.9.3.1.1}"
MIRRORS=(
  "https://mirror.clarkson.edu/blender/release"
  "https://ftp.halifax.rwth-aachen.de/blender/release"
  "https://download.blender.org/release"
)
MAJOR_MINOR="${BLENDER_VERSION%.*}"        # 5.0.1 -> 5.0

case "$(uname -s)" in
  Linux)
    TARBALL="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
    mkdir -p "$PREFIX/dl"
    if [ ! -s "$PREFIX/dl/$TARBALL" ]; then
      for m in "${MIRRORS[@]}"; do
        echo "[setup] downloading $m/Blender${MAJOR_MINOR}/$TARBALL"
        if curl -fL --retry 3 -o "$PREFIX/dl/$TARBALL.part" "$m/Blender${MAJOR_MINOR}/$TARBALL"; then
          mv "$PREFIX/dl/$TARBALL.part" "$PREFIX/dl/$TARBALL"; break
        fi
      done
      [ -s "$PREFIX/dl/$TARBALL" ] || { echo "[setup] download failed from all mirrors" >&2; exit 1; }
    fi
    # sha256 check (best effort: Blender publishes blender-<ver>.sha256 next to the tarballs)
    for m in "${MIRRORS[@]}"; do
      if curl -fsL -o "$PREFIX/dl/blender-${BLENDER_VERSION}.sha256" "$m/Blender${MAJOR_MINOR}/blender-${BLENDER_VERSION}.sha256"; then
        want=$(grep "$TARBALL" "$PREFIX/dl/blender-${BLENDER_VERSION}.sha256" | awk '{print $1}')
        have=$(sha256sum "$PREFIX/dl/$TARBALL" | awk '{print $1}')
        if [ -n "$want" ]; then
          [ "$want" = "$have" ] || { echo "[setup] sha256 mismatch: want $want have $have" >&2; exit 1; }
          echo "[setup] sha256 ok"
        fi
        break
      fi
    done
    if [ ! -x "$PREFIX/blender-${BLENDER_VERSION}/blender" ]; then
      echo "[setup] extracting to $PREFIX/blender-${BLENDER_VERSION}"
      mkdir -p "$PREFIX/blender-${BLENDER_VERSION}"
      tar -xJf "$PREFIX/dl/$TARBALL" -C "$PREFIX/blender-${BLENDER_VERSION}" --strip-components=1
    fi
    ln -sfn "$PREFIX/blender-${BLENDER_VERSION}" "$PREFIX/blender"
    BLENDER="$PREFIX/blender/blender"
    PY=$(ls "$PREFIX/blender/${MAJOR_MINOR}/python/bin/"python3.* | grep -E 'python3\.[0-9]+$' | head -1)
    ;;
  Darwin)
    BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
    PY=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3.* | grep -E 'python3\.[0-9]+$' | head -1)
    ;;
  *) echo "unsupported OS" >&2; exit 1;;
esac

echo "[setup] blender: $BLENDER"
echo "[setup] python : $PY"
"$PY" -m ensurepip --upgrade >/dev/null 2>&1 || true
PYTHONNOUSERSITE=1 "$PY" -m pip install --upgrade pip >/dev/null
PYTHONNOUSERSITE=1 "$PY" -m pip install "$OCP_SPEC"
PYTHONNOUSERSITE=1 "$PY" -c "import OCP, sys; from OCP.RWGltf import RWGltf_CafWriter; from OCP.STEPCAFControl import STEPCAFControl_Reader; print('[setup] OCP ok', sys.version.split()[0])"
"$BLENDER" -b --factory-startup -noaudio --python-expr "import bpy,sys; print('[setup] blender ok', bpy.app.version_string, sys.prefix)" 2>/dev/null | grep '\[setup\]'
echo
echo "export STEP2BLEND_BLENDER=$BLENDER"
echo "export STEP2BLEND_PYTHON=$PY"
