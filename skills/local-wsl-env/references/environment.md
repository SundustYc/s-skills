# Local WSL environment

Checked on 2026-12-23 from the Ubuntu host and a fresh WSL login shell.
These versions describe the machine on that date. Follow project pins and
recheck the relevant tool in the shell that will run the task.

## Host, files and services

| Item | Observed value |
|---|---|
| Distribution | Default distro `Ubuntu`, WSL 2, Ubuntu 24.04.3 LTS, x86_64 |
| Windows / WSL / WSLg | Build 10.0.26300.10251 / 3.0.5.0 / 1.0.79 |
| Running kernel | `6.18.58.1-microsoft-standard-WSL2` |
| Account | `s`, home `/home/s`, Bash 5.2, projects under `/home/s/project` |
| Resources visible to WSL | Ryzen 5 7500F, 12 logical CPUs, 15.43 GiB RAM, 4 GiB swap |
| Filesystems | Linux root and projects on ext4, Windows drives on 9p under `/mnt/c` and `/mnt/d` |

Use `wslpath -w` or `wslpath -u` to translate paths. Windows sees the
project directory as `\\wsl.localhost\Ubuntu\home\s\project`. Check live
space with `df -h / /mnt/c /mnt/d` before large downloads or builds.

The host runs systemd as PID 1. Snap was purged, including the obsolete
snapd mount. `systemctl is-system-running` reported `running` and
`systemctl --failed` listed no failed units.

## Shell and development tools

From Windows, use a login shell for development commands. On this host
`~/.profile` sources `~/.bashrc`, which sets up CUDA and NVM for
non-interactive logins. Check the paths in the shell that will run the task:

```powershell
wsl.exe -d Ubuntu --exec bash -lc 'command -v node npm pnpm nvcc'
```

A fresh `wsl.exe -d Ubuntu --exec bash -c` skips those startup files.
In that case `npm` resolved to `/mnt/d/Environment/nodejs/npm` and
`node` and `nvcc` were missing. Switch to `bash -lc` before installing tools.

- **Node.js** is managed by NVM. The default was Node 24.23.0, npm 11.21.3
  and pnpm 9.15.9 via Corepack. All three resolved under `~/.nvm` in
  interactive Bash and `bash -lc`. Run `nvm use` for a project's `.nvmrc`.
  For Linux builds, `node -p process.platform` should print `linux`.

- **Python** has system Python 3.12.3 (`/usr/bin/python3`, externally managed),
  uv 0.13.12 under `~/.local/bin`, pipx 1.4.3 and Conda 26.10.0 in `~/miniconda3`.
  Use the project's environment. For Conda in a fresh shell, run
  `. "$HOME/miniconda3/etc/profile.d/conda.sh"` before `conda activate`.
- **Kimi Code** is under `$HOME/.kimi-code/bin`. If absent from PATH,
  use `export PATH="$HOME/.kimi-code/bin:$PATH"` in that shell.
- **Build tools** include Git 2.55.0, GCC 13.3, CMake 3.28.3 and OpenJDK 21.
  `rg`, `jq`, `gh`, `curl`, `wget` and `ffmpeg` are available.

## Network and sandbox

`wslinfo --networking-mode` reported `mirrored`. The agent shell had
`HTTP_PROXY`, `HTTPS_PROXY` and `ALL_PROXY` plus lowercase equivalents
pointing to `http://127.0.0.1:7897`. The host could reach that local port.
Proxy settings can vary across shells. Check presence without printing
credentials, for example `printenv | cut -d= -f1 | grep -i '_proxy$'`.

In this Codex sandbox, PID 1 was `codex`, `/dev/dxg` was hidden and the
local proxy, Windows interop, sudo and WSLg inspection were blocked.
If a task needs host access, use the platform's approval flow to verify
the specific operation on the host before changing configuration.

## Docker and NVIDIA

- Ubuntu's `docker.service` and `containerd.service` were active. User `s`
  belongs to the `docker` group. Context `default` uses
  `unix:///var/run/docker.sock`. Docker client and server were 29.10.1,
  Compose v5.8.1 and Buildx v0.39.1. Check `docker context show`,
  `docker version` and `docker compose version` without sudo.
- The host exposed `/dev/dxg` and an RTX 4070 Ti SUPER with 16,376 MiB
  VRAM, driver 617.42. Verify with `/usr/lib/wsl/lib/nvidia-smi`.
  Docker lists the NVIDIA runtime alongside the default `runc`.
  NVIDIA Container Toolkit was 1.18.0. GPU use inside a container was untested.
- **CUDA 12.8** is the default. `CUDA_HOME` and the `/usr/local/cuda`
  symlink both point to `/usr/local/cuda-12.8`. `nvcc --version` reported
  12.8.93. A fresh CMake build and a GPU kernel ran with runtime 12.8.
  Ubuntu's CUDA 12.0 toolkit was removed. Old CMake caches may still point
  to `/usr/bin/nvcc`. For affected projects, configure in a new build
  directory with the project's usual options and verify `CMAKE_CUDA_COMPILER`.

## WSLg

The host uses `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0` and
`PULSE_SERVER=unix:/mnt/wslg/PulseServer`. The system distro owns Weston.
A local restart test showed PulseAudio reconnecting on playback and
`xdg-desktop-portal-gtk` restarting on the next D-Bus request. The latter
can show `failed` until then. Other GUI clients may lose unsaved work.
Follow the GUI check in [SKILL.md](../SKILL.md) before a restart.
