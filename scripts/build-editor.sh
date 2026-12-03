#!/usr/bin/env bash
# Build and link the local scratch-editor GUI.
addon_name="jtScratch"
addon_dir="$ETROBO_ADDON/$addon_name"

unset if_needed
if [ "$#" == "1" ] && [ "$1" == "--if-needed" ]; then
    if_needed="if-needed"
elif [ "$#" != "0" ]; then
    echo "Error: Invalid editor build arguments." >&2
    exit 1
fi

if [ "$ETROBO_OS" != "win" ]; then
    echo "Error: Linked Scratch Desktop builds require the Windows etrobo environment." >&2
    exit 1
fi
editor_dir="$addon_dir/repos/scratch-editor"
desktop_dir="$addon_dir/repos/scratch-desktop"
if [ ! -f "$editor_dir/package.json" ] || [ ! -f "$editor_dir/packages/scratch-gui/package.json" ]; then
    echo "Error: scratch-editor repository not found. Run jtScratch install first." >&2
    exit 1
fi
if [ ! -f "$desktop_dir/package.json" ]; then
    echo "Error: scratch-desktop repository not found. Run jtScratch install first." >&2
    exit 1
fi
if [ ! -f "$editor_dir/node_modules/.bin/webpack.cmd" ] ||
   [ ! -f "$desktop_dir/node_modules/.bin/electron-builder.cmd" ]; then
    echo "Error: Windows dependencies are missing. Run jtScratch install first." >&2
    exit 1
fi
if [ ! -f "$addon_dir/scripts/windows-npm.sh" ]; then
    echo "Error: Windows npm helper not found: $addon_dir/scripts/windows-npm.sh" >&2
    exit 1
fi
. "$addon_dir/scripts/windows-npm.sh"

# Reject workspace links or existing Desktop links pointing to another checkout.
for package in task-herder scratch-storage scratch-svg-renderer scratch-paint scratch-render scratch-vm scratch-gui; do
    actual="$(realpath -e -- "$editor_dir/node_modules/@scratch/$package")"
    expected="$(realpath -e -- "$editor_dir/packages/$package")"
    if [ -z "$actual" ] || [ -z "$expected" ] || [ "$actual" != "$expected" ]; then
        echo "Error: Workspace @scratch/$package does not point to $editor_dir/packages/$package." >&2
        exit 1
    fi
done
desktop_gui="$desktop_dir/node_modules/@scratch/scratch-gui"
expected_gui="$(realpath -e -- "$editor_dir/packages/scratch-gui")"
if [ -L "$desktop_gui" ] && [ "$(realpath -e -- "$desktop_gui")" != "$expected_gui" ]; then
    echo "Error: Desktop GUI is linked to a different checkout: $desktop_gui" >&2
    exit 1
fi

# Serialize editor builds and cache checks across build and start commands.
logs_dir="$addon_dir/logs"
cache_file="$logs_dir/build_scratch-editor.state"
if ! mkdir -p "$logs_dir" || ! exec 9>"$logs_dir/build_scratch-editor.lock" || ! flock -x 9; then
    echo "Error: Could not lock the scratch-editor build state in $logs_dir." >&2
    exit 1
fi
set -o pipefail

# Hash source files, npm's installation marker, and the Windows build environment.
editor_inputs() {
    local source_hash environment_hash lock_hash script_hash editor_real lock_info
    editor_real="$(realpath -e -- "$editor_dir")" || return 1
    source_hash="$(
        cd "$editor_dir" || exit 1
        set -o pipefail
        git ls-files -z --cached --others --exclude-standard |
            while IFS= read -r -d '' file; do
                if [ -e "$file" ] || [ -L "$file" ]; then
                    printf '%s\0' "$file"
                fi
            done | xargs -0 -r sha256sum | sha256sum
    )" || return 1
    lock_hash="unavailable"
    lock_info="unavailable"
    if [ -f "$editor_dir/node_modules/.package-lock.json" ]; then
        lock_hash="$(sha256sum "$editor_dir/node_modules/.package-lock.json")" || return 1
        lock_info="$(stat -c '%i %s %y %z' "$editor_dir/node_modules/.package-lock.json")" || return 1
    fi
    script_hash="$(sha256sum "$addon_dir/scripts/build-editor.sh" \
        "$addon_dir/scripts/windows-npm.sh" "$addon_dir/scripts/windows-npm.ps1" \
        "$addon_dir/scripts/windows-environment.ps1" | sha256sum)" || return 1
    environment_hash="$(windows_npm "$editor_dir" build-info)" || return 1
    environment_hash="${environment_hash%$'\r'}"
    if [[ ! "$environment_hash" =~ ^[0-9a-f]{64}$ ]]; then
        echo "Error: Could not identify the Windows build environment." >&2
        return 1
    fi
    printf '%s\n' "$editor_real" "$source_hash" "$lock_hash" "$lock_info" \
        "$script_hash" "$environment_hash" | sha256sum
}

