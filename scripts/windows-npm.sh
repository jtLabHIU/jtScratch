#!/usr/bin/env bash
# Run npm in a Windows-accessible repository through the Windows Node.js environment.
windows_npm() {
    local repository="$1"
    local action="$2"
    local workspace="$3"
    local browser="$4"
    local port="${5:-8601}"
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

    if [ "$action" != "start" ] && [ "$action" != "workspace-start" ] && [ "$action" != "s3h-start" ]; then
        if [ -n "$workspace" ]; then
            powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$helper_windows" \
                -Directory "$repository_windows" -Workspace "$workspace" -Action "$action"
        else
            powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$helper_windows" \
                -Directory "$repository_windows" -Action "$action"
        fi
        return "$?"
    fi

    # Keep the Windows launcher running until Ctrl+C can be handled explicitly.
    local stop_helper="$addon_dir/scripts/windows-stop.ps1"
    local stop_helper_windows token_file token launcher status browser_launcher browser_helper_windows
    local interrupted
    unset interrupted
    if [ ! -f "$stop_helper" ]; then
        echo "Error: Windows stop helper not found: $stop_helper" >&2
        return 1
    fi
    stop_helper_windows="$(wslpath -w "$stop_helper")"
    if [ "$?" != "0" ] || [ -z "$stop_helper_windows" ]; then
        echo "Error: Could not convert the Windows stop helper path: $stop_helper" >&2
        return 1
    fi
    token_file="$(mktemp "${TMPDIR:-/tmp}/jtScratch-start-XXXXXXXX")"
    if [ "$?" != "0" ] || [ -z "$token_file" ]; then
        echo "Error: Could not create a temporary Windows start token." >&2
        return 1
    fi
    token="${token_file##*/}"

    trap 'interrupted=interrupted' INT
    local start_args=(-Directory "$repository_windows" -StartToken "$token" -Action "$action" -Port "$port")
    if [ -n "$workspace" ]; then start_args+=(-Workspace "$workspace"); fi
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$helper_windows" "${start_args[@]}" &
    launcher="$!"
    if [ -n "$browser" ]; then
        if [ ! -f "$addon_dir/scripts/windows-browser.ps1" ] ||
           ! browser_helper_windows="$(wslpath -w "$addon_dir/scripts/windows-browser.ps1")" ||
           [ -z "$browser_helper_windows" ]; then
            echo "Error: Could not locate the Windows browser helper; the server will remain running." >&2
        else
            powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$browser_helper_windows" \
                -StartToken "$token" -Port "$port" &
            browser_launcher="$!"
        fi
    fi
    while :; do
        if [ -z "$interrupted" ]; then
            wait "$launcher"
            status="$?"
        fi
        if [ -z "$interrupted" ]; then
            break
        fi
        unset interrupted

        # Stop only processes belonging to this start invocation.
        if ! powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$stop_helper_windows" \
            -StartToken "$token"; then
            echo "Error: Could not stop the Windows start process; try Ctrl+C again." >&2
            if ! kill -0 "$launcher" 2>/dev/null; then
                status=1
                break
            fi
            continue
        fi
        if kill -0 "$launcher" 2>/dev/null; then
            if ! kill "$launcher" && kill -0 "$launcher" 2>/dev/null; then
                echo "Error: Could not stop the WSL Windows launcher ($launcher)." >&2
                status=1
                break
            fi
        fi
        wait "$launcher" 2>/dev/null
        status=130
        break
    done
    trap - INT
    if [ -n "$browser_launcher" ]; then
        if ! wait "$browser_launcher"; then
            echo "Warning: The editor browser helper did not complete successfully." >&2
        fi
    fi
    if ! rm -- "$token_file"; then
        echo "Error: Could not remove $token_file." >&2
        return 1
    fi
    return "$status"
}
