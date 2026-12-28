# MOBLAND MEDIA CENTER — Royal Platinum 2.4.0
For Kodi 21 Omega (21.3 recommended). Royal Platinum home with Netflix and Prime Video account shortcuts and automatic assigned-add-on widgets.

## Official update repository
This release is hosted at https://github.com/m5dsgfz2ry-collab/KingMobland. If you are not already using repository 1.2.0, download [repository.mobland.media-1.2.0.zip](mobland/repository.mobland.media-1.2.0.zip) and install it in Kodi. Never publish personal credentials, Kodi profiles or private media data.

## Update existing Mobland
1. Install the new repository ZIP from Kodi's **Install from zip file** screen. Keep the same add-on ID; do not uninstall the old setup, reset Kodi or erase profile files.
2. In **Add-ons → Install from repository → MOBLAND MEDIA CENTER Repository → Program add-ons → Mobland Media Center Setup**, choose v2.4.0. If installed, select **Versions** and choose the new version from the repository, not local cache.
3. Enable native automatic updates in Kodi and for the setup add-on. New releases are checked roughly every 15 minutes at idle. No forced installation.
4. Existing skin, home mappings, free-TV/EPG settings and addon authorisations are preserved. Fresh installs can run Complete setup. To rebuild a skin, switch to Estuary first.

## Royal Platinum theme (2.3.0)
A warm metallic gold border pulses gently around Kodi's built-in dialog panels, including standard popups, lists, confirmation boxes, settings, notifications, keyboard, sliders and media information. The existing black/gold look remains. Titles, dialog buttons and home navigation use the bundled Cormorant Garamond Bold serif; regular body text stays readable in Lato. The optional Arial body font is retained; Mobland-specific royal titles remain ornate in both font sets. Invisible playback input overlays and boxless spinner/volume indicators are not decorated.

After the setup update, return to Mobland Home with playback stopped. The local service applies the visual changes once and reloads the skin when idle; original XML files are backed up under the Mobland skin folder. No home mappings or account settings are changed. If automatic application is unavailable, open Mobland Hub and choose **Apply / repair Royal Platinum skin**. Check **Royal Platinum skin status** to confirm the active skin and installed files. If that fails, temporarily switch to Estuary and choose Build or update Mobland skin only in the Hub. Use **Toggle gold border pulse (animated / steady)** in the Hub to reduce motion.

Third-party add-ons with entirely custom windows or external apps may not inherit the Kodi skin dialog styling. This release has XML/schema and simulated migration tests, not a live Kodi-device rendering test.

## Home widgets
Open **Mobland Hub → Customise home section links** and assign an installed enabled add-on or a saved Kodi favourite folder to a section. Highlight that tile on Home: Kodi loads up to 12 items from the assigned directory, including folders and playable entries the add-on returns. If its root has only category folders or does not provide useful directory items, open the add-on, save the desired folder as a Kodi favourite, then use **Choose widget folder for a section**. A disabled or missing add-on clears its widget. Native Kodi shortcuts and external applications remain shortcuts rather than invented widget feeds. No media is scraped or hosted by Mobland; use authorized sources only.

## Phone mirroring (2.4.0)
The Phone tile replaces TikTok in the same position on Royal Platinum Home. Games, Pictures, Videos and your other tabs remain unchanged. Select **Phone → Scan QR code to mirror iPhone (AirDroid Cast TV)**. Install AirDroid Cast TV on Shield via Google Play (package com.sand.aircasttv) and AirDroid Cast on iPhone from the App Store. On the same home network, launch the receiver from Phone, scan its live QR code or enter its cast code in the iPhone app, accept any receiver prompt and tap Start Broadcast on iPhone. The external receiver generates the pairing code and manages the session; Mobland never creates a fake pairing QR or stores credentials or screen data. See https://www.airdroid.com/guide/cast/ and https://apps.apple.com/gb/app/airdroid-screen-mirror-cast/id1539892125.

