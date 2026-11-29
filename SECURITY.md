# Security Policy

## Reporting Security Issues

If you discover a security vulnerability in GODMODE, please open a private issue or contact the maintainer directly. Do not disclose vulnerabilities publicly until they have been addressed.

## Security Design

- GODMODE runs as a regular user process and does not require root privileges for the application itself.
- Privileged operations (`pacman`, `systemctl`, process termination, cache cleanup) are executed individually via `sudo` only after explicit user confirmation.
- User input is validated before being passed to external commands to reduce the risk of command injection or option injection.
- External commands are invoked with argument lists rather than shell strings (`shell=True` is not used).
- The calculator uses a safe expression parser instead of `eval`.

## Known Limitations

- The **Quick Launch** tool executes a user-provided command. Use it only with commands you trust.
- GODMODE reads local system files (for example `/proc`, `/etc/os-release`, `/etc/resolv.conf`) to display information. These reads are local only.
- Network features (ping, DNS lookup, speed test) initiate outbound connections only when the user explicitly chooses those actions.

## Privacy

GODMODE does not transmit any system information to external servers. See the privacy section in [README.md](README.md) for details.
