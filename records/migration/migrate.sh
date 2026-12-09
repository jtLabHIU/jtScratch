#!/usr/bin/env bash
set -e

# Resolve paths from the migration directory regardless of the caller's directory.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || {
    echo "Error: Could not access the migration directory." >&2
    exit 1
}
editor="../../repos/scratch-editor"
if [ ! -d "$editor" ]; then
    echo "Error: scratch-editor repository not found at $editor. Run jtScratch install first." >&2
    exit 1
fi
gui="$editor/packages/scratch-gui/src/lib/libraries/extensions"
vm="$editor/packages/scratch-vm/src"

# Copy extension artwork.
mkdir -p "$gui/jtmesh" "$gui/jttello" "$gui/jtv2microbit"
cp "jtmesh-small.png" "$gui/jtmesh/jtmesh-small.png"
cp "jtmesh.png" "$gui/jtmesh/jtmesh.png"
cp "jttello-small.png" "$gui/jttello/jttello-small.png"
cp "jttello.png" "$gui/jttello/jttello.png"
cp "jtv2microbit-illustration.svg" "$gui/jtv2microbit/jtv2microbit-illustration.svg"
cp "jtv2microbit-small.svg" "$gui/jtv2microbit/jtv2microbit-small.svg"
cp "jtv2microbit.png" "$gui/jtv2microbit/jtv2microbit.png"

# Copy extension implementations and the IO helper.
mkdir -p "$vm/extensions/scratch3_jthttp" "$vm/extensions/scratch3_jtmesh" \
    "$vm/extensions/scratch3_jttello" "$vm/extensions/scratch3_jtv2microbit" "$vm/io"
cp "scratch3_jthttp-index.js" "$vm/extensions/scratch3_jthttp/index.js"
cp "scratch3_jtmesh-index.js" "$vm/extensions/scratch3_jtmesh/index.js"
cp "scratch3_jttello-index.js" "$vm/extensions/scratch3_jttello/index.js"
cp "scratch3_jtv2microbit-index.js" "$vm/extensions/scratch3_jtv2microbit/index.js"
cp "io-helper.js" "$vm/io/helper.js"