For native iPhone Screen Mirroring, choose **Phone → AirPlay screen mirroring (AirScreen)** and install AirScreen - AirPlay & Cast (com.ionitech.airscreen) from Google Play. Start the receiver, open iPhone Control Centre > Screen Mirroring and choose the receiver shown on TV. Enter a passcode if requested. Both receiver apps may have fees, ads, compatibility restrictions or casting limits. Protected media may not be mirrored. Mobland launches only known locally installed receiver apps normally without website intents. If detection is unavailable, the user can explicitly confirm installation or open Shield apps. No receiver APKs are bundled; availability and pairing have not been tested on a physical Shield. Update and return to idle Home or use **Apply / repair Royal Platinum skin**. Earlier add-on settings are retained.

## Mobland Gaming Centre
Select **Games** on Royal Platinum Home (or **Mobland Gaming Centre** in the Hub). The included 12 original, offline, silent games use Kodi's D-pad and OK/Select; no external game download or ROM is needed: Crown Quest, Royal Rally, Meteor Patrol, Vault Memory, Crystal Circuit, Lost Relics, Neon Courier, Gold Coast Fishing, Orbit Rescue, Tower Tactics, Crown Code and Royal Lanterns. High scores are stored locally in the setup add-on profile. These are original retro-style titles, not copies of commercial arcade/console games. 
The **Classic standalone games** menu installs and launches 2048, Mr. Boom and Dinothawr with Kodi's native Add-on Manager; compatible binaries are selected by Kodi. **Retro consoles** offers eight native emulator install shortcuts (NES, SNES, Game Boy/Color, GBA, Mega Drive, PS1, Dreamcast and arcade). For emulators, add your own authorized game files and any required firmware using Kodi's native Games browser. No commercial game files, ROM packs or firmware are bundled. Pair a Bluetooth gamepad in the Shield settings and map it under Kodi's System > Input; the original games use standard navigation actions. Tested game rules and migration locally, but physical Shield rendering, controller mappings and third-party client playback have not been verified.

## Netflix and Prime Video
The two separate home tiles open the official TV apps on Android TV / NVIDIA Shield; install them using Google Play (or the built-in Streaming accounts menu) if needed. If you are already signed into the apps, their existing sessions are reused. Otherwise sign in through each official provider, using your own subscription. Mobland does not take account credentials or copy tokens. On desktop platforms, the shortcut attempts to open the official website in the system browser. Use Mobland Hub → Netflix & Prime Video account centre for app launch, store shortcuts and section linking. A user-installed, compatible Kodi add-on can instead be assigned to the tab and provide native widgets if its directories support them. There is no native widget feed from the external official apps, and Mobland cannot access their watchlists or authenticate on your behalf.

## Real-Debrid
Open **Mobland → Real-Debrid Account Centre → Authorise shared Real-Debrid**. If needed, install/enable ResolveURL via a repository you trust. Use the resolver's Real-Debrid authorization option. On a phone go to https://real-debrid.com/device, sign in, and enter the code displayed by Kodi. Do not share passwords, codes, tokens or API keys.

Compatible add-ons actually using the same enabled ResolveURL instance may share its account automatically. New potential candidates are detected every two minutes while Kodi is idle, and a non-disruptive notification appears. Individual integrations need their own authorization; unsupported add-ons cannot use it. Turn off discovery from the account centre if desired. Mobland never reads credentials or copies tokens. Only use media you are authorized to access.

No third-party repositories are preloaded. Use My repositories to manage your own.

## Maintenance
Source is in source/. Run `python build_release.py` to generate repository ZIPs, checksums, metadata, release marker and file-manager index pages. Change the setup/repository versions before publishing updates. Publish release artifacts and metadata together, retaining earlier versions if desired. Run `python -m unittest discover -s tests` for discovery tests. This release has static, dialog-theme migration and simulated discovery checks, not a live Kodi installation or playback test.

