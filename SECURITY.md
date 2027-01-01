# Security Policy

## Supported versions

Security fixes are developed against the latest maintained release. Development branches may contain incomplete features and must not be deployed to production.

## Reporting a vulnerability

Please do not publish exploitable vulnerabilities, credentials, bot tokens, personal data, or attack instructions in public issues.

Use GitHub's private vulnerability reporting feature when available. If it is unavailable, contact the repository maintainer privately through a verified contact channel listed on the repository profile.

Include:
- A concise description and impact.
- Affected version/commit.
- Minimal reproduction steps that do not expose real users or production data.
- Suggested mitigation, if known.

## Secret handling

- Never commit .env files, bot tokens, passwords, signing keys, or database credentials.
- Rotate any credential that has been exposed.
- Logs and bug reports must redact secrets and personal data.
- Use least-privilege Telegram bot permissions.

## Deployment warning

The development branch is not a production release. Back up the database before migrations or upgrades.
