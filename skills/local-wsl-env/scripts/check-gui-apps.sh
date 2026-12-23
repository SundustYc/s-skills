#!/usr/bin/env bash
# Read-only WSLg check. Exit 0 = CLEAR, 1 = ACTIVE, 2 = UNKNOWN.
set -u

unknown() {
    printf 'UNKNOWN %s\n' "$1"
    exit 2
}

[[ -n ${WSL_DISTRO_NAME:-} ]] || unknown 'Missing WSL_DISTRO_NAME'
# A Linux cwd may be untranslatable in the WSLg system distro.
cd /mnt/c || unknown 'Cannot access /mnt/c'
system_distro() {
    timeout 5s wsl.exe --distribution "$WSL_DISTRO_NAME" --system "$@"
}

# Use a single PID namespace for ss and /proc. Ubuntu alone cannot see
# PulseAudio running in the system distro. Do not print unrelated sockets.
snapshot=$(system_distro ss -xHapn 2>&1) || unknown 'Cannot inspect WSLg sockets'
declare -A owners=() clients=()
x11=0 wayland=0
while read -r type state recv send address inode peer_address peer owners_field; do
    [[ $type == u_* ]] || unknown 'Unexpected ss output'
    [[ $type == u_str ]] || continue
    if [[ $state == ESTAB && $inode =~ ^[0-9]+$ ]]; then
        owners[$inode]=$owners_field
    fi
    case "$address" in
        /tmp/.X11-unix/X0|@/tmp/.X11-unix/X0) display=x11 ;;
        /mnt/wslg/runtime-dir/wayland-0) display=wayland ;;
        *) continue ;;
    esac
    case "$state" in
        LISTEN)
            [[ $recv == 0 ]] || unknown 'Pending display connection'
            if [[ $display == x11 ]]; then x11=1; else wayland=1; fi ;;
        ESTAB)
            [[ $peer =~ ^[1-9][0-9]*$ ]] || unknown 'Missing display peer'
            clients[$peer]=$display ;;
        *) unknown 'Display connection changing' ;;
    esac
done <<< "$snapshot"
(( x11 && wayland )) || unknown 'Missing X11 or Wayland listener'

# Resolve the client end of each connection, not the compositor. ss truncates
# process names. Verify that the same file descriptor still owns this socket.
declare -A apps=()
owner_pattern='pid=([0-9]+),fd=([0-9]+)'
for peer in "${!clients[@]}"; do
    rest=${owners[$peer]-}
    [[ $rest =~ $owner_pattern ]] || unknown "Unidentified ${clients[$peer]} client"
    while [[ $rest =~ $owner_pattern ]]; do
        pid=${BASH_REMATCH[1]} fd=${BASH_REMATCH[2]}
        rest=${rest#*"${BASH_REMATCH[0]}"}
        links=$(system_distro readlink "/proc/$pid/fd/$fd" "/proc/$pid/exe") ||
            unknown 'Cannot resolve display client'
        [[ $links == "socket:[$peer]"$'\n'/* ]] || unknown 'Display client changed'
        exe=${links#*$'\n'}
        case "$exe" in
            /usr/bin/pulseaudio|/usr/libexec/xdg-desktop-portal-gtk) continue ;;
        esac
        apps[$pid]=${exe##*/}
    done
done

if (( ${#apps[@]} )); then
    printf 'ACTIVE\n'
    for pid in "${!apps[@]}"; do
        printf '  %q (WSLg PID %s)\n' "${apps[$pid]}" "$pid"
    done
    exit 1
fi
printf 'CLEAR\n'
