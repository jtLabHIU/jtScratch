#!/usr/bin/env bash
# Build the selected editor workspaces and optionally link the GUI to Desktop.
addon_name="jtScratch"
addon_dir="$ETROBO_ADDON/$addon_name"
unset build_mode skip_gui link_desktop

for argument in "$@"; do
    case "$argument" in
        --rebuild|--refresh)
            if [ -n "$build_mode" ]; then
                echo "Error: Specify only one editor rebuild mode." >&2
                exit 1
            fi
            build_mode="$argument"
            ;;
        --no-gui) skip_gui="skip" ;;
        --link) link_desktop="link" ;;
        *)
            echo "Error: Invalid editor build argument: $argument" >&2
            exit 1
            ;;
    esac
done
if [ -n "$skip_gui" ] && [ -n "$link_desktop" ]; then
    echo "Error: The GUI must be built before it can be linked." >&2
    exit 1
fi
if [ "$ETROBO_OS" != "win" ]; then
    echo "Error: Editor builds require the Windows etrobo environment." >&2
    exit 1
fi
editor_dir="$addon_dir/repos/scratch-editor"
desktop_dir="$addon_dir/repos/scratch-desktop"
if [ ! -f "$editor_dir/package.json" ] || [ ! -f "$editor_dir/packages/scratch-gui/package.json" ]; then
    echo "Error: scratch-editor repository not found. Run jtScratch install first." >&2
    exit 1
fi
if [ ! -f "$editor_dir/node_modules/.bin/webpack.cmd" ]; then
    echo "Error: Windows scratch-editor dependencies are missing. Run jtScratch install first." >&2
    exit 1
fi
if [ -n "$link_desktop" ] && [ ! -f "$desktop_dir/package.json" ]; then
    echo "Error: scratch-desktop repository not found. Run jtScratch install first." >&2
    exit 1
fi
if [ ! -f "$addon_dir/scripts/windows-npm.sh" ]; then
    echo "Error: Windows npm helper not found: $addon_dir/scripts/windows-npm.sh" >&2
    exit 1
fi
. "$addon_dir/scripts/windows-npm.sh"

logs_dir="$addon_dir/logs"
log_file="$logs_dir/build_scratch-editor.log"
if ! mkdir -p "$logs_dir" || ! : > "$log_file"; then
    echo "Error: Could not write build log: $log_file" >&2
    exit 1
fi
set -o pipefail
echo "Building scratch-editor with Windows npm. Log: $log_file" | tee -a "$log_file" || exit 1
if [ "$build_mode" == "--refresh" ]; then
    for package in task-herder scratch-storage scratch-svg-renderer scratch-paint scratch-render; do
        echo "Building @scratch/$package..." | tee -a "$log_file" || exit 1
        if ! windows_npm "$editor_dir" workspace-build "@scratch/$package" 2>&1 | tee -a "$log_file"; then
            echo "Error: @scratch/$package build failed. See $log_file" >&2
            exit 1
        fi
    done
fi
if [ -n "$build_mode" ]; then
    if ! windows_npm "$editor_dir" workspace-build "@scratch/scratch-vm" 2>&1 | tee -a "$log_file"; then
        echo "Error: scratch-vm build failed. See $log_file" >&2
        exit 1
    fi
fi
if [ -z "$skip_gui" ]; then
    for action in gui-clean gui-dist; do
        if ! windows_npm "$editor_dir" "$action" 2>&1 | tee -a "$log_file"; then
            echo "Error: scratch-gui $action failed. See $log_file" >&2
            exit 1
        fi
    done
fi
if [ -n "$link_desktop" ]; then
    desktop_gui="$desktop_dir/node_modules/@scratch/scratch-gui"
    expected_gui="$(realpath -e -- "$editor_dir/packages/scratch-gui")"
    if [ -z "$expected_gui" ]; then
        echo "Error: Could not resolve the local GUI directory." >&2
        exit 1
    fi
    if [ -L "$desktop_gui" ] && [ "$(realpath -e -- "$desktop_gui")" != "$expected_gui" ]; then
        echo "Error: Desktop GUI is linked to a different checkout: $desktop_gui" >&2
        exit 1
    fi
    for action in gui-register gui-link; do
        repository="$editor_dir"
        if [ "$action" == "gui-link" ]; then repository="$desktop_dir"; fi
        if ! windows_npm "$repository" "$action" 2>&1 | tee -a "$log_file"; then
            echo "Error: GUI $action failed. See $log_file" >&2
            exit 1
        fi
    done
    if [ "$(realpath -e -- "$desktop_gui")" != "$expected_gui" ] ||
       [ ! -f "$desktop_gui/dist/scratch-gui.js" ]; then
        echo "Error: Desktop does not resolve to the built scratch-editor GUI. See $log_file" >&2
        exit 1
    fi
fi
