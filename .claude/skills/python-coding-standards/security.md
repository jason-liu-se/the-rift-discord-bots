<!-- Adapted from https://github.com/tacogips/claude-code-agent/tree/94624e601aa3b2a0fcadfda483228680ba1904e9/.agents/skills/ts-coding-standards (MIT, (c) tacogips). Trimmed to general guidance and aligned with this repo. -->

# Security: Keeping Secrets Out

Code, tests, docs, logs, Discord replies, and commit messages must never contain
information that exposes the host machine or credentials.

## Never Include

| Category                | Examples                                                       |
| ----------------------- | -------------------------------------------------------------- |
| Host absolute paths     | `/home/<user>/...`, `/Users/<user>/...`, `C:\Users\<user>\...` |
| Environment values      | `TOKEN`, `MONGO_ID`, any value from `.env`                     |
| Database credentials    | Connection strings with passwords                              |
| Keys                    | SSH private keys, signing keys, key passphrases                |
| Service credentials     | Bot tokens, OAuth secrets, API keys                            |
| Private repository URLs | Unless the user explicitly asks                                |

## Guidelines

- **Paths:** use paths relative to the project root, or build them from the
  module's location (`Path(__file__).resolve().parent / "file.md"`).
- **Credentials:** read them from the environment (`.env`, loaded in
  `bot_main.py`), never hard-code them, including in tests and examples. In
  example config, show a placeholder, not a real value.
- **Logs and replies:** don't log secrets or full connection strings, and never
  echo exception text from PyMongo or Discord to users.
- **Discord content:** text a user supplies and the bot re-posts (scheduled
  messages, reward names) can ping `@everyone` or roles; pass
  `allowed_mentions` when that's not intended.
- **Docs:** describe locations relative to the repo, not your machine.

## Before Committing

- [ ] No absolute host paths
- [ ] No environment variable values (names and references are fine)
- [ ] No tokens, keys, or passwords
- [ ] No connection strings with credentials
- [ ] No private repository URLs (unless requested)

## If a Request Would Break These Rules

1. Warn the user about the risk.
2. Suggest a safe alternative (environment variable, secret manager).
3. Proceed only if the user confirms after understanding the risk.

## References

- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [The Twelve-Factor App: Config](https://12factor.net/config)