# Include every GUI file so deleted or changed assets invalidate the cache.
gui_output() {
    (
        cd "$editor_dir/packages/scratch-gui/dist" || exit 1
        set -o pipefail
        find . \( -type f -o -type l \) -print0 | sort -z | xargs -0 -r sha256sum | sha256sum
    )
}

if ! inputs_before="$(editor_inputs)"; then
    echo "Error: Could not determine scratch-editor build inputs." >&2
    exit 1
fi
if [ -n "$if_needed" ] && [ -f "$editor_dir/node_modules/.package-lock.json" ] && [ -f "$cache_file" ] &&
   [ -e "$desktop_gui" ] &&
   [ "$(realpath -e -- "$desktop_gui")" == "$expected_gui" ] &&
   [ -f "$desktop_gui/dist/scratch-gui.js" ]; then
    if ! output_before="$(gui_output)"; then
        echo "Error: Could not verify the scratch-editor GUI output." >&2
        exit 1
    fi
    if [ "$(printf '%s\n%s\n' "$inputs_before" "$output_before")" == "$(cat "$cache_file")" ]; then
        echo "scratch-editor inputs and GUI output are unchanged; skipping the editor build."
        exit 0
    fi
fi
if ! rm -f -- "$cache_file"; then
    echo "Error: Could not invalidate scratch-editor build state: $cache_file" >&2
    exit 1
fi

# Build editor packages and the distributable GUI before linking it to Desktop.
log_file="$logs_dir/build_scratch-editor.log"
: > "$log_file"
if [ "$?" != "0" ]; then
    echo "Error: Could not write build log: $log_file" >&2
    exit 1
fi
if ! echo "Building scratch-editor with Windows npm. Log: $log_file" | tee -a "$log_file"; then
    echo "Error: Could not write build log: $log_file" >&2
    exit 1
fi
for package in task-herder scratch-storage scratch-svg-renderer scratch-paint scratch-render scratch-vm; do
    if ! echo "Building @scratch/$package..." | tee -a "$log_file"; then
        echo "Error: Could not write build log: $log_file" >&2
        exit 1
    fi
    if ! windows_npm "$editor_dir" workspace-build "@scratch/$package" 2>&1 | tee -a "$log_file"; then
        echo "Error: @scratch/$package build failed. See $log_file" >&2
        exit 1
    fi
done
for action in gui-clean gui-dist gui-register; do
    if ! echo "Running $action..." | tee -a "$log_file"; then
        echo "Error: Could not write build log: $log_file" >&2
        exit 1
    fi
    if ! windows_npm "$editor_dir" "$action" 2>&1 | tee -a "$log_file"; then
        echo "Error: scratch-editor $action failed. See $log_file" >&2
        exit 1
    fi
done
if ! windows_npm "$desktop_dir" gui-link 2>&1 | tee -a "$log_file"; then
    echo "Error: Could not link scratch-editor GUI to Desktop. See $log_file" >&2
    exit 1
fi
if [ "$(realpath -e -- "$desktop_gui")" != "$expected_gui" ] ||
   [ ! -f "$desktop_gui/dist/scratch-gui.js" ]; then
    echo "Error: Desktop does not resolve to the built scratch-editor GUI. See $log_file" >&2
    exit 1
fi

# Only cache a complete build made from unchanged inputs.
if ! inputs_after="$(editor_inputs)" || ! output_after="$(gui_output)"; then
    echo "Error: Could not record the scratch-editor build state." >&2
    exit 1
fi
if [ "$inputs_before" != "$inputs_after" ]; then
    echo "Error: scratch-editor build inputs changed during the build. Run the command again." >&2
    exit 1
fi
if [ ! -f "$editor_dir/node_modules/.package-lock.json" ]; then
    echo "npm installation marker is missing; the editor will be rebuilt on the next start."
    echo "The local GUI link will remain in scratch-desktop/node_modules."
    exit 0
fi
state_temp="$(mktemp "$logs_dir/build_scratch-editor.state.XXXXXXXX")"
if [ "$?" != "0" ] || [ -z "$state_temp" ]; then
    echo "Error: Could not create temporary scratch-editor build state in $logs_dir." >&2
    exit 1
fi
if ! printf '%s\n%s\n' "$inputs_after" "$output_after" > "$state_temp" ||
   ! mv -f -- "$state_temp" "$cache_file"; then
    echo "Error: Could not save scratch-editor build state: $cache_file" >&2
    rm -f -- "$state_temp" || echo "Error: Could not remove $state_temp." >&2
    exit 1
fi

# Keep the GUI link for the Desktop build or development server.
echo "The local GUI link will remain in scratch-desktop/node_modules."
