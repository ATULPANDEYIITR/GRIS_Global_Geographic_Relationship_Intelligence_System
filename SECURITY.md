# Security policy

## Supported version

Security fixes are intended for the latest version on the default branch.

## Reporting a vulnerability

Please do not publish credentials, personal information, or exploitable details in a public issue. Use GitHub's private vulnerability reporting feature for this repository when it is enabled. If private reporting is unavailable, contact the repository owner privately through a verified channel.

## Security design and deployment notes

- The default server bind is `127.0.0.1`; do not bind to a public interface without an authentication and TLS layer.
- GRIS has no built-in authentication or multi-user access controls.
- JSON request bodies are limited to 1 MB, record counts are bounded, and data is validated before persistence.
- Workspace writes use a same-directory temporary file and atomic replacement.
- Static file serving is restricted to the known application assets; user-provided text is rendered as text in the browser.
- Responses include content-type, framing, referrer, and content-security policy protections.
- Operator workspace files may contain sensitive data. They are excluded from Git by default and should be protected with operating-system permissions and encrypted backups.
- The Docker configuration runs as a non-root user, drops Linux capabilities, and mounts a persistent data volume.
