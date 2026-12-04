# Moonlight

Created by **Kaotick Jay**. Your window to the night. An offline moon phase app and Magickal Toolbox for **Windows, Linux and Android**. The current Moon illustration, phase and illumination remain the opening focus; optional tools add working briefs and your own source-aware ritual correspondences.

**Free means free.** No ads, telemetry, tracking, accounts, subscriptions or email collection. No telemetry or personal data is sent to us. Preferences and correspondence notes are stored locally on your device. Moon calculations happen entirely on your device; The Moon screen needs no permissions. No location access, coordinate entry, location permissions, runtime downloads or remote network services are used. Notes stay on-device.

## Features

- Current phase and illuminated percentage, refreshed each minute in Now mode.
- Explore dates from 2001 through 2100 at local noon.
- Upcoming new and full moons, with local times and each event’s UTC offset.
- Tools for returning to now, choosing a date and copying details to the clipboard.
- About, privacy, credits and licenses, and a guide to reading the Moon.
- Procedural night sky and cratered Moon artwork; no remote image assets.

The illustration is decorative: waxing is illuminated on the right. It does not reproduce your local sky orientation, libration or eclipse darkening. Phase names are nearest-eighth categories, not exact event instants.

## Magickal tools

The existing Moon illustration, opening screen, lunar calculations and date controls remain the primary experience. Open **Working brief** or **Ritual correspondences** from Tools (desktop) or Explore & about (Android).

- **Working brief:** combine an optional intention, planetary correspondence focus, current lunar phase and your local notebook. Planet selection filters notes; it does not calculate a planetary hour or local sky conditions.
- **Ritual correspondences:** add, edit, filter and delete source-aware entries with tradition, context, source status, edition and page. Keep planetary sephiroth and letter paths distinct. Modern Magick first edition is the tentative reference; no unverified tables are attributed to Kraig.
- **No location-based tools:** GPS, manual coordinates and planetary hours have been removed. Traditional planetary hours depend on local sunrise/sunset. Moon phases still use the device clock and display times in the device time zone without determining geographic position.
- Notebooks stay local: Android private preferences; desktop `$XDG_CONFIG_HOME/moonlight/correspondences.json` (default `~/.config/moonlight`) or `%APPDATA%/moonlight/correspondences.json`. Android removes old latitude, longitude and toolbox zone preferences on launch, preserving correspondence notes.

## Downloads

Get version 0.3.1 from [GitHub Releases](https://github.com/kaotickj/moonlight/releases).

- **Windows x64.** Extract the portable ZIP and open `Moonlight.exe` in the extracted folder.
- **Linux x86-64.** Extract the archive and run `./Moonlight` from its folder. This package was tested on Debian 13.
- **Android.** Use the APK on Android 7 or later with an arm64-v8a or x86_64 device.

## Run the desktop app

Install Python 3.10 or later with Tkinter, then run:

```sh
python desktop.py
```

On Linux the command is usually `python3 desktop.py`; install your distribution’s Tkinter package if needed (for example `python3-tk` on Debian/Ubuntu). The app uses the standard library and bundled Astronomy Engine; no runtime downloads are needed. Desktop date entry uses `YYYY-MM-DD`.

The [Windows portable workflow](.github/workflows/windows-portable.yml) builds the Windows ZIP and runs its executable after unpacking. To build the desktop app yourself, run PyInstaller on the target operating system. Include `app/src/main/python` at the same relative path and include `CREDITS.txt`, `LICENSE`, and `PYTHON-LICENSE.txt` in the bundle.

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

- **Astronomy Engine 2.1.19**, Don Cross — MIT; original copyright and license retained in `astronomy.py`.
- Reference tables: **Fred Espenak, NASA/GSFC**; used for regression tests, not runtime requests.
- Android Python bridge: **Chaquopy** contributors; Python: **Python Software Foundation** and contributors.
- Desktop UI: **Tcl/Tk** via Python’s Tkinter.

See [CREDITS.txt](CREDITS.txt), [Astronomy Engine notice](app/src/main/python/ASTRONOMY-NOTICE.md), and [Python license](PYTHON-LICENSE.txt). Platform runtime distributions retain their bundled license notices.

The official Moonlight app is free, ad-free and tracking-free. GPL preserves software freedoms; it does not prohibit commercial redistribution or require forks to follow this product promise.

The published 0.3.1 APK signing certificate has SHA-256 digest `d65205a65647aeca1a885080bfc1234476eb6f6d29e662cddc84316c901fb2de`.

## Optional support

Moonlight stays free. Donations unlock nothing and are never required.

- [GitHub Sponsors](https://github.com/sponsors/kaotickj)
- [Patreon](https://www.patreon.com/KaotickJay)
- [PayPal](https://paypal.me/kaotickj)

These are also available in Explore & About. Opening a support link launches your browser; external services have their own privacy policies. Funding configuration is copied from Kaotick Jay’s Python Music Player.

### Working briefs and correspondence context

The working-brief tool combines intention, planetary focus and source-labelled notes with the current lunar phase. No location is read or entered.

Notebook entries can record tradition, context (such as color scale, sephirah or
letter path), and your assessment: Unverified note, Checked against source, or
Personal practice. Older notes remain readable and are treated as unverified.
Use a planet's name as the subject to include it in that planet's brief. Categories
can include intention, color, incense, symbols, tools, divine names, and materials;
keep planetary sephiroth and planetary letter paths distinct. Status is your own
assessment, not independent verification by Moonlight.

Donald Michael Kraig's *Modern Magick* is the intended reference for this workflow,
but edition-specific correspondence tables have not been verified or bundled.
The notebook starts empty; it never silently substitutes a generic table for
Kraig's system. Record your edition and page alongside each source-based note,
and label personal adaptations as Personal practice.

If notebook data is invalid, the working brief still shows astronomical results and reports the notebook problem without changing the saved data.
