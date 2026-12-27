#!/bin/sh
# Remove the current user's managed scratchpad runtime and launcher.

set -eu

bin_dir=${HOME:?Set HOME before uninstalling}/.local/bin
app_dir=$bin_dir/scratch-cpp-py
launcher=$bin_dir/scpp
work_dir=$bin_dir/.cpp-scratch-py-install
marker=.scpp-installed
launcher_tag='# Installed by cpp-scratch-py'

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

remove_launcher() {
    if [ -e "$launcher" ] || [ -L "$launcher" ]; then
        if [ -L "$launcher" ] || [ ! -f "$launcher" ] || ! grep -Fqx -- "$launcher_tag" "$launcher"; then
            fail "Existing command is not managed by this installer: $launcher"
        fi
        rm -- "$launcher"
    fi
}

if [ ! -d "$bin_dir" ]; then
    printf '%s\n' 'scpp is already uninstalled.'
    exit 0
fi

(umask 077 && mkdir -- "$work_dir") || fail "Could not start uninstallation in $work_dir"
trap 'rmdir -- "$work_dir"' EXIT
trap 'exit 1' HUP INT TERM

if [ -e "$app_dir" ] || [ -L "$app_dir" ]; then
    if [ -L "$app_dir" ] || [ ! -d "$app_dir" ] || [ ! -f "$app_dir/$marker" ]; then
        fail "Existing directory is not managed by this installer: $app_dir"
    fi
fi

remove_launcher
rm -rf -- "$app_dir"
printf '%s\n' 'scpp is uninstalled.'
