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

The earlier `Power-Match` APK and its original x86_64 input were also verified separately. In the offline emulator, the earlier patch imported a test folder and its two links in order. With browsing history enabled in that disposable profile and “Mostrar solo mis accesos y carpetas” selected, the test pages remained in History after restarting IronFox and did not appear in the shortcuts grid. The folder remained visible. A local fixture supplied the pages. The APK contains twelve packaged shortcut icon images, including the Solred, Toyota and IPTV Extreme resources. This verifies the images in the APK. Their rendering as twelve tiles in a combined build still needs testing.

## Morphe port acceptance

- Verify the original [IronFox 162.0 release](https://gitlab.com/ironfox-oss/IronFox/-/releases/v162.0) with the checksum check in this directory and the [publisher certificate](https://ironfoxoss.org/download/#app-verification).
- `locate_release_tab_layout.py APK ABI` (with Androguard 4.1.3) verifies the original APK and locates the stock `TabLayout-WoebZNQ` entry in `classes3.dex`. It checks that there is exactly one call each to the native grid and list implementations. The official ARM64 and x86_64 builds returned identical descriptors, call offsets, and instruction hashes. The tool rejected the Nightly QA APK as a release input.
- The lab `TabCarouselKt.class` had 28 distinct direct static Compose references. Zero of those exact owner/name/descriptor triples appeared in the release DEX method tables, including the pager entry point. `audit_compose_abi.py APK TabCarouselKt.class JAVAP` reproduces this negative linkage check. The result rules out injecting the lab class unchanged. Resolving optimized entry points and dependencies requires a separate port.
- `audit_optimized_carousel.py ORIGINAL QA_APK ABI` (Androguard 4.1.3) compares the pinned, optimized emulator APK with the official DEX. It identifies the release horizontal pager and state initializer by signature constraints and instruction comparison. Their opcode sequences match the laboratory versions by 93.9% and 100%, respectively. The report also checks the Compose receiver and privacy-card references. The results are identical for the official ARM64 and x86_64 inputs. Tentative type substitutions give 17 additional exact symbol matches beyond the 6 unchanged references, with 22 direct calls still unresolved. The report does not check transitive synthetic classes, access rules, or executable compatibility.
- Some generated callbacks need to be rebuilt with the release types. R8 also merged implementation helpers across unrelated owners in the lab build. For example, the lab mapping places Compose's default padding helper in a generated method of a Nimbus converter. Substituting R8 class names globally cannot safely resolve these cases.
- The stock x86_64 release installed successfully in the isolated emulator alongside the Nightly QA package. This establishes a test baseline for a future candidate. The location check does not change either APK or produce an extension.
- Run `check_gecko_payload.py ORIGINAL CANDIDATE ABI` against each patched candidate. It verifies the official input checksum and checks the contents and names of native libraries and `omni.ja`. The earlier `Power-Match` APK preserved all 17 entries on x86_64. The Nightly QA APK failed this comparison as expected. A matching payload is a prerequisite. It does not check the Android signing lineage or prove that every protection remains enabled.
- Leave Gecko binaries, privacy controls, updater settings and user data intact. Keep this experiment separate from Firefox patches and verify the combined profile with disposable shortcuts, folders, cookies and history before considering any physical installation.

## Morphe hook test

The separate `morphe-lab` bundle contains one disabled-by-default probe for the two verified 162.0 version codes. Its matching code requires the stock tab layout entry and the exact native grid and list calls. When explicitly enabled, it adds a no-op on either side of the grid call. It does not contain the carousel renderer.

Build the probe with `morphe-lab/build_probe.py --help` using Kotlin 2.3.20, Morphe Desktop 2.6.3, D8 from R8 9.5.29, Android API 36 stubs, and Java 21. Keep the output in a temporary directory. Apply only `IronFox Tab Layout Hook (Lab)`, with Morphe's `--exclusive` and `--unsigned` options, to the verified original APK. Check the output with:

```sh
python3 experiments/ironfox-162-carousel/morphe-lab/verify_probe.py ORIGINAL CANDIDATE ABI
```

Both ABI outputs passed the hook and engine-payload checks. The unpatched APK failed the hook check as expected. The x86_64 output, signed with a disposable emulator-only key, started in the offline emulator. The native grid displayed the privacy card, added a second local tab and closed it without closing the first. The same candidate failed the in-place update test against the publisher-signed app with `INSTALL_FAILED_UPDATE_INCOMPATIBLE`. This is independent of the pending carousel implementation.

## Renderer staging

`morphe-lab/CarveLabRenderer.java` isolates the renderer, the vertical gesture coroutine and its dependencies from the pinned laboratory APK, renames them, and assembles adapters for stock IronFox. Its arguments are the APK, its R8 map or a class-map extract with the map ID, a descriptor-pair file combining the previous ABI audit with `renderer-types.tsv`, `renderer-methods.tsv`, and the staging `.dex` path. Keep `renderer-fields.tsv` and `renderer-shims` next to the method map. Use the Morphe Desktop 2.6.3 JAR on the Java 21 classpath.

`morphe-lab/audit_staged_renderer.py ORIGINAL STAGING_DEX ABI` checks the resulting DEX against the pinned stock APK. The name, symbol and interface checks are a preflight. Compose argument defaults, accessibility and runtime behavior require separate emulator tests. For an isolated test, pass `--renderer STAGING_DEX --original ORIGINAL --abi ABI` to `build_probe.py` and explicitly enable `IronFox Tab Carousel (Emulator Lab)`. This leaves the stock grid and list as fallbacks. The pilot has an in-process grid switch and uses the stock card's open and close actions. The stock card does not accept the laboratory card's extra long-press callback. Keep this bundle out of the production patch list.

The pilot applied to the official x86_64 and ARM64 APKs, and to the earlier x86_64 Power-Match build. All three builds preserved the 17 Gecko payload entries. In the offline x86_64 emulator the patched official APK opened the carousel with the privacy card, added a tab, paged horizontally, opened a card, and closed with X and upward swipe. Canceling the normal-mode confirmation preserved the normal tab, and confirming it preserved an existing private tab.

The combined x86_64 Power-Match build opened the carousel and returned to the native grid with the same tab still present. Confirming the close-all action in private mode closed the private tab and preserved the normal tab. Importing two Opera shortcuts from a local HTML fixture created a folder with both shortcuts in order. The same folder and order were verified again after stopping and relaunching the app. Saving Downloads into a bottom toolbar slot took effect. Settings accepted the Darkest theme. Quit showed history and tabs enabled and cookies disabled. After confirming, the relaunch showed zero normal tabs and the imported folder. This run did not exercise an existing web session or the Windscribe tunnel.

## Combined ARM64 candidate

`port_verified_delta.py OFFICIAL_X86 OFFICIAL_ARM64 TESTED_X86_COMBINED RAW_OUTPUT` applies the 27 entries changed in the pinned combined x86 build to the pinned ARM64 original. The script requires the exact input hashes and verifies the original content of every changed entry. The stock manifests differ only at the version code. The resulting manifest retains the official ARM64 version code `2016201458`. Native libraries and Gecko are taken from the ARM64 original.

Run `zipalign -P 16 4 RAW_OUTPUT ALIGNED_OUTPUT`, then `zipalign -c -P 16 4 ALIGNED_OUTPUT`, `aapt dump badging ALIGNED_OUTPUT` and `check_gecko_payload.py OFFICIAL_ARM64 ALIGNED_OUTPUT arm64-v8a`. The candidate passed the alignment and ZIP checks, advertised `org.ironfoxoss.ironfox` and only ARM64, and preserved all 17 Gecko entries. The 12 offline icon PNGs match the tested donor. This is a fixed-version QA build from pinned inputs. The combined legacy code has not been validated as a standalone Morphe bundle.

## ARM64 execution and side-by-side migration rehearsal

The offline Android 36 Google APIs emulator advertised `x86_64,arm64-v8a` with `libndk_translation.so`. Android installed the official APK and the combined clone as `arm64-v8a`. The QA clone used Morphe's `Clone app` patch alone against the combined candidate with the default `.morphe` suffix, then received a disposable emulator certificate. Its APK retained the 17 original Gecko entries. The official and cloned packages coexisted. The same-ID combined APK with the QA signature was rejected with `INSTALL_FAILED_UPDATE_INCOMPATIBLE`.

The clone rendered `about:robots` with Gecko and opened the carousel. Adding a second tab, paging horizontally, opening a card, and swiping a tab closed worked. A long press opened the card, so the intended separate long-press action is still missing. A local HTML fixture imported one folder and twelve shortcuts in order. All twelve custom icons rendered offline once each shortcut matched the configured host and path. Reinstalling the clone at the same version with the same test key, then cold-booting the emulator, preserved the folder and order. The original package remained installed throughout. The Quit dialog had history and tabs checked and cookies unchecked. The emulator disconnected during the relaunch after confirming Quit, so browser state after Quit could not be verified in that run. Native hardware and web-session retention remain unverified.

The official ARM64 signer matched the certificate published by IronFox. Android requires that signer or its valid signing lineage for an in-place update. The official APK explicitly disables application backup and full backup in its manifest. The side-by-side rehearsal leaves the original browser available while the new profile is filled. A retained bookmarks HTML export can be reimported into home shortcuts. Supported Firefox data, such as bookmarks and saved logins, may also transfer via Sync once both profiles have been verified. Reopen or sign in to sites in the new profile as needed. The rehearsal did not copy cookies, authentication, browser settings or private app storage. Keep the official installation until the owner has checked the migrated data. The unsigned candidate and QA signature are unsuitable as an update source.

To repeat the clone build, use Morphe Desktop 2.6.3 and the reviewed Morphe patches 2.6.0 bundle through the local CLI:

```sh
java -jar MORPHE_DESKTOP patch --patches MORPHE_PATCHES --exclusive --unsigned \
  --enable 'Clone app' --out QA_CLONE_UNSIGNED COMBINED_ARM64_UNSIGNED
```

Confirm the output package, the absence of an `original-package` declaration and that provider authorities are distinct before signing the lab clone with a disposable key. Verify `check_gecko_payload.py OFFICIAL_ARM64 QA_CLONE_UNSIGNED arm64-v8a`. Rebuilding and aligning the full combined APK with the pinned donor reproduced SHA-256 `cea53f686bd4dbf7e44ecf2208f9f6d1be6d676c604c39ebfa6d717b3c29d878` byte for byte.

## Recovered local Morphe bundle

The local build can now produce an opt-in `IronFox 162 Recovered Pack (Lab)` MPP. Pass `--recovered-stock-x86 PINNED_OFFICIAL_X86 --legacy-resources-from PINNED_TESTED_COMBINED_X86` to `morphe-lab/build_probe.py` with the tools listed above. Leave the standalone renderer disabled for this build. The builder requires both APK hashes. It extracts only the pinned class replacements, extension classes and private PNGs. The MPP contains no APK, native library, signing key or Gecko payload. The earlier combined APK is a required local build input.

Apply the recovered patch by its exact name using `--exclusive --unsigned` and an official 162.0 APK. It checks all 15 targeted stock classes before replacing them. It refuses to patch an APK with a previously changed carousel class. The resource dependency rebuilds the Quit drawable, the thirteen PNGs, the seven OLED colors and the existing companion manifest declarations. It does not import a resource table or replace a whole APK.

Two builds produced MPP SHA-256 `131745fc4a86cb2046cb00bc966561a0e8a8702f2fa82fa460cc35cc40982b93`. `VerifyRecoveredIronFoxPack` confirmed all 145 recovered classes in both ABI outputs and the Gecko comparison matched all 17 official entries. The new resource IDs, values and manifest matched the tested donor. The Morphe resource compiler normalized two existing case-colliding checkbox resource names, preserving their numeric IDs. No affected call site was found. The x86_64 emulator opened the recovered carousel, accepted the Darkest theme and retained the test folder after reinstalling. The ARM64 translation emulator accepted installation of the same bundle's QA clone. Its host emulator process exited while opening the clone with two graphics configurations, before the UI could be verified.

The runner's prepared profile stays disabled. The lab MPP is built locally from the pinned donor. It is not a distributable release from original sources. A physical ARM64 QA run, the carousel long-press action, a permanent signer and the final installation identity are still release gates. If the owner adopts the side-by-side build, the runner will also need explicit support for that verified output identity and its own certificate pin before an Obtainium import link is generated.

The source prototype retains its MPL notice. IronFox and Mozilla are independent upstream projects.
