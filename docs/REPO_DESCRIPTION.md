# Repository settings

**Project name:** Custody

**Repository path:** `custody`

**Tagline:** Chain of custody for public posts.

**Description** (GitLab "Project description" / GitHub "About", 230 characters):

Chain of custody for public X/Twitter posts. Captures each post from several independent sources, cross-checks them, saves media and seals everything in a SHA-256-hashed evidence package. Self-hosted, no X login, no API key.

**Topics:** chain-of-custody, osint, evidence, digital-forensics, archiving, twitter, x, disinformation, fact-checking, fastapi, self-hosted, sha256

**Avatar:** `docs/icon-512.png` (vector: `docs/icon.svg`). Two interlocked chain links that end in a verification seal, in the crisisindata.org palette: ink `#1D2430`, paper `#EEF1F3`, accent `#2F6F8F`.

**Social preview / longer blurb** (e.g. for a release post or the project landing page):

Posts get edited, deleted or disputed, and screenshots prove nothing. Custody fetches a public X/Twitter post from four independent sources, stores every raw response byte-for-byte, flags where the sources disagree, downloads the media and writes a manifest with the SHA-256 of every file. The result is an evidence package (ZIP, PDF and HTML record) that anyone can verify with `sha256sum -c`.
