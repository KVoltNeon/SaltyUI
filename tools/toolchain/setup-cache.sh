#!/bin/sh
# Opt in once per Linux user. Never source checkout code at shell startup.
set -eu
umask 077

usage() {
    printf 'Usage: %s [bash|zsh|fish]\n' "$0" >&2
    exit 2
}

[ "$#" -le 1 ] || usage
: "${HOME:?Set HOME to your Linux home directory}"
shell=${1-${SHELL:-}}
line='export BLOOD_CACHE_MAX_GB="${BLOOD_CACHE_MAX_GB:-2}" # SaltyUI'
case ${shell##*/} in
    bash)
        # Bash reads the first existing login profile, or .bashrc for regular terminals.
        profile=$HOME/.profile
        for path in "$HOME/.bash_profile" "$HOME/.bash_login"; do
            if [ -f "$path" ]; then
                profile=$path
                break
            fi
        done
        set -- "$HOME/.bashrc" "$profile"
        ;;
    zsh) set -- "${ZDOTDIR:-$HOME}/.zshenv" ;;
    fish)
        line='test -n "$BLOOD_CACHE_MAX_GB"; or set -gx BLOOD_CACHE_MAX_GB 2 # SaltyUI'
        set -- "${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d/saltyui-blood.fish"
        ;;
    *) usage ;;
esac

can_update() {
    case $1 in /*) ;; *) return 1 ;; esac
    [ ! -L "$1" ] || return 1
    [ ! -e "$1" ] || { [ -f "$1" ] && [ -r "$1" ] && [ -w "$1" ]; }
}

for path do
    if ! can_update "$path"; then
        printf 'Leaving %s untouched. Add this line manually if appropriate.\n%s\n' "$path" "$line" >&2
        exit 1
    fi
done
for path do
    if [ -f "$path" ] && grep -Fqx "$line" "$path"; then
        printf 'Already configured in %s\n' "$path"
    else
        mkdir -p "$(dirname "$path")"
        printf '\n%s\n' "$line" >> "$path"
        printf 'Added the BLOOD cache default to %s\n' "$path"
    fi
done
printf 'Open a new terminal to use the 2 GiB default across projects.\n'
