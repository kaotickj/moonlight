# Moonlight

Created by **Kaotick Jay**. Your window to the night. An offline moon phase app and Magickal Toolbox for **Windows, Linux and Android**. The current Moon illustration, phase and illumination remain the opening focus; optional tools add planetary hours and your own source-aware ritual correspondences.

**Free means free.** No ads, telemetry, tracking, accounts, subscriptions or email collection. No data is collected, sold or shared. Moon calculations happen entirely on your device; The Moon screen needs no permissions. Planetary hours optionally requests foreground GPS permission only after you choose Use device location; manual entry is always available. No runtime downloads or remote network services are used by Moonlight. Windows device location uses OS-managed providers after explicit consent; Linux can read a GPS receiver via local gpsd.

## Features

- Current phase and illuminated percentage, refreshed each minute in Now mode.
- Explore dates from 2001 through 2100 at local noon.
- Upcoming new and full moons, with local times and each eventâ€™s UTC offset.
- Tools for returning to now, choosing a date and copying details to the clipboard.
- About, privacy, credits and licenses, and a guide to reading the Moon.
- Procedural night sky and cratered Moon artwork; no remote image assets.

The illustration is decorative: waxing is illuminated on the right. It does not reproduce your local sky orientation, libration or eclipse darkening. Phase names are nearest-eighth categories, not exact event instants.

## Magickal tools

The existing Moon illustration, opening screen, lunar calculations and date controls remain the primary experience. Open **Planetary hours** or **Ritual correspondences** from Tools (desktop) or Explore & about (Android).

- **Planetary hours:** manually enter latitude, longitude and IANA time zone, or use device location to fill coordinates. Both options remain available. Confirm the time zone yourself: no coordinates are sent to a geocoding service. Calculate now or a date at noon in that zone. Results are snapshots; use Calculate now to refresh.
- Each planetary day starts at sunrise. Daylight and night are each divided into twelve equal elapsed-time intervals, following Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon. Before dawn belongs to the preceding planetary day. All displayed times include their UTC offset, including DST transitions. Polar locations without a complete daily cycle show unavailable rather than fabricated hours.
- Sunrise/set uses the bundled Astronomy Engine, the apparent upper solar limb and standard refraction at sea level. Terrain, elevation and actual weather are not modeled. This is a calculated horizon, not an observational guarantee.
- **Device location:** Android requests a single fresh GPS fix with a 30-second timeout and stops on closing/backgrounding. GPS-only access needs precise permission; denial or approximate-only permission leaves manual entry available. No network location provider or background-location permission is used. Windows uses its system location service (which may use external providers under Windows settings) after a separate disclosure. Linux uses an optional GPS receiver already configured with local gpsd at `127.0.0.1:2947`, with a bounded wait. Neither desktop backend has been tested with real location hardware here.
- Android saves successfully used coordinates and zone privately; **Forget saved location** removes them. Desktop coordinates last only for that tool window. Neither app tracks location in the background.
- **Ritual correspondences:** add, edit, filter and delete your entries, with subject, category, value, source, edition, page and notes. A source is required; “Personal notes” is valid. Keep planetary sephiroth and planetary letter paths in separate categories. No correspondence table is attributed to Donald Michael Kraig until the book, edition and entries are verified. No generic table is silently substituted.
- Notebooks stay local: Android private preferences; desktop `$XDG_CONFIG_HOME/moonlight/correspondences.json` (default `~/.config/moonlight`) or `%APPDATA%/moonlight/correspondences.json` on Windows. Save each edit explicitly. No sync or external publishing.

Validation: 24 Python regression tests pass, including all 10 existing Moon tests and new hour-boundary, pre-dawn, DST, fractional-zone, date-line, polar and correspondence checks. Desktop UI smoke testing uses an isolated virtual display and temporary notebook. Full local unsigned debug and release builds and lint pass with the pinned Gradle 8.7 / JDK 17 / SDK 34 / Python 3.12 toolchain: 0 errors, 34 warnings per variant. Five location-adapter tests use simulated providers without requesting location permission. Real phone/GPS behavior remains untested. See `tests/TOOLBOX-VALIDATION.txt` for evidence and remaining checks. This toolbox update uses version 0.3.0 (Android versionCode 4). GitHub verification artifacts are explicitly unsigned and cannot be installed as releases. Signing and phone testing remain separate release gates.

