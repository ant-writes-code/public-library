# Security and responsible reporting

This page covers software vulnerabilities. For [sensitive copyright or credit concerns](ATTRIBUTION.md#sensitive-copyright-or-credit-concerns), use the separate rights contact process.

Use [GitHub private vulnerability reporting](https://github.com/ant-writes-code/public-library/security/advisories/new) if it is available. Otherwise ask for a private reporting channel through a public issue with only the subject “Request for a private security contact”. Do not post details, personal backups, credentials or proof-of-concept files in a public issue. Include the affected version from About Library, browser and operating system in the private report.

Reports are triaged on a best-effort basis for the latest release and current release candidate. There is no automatic software update. Replace older copies to receive fixes. Back up your saves first.

Download the HTML from the project repository or a release you trust. HTML can run code. The checksum catches damaged or mismatched downloads, but cannot protect against someone replacing both the file and its checksum. The optional server is a single-user development tool. Keep it bound to 127.0.0.1. Do not expose it as a hosted service.

## Maintainers

Treat imported source records and backups as untrusted input. Keep rendered text escaped, constrain links and network hosts, bound downloads, validate backup structure before saving, and keep third-party executable scripts out of the portable file. Never include local enrichment, account keys or personal backups in a release. If credentials leak, revoke them immediately, review logs and arrange cleanup of affected history and release assets.
