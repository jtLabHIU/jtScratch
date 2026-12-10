#!/usr/bin/env bash
# Report work in a repository that exists only there and would be lost or left behind without it.
report_unsaved_work() {
    local repository="$1"
    local changes commits stashes marker marker_path
    unset unsaved_work

    if ! changes="$(git -C "$repository" status --porcelain --untracked-files=normal)" ||
       ! commits="$(git -C "$repository" log --oneline HEAD --branches --not --remotes)" ||
       ! stashes="$(git -C "$repository" stash list)"; then
        echo "Error: Could not check $repository for unsaved work." >&2
        return 1
    fi
    if [ -n "$changes" ]; then
        echo "Uncommitted changes in $repository:" >&2
        printf '%s\n' "$changes" | sed 's/^/  /' >&2
        unsaved_work="unsaved"
    fi
    if [ -n "$commits" ]; then
        echo "Unpushed commits in $repository:" >&2
        printf '%s\n' "$commits" | sed 's/^/  /' >&2
        unsaved_work="unsaved"
    fi
    if [ -n "$stashes" ]; then
        echo "Stashes in $repository:" >&2
        printf '%s\n' "$stashes" | sed 's/^/  /' >&2
        unsaved_work="unsaved"
    fi
    for marker in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD BISECT_LOG rebase-merge rebase-apply; do
        if ! marker_path="$(git -C "$repository" rev-parse --path-format=absolute --git-path "$marker")"; then
            echo "Error: Could not check $repository for an unfinished Git operation." >&2
            return 1
        fi
        if [ -e "$marker_path" ]; then
            echo "Unfinished Git operation ($marker) in $repository" >&2
            unsaved_work="unsaved"
        fi
    done
    [ -z "$unsaved_work" ]
}

# Check whether a path is the given directory or is inside it.
# Compare actual directories, because Windows paths can differ only in letter case.
is_same_or_inside() {
    local path="$1"
    local directory="$2"
    while :; do
        if [ "$path" == "$directory" ] || [ "$path" -ef "$directory" ]; then
            return 0
        fi
        if [ "$path" == "/" ]; then
            return 1
        fi
        path="$(dirname -- "$path")"
    done
}
