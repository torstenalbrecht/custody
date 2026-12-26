# Custody for Firefox

*[Deutsche Version](README.de.md)*

The Custody browser extension is for anyone who does not want to run a server. It captures public X posts as a verifiable evidence package right in your own Firefox. There is no server, no account and nothing to install besides the extension itself.

## Usage

- **Button on each post:** on x.com, every post gets a **"Capture"** button in its action bar.
- **Context menu:** right-click a post link or a post page → **"Capture post with Custody"**.
- **Toolbar:** click the Custody icon. The field is pre-filled with the current post, and you can paste several links, one per line.

Each package is saved as a ZIP in your downloads folder under `Custody/`. The popup lists this session's captures with status, flags and the manifest hash.

## What's in the package

The package format is the same as the server version's:
- **Raw responses** from syndication, FxTwitter, vxTwitter and x.com, stored byte-for-byte
- **Media:** photos at original size, videos at the highest bitrate
- **Data and cross-check:** `capture.json` with the source cross-check and flags
- **Readable record:** `record.html`, which can be kept as a PDF via "Print → Save as PDF"
- **Hashes:** `manifest.json`, `manifest.sha256` and `SHA256SUMS`, verifiable with `sha256sum -c SHA256SUMS`

Packages from the extension also work with a Custody server instance. An unpacked package in `data/captures/` shows up in the index and passes the integrity check.

**Differences from the server version:** there is no OCR and no ready-made PDF (a printable record instead). Media are capped at 200 MB per file, and there is no archive and no search. If you need those, use the server version.

## Privacy

- **Minimal transmission:** the extension sends no data to its developers. When you capture a post, only that post's link goes to the sources (X, fxtwitter, vxtwitter), without cookies or your X login. The popup and the button's tooltip say so, which meets Mozilla's conditions for user-initiated transmission; the manifest therefore declares `data_collection_permissions: none`. Privacy policy: https://crisisindata.org/en/custody/privacy
- **Logged out:** all requests use `credentials: "omit"`. Your own X login is never sent, so captures show the public view.
- **No storage:** the extension stores nothing permanently. The popup list lives only in memory until Firefox suspends or restarts the extension.
- **Button on x.com:** the script there only reads the link of the post in question.
- **Permissions:**
  - access to x.com, twitter.com, cdn.syndication.twimg.com, pbs.twimg.com, video.twimg.com, api.fxtwitter.com and api.vxtwitter.com
  - `downloads` to save the ZIP
  - `menus` for the context menu

If you revoke the permissions in `about:addons`, the popup shows a button to grant them again.

## Develop and test

```bash
cd extension
npm test                 # Node tests: core logic, ZIP, background with a simulated Firefox API
npx web-ext lint         # Mozilla's validator (0 errors, 0 warnings)
npx web-ext run          # starts a fresh Firefox with the extension loaded
npx web-ext build        # → dist/custody-1.0.0.zip
```

To try it quickly without web-ext: `about:debugging` → *This Firefox* → *Load Temporary Add-on* → select `extension/manifest.json`. The extension then stays loaded until Firefox restarts.

Requires Firefox 140 or later (142 on Android).

## Publishing

Firefox only installs extensions permanently if Mozilla has signed them. There are two ways, both with a free account on addons.mozilla.org (AMO):

1. **Listed on AMO (recommended for regular users):** upload `dist/custody-1.0.0.zip` under *Developer Hub → Submit a New Add-on → On this site*. After Mozilla's review, Custody can be installed from the add-on store in one click and updates automatically. Listing texts are in [`../docs/AMO_LISTING.md`](../docs/AMO_LISTING.md).
2. **Unlisted, self-distributed:** `npx web-ext sign --channel=unlisted --api-key=… --api-secret=…` produces a signed `.xpi` that you can offer as a GitLab release, for example. The API keys are in the Developer Hub under *Manage API Keys*.

The code is neither bundled nor minified, so Mozilla does not need a separate source code upload.

