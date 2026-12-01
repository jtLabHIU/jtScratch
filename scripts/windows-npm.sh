#!/usr/bin/env bash
# Run npm in a Windows-accessible repository through the Windows Node.js environment.
windows_npm() {
    local repository="$1"
    local action="$2"
    local helper="$addon_dir/scripts/windows-npm.ps1"
    local helper_windows repository_windows repository_real

    if [ "$(command -v powershell.exe)" == "" ] || [ "$(command -v wslpath)" == "" ]; then
        echo "Error: powershell.exe and wslpath are required to run Windows npm." >&2
        return 1
    fi
    if [ ! -f "$helper" ]; then
        echo "Error: Windows npm helper not found: $helper" >&2
        return 1
    fi
    helper_windows="$(wslpath -w "$helper")"
    if [ "$?" != "0" ] || [ -z "$helper_windows" ]; then
        echo "Error: Could not convert the Windows npm helper path: $helper" >&2
        return 1
    fi
    repository_real="$(realpath -e -- "$repository")"
    if [ "$?" != "0" ] || [ -z "$repository_real" ]; then
        echo "Error: Could not resolve repository path: $repository" >&2
        return 1
    fi
    repository_windows="$(wslpath -w "$repository_real")"
    if [ "$?" != "0" ] || [ -z "$repository_windows" ]; then
        echo "Error: Could not convert the repository to a Windows path: $repository" >&2
        return 1
    fi
    if [[ ! "$repository_windows" =~ ^[A-Za-z]:\\ ]]; then
        echo "Error: Windows npm requires a repository on a Windows drive: $repository" >&2
        return 1
    fi

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$helper_windows" \
        -Directory "$repository_windows" -Action "$action"
}
