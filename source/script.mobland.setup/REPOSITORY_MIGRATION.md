# MOBLAND MEDIA CENTER — Royal Edition 1.9.0
For Kodi 21 Omega (21.3 recommended). Migrated from the existing v1.8.0 build.

## New repository
Publish the **contents** of this upload archive in the root of the public GitHub repository `m5dsgfz2ry-collab/KingMobland`, using the `main` branch. Do not upload personal credentials, Kodi profiles or private media data. This build is prepared for that exact repository name; if it changes, edit the release URLs in the repository manifest and setup source, then rebuild.
 
Once published, download [repository.mobland.media-1.2.0.zip](mobland/repository.mobland.media-1.2.0.zip) or enable GitHub Pages for main/root and add the Pages URL in Kodi File Manager (the page should show the repository ZIP).

## Update existing Mobland
1. Install the new repository ZIP from Kodi's **Install from zip file** screen. Keep the same add-on ID; do not uninstall the old setup, reset Kodi or erase profile files.
2. In **Add-ons → Install from repository → MOBLAND MEDIA CENTER Repository → Program add-ons → Mobland Media Center Setup**, choose v1.9.0. If installed, select **Versions** and choose the new version from the repository, not local cache.
3. Enable native automatic updates in Kodi and for the setup add-on. New releases are checked roughly every 15 minutes at idle. No forced installation.
4. Existing skin, home mappings, free-TV/EPG settings and addon authorisations are preserved. Fresh installs can run Complete setup. To rebuild a skin, switch to Estuary first.

## Real-Debrid
Open **Mobland → Real-Debrid Account Centre → Authorise shared Real-Debrid**. If needed, install/enable ResolveURL via a repository you trust. Use the resolver's Real-Debrid authorization option. On a phone go to https://real-debrid.com/device, sign in, and enter the code displayed by Kodi. Do not share passwords, codes, tokens or API keys.

Compatible add-ons actually using the same enabled ResolveURL instance may share its account automatically. New potential candidates are detected every two minutes while Kodi is idle, and a non-disruptive notification appears. Individual integrations need their own authorization; unsupported add-ons cannot use it. Turn off discovery from the account centre if desired. Mobland never reads credentials or copies tokens. Only use media you are authorized to access.

No third-party repositories are preloaded. Use My repositories to manage your own.

## Maintenance
Source is in source/. Run `python build_release.py` to generate repository ZIPs, checksums, metadata, release marker and file-manager index pages. Change the setup/repository versions before publishing updates. Publish release artifacts and metadata together, retaining earlier versions if desired. Run `python -m unittest discover -s tests` for discovery tests. This release has static and simulated discovery checks, not a live Kodi installation or playback test.
