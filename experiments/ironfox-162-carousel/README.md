# IronFox 162.0 tab carousel source experiment

This folder is a source-only Fenix prototype for IronFox 162.0. It is not part of the published Morphe patch list.

The carousel keeps native tab selection, tab thumbnails, close actions and normal/private state. The original clickable privacy report card appears above the carousel. The native grid stays available and continues to handle groups, multiselect, inactive-tab headers and onboarding.

## Reproduce the source experiment

Use the prepared Gecko tree from IronFox 162.0. The IronFox baseline is `4b791561c849bff3f141a0f983a732216946fe70`, with Gecko pinned to `28eab01ab96ba4885f9f693a946bf027b7d15658`. Run:

```sh
python3 experiments/ironfox-162-carousel/integrate.py /path/to/ironfox/external/gecko
```

Inspect the diff before compiling. Test in an offline emulator with disposable data. Verify swipe and tap navigation, X and upward gesture, add tab, privacy report, and cancel/confirm of bulk closing in each tab mode.

## Emulator results

The initial debug build passed the tab navigation, add, X and upward close gestures, normal/private isolation, and cancel/confirm bulk close tests in an offline Android 16 x86_64 emulator. Private-mode screen capture remained restricted.

The follow-up build retained the active native privacy report card in the carousel. On the same emulator, the card opened the native report. Adding a normal tab, changing cards, closing the selected tab with X and returning to the native grid all passed with the report enabled. The follow-up debug APK had SHA-256 `13657ce9251fb20d3c37982de21fb36072189e6d6c6804c20eb00fcf88c2cf42`. This APK was built for the emulator. No phone upgrade was tested.

## Morphe port acceptance

- Verify the original [IronFox 162.0 release](https://gitlab.com/ironfox-oss/IronFox/-/releases/v162.0) with the checksum check in this directory and the [publisher certificate](https://ironfoxoss.org/download/#app-verification).
- Identify the exact Compose call sites and extension references in that release APK. Bytecode for the official ARM64 and x86_64 inputs matches between the two ABIs, but differs from the lab Nightly build.
- The lab `TabCarouselKt.class` had 28 distinct direct static Compose references. Zero of those exact owner/name/descriptor triples appeared in the release DEX method tables, including the pager entry point. `audit_compose_abi.py APK TabCarouselKt.class JAVAP` reproduces this negative linkage check. The result rules out injecting the lab class unchanged. Resolving optimized entry points and dependencies requires a separate port.
- Leave Gecko binaries, privacy controls, updater settings and user data intact. Keep this experiment separate from Firefox patches and verify the combined profile with disposable shortcuts, folders, cookies and history before considering any physical installation.

The source prototype retains its MPL notice. IronFox and Mozilla are independent upstream projects.