## Prior version 0.2.1 status (before toolbox changes)

| Platform | Status |
| --- | --- |
| Windows | Portable executable built; desktop startup, date selection, return-to-now and credits smoke checks passed. |
| Linux | Shared desktop source ready; requires Python 3.10+ and Tkinter. No native Linux binary built or verified yet. |
| Android | APK build and lint passed (0 errors, 14 warnings); release APK signed and signature verified; phone testing pending. Android 7+, arm64-v8a and x86_64. |

No GitHub Release is published yet. The signed APK is available in the local delivery. Build outputs and signing keys are excluded from source control.

## Run the desktop app

Install Python 3.10 or later with Tkinter, then run:

```sh
python desktop.py
```

On Linux the command is usually `python3 desktop.py`; install your distributionâ€™s Tkinter package if needed (for example `python3-tk` on Debian/Ubuntu). The Moon screen uses the standard library. Planetary hours needs IANA time-zone data. Linux normally provides this; install `python -m pip install -r requirements-desktop.txt` when preparing Windows or a portable bundle. Once installed, calculations work offline. Desktop date entry uses `YYYY-MM-DD`.

For a bundled Windows or Linux build, run PyInstaller on that operating system, including `app/src/main/python` at the same relative path and `CREDITS.txt` and `PYTHON-LICENSE.txt` at the bundle root. Include `toolbox_ui.py` and collect the `tzdata` package and its data (`--collect-all tzdata`) when freezing the desktop app. Native Linux packaging remains to be verified.

## Build Android

Use JDK 17, Gradle 8.7, Android SDK platform 34/build-tools 34.0.0, and Python 3.12. The project pins Android Gradle Plugin 8.5.2 and Chaquopy 17.1.0. Set `ANDROID_HOME` or an ignored `local.properties` for the SDK.

```sh
gradle :app:assembleDebug :app:lintDebug
```

Debug output is intentionally unsigned. Release keys must be stored privately, backed up, and never committed. Signing credentials are stored as encrypted GitHub Actions secrets, not repository files. The existing **Signed Android release** workflow uses Moonlight’s configured signing secrets; it does not automatically use another app’s key. **Verify Moonlight toolbox** builds/tests the current source and uploads an explicitly unsigned verification APK for one day. Do not treat that artifact as an installable release. Reusing another app’s signing key requires an authorized signing workflow and may prevent in-place updates from an older Moonlight signer. Android builds may download build dependencies; the installed app remains offline.

## Verify calculations

```sh
python -m unittest discover -s tests -v
```

The original 10 lunar regression tests continue to pass. The original offline astronomy engine is unchanged. Fourteen selected NASA reference phase events agree within two minutes; this sample tolerance is not an accuracy guarantee across the full supported range. Device clock and time-zone settings affect displayed dates.

## Attribution and licensing

Moonlight is licensed under **GPL-3.0**; see [LICENSE](LICENSE). Third-party components retain their own licenses and notices.

- **Astronomy Engine 2.1.19**, Don Cross â€” MIT; original copyright and license retained in `astronomy.py`.
- Reference tables: **Fred Espenak, NASA/GSFC**; used for regression tests, not runtime requests.
- Android Python bridge: **Chaquopy** contributors; Python: **Python Software Foundation** and contributors.
- Desktop UI: **Tcl/Tk** via Pythonâ€™s Tkinter.

See [CREDITS.txt](CREDITS.txt), [Astronomy Engine notice](app/src/main/python/ASTRONOMY-NOTICE.md), and [Python license](PYTHON-LICENSE.txt). Platform runtime distributions retain their bundled license notices.

The official Moonlight app is free, ad-free and tracking-free. GPL preserves software freedoms; it does not prohibit commercial redistribution or require forks to follow this product promise.

Release certificate SHA-256: `c89375ffb63f4c9f155a960c5be00d53ccbee3087bf351c9c5c29d76ae21df34`.

## Optional support

Moonlight stays free. Donations unlock nothing and are never required.

- [GitHub Sponsors](https://github.com/sponsors/kaotickj)
- [Patreon](https://www.patreon.com/KaotickJay)
- [PayPal](https://paypal.me/kaotickj)

These are also available in Explore & About. Opening a support link launches your browser; external services have their own privacy policies. Funding configuration is copied from Kaotick Jay’s Python Music Player.
