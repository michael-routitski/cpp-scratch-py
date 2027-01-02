#!/bin/sh
# Install the scratchpad runtime and its launcher in the current user's home.

set -eu

source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
bin_dir=${HOME:?Set HOME before installing}/.local/bin
app_dir=$bin_dir/scratch-cpp-py
launcher=$bin_dir/scpp
work_dir=$bin_dir/.cpp-scratch-py-install
marker=.scpp-installed
launcher_tag='# Installed by cpp-scratch-py'

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

check_destinations() {
    if [ -e "$app_dir" ] || [ -L "$app_dir" ]; then
        if [ -L "$app_dir" ] || [ ! -d "$app_dir" ] || [ ! -f "$app_dir/$marker" ]; then
            fail "Existing directory is not managed by this installer: $app_dir"
        fi
    fi
    if [ -e "$launcher" ] || [ -L "$launcher" ]; then
        if [ -L "$launcher" ] || [ ! -f "$launcher" ] || ! grep -Fqx -- "$launcher_tag" "$launcher"; then
            fail "Existing command is not managed by this installer: $launcher"
        fi
    fi
}

stage_runtime() {
    mkdir -- "$work_dir/app"
    cp -- "$source_dir/main.py" "$work_dir/app/"
    for package in application asm_display code_editor compiler config export file_kernel tools_display mirror options_display persistence result_display terminal_kernel; do
        mkdir -- "$work_dir/app/$package"
        cp -- "$source_dir/$package/"*.py "$work_dir/app/$package/"
    done
    cp -- "$source_dir/config/template.cpp" "$source_dir/config/bitcalc_template.cpp" "$source_dir/config/includes.csv" "$source_dir/config/assembly_comments.csv" "$work_dir/app/config/"
    : > "$work_dir/app/$marker"
}

stage_launcher() {
    cat > "$work_dir/scpp" <<'EOF'
#!/bin/sh
# Installed by cpp-scratch-py
exec python3 "${HOME:?Set HOME before running scpp}/.local/bin/scratch-cpp-py/main.py" "$@"
EOF
    chmod 755 "$work_dir/scpp"
}

cleanup() {
    if [ -d "$work_dir/previous" ] && [ ! -e "$app_dir" ]; then
        mv -T -- "$work_dir/previous" "$app_dir" ||
            fail "Could not restore the previous installation from $work_dir/previous"
    fi
    rm -rf -- "$work_dir"
}

publish_installation() {
    if [ -d "$app_dir" ]; then
        mv -T -- "$app_dir" "$work_dir/previous"
        for state_file in .cpp-scratch-layout.txt .cpp-scratch-source.cpp; do
            if [ -f "$work_dir/previous/$state_file" ]; then
                cp -- "$work_dir/previous/$state_file" "$work_dir/app/$state_file"
            fi
        done
    fi
    mv -T -- "$work_dir/app" "$app_dir"
    if ! mv -fT -- "$work_dir/scpp" "$launcher"; then
        mv -T -- "$app_dir" "$work_dir/app"
        fail "Could not install the launcher at $launcher"
    fi
}

mkdir -p -- "$bin_dir"
(umask 077 && mkdir -- "$work_dir") || fail "Could not start installation in $work_dir"
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
check_destinations
stage_runtime
stage_launcher
publish_installation
printf 'Installed scpp at %s\n' "$launcher"
