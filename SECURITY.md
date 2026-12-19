# Security Policy

## Supported Versions

This is an educational/demonstration project. Security updates are provided on a best-effort basis.

| Version | Supported          |
| ------- | ------------------ |
| Latest  | :white_check_mark: |
| Older   | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please report it responsibly:

1. **Do not** open a public issue for security vulnerabilities
2. Email security concerns to the repository maintainer via GitHub
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond to security reports within 7 days and work with you to address the issue.

## Security Considerations

**Important**: This is a demonstration/educational platform intended for learning Zero Trust concepts. 

### Demo Mode Warnings

- Demo mode uses a fixed manager login and generated passwords for 20 fake users, with no email, SMS, authenticator or face step
- Do NOT deploy demo mode to production or expose it to untrusted networks
- Demo manager credentials (`Ztna`/`Ztna123`) are publicly documented

### Production Deployment

For production use:

1. Set `ZTNA_DEMO=0`
2. Set your own `ZTNA_MANAGER_USER` and `ZTNA_MANAGER_PASSWORD`; never reuse the public demo password
3. Configure strong `ZTNA_ADMIN_KEY` (32+ characters)
4. Configure strong `ZTNA_AUDIT_ANCHOR_KEY` (32+ characters)
5. Use proper OIDC/Keycloak integration instead of local auth
6. Deploy behind TLS termination (nginx, Traefik)
7. Enable `ZTNA_ADMIN_REQUIRE_MTLS=1` for admin API
8. Use PostgreSQL instead of SQLite for the enterprise audit chain
9. Configure proper firewall rules and network isolation
10. Regular security audits and penetration testing
11. Monitor audit logs and SIEM integrations
12. Keep `.env.production` and `production_data/` private (both are ignored by git); revoke and replace any password, app password or Twilio token that was exposed

### Known Limitations

- The manager console signs in with a username and password only, in both modes (no manager MFA)
- In-memory device blocks are not persistent across restarts (use enterprise API for production)
- The local audit chain (`audit.jsonl` with anchor files) has a single writer: run one program instance per data folder
- Sessions, sign-in requests and alerts are stored in a local SQLite database, so state is not shared between computers
- Alert emails and SMS look up this computer's public IP and city with online services (ipify, ipapi.co, ipwho.is); set `ZTNA_ALERT_IP_LOOKUP=0` to disable
- SMS and WhatsApp delivery depend on the Twilio account and the carrier; some phones file the messages as spam

## Security Features

This implementation includes:

- **Tamper-evident audit chain** with HMAC-SHA256 and external anchors
- **Fail-closed design** - integrity failures refuse operations rather than bypassing audit
- **Cryptographic verification** of all audit records on startup and before mutations
- **Rate limiting and throttling** with exponential backoff
- **Device posture validation** before access decisions
- **MFA**: authenticator app (TOTP) with encrypted secret storage, and one-time codes by email, SMS or WhatsApp (5 minutes, single use, 3 attempts)
- **Face recognition** with liveness challenges in production sign-in
- **Manager approval** of every employee sign-in
- **Security alerts** by email, SMS and webhook, plus the manager console
- **Signed HTTP requests** with body integrity verification
- **Context-aware risk scoring**

## Responsible Disclosure

We appreciate security researchers and users who report vulnerabilities responsibly. Findings will be credited in release notes unless anonymity is requested.
