# Security Policy

## Reporting Security Issues

If you discover a security vulnerability in GODMODE, please open a private issue or contact the maintainer directly. Do not disclose vulnerabilities publicly until they have been addressed.

## Security Design

- GODMODE runs as a regular user process and does not require root privileges for the application itself.
- Privileged operations (`pacman`, `apt`, `dnf`, `zypper`, `systemctl`, cache cleanup) are executed individually via `sudo` only after explicit user confirmation. GODMODE never auto-elevates silently.
- On Windows, service management uses PowerShell cmdlets without automatic elevation. If administrator rights are missing, GODMODE explains that the terminal must be restarted as Administrator; operations are never performed behind the user's back.
- User input is validated before being passed to external commands to reduce the risk of command injection or option injection. Service names passed to PowerShell are additionally single-quoted after character validation.
- External commands are invoked with argument lists rather than shell strings (`shell=True` is not used).
- The calculator uses a safe expression parser instead of `eval`.
- Cleanup targets are guarded: the filesystem root, the user's home directory as a whole, `C:\Users` and critical system directories (including symlink aliases such as `/bin`) are never cleared. Symlinks and Windows junctions are removed as links without following them, and deletion never leaves the chosen target directory. A temp directory must additionally have a recognized name (`tmp`, `Temp`, macOS `T`), which neutralizes a hostile `TMPDIR` pointing at user data.

## Known Limitations

- The **Quick Launch** tool executes a user-provided command. Use it only with commands you trust.
- GODMODE reads local system files (for example `/proc`, `/etc/os-release`, `/etc/resolv.conf`) to display information. These reads are local only.
- Network features (ping, DNS lookup, speed test) initiate outbound connections only when the user explicitly chooses those actions.
- The macOS launchd integration is intentionally limited to safe operations (list, status, `kickstart` with confirmation); it never unloads or boot-outs system services on its own.

## Privacy

GODMODE does not transmit any system information to external servers. See the privacy section in [README.md](README.md) for details.
