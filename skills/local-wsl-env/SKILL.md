---
name: local-wsl-env
description: >-
  Use for this machine's WSL environment (本机 WSL 环境), including shell
  paths, development tools, proxy, Docker, NVIDIA/CUDA, WSLg and sudo
  (passwordless commands, sudo -A, ssh-askpass). Applies inside Ubuntu and
  from Windows targeting this distro. Skip generic Linux questions and
  Windows-side elevation.
metadata:
  short-description: Local WSL environment, toolchains, WSLg and sudo
---
# Local WSL execution environment

This machine runs Ubuntu 24.04 on WSL 2 as user `s`. Projects normally live
under `/home/s/project`. For environment checks and troubleshooting, read
the relevant section of the [local environment notes](references/environment.md).
They cover login-shell PATH differences, Python and Node.js, the local proxy,
Docker, CUDA compiler selection, WSLg and sandbox limitations.

## Choose the shell

Run the commands below in WSL Bash. From Windows PowerShell, use the target
distro's Bash, for example `wsl.exe -d Ubuntu -e bash -lc 'sudo -n -l'`.
Windows `sudo.exe` is unrelated. Run the GUI check and restart in the same
distro as the password prompt.

## Sudo

Use sudo only for authorized work that needs root. Passwordless access
does not expand the task. Skip the rest of this file for unprivileged work.

### 1. Check whether a password is needed

The following commands have `NOPASSWD` on this host. Check `sudo -n -l` if
the policy may have changed.

| Executable | Allowed arguments |
|---|---|
| `/usr/bin/apt`, `/usr/bin/apt-get`, `/usr/bin/dpkg` | Any |
| `/usr/bin/systemctl`, `/usr/sbin/service` | Any |
| `/usr/bin/tee` | Only `/proc/sys/vm/drop_caches` as the sole argument |

- For a matching command, run `sudo -n -- <command> [args...]` once. Skip Weston.
- Otherwise check the shared credential cache with `LC_ALL=C sudo -Nnv`.
  This checks without running the intended command or refreshing the ticket.
  The local timeout is 120 minutes across user `s`'s shells.
- If the check succeeds, run `sudo -n -- <command> [args...]` once. Skip Weston.
- Continue below only when sudo itself reports that a password is required
  before the command starts. Handle sandbox restrictions, policy denials and
  command errors separately. Never replay a command based on exit status alone.

### 2. Check GUI apps before restarting Weston

On this host the password dialog can fail to appear without an error.
Restart Weston before opening a new askpass dialog. **Restarting disconnects
WSLg apps and can lose unsaved work.** Audio may briefly drop out.

Immediately before restarting, set `SKILL_DIR` in the same shell to the
absolute WSL path of the directory containing this `SKILL.md`. Always run
[the GUI check](scripts/check-gui-apps.sh) through Bash. This works even
when Magpie installs the script with mode `0644`. Leave its permissions unchanged.

```bash
bash "$SKILL_DIR/scripts/check-gui-apps.sh"
```

The script only inspects X11 and Wayland connections. It ignores exactly
`/usr/bin/pulseaudio` and
`/usr/libexec/xdg-desktop-portal-gtk`, which recovered in local tests.

| Output and exit code | Action |
|---|---|
| `CLEAR` (0) | Proceed without an extra question. |
| `ACTIVE` (1) | Name the apps, explain that unsaved work may be lost and ask before restarting. |
| `UNKNOWN` (2), missing script or check failure | Explain what could not be checked and ask before restarting. |

If the sandbox blocks inspection, use the host's normal approval mechanism
to retry the read-only check where permitted. If the user closes the apps,
check again. Without clearance or explicit restart approval, leave Weston alone.

### 3. Restart once and wait for recovery

Weston lives in the WSLg system distro. A local `pkill` cannot reach it.
Run this Bash block only after step 2. It waits up to 30 seconds for a new
PID, including five seconds for the display to settle. On failure, stop
and report the error. Do not loop over restarts.

```bash
timeout 30s bash -c '
  set -eu
  cd /mnt/c
  system_distro() { wsl.exe --distribution "${WSL_DISTRO_NAME:?}" --system "$@"; }
  old=$(system_distro pgrep -x weston)
  [[ $old =~ ^[0-9]+$ ]] || exit 1
  system_distro pkill -9 -x weston
  while sleep 1; do
    new=$(system_distro pgrep -x weston) || continue
    if [[ $new =~ ^[0-9]+$ && $new != "$old" ]]; then
      sleep 5
      [[ $(system_distro pgrep -x weston) == "$new" ]] || exit 1
      exit 0
    fi
  done
  exit 1
'
```

### 4. Open the password dialog

Use the wrapper for this command only. For example, with the authorized
command and arguments stored in a Bash array named `command_args`:

```bash
SUDO_ASKPASS=/home/s/bin/ssh-askpass-notify sudo -A -- "${command_args[@]}"
```

Allow about two minutes for the user to enter the password on the Windows
desktop. The wrapper reports progress on stderr. `waiting for password`
means the dialog was requested. `submitted` means sudo received input and
may retry an incorrect password. On cancellation, timeout or failure, stop
and report the outcome. Check whether the command ran before considering a retry.

Never run the wrapper on its own or capture its password output. Do not
persist `SUDO_ASKPASS`, modify `/usr/bin/ssh-askpass`, or change sudoers
as part of this flow. Return to unprivileged commands as soon as possible.
