# VLC redesign stages and reconciliation

**28 December weekly maintenance: M24, normal 1.1.21.** Status and acceptance:
[issue 22](https://github.com/Darkaxt/vlc/issues/22).

Requirements: R62 and R111-R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved.
- Merge upstream master `3f24066069c1af6ef078d2d33ef5f5ab452f1269` (128 commits since `6aecca38`)
  through normal merge history. The fork's `fitVideoWindow` already covers upstream `1d649615`.
- Windows MPV moves to Darkaxt/mpv master `d7e7a91e78f208dbafcb20594f0bc5e63a9394e4` (plain
  branch, no AnimeJaNai); FFmpeg `9a861e96` and libplacebo `9fabf6d5` are unchanged.
- VLC's own renderers: Windows binds libplacebo 7.387.0 (with fast_float 8.2.2 and the glad 2.0.8
  generator) and glslang 16.7.0 as source-built overlays. Link maps prove libplacebo in the
  placebo, placebo_vk, placebo_gl, glsampler_builtin and pl_scale plugins, and glslang in
  placebo_vk (with its separate default-resource-limits library), the only plugin that compiles
  SPIR-V. OpenGL and Vulkan stay enabled.
- libplacebo 7.387 expects Dolby Vision pivots divided by 2^depth; `vlc_placebo_DoviMetadata`
  follows it on every platform (Linux already linked 7.387 with the old scale).
- macOS: the prebuilt contrib pin moves to `e9e73be4`, the last contrib change of `3f240660`.
- The file size upstream shows in the video grid's information panel is also shown by the media
  information dialog, which the library's "Properties & metadata" and the player's "Properties"
  open, and by the player settings' inline Media Information. A size only the media library knows
  is shown too.
- The redesign has its own controls, so upstream's keyboard changes are made there as well: closing
  a control-bar, title-bar or library menu returns the opening focus reason; Speed focuses its
  slider; Shift switches snapping during a drag; an empty library view hands arrows and Enter to
  the action that helps, without taking focus from the search field.
- Library: Stream opens streaming and Convert / Save opens converting; a right click inside a
  selection keeps it.
- The Windows package takes every Lua script from this source. Upgrades remove the untouched
  `mpora.luac` and `zapiks.luac` of earlier releases and keep changed files.
- Upstream's held-back clock series stays held back; the clock rate is measured again.
- Upstream's Explorer COM verbs are compiled in but not registered: `fork-installer.nsi`
  registers no file associations. Its NSIS/MSI changes do not apply to that installer.

**21 December weekly maintenance: M23 COMPLETE — normal 1.1.20 published, independently verified and deployed.**

Normal [redesign-v1.1.20](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.20) is Latest
with all 29 assets (Windows 5, macOS arm64 6, Linux x86_64 and aarch64 8 each, plus manifest and
SHA256SUMS), compiled application source `c9308dc5`, integrated upstream `6aecca38` (167 commits
since `9e9e0f04`) and Windows MPV `83dfa342`. All 29 public assets were downloaded again and
SHA256 verified with the tag checked exact (`verification/public-artifact-readback.json`,
`published-tag.json`); a name scan of 27,262 archive members found no private Dolby Vision clip or
receipt (`verification/private-name-scan.json`). Audited by Astra 6.3 at `c43dc902`: AUTHORIZE
(9 findings fixed, 8 overruled, 1 declined). Deployed to `D:\Tools\Modern VLC` (1,754 files
verified, portable profile carried, headless dummy quit at `c9308dc5` loads 604 modules from the
cache with no stale warnings, HKCU open commands keep `--started-from-file`); retention promoted
to 1.1.20 (run139, next 140; the run135 reports and 1.1.19 trim receipts it still cites moved to
`releases/1.1.20/verification/previous-1.1.19` with unchanged hashes).
Cleanup: the 1.1.19 release folder, the previous deployed tree, superseded weekly exports and
staging shares, the local copies of published assets except the win64 portable zip, manifest and
sums, and spent one-off scripts (transactions `8a86647a`, 17,238 files, 16.4 GB, and `5fe54dd0`,
0.38 GB, 0 residuals); both packaging worktrees and D: scratch including the Sandbox QA mapping;
in the distro, 18 superseded candidates, the b439f4a9 MPV tree and 1.1.19 scripts (gated
`native-trim-apply-1.1.20.py`, ticket `3f87c8ec`; the first dry run missed one file because of a
stray control character in the pattern, recorded and corrected on the same ticket), 2.7 GB freed
with FITRIM. The distro disk was then compacted through the admin broker (59.1 → 56.6 GB).
Receipts in `releases/1.1.20/verification/final-cleanup`.
blockers = 0, tracked_deferrals = 0. The M23 integration record follows.

Requirements: R62 and R111–R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved, plus the two next-cycle QA items recorded at M22 closure.
Branch `claude/weekly-upstream-20261221` starts from master `35adaf1e` (M22 closure) and merges
upstream master `6aecca383892c34a5560f196eec04104ecc5ae87` (167 commits since `9e9e0f04`) through
normal merge history (`18c4cf91`). Windows MPV moves from Darkaxt/mpv `62d2a880` to master
`83dfa3420b17167069ad8722b88f794c7c75e410` (plain branch, no AnimeJaNai; FFmpeg `9a861e96` and
libplacebo `9fabf6d5` unchanged; `e87edc45`).

Upstream changes bound per platform:
- Theme: upstream replaced ColorContext with the attached `Theme` type (Qt ≥ 6.5
  QQuickAttachedPropertyPropagator). The redesign QML uses the new API; on Qt < 6.5 (Linux Noble
  Qt 6.4.2) `style/colorcontext` derives from QuickControls2Impl's QQuickAttachedObject, which has
  the same interface. The fork keeps qico (engine icons) and the Qt 6.4 table workaround that
  upstream removed with its Qt 6.8 minimum.
- FFmpeg always enables swresample and upstream adds the swresample channel mixer. Windows merges
  FFmpeg into avcodec, so the mixer is built into the avcodec plugin: the overlay enables
  swresample (ffmpeg -r2) and the link verifier binds libswresample.a to avcodec. Noble's
  swresample is older than the module's 6.1.100 minimum, so Linux does not build it.
- mysofa 1.3.4: Windows source-built overlay, bound by path into spatialaudio (through the SDK
  libspatialaudio) with a link map (`bb073161`, `34d7d838`).
- macOS: the prebuilt contrib pin moves to the VideoLAN archive of `7f7eceea`, the last contrib
  change of `6aecca38` (identical contrib tree).
- Upstream's new first/last-picture fades and decoder restart change merged cleanly; the clock
  revert stays and the clock rate is measured again.

QA items from M22 (`6e79e26a`):
- The "Add subtitle file", subtitle folder, queue subtitle, audio track and preset pickers no
  longer force Qt's non-native file dialog; they use the system dialog (diagnostics mode still
  forces non-native dialogs app-wide).
- While the bottom controls overlay the video (a paused video keeps them up), subtitles are
  raised by the covered height: mpv's runtime `sub-margin-y-offset` on Windows (as mpv's own OSC
  does; it applies to unstyled text subtitles, ASS-styled tracks keep their own placement) and,
  under VLC playback, a transient SPU lift in thousandths of the output height
  (`sub-controls-clearance`, no OSD, never saved), so the user's `sub-margin` stays untouched. The
  floating player is excluded (its controls sit below the picture).

Ledger:
- Ruling: mpv's subtitle offset is applied only to the pinned Windows libmpv, which has the
  option; Linux/macOS use distribution libmpv whose versions may lack it and an unknown property
  would raise an error dialog. Cost if wrong: on Linux/macOS under mpv a paused subtitle can
  still sit behind the controls; VLC playback is covered on every platform.
- Ruling: the audit's size-ratchet findings on upstream-imported files (AUTHORS, NEWS,
  modules/codec/cc.c, the macOS VLCMainVideoView xib/controller, src/input/input.c MainLoop,
  src/video_output/video_output.c) are overruled: the flagged growth is upstream's content merged
  verbatim (input.c and video_output.c also carry the fork's own small retained changes), and the
  fork does not restructure upstream code so later merges stay clean. PLAN.md growth is this
  record; its split is tracked by the maintenance finding. Cost if wrong: none for users.
- Audit round 1 (Astra, BLOCK at `15633499`): fixed the Qt < 6.8 accessibility guard, the
  private-build `focusOutEvent` definition, ResumeDialog `click()` on Qt 6.4, and reworked the
  subtitle lift (transient SPU field, best-effort mpv write, floating player excluded).
- Audit rounds 2–5 (Astra): fixed archive symlinks becoming copies (`51584d4d`), the
  order-independent chained-link check (`0f2899f6`), the libmysofa pkg-config major.minor check
  (`07eabdda`), stale noble-updates packages on Linux runners (`1390cc51`), the update dialog
  version (`5431bb57`), the CI musl source fallback (`c9308dc5`) and mysofa in the Windows
  corresponding-source set (`c178fd29`); AUTHORIZE at `c178fd29`, then at `c43dc902` after the
  musl fallback moved to the Debian and Ubuntu archives (musl.libc.org and www.musl-libc.org are
  one server, unreachable from the x86_64 runner twice). The apt-listing nit was declined.
- Windows: run136 failed on the mysofa archive symlink and run137 on the mysofa .pc version (both
  corrected on ticket 37465f85); run138 (`1390cc51`) succeeded but still declared 1.1.19 in the
  update dialog, so the ticket was closed and renewed (42457ea7). Run139 from `c9308dc5`: exit 0,
  OOM 0, 410 plugins, 417 PE files; installer attempt 2 exit 0.
- Ruling: the Windows portable, symbols and corresponding-source packages are produced by
  `c178fd29`, which differs from the compiled source `c9308dc5` only in
  `tools/windows-player/package-release.py` and its test (package-windows-1.1.20.py asserts the
  ancestry and that diff). Cost if wrong: none for users; the binaries are run139's.
- Ruling: linux-x86_64 is packaged from `c43dc902` (tooling-only diff from `c9308dc5`, allow-listed
  in stage-native-artifact.py); linux-aarch64 and macOS arm64 from `c9308dc5`.
- CI: linux-aarch64 run 50794985716 (`c9308dc5`), linux-x86_64 run 50808784762 (`c43dc902`),
  macos-arm64 run 50825518979 (`c9308dc5`; GitHub cancelled eight earlier dispatches that day
  with "not acquired by Runner", so a bounded retry loop redispatched until one ran). All three
  passed their package and both-engine native player checks.
- Clock: the revert stays; about one media second per wall second in plain and seek modes
  (`releases/1.1.20/verification/windows/clock-rate-1.1.20.json`).
- Sandbox QA on the installed 1.1.20 build: installer lifecycle, VLC/MPV playback and MPV DV P5/P8.1
  pass; "Add subtitle file" opens the system dialog; a paused subtitle sits above the bottom
  controls under both engines (`releases/1.1.20/verification/windows/sandbox/qa-1.1.20.json`).
  Observed: the MPV engine ignores VLC's `--start-time` (CLI only; not an M22 item).
- Publication, deployment, cleanup and disk compaction: done (closure record above).

**14 December weekly maintenance: M22 COMPLETE — normal 1.1.19 published, independently verified and deployed.**

Normal [redesign-v1.1.19](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.19) is Latest
with all 29 assets (Windows 5, macOS arm64 6, Linux x86_64 and aarch64 8 each, plus manifest and
SHA256SUMS), tag target and compiled application source `cf7877a5`, integrated upstream `9e9e0f04`
(192 commits since `277d9be7`) and Windows MPV `62d2a880`. All 29 public assets were downloaded
again and SHA256 verified with the tag checked exact (`verification/public-artifact-readback.json`,
`published-tag.json`); a name scan of 27,226 archive members found no private Dolby Vision clip or
receipt (`verification/private-name-scan.json`). Producers: Windows run135 (build ticket
3c71246c), linux-x86_64 and linux-aarch64 run 49321219367 (`51f5a9f2`), macos-arm64 run
49419891960 (`9d42cf63`). macOS Intel is dropped by the owner's decision (`7ea4854a`); macOS
arm64 now builds on `macos-latest` and its minimum follows the runner, so the packaged
`LSMinimumSystemVersion` is 26.0 (owner policy 14 December: no old-OS support; `e6cbb195`).
Pinned macos-15 and macos-26 labels were never allocated that day; the gettext download then
failed when ftpmirror.gnu.org redirected to a mirror with an invalid certificate, so
`source_transport.py` now falls back to ftp.gnu.org and mirrors.kernel.org (`9d42cf63`, with a
test; 95 packaging tests pass). The clock revert stays (0.93 media/wall in plain and seek modes,
`verification/windows/clock-rate-1.1.19.json`). Deployed to `D:\Tools\Modern VLC` (1,743 files
verified, portable profile carried, ml.db backed up before the model 39 → 40 migration, headless
dummy quit logs no stale plugins cache, HKCU open commands keep `--started-from-file`); retention
promoted to 1.1.19.
Cleanup (owner rule 15 December: no old releases or similar leftovers on the PC): the 1.1.17 and
1.1.18 release folders, the previous deployed tree, superseded staging shares, the local copies
of published assets except the win64 portable zip, manifest and sums, and old one-off cycle
scripts (transaction `117ed7c0`, 22,027 files, 13.7 GB, 0 residuals); the packaging worktree
(`a5a0b5d8`) and D: scratch including the Sandbox QA mapping (`c39d904f`, 1.8 GB); in the distro,
41 superseded candidates and old MPV trees (gated `native-trim-apply-1.1.19.py`, ticket
`cd994852`, 24.1 GiB logical, 19.6 GiB freed) and 89 unbound 1.1.12-era leftovers (gated
`native-leftover-trim-1.1.19.py`, ticket `96cafe48`), FITRIM run after each. build-retention.json
no longer points at an old release folder: the two run125 reports it cites moved to
`releases/1.1.19/verification/previous-1.1.18` with unchanged hashes, and the parked native
cleanup lists now point at the trim report. Receipts in `releases/1.1.19/verification/final-cleanup`.
Next-cycle work items (QA findings present unchanged in published 1.1.18, so not M22
requirements): the "Add subtitle file" picker forces Qt's non-native QFileDialog
(`player_media_tools.cpp:451-477`) whose body renders transparent, and a paused subtitle sits
behind the persistent bottom controls; verify with a Sandbox screenshot of the picker and of a
paused subtitle clear of the controls.
blockers = 0, tracked_deferrals = 0. The historical M22 integration record follows.

Requirements: R62 and R111–R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved. Branch `claude/weekly-upstream-20261214` starts from
master `28c8426ddcc` (M21 closure) and merges upstream master
`9e9e0f04d831885e6e04a15aa61623bc4bf72094` (192 commits since `277d9be7`) through normal merge
history (`63f24032d89`). Windows MPV moves from Darkaxt/mpv `b439f4a9` to master
`62d2a880ee259d101230034e3fae56a51734cf73` (plain branch, no AnimeJaNai; FFmpeg `9a861e96` and
libplacebo `9fabf6d5` unchanged); source.json, the tarball sha256 in build-mpv-runtime.sh and the
generated notices move together (`ca3d3a8025e`).

Upstream dependency changes bound per platform:
- Qt 6.12.1. VLC now requires static Qt ≥ 6.12.1 (qt.hpp static_assert), so the Windows SDK's
  Qt 6.8.3 is rebuilt in place from upstream's exact contrib recipe by
  `tools/windows-player/rebuild-qt-suite.sh` (qtbase, qtshadertools host tools, qtdeclarative,
  qtsvg; host tools in `/work/build/contrib/bin`; every other SDK stamp held after an audited
  dry run; no network). The fork's three MinGW patches were regenerated on 6.12.1 with zero fuzz
  and are verified reverse-applied in the built tree; it replaces rebuild-qt-network.sh and
  rebuild-qt-timers.sh. Linux and macOS use dynamic distribution/Homebrew Qt and are unaffected.
- medialibrary 0.15.0 with the new utf8proc 2.12.0 dependency (Windows: source-built in
  `/work/upstream-medialibrary-0.15.0/prefix`; Linux: `libutf8proc-dev`). The database migrates
  model 39 → 40; the upgrade check now opens a 1.1.18 (model 39) profile.
- librist 0.2.21: Windows source-built overlay linked into both RIST plugins with link maps.
- freetype 2.15.0-r2 (named-instance hvf patch): Windows overlay revision bumped.
- macOS: the prebuilt contrib pin moves to the VideoLAN archive of `9e9e0f04` itself, so no
  reviewed non-Windows recipe delta remains.

Ledger:
- Windows: verified. Run134 exposed an exit crash under Qt 6.12.1 (QThreadData cleanup reading
  freed emutls storage on the adopted interface thread) and QML errors from upstream's folders
  model rework; fixed by Qt patch 0004 and the MLFoldersModel adaptation (`57e65bcc`,
  `17fedcb0`). Compiled source `cf7877a5`, build ticket 3c71246c closed; 417 PE files and
  410 plugins verified (`verification/retained-build-verification-1.1.19.json`). Sandbox
  installer lifecycle and playback passed, the 1.1.18 profile migrates medialibrary 39 → 40.
  The 1.1.18 seed build showed 0xC0000374 at exit in the same Sandbox run (not diagnosed; a
  1.1.18 property, 1.1.19 exits 0).
- Linux: verified. Ubuntu superseded openjpeg2 2.5.0-2ubuntu0.5 on 7 December; its source now
  comes from snapshot 20261201T000000Z (`51f5a9f2`, packaging only). linux-x86_64 and
  linux-aarch64 from run 49321219367 staged with whole-artifact hashes verified.
- macOS Intel: dropped by the owner's decision on 14 December (`7ea4854a`). Homebrew no longer
  bottles Intel: 112 formulae built from source for about 4 h and libass failed on
  gobject-introspection. Release notes point Intel Macs to 1.1.18; workflow, target selection,
  cache compaction and packaging tests no longer carry the target.
- macOS arm64: pending. Six dispatches on macos-15 got no hosted runner ("not acquired ... after
  multiple attempts"); a probe acquired macos-latest (macOS 26) at once while macos-15 and
  macos-26 waited 15 min. Retry scheduled 23:13 local on the separate dispatch branch
  `claude/weekly-upstream-20261214-arm64` (same commit `51f5a9f2`).
- QA round (GPT runtime in Sandbox, Gemini source review of `cf7877a5`): Gemini found no merge
  regressions. GPT found no crash or hang (seven launch cases exit 0, both public DV clips
  render) and two should-fix issues, both identical in published 1.1.18: the "Add subtitle
  file" picker forces Qt's non-native QFileDialog (`player_media_tools.cpp:451-477`) whose body
  renders transparent, and a paused subtitle sits behind the persistent bottom controls (no
  subtitle-avoid-controls logic). Both moved to next-cycle work items at closure (see above).

**7 December weekly maintenance: M21 COMPLETE — normal 1.1.18 published, independently verified and deployed.**

Normal [redesign-v1.1.18](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.18) is Latest
with all 35 assets, tag target and compiled application source `331356bb`, integrated upstream
`277d9be7` (230 commits since `c5d6cdb8`) and Windows MPV `b439f4a9`. All 35 public assets were
downloaded again and SHA256 verified with the tag checked exact
(`verification/public-artifact-readback.json`, `published-tag.json`); a name scan of 28,558 zip
members found no private Dolby Vision clip or receipt (`verification/private-name-scan.json`).
Producers: Windows run125 (workflow e706ddfc, 417 PE, 410 plugins, OOM 0), installer attempt 3
(`eb7a1b45`), portable/symbols/source packaged by `74b476ec`; macos-arm64 47780681670 (`570ca4e4`),
macos-intel 47783810136 (`81e1cb0c`), linux-x86_64 47797525960 (`e61655b9`), linux-aarch64
47797531566 (qualified at `e61655b9`, package generated at `083532790f` by run 47792608158). The
manifest records each producer and the clock revert stays (0.93 media/wall). Deployed to
`D:\Tools\Modern VLC` (1,672 files verified against FILE-MANIFEST, portable profile carried, headless
dummy quit logs no stale plugins cache, HKCU open commands unchanged); retention promoted to 1.1.18.
Cleanup: 37.0 GB of spent Windows candidates, scratch and the previous deployed tree (transaction
`97da967c`, 0 residuals), 2.2 GB of share/Sandbox scratch, the 1.1.16 release folder (1.33 GB) and
8.49 GB of superseded native candidates in the distro (gated `native-trim-apply-1.1.18.py`, ticket
`cd685b04`, 20 directories, FITRIM run); receipts in `releases/1.1.18/verification/final-cleanup`.
blockers = 0, tracked_deferrals = 0. The historical M21 integration record follows.

Requirements: R62 and R111–R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved. Branch `claude/weekly-upstream-20261207` starts from
master `44c0c043a8a` (M20 closure) and merges upstream master
`277d9be723e2163abf03e629fa46596477a8cbee` (230 commits) through normal merge history
(`90f0d79165f`). Two conflicts were resolved by hand:
- `configure.ac`: the fork's `have_qt65` default and upstream's new `have_qt_quick_private`
  default are both kept.
- `PlayerView.qml`: the fork's preferHotkeys `Binding` stays. Upstream's `!controlBar.menu`
  term (22e1294ead1) targets the stock ControlBar/TracksMenu; RedesignControlBar has no
  `menu` property, so it does not apply.
Upstream made no change to `src/clock`, `es_out.c`, `decoder.c` or the audio output decoder, so
the 1.1.17 clock revert (`b52e25f3` + `49d2fb34`) stays; the plain-play clock rate is re-measured
on the new build.

Windows MPV moves from Darkaxt/mpv `3c84a3ba` to master
`b439f4a9f4183909065c1a4449ac87550b19f4ef` (42 commits, plain branch, no AnimeJaNai). Its
meson.build and public `include/` headers are unchanged, so the vendored headers, libplacebo
`9fabf6d5` and FFmpeg `9a861e96` pins stay. Tarball SHA256 `d6208758…`.

Upstream contrib version/security changes to libraries shipped plugins or libvlccore link:
FFmpeg 9.0→9.1, freetype 2.14.3→2.15.0, fribidi 1.0.16→1.0.18, gme 0.6.5→0.6.6, libiconv
1.18→1.19.1 and the zvbi GPL-2-only packet 8/30 and PDC removal. Windows binds each as an
explicit source-built codec overlay from upstream's SHA-512 pinned archive with upstream's
patches (zvbi in a new `-r2` home). These libraries have several consumers (consumers taken
from the 1.1.17 link maps): `upstream-codec-links.mk` and the new
`upstream-core-links.mk` bind every consumer (avcodec, avformat, swscale, postproc, soxr,
chromaprint, the Qt interface, freetype, libass, skins2, aribcaption, bluray, zvbi, gme,
libvlccore) to the overlay archives, and `verify-upstream-codec-links.py` checks each
consumer's link map for the overlay member and the absence of the SDK copy. smb2 only gained
`-DENABLE_LIBDCERPC=OFF` and has no Windows SDK library, so nothing is bound. macOS moves
its prebuilt contrib pin to VideoLAN `feb817ab`, the last upstream contrib/CI change before
`277d9be7`, which already contains every bump; Linux keeps its distribution libraries.

Acceptance (unchanged from M20): Windows normal full build, link-map overlay verification,
packaging against the 1.1.17 baselines, Sandbox installer lifecycle with VLC-native, MPV-native
and DV playback, the four CI targets, publication as Latest with every asset read back,
deployment to `D:/Tools/Modern VLC` and the release-storage retention.

Ledger — source ready for validation (not verified) at the commit carrying this record: the
merge, the MPV pin (source.json, build-mpv-runtime.sh), the five overlays and the zvbi-r2 home
(build-upstream-codecs.py), consumer bindings (upstream-codec-links.mk, upstream-core-links.mk,
build-player.sh), link verification (verify-upstream-codec-links.py), configure assertions,
packaging checks (package-release.py, release_profile.py), source retrieval
(prepare-upstream-sources.py), the macOS pin (native-inputs.json) and version 1.1.18
(fork_release.hpp). All archives are staged and match upstream SHA512SUMS; every patch applies.
The packaging regressions pass (94). Unexecuted: the Windows run122 build (driver
`upstream-1.1.18-mpv-normal.py`: MPV b439f4a9 runtime, overlays, full normal pipeline), link-map
verification, the clock-rate check, packaging, the Sandbox acceptance and the four CI targets.
Blockers: none known. Tracked deferrals: none.

Run122 (ticket `5ca405ae`, attempt 1, workflow `2ded3d10`) FAILED, exit 1, no OOM, peak 2.24 GB:
MPV b439f4a9 built (`libmpv-2.dll` `4dbad592…`) and its notices regenerated, the medialibrary
and runtime steps passed, then `upstream-codecs` stopped with `PermissionError` executing
libiconv's `source/configure`: the overlay extraction wrote members with `write_bytes`, dropping
their executable modes. Correction: `build-upstream-codecs.py` sets 0755 for every archive member
with an executable bit and restores those modes in already prepared homes (libiconv 1.19.1 was
prepared by run122). Driver `upstream-1.1.18-r2-normal.py` reuses the run122 MPV tree and
notices and runs the full normal pipeline as run123 into a fresh candidate (build-correct on the
original ticket). The macOS Intel CI run 47780686165 failed on a DNS error fetching the VideoLAN
contrib archive; `build-native.py` now retrieves through `source_transport.retrieve` (81e1cb0c).

Run123 (attempt 5, workflow `18875cfc`, correction 2 on `windows-normal-full`) FAILED, exit 1,
no OOM, peak 2.17 GB: the medialibrary, runtime and `upstream-codecs` steps passed (all five
overlays built, FFmpeg 9.1 in 608 s) and the codec notices regenerated, then `configure-player`
asserted on `GME_LIBS`, which named the SDK contrib library directory. `configure.ac` prepends
`${CONTRIB_DIR}/lib/pkgconfig` to `PKG_CONFIG_PATH`, so modules not preset on the command line
(GME, FREETYPE, FRIBIDI, AVCODEC, AVFORMAT, SWSCALE) resolved the SDK `.pc` files. Correction:
`configure-player.py` presets each of those `*_CFLAGS`/`*_LIBS` from the overlay `.pc` files
(after checking the receipt version) and asserts every preset names the overlay prefix; the
SDK and overlay majors match (avcodec 63, avutil 61, swscale 10, freetype 26), POSTPROC stays
on the SDK and links the overlay avutil through the LDFLAGS order and the link-map check. The
Linux CI runs failed collecting sources: Noble superseded expat `2.6.1-2ubuntu0.7` (still the
runner's installed build) on 1 December, so `native-inputs.json` pins its archived source from
snapshot `20261128T000000Z` (0b75d1ed). Run124 is the third and last correction on this ticket.

Run124 (attempt 6, workflow `f0486aa1`) FAILED, exit 2 in the `player` step, no OOM, peak 1.69 GB:
configure now passed with the overlay presets and libvlccore, libvlc and the executables built,
then the Qt `dialogs/metatypes.stamp` rule stopped on a missing `bookmarks.moc.cpp.json`.
Upstream `3845bfc7` activates the metatypes/qmltypes chain and `69399c18` makes it fail on any
missing moc JSON; the retained tree held 153 `.moc.cpp` outputs, only 10 with JSON, generated
before `--output-json` applied. Correction: `build-player.sh` removes retained `.moc.cpp` outputs
without JSON when the Qt Makefile passes `--output-json`, so make regenerates both, and
`qt-objects.mk` passes `$(MOC_EXTRA_ARGS)` to its player-controller moc rule. With three
corrections used, ticket `5ca405ae` is closed and renewed for run125.

Run125 (renewed ticket `865b6d8b`, attempt 1, workflow `e706ddfc`) PASSED, exit 0, no OOM, peak
3.68 GB, on application source `331356bb`: 417 PE files, 410 plugins, every overlay consumer's
link map verified. The retained-cohort check (`verify-retained-build-1.1.18.py`) now also hashes
each multi-consumer overlay's archives, link maps and unstripped consumers (iconv, fribidi,
freetype2, FFmpeg, gme, zvbi). The clock rate is 0.93 media/wall for plain play and paused seeks,
as in 1.1.17 (`verification/windows/clock-rate-1.1.18.json`).

Packaging first failed (7z: cannot find `libstream_out_chromaprint_plugin.dll`): the new
multi-consumer loop in `package-release.py` reused the variable `name`, which holds the package
directory name. `74b476ec` renames it; `release_source.PACKAGING_FILES` admits that file, so the
packaging producer is `74b476ec` while the application source stays `331356bb`. Portable, 7z,
symbols (417 PE) and corresponding source were packaged against the 1.1.17 baselines. Installer
attempt 2 (workflow `0a4a8cf4`) FAILED: it was dispatched before packaging and could not read
`BUILDINFO.json`. The correction (readiness r6) binds the packaged portable `FILE-MANIFEST.json`
SHA256 as an explicit input and verifies every payload file against it; attempt 3 (workflow
`eb7a1b45`) PASSED, exit 0, no OOM. Sandbox: the installer lifecycle (registered uninstaller,
portable profile, extra user files, original VLC and newer registration preserved) and the
installed VLC-native, MPV-native, MPV DV5 and DV8.1 playback passed.

CI: macos-arm64 47780681670 passed from `570ca4e4`; macos-intel runs from `81e1cb0c` (the
`source_transport` retrieval). Linux runs needed three more archived Noble source pins for
runner libraries superseded in early December (icu `74.2-1ubuntu3.1`, nghttp2 `1.59.0-1ubuntu0.4`, openssl `3.0.13-0ubuntu3.16`; snapshot
`20261128T000000Z`), and `prepare-native-review.py` now passes the same Qt metatypes directory as
`build-native.py` (`QT_METATYPES_DIR`; Noble ships Qt 6.4.2 metatypes under
`/usr/lib/<triplet>/metatypes`), since upstream's metatypes chain otherwise stops the review make
(`e61655b9`, merged here). linux-x86_64 47797525960 built and packaged at `e61655b9`. linux-aarch64 47797531566 took the
workflow's test-only repair path: it reused the unchanged normal package generated at `083532790f`
(run 47792608158) and ran the full player and package checks on it. That run re-uploads only the
assets it re-verified, so the symbols and corresponding source are staged from the generating run's
artifact, bound by the byte-identical PACKAGE-STATUS (`stage-native-artifact.py --package-artifact`).
macos-intel 47783810136 passed from `81e1cb0c`.

**30 November weekly maintenance: M20 COMPLETE — normal 1.1.17 published, independently verified and deployed.**

Normal [redesign-v1.1.17](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.17) is Latest
with all 35 assets, tag target and compiled application source `49d2fb34`, integrated upstream
`c5d6cdb8` (128 commits) and Windows MPV `3c84a3ba`. All 35 public assets were downloaded again and
SHA256 verified (`verification/public-artifact-readback.json`); a name scan of 28,542 zip members
found no private Dolby Vision clip or receipt. Upstream's 29 November clock and pause rework
(`f5142f23919`..`2db16fa53d6`, 28 commits) is held back: it advances media ~50-57x real time
(reproduced locally and on upstream nightly c5d6cdb8). `b52e25f32cd` reverts it and `49d2fb34b3e`
restores the fork's 1.1.16 paused-reset clock and es_out fixes that two of those commits had
replaced; Windows run121 measures 0.93 media/wall and the paused-seek check equals 1.1.16.
Artifact producers, each with the application source identical to `49d2fb34`:
- Windows: normal run121 (workflow 8573a822, exit 0, OOM 0) and installer (e845557e); portable,
  symbols and source packaged from `49d2fb34` itself. Sandbox installer lifecycle and installed
  VLC-native, MPV-native, MPV DV5 and DV8.1 playback passed.
- linux-x86_64 46464053596, linux-aarch64 46464061104, macos-arm64 46464069374 (second attempt;
  the first was never allocated a hosted runner) from `49d2fb34`.
- macos-intel 46476350182 from tooling-only `d6ed4208`: run 46464075241 lost freetype to a
  SourceForge timeout, so `source_transport.py` now retries the same URL on hosted CI after a
  connection failure or 5xx (60 s, then 180 s; the pinned checksum still decides). A same-SHA rerun
  would hit "Package directory already exists" from the cache the failed run saved.
- Linux on Ubuntu 24.04's Qt 6.4 needed guards for upstream QML (bd19cddc, 98ce774a, d3be19f8) and
  archived noble source pins; CI source retrieval falls back across runner mirrors and Launchpad.
Deployed to `D:/Tools/Modern VLC` from the public read-back portable ZIP (1653 files verified,
packaged mtimes kept, no stale plugins cache, live `portable/` profile and HKCU open commands kept).
The 1.1.17 cohort is promoted in build-retention.json (verify-retained-build-1.1.17.py passed:
run121, next122 absent, 410 coherent plugins); its Windows mirror is
`scratch-share/delivered-1.1.17-49d2fb34`. Local releases are 1.1.16 and 1.1.17, each with only the
portable ZIP, SHA256SUMS and manifest. Superseded run119/run120 outputs (transaction 177513c7,
10.9 GB), then 1.1.15, the previous deploy tree, the 1.1.16 mirror, local 1.1.17 package copies
and task scratch (transaction 2d8f557f, 62,327 entries, 32.2 GB) were retired. Native ext4
residuals (upstream-1.1.16-af59bc42 runtime/symbols) stay inventoried under the existing M6
boundary.

Original M20 scope:

Requirements: R62 and R111–R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved. Branch `claude/weekly-upstream-20261130` starts
from master `91381eb6560` (M19 closure plus the deploy-mtime note) and merges upstream
master `c5d6cdb85e28613d90b61c75d351c2066d8b3377` (128 commits) through normal merge
history. Eight conflicts were resolved by hand:
- Qt build (`Makefile.am`, `meson.build`): upstream's qmltyperegistrar/qmlimportdir
  pipeline and `qmlcachegen --bare -I` are taken; the fork's added QML/C++ sources stay
  registered. `--validate-basic-blocks` stays behind HAVE_QT67 (Ubuntu 24.04 ships Qt6.4,
  whose qmltyperegistrar/qmlcachegen accept every other new flag).
- `src/libvlc-module.c`: `spu-fill` is now an integer area enum upstream; the fork default
  maps to `VLC_SUBPICTURE_AREA_VIDEO` on macOS/desktop Linux and the window area elsewhere.
- `src/clock/clock.c`, `src/input/es_out.c`: upstream's pause-date rework supersedes the
  fork's conditional reset (the es_out logic was already identical); the fork's
  `input_clock.c` paused guard, which upstream did not touch, stays.
- `FadingEdge.qml`, `MainDisplay.qml`, `mainui.cpp`: upstream changes are additive to the
  fork's layout and owners; Figma-governed visuals are unchanged.
Windows MPV moves from Darkaxt/mpv `eaa43847` to master
`3c84a3baa1bc1f29cdd806bf5954d165a6e46d53` (plain branch, no AnimeJaNai). Its libmpv
render API now defaults to `gpu-next`; Windows explicitly requests
`MPV_RENDER_RENDERER_GPU` so the qualified Dolby Vision path (vf libplacebo
apply_dolbyvision → BT.709/sRGB) is unchanged. The vendored client/render headers follow
3c84a3ba; its meson minimums are unchanged, so libplacebo `9fabf6d5` and FFmpeg `9a861e96`
stay. macOS/Linux use stock mpv0.42 and are unaffected.
Dependency integration: the macOS prebuilt contrib pin moves to VideoLAN's `0d286bf5`
archive (the last upstream contrib/CI change before c5d6cdb8), which contains dav1d1.5.5,
the libnfs gnutls pkg-config export and the gnutls3.7/nettle3.10 minimums. Windows keeps its
retained SDK (gnutls3.8.13 and nettle3.10.2 already satisfy the new minimums; the libnfs
overlay builds without TLS) and adds dav1d1.5.5 as an explicit source-built codec overlay
bound to the actual `libdav1d_plugin` link map. Linux keeps its distribution libraries.
`fork_release.hpp` is 1.1.17.
Acceptance: coherent source and version bump; MPV 3c84a3ba rebuild and Windows normal run119
with verified codec links (including dav1d); all five native targets with the established
package, source, symbol and license gates; Windows Sandbox installer and both-engine playback,
including DV5/DV8.1 and a paused seek; normal 1.1.17 publication, independent asset retrieval,
deployment to `D:/Tools/Modern VLC` with preserved plugin mtimes and its portable profile,
retained-build binding and cleanup, keeping at most two local release folders.

**23 November weekly maintenance: M19 COMPLETE — normal 1.1.16 published, independently verified and deployed.**

Normal [redesign-v1.1.16](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.16) is Latest
with all 35 assets, tag target and compiled application source `af59bc42`, integrated upstream
`391a3bf8` and Windows MPV `eaa43847`. All 35 public assets were downloaded again and SHA256
verified (`verification/public-artifact-readback.json`); a name scan of 28,607 zip members and the
JSON indexes found no private Dolby Vision clip or receipt. Artifact producers, each with the
application source identical to `af59bc42` and recorded separately in RELEASE-MANIFEST.json:
- Windows: normal run118 (workflow 2bc0bb95, exit 0, no OOM, group empty) and installer
  (58dfe401); portable/source packaging from packaging-only `a5df991a` (package-release.py maps
  mkv-linked codec records to `libmkv_plugin.dll`). Sandbox installer lifecycle and installed
  VLC-native, MPV-native, MPV DV5 and DV8.1 playback passed.
- linux-aarch64 and macos-intel: CI 45138321181 from `af59bc42`.
- macos-arm64: CI 45190777678 from `af59bc42`. The first run's MPV->VLC handover left VLC
  without a clock and its quit never returned; two reruns were never allocated a hosted runner
  and the third passed in full. Classified intermittent, cause not established
  (`verification/ci-macos-arm64-hang-45138321181.md`).
- linux-x86_64: CI 45223060029 from tooling-only `d74b931f`. GitHub's x86_64 runners received
  intermittent 403/502/503 and truncated bodies from archive.ubuntu.com and its azure mirror,
  so `source_transport.py` now falls back, on hosted CI only, from archive.ubuntu.com to
  azure.archive.ubuntu.com and then to Launchpad's librarian for named Debian source members.
  The pinned checksum still decides acceptance. The resume path was unusable because no
  complete seed covers the pinned archived closure; reruns at the same SHA on the same ref fail
  with "Package directory already exists" because Actions caches save the failed package dir.
Deployed to `D:/Tools/Modern VLC` from the public read-back portable ZIP (1651 files verified,
live `portable/` profile carried over). The 1.1.16 cohort is promoted in build-retention.json
(verify-retained-build-1.1.16.py passed: run118, next119 absent, 417 PE/symbol pairs, 410
plugins); its Windows mirror is `scratch-share/delivered-1.1.16-af59bc42`. Local releases are
1.1.15 and 1.1.16. Superseded 1.1.15 mirrors, packaging copies, the previous deploy tree and
task scratch were retired by transaction 83ec9b70 (23,719 entries, 28.5 GB). Native ext4
residuals (1.1.15 runtime/symbols, MPV 162b1ce4/e471496c trees and notices) stay inventoried
under the existing M6 boundary: the installed cleanup helper has no Linux backend.

Original M19 scope:

Requirements: R62 and R111–R113, with every delivered interface, playback, profile and
runtime-provenance contract preserved. Branch `claude/weekly-upstream-20261123` starts
from master `a3e1775b243` (M18 closure) and merges upstream master
`391a3bf87302769a3e45143b8a2f9961be45db0e` (81 commits) through normal merge history.
The merge is conflict-free; upstream changes to fork-modified Qt files are additive
(Qt6.8 pending-QML-type cleanup, `qt-slider-colours`, the legacy volume control and
the lyrics button's `Player.hasLyrics` visibility). Windows MPV moves from Darkaxt/mpv
`162b1ce4` to master `eaa4384755899c318ee8e4abdba19dc80c92260f`: the plain branch,
without AnimeJaNai. Its meson minimums for libplacebo and FFmpeg, the public client and
render headers, and ao_wasapi are unchanged, so libplacebo `9fabf6d5`, FFmpeg
`9a861e96` and the vendored headers stay. Dependency integration:
the macOS prebuilt contrib pin moves to VideoLAN's `391a3bf8` archive, which
already contains the merged recipes. Windows keeps its retained SDK and builds the
upstream libebml/libmatroska security patches and libnfs 8.0.1 as explicit codec
overlays, bound to the actual mkv/nfs plugin link maps. Linux keeps its distribution
libraries. `fork_release.hpp` is 1.1.16.
Acceptance: coherent source and version bump; MPV eaa43847 rebuild and Windows
normal run118 with verified codec links; all five native targets with the established
package, source, symbol and license gates; Windows Sandbox installer and both-engine
playback; normal 1.1.16 publication, independent asset retrieval, deployment to
`D:/Tools/Modern VLC` with its portable profile, retained-build binding and cleanup,
keeping at most two local release folders.

**16 November weekly maintenance: M18 COMPLETE — normal1.1.15 published and independently verified on all five targets.**

Current acceptance: normal application source is b7af94fe3f2c59ae4c96476f565ceb75d5c49c0a;
later diagnostic/artifact producer is f19e8020972241bda9b99652f823a374bc8395ab.
Both Linux targets passed native UI, actual installed DEB/Fedora45 RPM/strict
Snap and affected core checks; all assets and indexed source members were verified.
Both Mac normal ZIP/DMG/signature/both-engine checks passed. Intel UI43888855818
and original AppleSilicon UI43892026989 attempt3 passed; full artifact hashes,
identical normal assets, normal-object restoration and actual composed main,
expanded Queue and Restore pictures were inspected. ARM attempts1/2 never
acquired a runner because of hosted capacity; no repeated normal build was needed.

Windows normal117 is COMPLETE with417 verified stripped PE/symbol pairs and410
plugins. Current native source/runtime/symbols are retained; no118 has started.
Renewed receipt d322ddac1b66f4f11a0996ad935ec9d8 preserves original32f4065a/M18;
normal6/51b1a3de and installer5/06028301 completed0, group-empty, noOOM, mounts
released. URL and multiframe mixer tests executed0. The test-only compiler SSP
DLL stays outside the product. Fresh normal SDR/P5 placement and actual Present,
natural EOF/resource release passed without foreground ownership. Installer
guest1352a160 passed both-engine installed playback, upgrade/profile preservation,
quoted registered uninstall paths with spaces and preservation of other installs;
workflow ended0 with guest/viewer tree exit verified. This task changed no Coordinator
code; it used the separately activated0.29.15 supported runtime.

Normal [redesign-v1.1.15](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.15)
is Latest with all35 assets, immutable tag/source b7af94fe and integrated upstream
493793a3. All35 public assets were independently retrieved and SHA256 verified,
including complete sources, matching symbols and each platform source index.
Fresh shipped-cache-unprimed Windows VLC and MPV lifecycle completed0 with natural
EOF, release and no plugin/QML/runtime errors. The inactive MPV probe could not
prove presentation: its original actual_picture=false result is retained, while
the explicitly allowed actual SDR/P5 proof is reused after exact whole-ZIP and417
PE mapping identity checks. No presentation criterion is waived or relaunch needed.
The verified117 weekly binding is promoted; next118 is absent. Current normal
runtime, native full symbols, SDK/MPV/codec objects and current Windows mirror are
retained under build-retention.json. The maintained read-only Windows helper is
`D:/VLC-Redesign/build/windows-x64/verify-retained-build-1.1.15.py`; it reads native
ext4 paths without launching Linux, compiling or allocating private mounts.
Obsolete1.1.12/13/14 release entries and local versions, replaced Windows mirror,
duplicate carriers/symbol copies and exact task scratch were transactionally retired.
Original tags/history and verified historical evidence on
`G:/VLC-Redesign/release-evidence/retired-by-1.1.15-20261116` remain available.
The pre-existing M6 native Linux cleanup backend boundary is preserved explicitly;
no raw UNC/Linux deletion or discard of active native objects was attempted.
M18 has no remaining software/delivery blocker or tracked deferral. S8 remains
COMPLETE; S9 remains NOT STARTED. Final evidence is
`D:/VLC-Redesign/releases/1.1.15/verification`; see M18-reconciliation-b7af94fe.json.
Upstream was frozen at493793a3 for this coordinated acceptance. Its default branch
is still master; b970733b was observed after the freeze and is outside this release.

Earlier M18 checkpoints below are historical and superseded by this current state.

Current normal application source is b7af94fe3f2c59ae4c96476f565ceb75d5c49c0a;
native run43881341331 retains the original five-target qualification. Linux ARM
completed its package/native checks, including installed strict Snap, both-engine
natural EOF, URL0 and the corrected multiframe mixer0. Intel's normal ZIP/DMG
both-engine/signature checks passed, with URL77 optional-IDN skip and mixer0;
its diagnostic Qt build then failed `ld: library 'b2' not found`. The review
driver omitted the normal build's verified make-time QT_LIBS argument. The bounded
test-only correction reuses that exact recorded argument, verifies archive and
dependency hashes and refuses a differing normal binding; focused positive and
changed-input checks pass. Actual diagnostic link/UI acceptance is still required.
Reuse the unchanged normal b7 packages/cache, without recompiling the application.
Do not confuse always-uploaded artifacts with passing native UI acceptance.

Windows remains externally unable to renew its closed32f4065a receipt under
installed Coordinator0.29.13. The separate owner merged the0.29.14 repair but its
protected installation failed; the user then explicitly stopped Coordinator work
in that task. No update activated and no supported renewal is available here.
Report this dependency; do not take over Coordinator, bypass its gate or rename
M18. Prepared117 recovery and its retained objects remain intact. Continue the
independent native checks and package preparation; no1.1.15 release is published.

Run43876459830 is closed: Linux ARM passed its full package/native workflow;
Linux x86 compiled and reached the known source-checksum failure; Apple Silicon
was cancelled before runner allocation, with explicit hosted ARM capacity
annotations; Intel linked the corrected Qt/archive graph and passed input-clock
regressions, then this driver's raw URL-test invocation misclassified Automake77
as failure. The test sets77 on optional IDN ENOSYS while continuing other URL
checks; no player crash or URL mismatch was reported. The boundary now records
that skip explicitly and preserves failure for every other nonzero status.
The corrected mixer fixture remains active regardless of NDEBUG. Final native
evidence must report URL pass versus skip separately. This final common source
includes the test corrections; retain every completed SDK/player object and
unchanged UI proof. The source753 candidate/92d packaging continuation are
historical intermediate evidence, not the final delivered cohort. Existing
package-only recovery43878768171 must finish under its original identity before
the next source-bound normal cohort; never cancel it merely for duration.
Windows admission remains waiting on the confirmed active0.29.14 repair owner.

Native run43876459830/source7537485e: Linux x86 completed its player build and
upstream test_url, but source packaging again rejected zlib's downloaded checksum.
Its compiler cache is retained; recover exact source from prior9c artifact14223716880
with the supported package-only path, without recompiling the application. Read
the original full job log, not a retry. The new mixer fixture's release build
warning (`expected` unused) exposed config.h redefining NDEBUG after the first
assert include. Do not count that optimized-away fixture as a regression pass.
The test-only correction uses explicit return checks, includes the actual module
through a controlled include path and keeps compiled application source7537485e.
The updated source carriers include that actual test/packaging producer. Compile
and execute the corrected fixture against the retained Linux/Windows core before
claiming mixer acceptance; no player/dependency rebuild for this fixture repair.

Current admission blocker (external dependency, original evidence retained):
normal116/workflow5bfea3458b4f3a14e26274f509821ed0 compiled/installed in16.4s,
then exact symbol verification rejected the410-pair Qt-only seed after full
staging replaced those stripped plugins. Group empty, no OOM, mounts released;
failure frozen under `verification/windows-symbol-failure116`. Prepared same-source
117 recovery preserves all objects and the failed manifest, using a fresh
incomplete full-graph manifest seeded only with the two untouched MPV pairs.
No changed source or compiler retry is needed. The original ticket32f4065a
reached its documented3-correction limit. Its supported build-close succeeded,
but replacement prepare6688e11d68d0fbb739dce535a8cc7972 for the same M18/scope
was refused STAGE_ALREADY_SUBMITTED by active Coordinator0.29.13. Do not rename
the stage, edit native state, reuse pending installer9 or bypass the WSL gate.
The source identifies the permanent unique-stage row as the cause. Read-only
ownership inspection confirmed active Morphe Extended task01a101b0-60c8-7323-b675-61d19ddd5a5b
already owns this exact0.29.14 repair in `D:/Temp/morphe-gate-renewal-20261116`;
do not compete with that writer. Resolve by verifying the installed forward
runtime and its supported closed-ticket renewal, then renew original32f4065a
with its private owner capability and continue original116 as117. Final Windows
normal regression/installer/picture acceptance, delivery and retained binding
cannot close before that admission and actual continuation pass. Independent
native run43876459830 on7537485e is already running; retain its watch/session.

Current cohesive correction is source-ready, with native correctness unverified:
forward all selected Darwin archive dependencies as ordered linker inputs, rather
than letting libtool defer static archives after direct dylib/tbd arguments;
retain exact CMake paths/hashes and both consumer link maps. Focused host checks
pass. Intel diagnostic43872059420/f284 remains the original queued verbose
continuation and must be inspected through completion; no duplicate diagnostic.

Review of upstream cffc1352cda established a separate integration regression:
DoWork_6_1_to_5_x advances6 floats although every input frame has7. The bounded
fix keeps upstream's conditional output LFE write and restores7-float input
stride. The new check-channel-mixer.c includes the actual production module and
checks two distinct input frames for5.0/5.1 output plus boundary sentinels; its
small make overlay uses the retained configured test Makefile without bootstrap
or reconfigure. Native validation must compile/run this and upstream test_url.
This is required affected regression work, not a new stage or a source-only
completion claim. The common application source must now include both repairs.
Windows original receipt's pending correction uses normal-mpv-full for run116
because the non-Qt mixer plugin changed; keep the existing409-plugin guard for
future Qt-only work, do not weaken it. Seed410 exact unchanged PE/symbol pairs
(excluding the mixer as well as app/core/Qt), report actual reuse and retain
SDK/MPV/codec objects. Diagnostic114's UI/core source remains unchanged and its
affected UI evidence is applicable; final normal picture/installer/delivery
still need acceptance. The NSIS fix alone does not justify player recompilation.

Closed test scratch was removed after frozen evidence and confirmed exits:
UI transactiondf08d419c3494422f726d459023e7f43 reclaimed1,066,926,997 bytes;
guest transaction482eecbb0dc3cd07702b01b1fc89077b reclaimed13,329 bytes.
Spent verified normal115 export carrier was removed by transaction500f6d2496641d3740e6e344aa88c899
(1,933,885,440 bytes); extracted inputs and recovery receipts remain intact.

Latest verified checkpoint: diagnostic9c958ffb passed the owned inactive-desktop
menu/engine/native-menu-close workflow at100%, plus floating Queue/drag/hover/
Restore for both engines at100/150/200%; every process exited0, the input desktop
and protected profiles stayed unchanged. Actual reference menu/Playback/expanded
Queue captures were inspected; this is not actual composed-video proof. Exact
results, screenshots, own synthetic geometry and helper are frozen under
`releases/1.1.15/verification/windows-9c958ffb/native-ui`. No application source
changed after9c in src/include/modules/share/contrib, so these checks remain
applicable while host packaging/link correction continues. The earlier claim
that the menu pass covered three DPIs was corrected; only floating did.

Owned Sandbox46d07b739826e33dd4a0c69a4704f24c confirmed the original install's
registered uninstall commands contain literal stray dollar signs. Its actual
result is retained in `verification/installer-original-nsis-failure/guest-result.json`.
The scoped original uninstaller removed that installation/registration with0;
workflow.end completed0 with whole-tree exit. The corrected installer still needs
the full guest pass. Installer8's actual outside failure is recorded on original
receipt32f4065ac9e1ff764814f1552c768a0a/check windows-installer. Its source-ready
correction must reissue the affected final normal projection under that receipt,
after the current Mac diagnosis closes the known source gap. Do not manufacture
another scope or replay normal114/115. Spent installer report scratch was removed
by transactione076848c2314a229fba206cf501ce747 (4,084 bytes).

Intel-only diagnostic run43872059420 pins f28443c521a and is queued, without jobs
allocated yet; retain its original run/watch, not a duplicate dispatch. Linux
x86 source recovery now also covers AppImage archives/recipe files from the
current pinned runtime source graph: both the prior source-index SHA256 and the
current SHA256/SHA512 must match before seeding the content-addressed cache.
It preserves rejected downloads and never changes a dependency checksum. Prior
complete x86 artifact14223716880/source9c958ffb contains the required exact zlib
archive; its source index was retrieved for diagnosis, not whole-artifact release
verification. Source recovery/packaging remains unexecuted on the current build.

Current acceptance gaps: CI43863442063 completed: Linux ARM passed; Linux x86
completed compilation but source packaging rejected the downloaded zlib1.3.2
checksum; Apple Silicon was cancelled before allocation for hosted capacity;
Intel passed vlc-qt-check but the Qt plugin link has unresolved BZIP2/ZSTD
references. Preserve original caches and use an Intel-only verbose link
continuation to expose the actual libtool command before correcting it. No new
player crash is established, and no Windows restaging starts until this cohesive
source correction is complete. Recover the exact Linux source archive through
the existing compiler-free package continuation, without changing its checksum.

Installer8/f18e5ff974526c186b158279ff46c6ca completed compilation but its log
contains NSIS6000 unknown-variable diagnostics in both uninstall registrations.
The template quoting is corrected; packaging rejects those diagnostics, and the
guest verifier must exercise actual registered commands with spaces in the
installation path. Artifact-only producer/source separation is now explicit and
the corresponding-source carrier includes the actual producer files. This is
the existing R113 repair, with real guest acceptance still pending. Sandbox353
failed before launch because its input paths overlapped a reserved mapping;
corrected workflow46d07b739826e33dd4a0c69a4704f24c retains the same scratch and
uses separate C:\\VlcPayload/C:\\VlcInstaller/C:\\VlcFixtures mappings. It is
queued, with no guest application outcome yet. M18 remains the sole ACTIVE stage.

Latest checkpoint: owned workflow09c56cfcb81e9a676cedd3dd68bc4448 completed0 with empty group, no OOM and released mounts. Diagnostic114/final normal115 both use9c958ffb and preserve409 non-Qt plugins,411 exact symbol pairs and3,319/3,345 objects, with unchanged configuration and MPV bytes. The1,933,885,440-byte export SHA256329d9969be22fa8f48b252b0d00d57edee8b03e8eaffbedc2a236129b1c4ae6f was verified before extraction; all417 final PE/symbol mappings pass and normal Qt lacks diagnostic hooks. Required Windows font download/ZIP extraction/onboarding/restart passed through the maintained verifier on this diagnostic counterpart (DPR1, light; both exits0 and input desktop preserved). Freeze its exact result/evidence before retiring test scratch. No other new UI/picture/delivery pass is claimed.

CI43859161933 is still running: Apple Silicon acquired a runner; both Linux jobs reached actual native workflows. Intel133271286754 failed the same `vlc-qt-check` link. Its retained config.log proves qmake flattened libarchive and its private flags into QT_LIBS; ARCHIVE_LIBS rebinding cannot update that variable. The cohesive correction now substitutes the CMake-selected paths into configured QT_LIBS as an explicit make argument, retaining Qt framework order and omitting the redundant Qt-only LIBADD append. It records those actual consumer flags with existing native link bindings. Focused positive/missing-dependency regressions pass. This changes Mac build binding only, with no player C++/QML or Windows dependency change. Finish the original jobs and requalify the affected coherent source; do not blindly repeat passed workflows or claim an unexplained shutdown repair. M18 remains ACTIVE.

Current validation checkpoint: Windows pipeline113 completed normal assembly from913a73ab with410 plugins and417 stripped PE/symbol mappings. The original workflow `e668363250d8cf1d8264e379e0399dd0` (build receipt32f4065ac9e1ff764814f1552c768a0a/check windows-normal-full/attempt5) completed0, tree exit verified, Linux populated=false, private mounts released, peak3,673,346,048 bytes and no OOM. MPV162b1ce4 bytes are unchanged. The full player step used1980.59s wall/1974.24s CPU; retain its graph for final current-mode staging instead of another full rebuild. Required `verify-font-onboarding.py` then refused before launch because this finite driver omitted the existing diagnostic Qt counterpart (marker assertion at line42); no acceptance player/scratch was created. The original passed target received that factual outside-failure record through build-fail. Correct its original receipt to assemble the diagnostic counterpart plus final normal common-source projection, preserving the completed graph. The source correction also refreshes Qt's archive-consumer map/hash on every current-mode restaging, alongside the retained non-Qt archive receipts. Diagnostic hooks must remain absent from the shipped normal runtime. Font/UI, normal packaged picture and final delivery acceptance remain unpassed; this is validation-tool preparation, not a newly observed player crash.

CI43848485492 is complete. Both Linux architectures passed normal package and actual native-player workflows; their only late job failure was cache retirement refusing the maintenance branch. Both compiler caches were saved. ARM artifact14221755304's native composed nine-view contact sheets were inspected for VLC and MPV; receipts and captures are under `releases/1.1.15/verification/initial-linux-arm-497`, with diagnostic-member retrieval explicitly distinguished from whole-artifact delivery verification. Intel failed `vlc-qt-check` because generated archive flags reduced CMake's selected `/usr/local/lib/libb2.dylib` to `-lb2`, outside this SDK-bound linker's search path. Source920c7579 binds actual release-cache library paths/hashes without reconfiguration or changing dependencies; focused regressions pass. It also restricts cache retirement to its supported maintained branch and uploads archive receipts/maps/cache. Apple Silicon was cancelled before allocation for reported hosted capacity constraints. Finish the original Windows workflow, freeze the cohesive correction and use retained objects for the affected common-source acceptance. No new crash census or taskbar review is required. M18 remains ACTIVE; no1.1.15 release exists. Older pre-launch wording below is historical.

Current correction checkpoint: original build receipt `32f4065ac9e1ff764814f1552c768a0a` is retained. Attempt1/workflow4568b926c14531e66287a8ddb8637d5c was refused before native launch because the installed gate requires Linux report scratch under D:/Temp; its supported correction issued attempt3 (pending installer attempt4). Workflowd1cc46457d83ccf07e146efb62d1e3e1 then reached retained pipeline112, compiled libarchive3.8.11, and failed in receipt assembly because the `archive` record variable had been overwritten by a codec archive Path. Linux exit1, populated=false, no OOM, peak1,510,400,000 bytes; private mounts released. Logs, state and original readiness are retained at `D:/VLC-Redesign/releases/1.1.15/verification/windows-first-failure`. The cohesive source correction uses `archive_record` and binds both actual archive consumers: the VLC archive plugin and Qt's subtitle/font ZIP readers. Their selected static library/dependencies and link maps are checked, with bounded source invalidation when archive headers/receipts change (installed archive.h retains its original30October timestamp). The affected source-policy checks pass; compiled correctness remains unknown. Resume the original failed pipeline from upstream-codecs, retaining its compiled archive/SDK/MPV/codec objects and incomplete symbol manifest, through the same original build ticket's failure-linked correction. Do not restart normal111 or create another stage. Its spent D: report scratch was retired after evidence preservation by transaction61832249963b61d40af47dbcec39a2e4 (5,505 bytes). CI43848485492 is still the original native matrix for source497fe719: Linux x86/ARM and Intel Mac remain running. Its Apple Silicon job133234821474 was cancelled before allocation; GitHub explicitly reports hosted ARM capacity constraints and failure to acquire a runner. This external condition blocks Apple Silicon qualification, not work on the other criteria; preserve the original run and do not classify it as a compiler/player crash or repeat crash censuses. After original outcomes are inspected, the corrected coherent source must receive the applicable native acceptance and final common-revision delivery. No1.1.15 release has been published.

Source ready for validation: the complete upstream merge is integrated, with no unresolved merge entries or known source-wiring gaps. Four upstream compatibility-removal commits (`2bcd9729`, `8d64a14a`, `0be96886`, `fb39292a`) retain their ancestry but their Qt minimum/guard/workaround removals are not selected for the supported Linux Qt6.4 tree. Functional `VideoSurface.hovered`, RoundButton and native drag-parent fixes are integrated; only visible internal queue drags reparent through a Qt ParentChange state. Windows MPV source/build recipe are unchanged from 1.1.14. `fork_release.hpp` is 1.1.15. `image_dependencies.py --archive-only`, the Windows codec/configure/link/source-notice checks, macOS archive link/source/package receipts and pinned native recipe allowlist carry libarchive3.8.11; existing zlib/png build bindings are unchanged. The exact upstream SHA512 of `libarchive-3.8.11.tar.xz` was checked after retrieval into the retained `D:/VLC-Redesign/build/windows-x64/mpv-source-inputs` input set, whose continuing consumer is this native cohort and weekly maintenance (retire with its replacement binding). The focused source-policy/link-map rejection checks pass. An initial test expectation mishandled Windows shell quoting; only that expectation was corrected, and its affected check passed. No player compiler or new player launch has run. The frozen merge SHA, reviewed source hashes and finite Windows normal/installer command targets will be bound by `E:/Temp/vlc-weekly-upstream-20261116/readiness.json` before managed admission. The normal driver `D:/VLC-Redesign/build/windows-x64/upstream-1.1.15-normal.py` first checks live native state111 and an absent run112, observes its predecessor group empty, and preserves unchanged mtimes and fresh incomplete symbol seeding. Public native workflow27432c7401a597a8ee140d59cef6f881 confirms completed0/tree exit; the former owner's private build-ticket status is inaccessible and is not adopted or replayed. The first normal validation targets only the required libarchive overlay plus changed full VLC graph. Required actual native/package/picture/delivery acceptance remains unexecuted. Mac/Linux use the existing cached native workflow after source freeze. Windows source packaging uses exact `D:/Temp/vlc-s8-weekly-20261116/source` scratch because its existing packager requires D: and performs sustained archive/small-file I/O; retire that scratch immediately after its packaging consumer exits through transactional cleanup.

Requirements: R62 and R111–R113, with all delivered interface/playback/profile and runtime-provenance contracts preserved. Integration branch `codex/weekly-upstream-20261116` starts from `claude/mpv-162b1ce4` (`d5d3890d232a489a70171a58fb0afeaa68357f40`) and includes M17 closure through normal merge history. Merge upstream master pinned at `493793a33a2c013b5d8b4a6b223c27cdb771df0d`. Preserve Linux's shipped Ubuntu24.04/Qt6.4 support by retaining the existing pre-6.8 compatibility guards and the two documented Qt6.4 workaround fixes; upstream's minimum-version/compatibility-removal commits cannot be applied unchanged to that supported target. Preserve their upstream ancestry and document the compatibility delta rather than rebuilding unrelated SDKs. Keep new functional Qt changes where compatible, the fork's MPV event-generation filter, Figma miniplayer and audio initialization behavior. Assess and bind the libarchive3.8.11 dependency update to actual selected libraries/sources, preserving unrelated objects. Acceptance remaining: coherent source/conflict/dependency integration and version bump; focused affected core/Qt/native engine workflows and actual safe rendering evidence where changed; all five native targets and established package formats/source/symbol/license gates; normal 1.1.15 publication, independent retrieval, retained build/weekly binding and cleanup. No new compiler/application validation has started. Existing native run111 remains the continuing Windows cohort; never replay historical counters or rebuild MPV162b1ce4 unnecessarily. M17 is COMPLETE; no other implementation stage is ACTIVE. M17 E: scratch cleanup applied transaction `5ec5db3c976c84418249da13924afa07` (2,721,168 bytes). The helper excluded pre-existing `releases/1.1.13/held-snap` and its three members as `preexisting_protected`; they remain unchanged, with the exact exclusion receipt retained in M17 evidence.

**16 November weekly maintenance: M17 COMPLETE — the two withheld 1.1.13 Snap packages are delivered.**
Compiler-free runs [43841199922 (x86_64)](https://github.com/Darkaxt/vlc/actions/runs/43841199922) and [43842129034 (aarch64)](https://github.com/Darkaxt/vlc/actions/runs/43842129034) recovered exact source-bound artifacts `13987741116` and `13876544490`, verified their whole-artifact digests, and passed strict snapd installation, identical payload checks, both-engine natural EOF and removal. Both Snap hashes match the original held bytes. Release 1.1.13 now has all35 assets; its manifest/checksums/notes are updated, both Snap downloads and both changed metadata assets were independently retrieved and SHA256 verified. The other31 assets retain the exact hashes from the prior independent readback; their unchanged runtime/UI/source evidence is reused. Evidence: `D:/VLC-Redesign/releases/1.1.13/verification/snap-delivery-20261116/delivery-verification.json`. Windows 1.1.14 remains Latest. Issue #1's delivery hold is resolved; the source restriction required solely for Snap reuse is lifted. No player compiler was invoked. Upstream integration is next, based on `claude/mpv-162b1ce4` and version 1.1.15 or higher. Upstream is pinned to `493793a33a2c013b5d8b4a6b223c27cdb771df0d` (master); origin/master at resumption was `da23656139f748adb2a8108907a50b9d7347b2eb`. No competing VLC writer or running build was observed.

**10 November delivery: M15 COMPLETE; M16 COMPLETE; normal1.1.12 published and independently verified.**

**14 November 1.1.14 (Windows-only): published as [redesign-v1.1.14](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.14), Latest, from `d1a0d3a1` on branch `claude/mpv-162b1ce4`, with 7 assets. Every asset was downloaded back and its SHA256 matched.**
The Windows MPV engine is source-built from Darkaxt/mpv `162b1ce4`, which carries the WASAPI session change, so the local patch was removed. It uses libplacebo `9fabf6d5` without NuvioDV's Vulkan-swapchain AnimeJaNai patches; FFmpeg `9a861e96` is unchanged. Built in WSL gate ticket 535e32ec, pipeline run 111. The 1.1.13 MPV tree is kept at `/work/mpv-runtime-e471496c` and its notices at `/scratch/dependency-notices-s8-e471496c`. Windows Sandbox: installer lifecycle, natural EOF for VLC and MPV on the control clip, and MPV on the public DV P5/P8.1 samples; the log does not show mpv colour mapping. macOS and Linux stay on 1.1.13. That branch merges into `codex/native-desktop` only after the issue #1 snaps are resolved, because `source.json` breaks Linux snap reuse. Any later Windows release must include that branch (merge it first, or build from it) and use version 1.1.15 or higher; a release from this branch alone would drop the 1.1.14 MPV runtime.

**15 November build-storage reclaim:** these candidates were deleted from the native `/toolchain/scratch` of VLC-Build-20261106: the 1.1.11 to 1.1.13 upstream build trees and their symbols, installer stagings and diagnostics. One gated WSL readiness ticket (476f9abc, attempt 2 after an FITRIM correction) ran a reviewed exact-target script that asserts the keep set. Kept: every `build-retention.json` binding, including `upstream-1.1.12-608ac3c4` and the bound release-symbol sets; `preview-1.1.8` (pipeline run 111 complete); 1.1.14 `d1a0d3a1`; and all of `/toolchain/work`, including both MPV trees. ext4 usage dropped from 49.5 to 33.7 GB. Optimize-VHD then took `ext4.vhdx` from 51.2 to 36.1 GB. This was an explicit user-requested reclaim. transactional-cleanup has no Linux backend, so the gated script with fixed targets stands in for it. Superseded Windows-side staging (43.4 GB) was removed via transactional-cleanup.

**13 November 1.1.13: published as [redesign-v1.1.13](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.13) from `da236561`, with 33 assets. Every asset was downloaded back and its SHA256 matched.**
Windows: setup lifecycle in Windows Sandbox, plus natural-EOF playback on the installed VLC and MPV engines. macOS arm64/Intel: CI run 43021259187, ZIP/DMG on both engines with strict signatures. Linux x86_64 (43063167659) and aarch64 (43066141962): native UI workflows on both engines, DEB install/purge, Fedora 45 RPM installation and format extraction passed. Linux packages were completed from the retained players without recompiling.
**Former tracked deferral: [issue #1](https://github.com/Darkaxt/vlc/issues/1), resolved 16 November.** Strict Snap checks could not reach the Store on 11–12 November. M17 subsequently qualified and published the original two packages without recompiling; see the current closure above. The historical failure remains evidence, not a current hold.

**11 November 1.1.13 Figma/QA follow-up: SOURCE COMPLETE.**
Implemented: optional `favorite` player control for both engines and the Figma
library item-menu actions (favorites, watched, Stream/Convert, show in folder,
go to source, properties); legible disabled network-dialog Save; MPV surface
resize no longer blocks the UI while the render thread waits on a Qt window call
(confirmed deadlock cycle with `compositor.cpp` window Enable/Disable); release-build
guard in `~MpvPlayback`; OpenSubtitles re-login clears the old token/VIP host and
parses `base_url`; translatable MPV dialog titles; engine buttons expose checked
state; subtitle search language follows the UI locale. QA items found not to be
defects: preparser release order, thumbnailer callback lifetime, icon-button names.
Evidence: icon extractor tests 9/9 and `check-customization.mjs` pass; WSL gate
ticket `e3dc03037503fa0466a8d363a1d0a1d3` attempt 3 (workflow `7e289d9e9e6195285b89c260cdda36fb`,
exit 0) compiled all changed C++ (including moc) `-fsyntax-only` with the retained
1.1.12 flags, 0 warnings, and all changed QML/JS with the pinned qmlcachegen with no
new diagnostics. Follow-up adds the remaining Figma items: library Add subtitle/
audio tracks for non-playing media (persistent per-file associations applied on
both engines), stored-playlist Shuffle and Export (M3U8), and the Add Subtitles
dialog target/source dropdowns with folder breadcrumb. Version is 1.1.13; the
normal five-platform 1.1.13 build/qualification/publication is the next stage.

Normal release [redesign-v1.1.12](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.12)
delivers Windows x64, macOS Apple Silicon/Intel and Linux x86_64/aarch64 with all35
qualified packages, complete corresponding sources, optional symbols and checksums.
Every published asset was independently downloaded and SHA256 matched; the
published Windows ZIP passed fresh unprimed both-engine EOF/resources/Qt exit0.
Actual current native pictures are reused only after whole-package identity;
the inactive-desktop MPV capture limitation is preserved, not called a picture pass.
README includes the original YouTube/Figma credits, comparisons and actual native
Mac/Linux screenshots. Both remote branches are synchronized; application/tag
source remains608ac3c4, separate packager producers remain in the delivered manifest.

Read-only retained verification ef4a37957ec6c5c06267a08b64d139a2 completed0:
source/configuration,410 plugins,417 stripped PE/symbol mappings, current codec
and image link maps pass; group empty, no OOM, private mounts released. No build
or initialization occurred. Native runtime is `/scratch/upstream-1.1.12-608ac3c4/runtime`,
symbols its sibling `upstream-1.1.12-608ac3c4-symbols`; canonical pipeline remains
`/scratch/preview-1.1.8/compilation`, normal108 complete and next109 absent.
Windows mirror is `D:/VLC-Redesign/build/windows-x64/scratch-share/delivered-1.1.12`.
The weekly automation retains its Monday schedule and now binds this delivery;
the sole owner must integrate compatible upstream changes, not merely count them.
Older1.1.11 release entry was retired with Git tags/history preserved. Qualified
evidence and recovery receipts are retained under `D:/VLC-Redesign/releases/1.1.12/verification`.
Spent staging and obsolete local1.1.11 packages were retired transactionally after
consumer checks; `M16-delivery-closure.json` records exact totals and receipt IDs.
Historical M6 native Linux cleanup-backend residuals remain explicitly inventoried;
they do not authorize raw deletion or disposal of the continuing native build.
No further crash census, tiny UI review, taskbar-size experiment or player rebuild
is required for this delivered cohort. S9 remains NOT STARTED.

Historical qualification checkpoints follow; their pending wording is superseded
by the delivered state above.

Final M15 reconciliation passed for the frozen application608ac3c4 across Windows x64,
Mac Apple Silicon/Intel and Linux x86_64/aarch64. Linux x86 continuation
42842708115/watch14078 completed0, including all5 formats, actual installed
DEB/RPM/Snap playback/removal and both9-view workflows. Artifact13781125996's
whole SHA16ed4cbd01a7c27b4fb99ea70bf2dbcd4edd7be90d65b06b0fca16ea70588b8a
and all assets were verified;1113 source members,188 MPV closure members,
1025 architecture members and363 legal members pass. Both contact sheets were
inspected. The spent2124114628-byte outer ZIP was retired through5d8dd0160877c80702901207212ba317,
without residuals. M15-reconciliation-608.json records R111/R112/R113 with no
unresolved current acceptance or tracked deferrals. Existing earlier failures
remain historical evidence, including the disclosed unreproduced Intel incident.
M16 now owns README/platform downloads, one normal1.1.12 release, independent
published retrieval and the retained/weekly binding. No further player build or
UI/crash census is required. Coordinator0.27.3 cutover is complete.

Pre-final checkpoint (historical, before final Linux retrieval): both Mac
architectures and Linux ARM are qualified on application608ac3c4. ARM artifact
13775962555 was independently retrieved: all5 formats, actual DEB/Fedora RPM/Snap
install/playback/removal, both9-view engine workflows, complete1105-member source,
187-member MPV closure,1022 architecture and361 legal members pass. Its spent
2054237121-byte outer ZIP was transactionally retired; assets/receipts remain.
Linux x86 continuation42842708115/watch14078 is still completing corresponding
sources/packages with producer72e5f588 and no player compilation. Do not restart
the original normal build or repeat passed platform/UI checks.

Current Windows guest bbd66aae0d45654300cfb7bb96175a88 passed actual install,
upgrade/data preservation, complete payload identity and uninstall lifecycle.
Both installed VLC/MPV reached natural EOF, released resources and finished Qt
shutdown. Installed VLC's composed picture was captured and inspected. The
additional installed MPV picture was not captured before the Coordinator owner's
requested cutover; it is not claimed passed. Existing actual portable MPV/DV
evidence remains valid for the byte-identical runtime. Final Windows reconciliation
compares the complete installed and portable1646-member manifest byte-for-byte,
checks both installed EOF/shutdown logs and all6 current actual MPV presentation
receipts against that manifest's Qt image. It passes without another launch;
the extra duplicate installed screenshot is not a new acceptance requirement.
The actual installer lifecycle/playback and actual current runtime pixels satisfy
R111/R112 together. Evidence: windows-608-final-reconciliation.json. The guest was released
normally through workflow.end: COMPLETED, native/workflow0, tree_exit_verified.
Its temporary client's null-result formatting error occurred after that successful
release; no guest action was replayed. The subsequent Coordinator0.27.3 cutover completed. Historical failed guest evidence below is preserved.

The user rejects repeated verification as a moving release boundary. Accept
applicable completed checks, disclose the historical unreproduced Intel fault,
and finish only the outstanding package/delivery criteria. No crash census,
new tiny UI review, speculative polish or player rebuild is required.

Current normal runtime source is608ac3c4 (upstream72d7d1e), pushed on the native
desktop branch. Native matrix42814777751 is closed: both Mac jobs passed; the
two Linux jobs failed only during exact corresponding-source downloads after
their normal builds completed. Packaging-only producer4cb10915 is pushed and
retains application608. x86 continuation42826842789/watch83713 closed1 after
Ubuntu returned only343930 of458134 bytes for the libraw1394 original archive.
ARM42827330717/watch76931 completed packaging and actual native playback checks
and is uploading its artifacts. Both retained the normal player and skipped
compilation. The x86 repair seeds verified Debian originals under content hashes;
the collector still independently requires current authenticated APT identity,
hashes, sizes and descriptor closure. No historical cache binding is imported.
Windows normal108/14a1428b669c7fa57c65305c5b17aa27/session69972 closed0:
410 configured plugins,417 split-symbol PE mappings, no OOM, group empty and
private mounts released. Player step625s/618s CPU; dependency objects retained.
The actual portable ZIP's fresh-profile VLC+ML EOF/Qt shutdown passed. NSIS
9a97cb5ebd9c905c401d16883e62863c/session17337 closed0, group empty. Its setup
and portable/source/symbol/7z archives passed independent hash/binding checks;
all6 current P5/P8.1/P8.4 placement/presentation/EOF/release cases pass.
Readiness293ef03668f5db2e068aca7750e507c2 owns both finite targets. Its original
b0771104 failed before dispatch because native report scratch required D:/Temp;
the same receipt's corrected attempt3 used exact scoped D: report/TEMP paths.

R113 source packaging exposed tar EOF preceding Git stdout EOF. With the exact
application prefix, closing at the tar marker reproduced Git141; draining10240
remaining bytes returned0. The focused producer regression now passes. Preserve
the built608 runtime cohort: the corrected packager archives that exact ancestor,
records its separate committed producer and includes that producer's actual source.
This packaging-only correction requires no new player compilation. The failed
partial source carrier was transactionally retired; corrected source assembly
completed with application608 and separate packager a683cb3c, without rebuilding.
Linuxx86's native build completed but source
collection failed when Ubuntu disconnected during cjson1.7.17-1 retrieval;
retained objects/cache and the original job evidence remain available for scoped
transport recovery. No new player crash is inferred from that download failure.
LinuxARM also completed its build/audit before Canonical's PCRE snapshot returned
HTTP504; a fresh exact endpoint probe returned503. The previous verified LinuxARM
source artifact13666219755 contains the same three checksum-pinned originals.
R113 now completes the retained partial payload directly and explicitly seeds
only those identical originals, without compiling the player or overwriting a
completed generation. Source/toolchain/native-byte checks and the separate
packaging producer bind this continuation. Normal affected Linux package/UI
qualification still follows. Do not rerun the original full build: its existing
partial package directory would correctly reject duplicate assembly.

MacARM job129825079436 passed. Both9-view native contact sheets were inspected;
the retrieved ZIP/DMG/symbol/source assets passed hashes and complete3570-member
source,41-member MPV closure, architecture and license audits. Spent outer ZIP
2506101201 bytes was retired by cleanup6ff78f1532109983e393766273bfdf1e.
Intel129825079423 passed all4 ordinary ZIP/DMG VLC/MPV EOF/exit checks, strict
signatures and4208-member bundle identity. Both current9-view native contact
sheets were inspected unobscured. Artifact13768558551 passed full retrieval,
3572-member corresponding-source,37-member MPV closure,535-member architecture
and3288-member legal audits. Spent2561508278-byte outer ZIP was retired through
cleanup2d8cb881404f21358e7c997b15cb4efe; assets and receipts remain.

Installer guest f82f3f759521df07024fb87ac32e5fc3 reached VLC EOF in headless System
context but did not reach Qt exit. Original request c9f050fdab35506ec6642d683513b926
and session28410 remain preserved. Supported Stop97323 is unsettled: original
worker337472 is absent, while its exact wsb exec334184 and guest viewer303424
remain. No direct process kill, raw wsb or host fallback is permitted. The
installed gate recovery boundary needs diagnosis/repair before a new guest;
prepared logged-in playback separates actual pictures from headless installer
lifecycle. This is not an established production VLC shutdown cause. Exact
private support packet is in installed-source-review/sandbox-stop-608-support.md.
The user explicitly authorized sending that report. Skill Creator owns the
Coordinator repair. Its guarded continuation settled only the accepted Stop:
the exact worker, exec and viewer are absent; original sessions28410/97323 have
closed. Native/workflow130 and tree_exit_verified=true preserve cancellation;
the original application request remains OUTCOME_UNKNOWN, with no replay.
Coordinator0.27.2 has passed protected installation/readiness and is finishing
qualification. Wait for its owner's release before starting a new guest.

Direct user steering now requires actual upstream integration/delivery within
M15 and rejects the historical unreproduced Intel incident as a blanket hold on
all platforms or Mac. No release-scope question remains pending. Preserve the
incident without a repair claim and run the ordinary affected package/UI checks
on the final integrated source. Pinned upstream master72d7d1e526b10bd3543641ebddd814180a6ccd12
adds17 commits to978212a4: parser format correctness, GBM failure ownership,
macOS native-library repairs, Qt page ownership and dependency generation.
The cohesive merge is committed and pushed; finish the affected Linux package
qualification, current installed Windows acceptance and final source
reconciliation before M16. Both current Mac targets are qualified. Reuse native
SDK/objects and preserve all prior evidence. No competing VLC source writer is
active; the Coordinator maintainer owns only its gate repair.

Historical1346 qualification and Intel incident (not current launch clearance):
Normal source1346af0b includes upstream978212a. Coordinated run42597474062 is
closed: Apple Silicon, Linuxx86 and LinuxARM succeeded. Their normal Mac ZIP/DMG
and Linux5-format checks, real DEB/Fedora RPM/Snap installation/removal and actual
9-view VLC/MPV workflows pass. Independent corresponding-source, architecture,
MPV closure and license audits pass for all4 native targets, including Intel:
source members3570/1085/1098/3572 and runtime closure members41/188/187/37.

Windows1346 portable/7z/source/symbol maps, fresh VLC+ML EOF and all6 DV
placement/presentation cases pass. NSIS ticket351 closed0/group empty/mounts
released. Guest50 terminated externally; its partial result remains failed.
Recovery guest51/773273fa verified installer lifecycle,1646-member payload,
both native EOF/shutdown checks, actual VLC/MPV pictures and uninstall. Original
session30474 closed0; guest/viewer processes exited. No host installation.
Routine guest connection/capture must use the owned Sandbox gate without asking
the user to open review windows. Its current empty status output is not admission;
the existing Coordinator maintainer's pending correction retains ownership.

Intel original normal ZIP VLC failed SIGILL(-4) after EOF/input teardown, before
Qt exit. Preserve original artifact13667725080 and failed logs. LLDB reproduction
and42603941318's4 traced launches exit0; they neither capture nor clear the fault.
42607281506 stopped at the default core-path preflight before player launch.
Private-core42608676926 and12-profile census42609672435 exit0 without a fault;
the latter streams output/creates a child session, unlike the original check.
File-backed42611631808 also closed0: all4 normal ZIP/DMG VLC/MPV EOF/exit checks
pass,4208 bundle members identical and signatures verified. Compilation skipped;
private core destination restored on the disposable hosted runner. No user-host
settings changes. These passing results establish no cause or repair.
Original Intel9-view pictures render but are obscured by the prior Apple crash
dialog; they are not unobscured native UI acceptance.

At the1346 checkpoint, remaining work was the upstream merge, affected normal
packages, unobscured Intel UI evidence and final source reconciliation. The
historical Intel fault remains an unresolved incident, not a blanket release
hold under the10 November user clarification. That checkpoint had no build,
guest or diagnostic left running. Verified assets and
recovery evidence are retained; the spent Intel2,561,232,158-byte transport ZIP
was transactionally removed after independent extraction/source/runtime audits.
M16 and publication follow the integrated affected acceptance, without another
release-scope decision.

Prior diagnostic progression (historical; current next actions above):
Linux004 closed1 in6m47s: exact native read is mapped at813,1067 on1920x1080,
not the requested/restored660,330 Qt position; its lower407 rows are off-screen.
GetImage73 returns BadMatch8, then later660,330 gives190644 chromatic pixels.
The capture raced the window manager, not empty source images. Integrate an
event-driven native-placement gate in the diagnostic bridge, followed by the
existing frame/render-thread/server fences and unchanged real-picture assertion.
No timed delay, action replay, pixel-wait or production renderer modification.
Together with the proven numeric-locale correction, complete source readiness
then run one normal retained four-architecture acceptance. Windows final9ab
installed picture/EOF/uninstall and exact guest disposal now pass; session73951
closed0, gate idle, sandbox_exit_verifiedtrue. Reconcile final source binding
without repeating unchanged Windows workflows unnecessarily.
Mac normal789 startup cause is now established: both original logs contain
"Non-C locale detected" and pinned MPV mp_create returns null for that condition.
Apply the documented post-QApplication LC_NUMERIC=C initialization on MPV-enabled
Unix, before playback controller creation; no repeated locale changes at engine
switch. Other categories and QLocale UI localization remain intact. Normal
package/runtime acceptance must use the new production source; test-only reuse
cannot qualify this correction. The original ARM launch observer remains owned
and must reach inspected completion/cancellation with its exact process sample.
Linux diagnostic42592898343/source2ba0 closed1 in9m37s with strict normal789
reuse; compilation/packages were skipped. Artifact13662777484 preserves the
failure. At that boundary the cached video has196175 chromatic pixels and the
interface1556, but output GetImage returns BadMatch8; later output has190643.
Thus valid source images and server completion do not prove native presentation.
Observe map state/root coordinates and the exact GetImage error on the same
renderer connection, queued immediately before that output read. The later GUI
map_state2 is not simultaneous evidence. No production change or relaxed check.
Both Mac normal packages completed and both stopped progressing at the MPV ZIP
launch. Requested normal cancellation of original42585461970 to recover its
redirected logs and preserve packages/caches; supervise original75616 through
actual completion before selecting the prepared exact-package launch observer.
The connected Windows guest passed both installed-engine EOF/clean shutdown and
actual full-size video pictures. Final owned uninstall is running in73951;
guest disposal and receipt inspection remain required. No host installation.

Prior diagnostic progression (retained evidence, superseded next actions):
Matrix42585461970/source789: both Linux architectures built their packages and
saved compiler caches, then failed the original immediate VLC restored-picture
assertion. Linuxx86 artifact13660625498 is2112978083B; ARM artifact13660190912
is2043659077B. ARM's failed render state is visible, embedded,600x420 with
drawing picture10485763 and completed request120; the successful clock followup
has the same identities/extents and request145. Server completion passes in both
observations. Next inspect the existing cached interface/video pixmap identities,
geometry and pixel counts under the picture lock, without creating a new source
picture, requesting a redraw or changing production code. Read the output pixels
first so additional source-image roundtrips cannot turn a later screenshot into
evidence for that original boundary. Verify normal bytes
outside all three diagnostic headers before reusing the exact789 normal package.
MacARM generated ZIP/DMG/source and passed normal VLC EOF; its normal MPV process
has not returned. Its stderr remains redirected until exit, preventing live stack
diagnosis. Prepare the existing startup_trace/trace_engine route for one normal
Mac ZIP observation: stream its durable log and sample the exact unreaped child
after a diagnostic cadence; never kill it on a timer or count this as acceptance.
Reuse its exact normal package and retain explicit cancellation/group supervision.
Intel Mac is still compiling Qt. Original watch75616 and owned
guest73951 remain active; Windows installed-picture/EOF/uninstall awaits a logged-in
owned guest. Normal builds stay serialized. Both Linux jobs have now exited and
saved immutable caches; a single-target UI-only diagnostic may independently
reuse that exact normal generation on another hosted runner while Mac continues.
Required reuse forbids normal compilation/package generation; the existing
cache-retirement guard preserves predecessors while another run exists.
No duplicate normal matrix, cold build, release or second ACTIVE stage.
Server-fence921 run42583173295 closed1/watch67467 exit1 in6m55s; exact9ab
normal package was reused and normal compilation/packaging skipped. The new
server-completion assertion passes, but restored-picture still has0 chromatic
pixels. Thus a missing server wait does not explain the failure. Preserve that
evidence (artifact13658224492,898955128B) and observe existing render task state
at the same read-only fence: visibility, completed request counter, drawing
picture, client/embedding presence and extents. No further renderer mutation.
The known CI source-transport repair is now integrated. Qualify it normally on
the four retained architecture cohorts; source-packaging changes cannot use
the UI-only package-reuse route. Existing SDK/configuration/object reuse stays
required. The added render-state getters remain diagnostic-only and normal
header bytes are verified identical to9ab. Native picture acceptance stays open.

Matrix42579644174 closed1; original watch69046 exited1. MacARM and LinuxARM
compiled their players but source packaging failed on GitHub release HTTP504
(libass0.17.5/libfuse3.15.0); both saved compiler caches. GitHub release-client
retrieval of both exact assets succeeds, and libass published checksum matches.
Apply the narrow CI source-transport correction with unchanged pinned checksums
and existing token used only for release reads, then resume those retained cohorts. Linux diagnostic921
run42583173295/watch67467 is running with exact normal9ab reuse required;
observe it before selecting any further renderer correction.

Matrix42579644174 Linuxx86 still fails the original immediate restored-picture:
mapped/exposed windows,0 chromatic pixels; separately labelled clock followup
190644 with inspected correct picture. The Expose correction did not resolve
this boundary. Before another production change, strengthen the diagnostic
fence with a read-only reply on the renderer's exact XCB connection: Qt's thread
FIFO and xcb_flush do not prove server completion before QScreen's separate
connection captures. This is not a redraw, retry or relaxed picture assertion.
The connection accessor is compiled only under VLC_PLAYER_DIAGNOSTICS; reuse
compares all bytes outside that guard in both affected headers. Reuse the exact
9ab normal runtime; the next test-only run must skip normal compilation/packages.
Intel's dependency retrieval failed HTTP504; both pinned URLs now answer200 and
its compiled cache was saved. Parent matrix ARM Linux/mac jobs remain running;
do not duplicate them. Windows9ab packages/installer and portable native+DV pass;
final installed-picture qualification awaits connection of owned guest49.

The complete candidate now includes7f787a0a's X11 Expose dispatch correction.
Run one coordinated normal four-architecture hosted acceptance matrix from this
identified revision, rather than a separate Linux qualification followed by a
duplicate Linux matrix run. Cocoa and Linux each retain their own SDK/objects;
the X11-only change does not affect Cocoa or Windows. Normal packages, installed
workflows, actual composed pictures and clean lifecycle remain required on every
architecture; this execution-order consolidation waives no criterion. The new
correction is source-ready, not verified. Keep M15 ACTIVE throughout any repair,
with final Windows common-revision binding and M16 delivery still pending.

Current9c365815 Linux42575096469 closed1: normal packages/install/EOF passed,
but the strengthened native check correctly rejects VLC's immediate restored
blank picture. MPV's integrated workflow passed. A render-thread FIFO fence and
final flush did not resolve VLC restoration; do not stack another production
hypothesis. On the unchanged normal runtime, retain the failed capture and a
separately labelled observation after an actual playback-clock transition, plus
read-only owned-X11 mapping/geometry. The original immediate capture still fails
acceptance. This test-only continuation must reuse9c normal packages and skip
normal compilation/packaging. Windows9c run105 closed0/group-empty/mounts released;
417 split-symbol mappings, actual packaged VLC+library EOF/shutdown and normal
MPV P5/P8.1/P8.4 presentation/EOF/release pass. Installer qualification remains.
All-architecture final qualification and publication remain pending.
Root-cause source evidence: DummyRenderWindow::event consumes Expose and returns
before QWindow dispatches the X11 subclass's exposeEvent; the actual9c journal
records Expose on the restored root but the intended client-pixmap reset cannot
run. Replace that dead override with X11 event observation, then delegate to the
base to preserve its existing backing-store behavior. This narrow production
correction does not affect Windows/Cocoa. It is source-ready, not accepted;
observe the original running diagnostic first, then qualify the complete normal
Linux result with the existing immediate actual-picture check and full workflow.
Diagnostic2ed39a9a run42578230745 closed1 in6m50s: exact9c normal package reused,
normal build/package skipped, all managers/audio/cache closed. The failed VLC
restore has0 chromatic pixels; after the real playback clock advances it has
190730 and the inspected full video/UI/subtitle picture is correct. Native
main/video/UI windows are all map_state2 at both observations. This is a delayed
restore/capture boundary, not permanently lost video. Keep the initial failure;
the separate followup is not acceptance. Artifact13656406939 is898816160B,
SHA25651f67da75a45791d8878dcbfe1b8b278aefe3610722715c587bdf5c8fa1d7324.
Current retained Linux cache10220138403 is1969783719B. Selected response/picture/
followup members have CRC/SHA checks; no whole-artifact download claim.

Normal d1313137 run42571358014 closed0 (watch43942 exit0,24m53s).
All five formats, both-engine EOF/exit, installed DEB/Fedora-RPM/strict-Snap,
native integrated workflows, worker-join regression, profile preservation and
cache/source closure pass. Actual inspected MPV main/subtitle/floating/expanded/
restored and VLC main/floating/expanded pictures are correct. The root journal
now keeps XID800049 through MPV floating creation/show; original missing-drawable
errors are absent. VLC's immediate restored capture is uniform gray and its
native root capture black, while Quick content is ready. Do not count restored
VLC picture acceptance as passed from the green workflow alone.
RenderTask flushes before drawing but leaves its final composite/clear buffered
when returning to its socket-notifier event loop; XCB polling does not flush it.
Deliver the finished frame at render end. The diagnostic capture also waits for
Quick rather than the separate X11 renderer: fence its FIFO render event queue
before taking native pixels, without a sleep or forcing another redraw. Reject
blank/gray captures of the colored fixture using measured chromatic pixels;
manual inspection of all actual pictures remains required. These complete
bounded production/capture changes are source ready for one retained normal
Linux qualification, not verified yet. No final architecture matrix/release.
The logs also retain library/ImageExt binding warnings at quit, after live
workflow completion; distinguish those from the former in-workflow failures.
Artifact13653544324 is2121270707B, SHA256
df55ff338f5477cc33dc4ee1df1a1e20417fd1e4c10727f9d4504212408001ec.
Selected members have CRC/SHA checks; no whole-artifact download claim. Current
cache10218534036 retains1969809053B. Browser59529 closed0: close15 acknowledged,
separate end16 released/native0. All current native/retrieval sessions exited.

Window-lifecycle observation42570074351/bf2b9391 closed1 (watch39510 exit1).
It reused the exact57 normal runtime without normal compilation/packages.
The floating root changes XID800049 to80004d during first show, without Qt
platform-surface notifications; cached compositor/redirected child IDs become
invalid. Qt6.4.2 QXcbWindow::setWindowFlags marks stays-on-top changes for
native recreation in show(). Configure floating flags before the compositor
constructor's first winId(), preserving other callers' default flags and Cocoa.
The complete bounded correction is source ready for validation: constructor
initialFlags, floating caller and platform guards are integrated; existing
native main/floating/expanded/restored actual-picture flow plus lifecycle
journal must prove stable XID and clean both-engine transfer/exit. No new unit
surrogate replaces that workflow. Run the retained normal Linux continuation
with unchanged one-worker/toolchain/package graph; a production delta requires
normal packaging. Final shared-source matrix still follows only after this passes.
Diagnostic artifact13652299385 is888903605B, SHA256
e9ad914ea78a5bd5150e9b6a7ba7ff5de796f1472557cb89382fcb5dd6ac69b9.
Managers/audio exited; cache10217627668 retains1969670232B and supersedes57's
cohort. Original selected journal/stderr/exit evidence is retained separately.

Normal57c3d56e run42566914724 closed1 (original watch48229 exit1): all five
Linux formats built, both engines reached EOF/exit0 in each extracted format,
and real dpkg/Fedora-RPM/strict-Snap installations passed both engines and
removed their owned installations. The worker-held ThreadRunner regression
passes both thread configurations. Source retention compaction, replacement
cache save and exact superseded-cohort retirement passed. Artifact13652880994
is2102840034B, SHA256d056f0a17581cd82d6912d2e587cbd3a0c4be539534443f4059d6a88fbdd847d.
Current cache10217273827 retains1969779381B. Required full UI qualification still
fails at miniplayer entry: missing X11 drawable/makeCurrent errors precede QML
library/image lifecycle warnings; the instrumented player exits0, not SIGSEGV.
Do not claim floating recovery from that result. Observe native window platform
create/destroy and parent identities through the existing diagnostic-only header
on the identical normal runtime, without recompiling/repackaging production.
The preceding read-only browser77078 closed0 (close26 ack, end27 release/native0).

The read-only unwinder42565557922/8833ff67 closed1 (original watch28033 exit1).
Actual full stack identifies MPV timer_pool_start/pass_upload_image calling
Mesa BeginQuery -> lp_setup_begin_query -> set_scene_state -> queued rasterization.
The fault is in previously queued rectangles at the first post-transfer frame.
Original fault stacks/registers remain intact; managers/audio exited and normal
objects were restored. Artifact13651596996 is888972312B, SHA256527445086ea2cc3f3e6a88505a8cc925aac1b9bbafc73ee2baf366955d264e14.
Its compaction failed because the preceding unsuccessful guard run overwrote
the valid source-retention proof with an incomplete-generation receipt, not
because a published source archive was shown corrupt. Cache saving/retirement
still ran. The source correction preserves old proof on no-op and records that
attempt separately; a focused regression passes both no-op paths. A complete
normal generation will establish fresh complete-source retention provenance.

Current cohesive source candidate: GUI-synchronous X11 provider transfer hooks
finish pending MPV GL work before old drawable redirection/reparenting, suppress
draws during transfer and resume after placement. Windows/Cocoa do not invoke
these hooks. The prepared library shutdown joins running history work, with an
existing Qt runner regression before install. Linux private reference profiles
select the actual dark setting. Source/syntax/ownership review is complete;
none of these production repairs has native acceptance yet. Freeze this complete
candidate for one retained normal Linux continuation, with normal one-worker
Mesa settings, the full two-engine/picture/EOF/installed-package workflows and
fresh source/cache closure. Repair any actual failure in this same stage before
the final shared-revision architecture matrix. No second ACTIVE stage or release.

The new GDB-only unwinder must be named in the existing test-only runtime-reuse
allowlist. Its omission is reproduced by the focused reuse regression before
correction; the corrected case passes while rejecting all production/configuration
changes. The already dispatched9b276ba4 run42565271784 remains owned by watch45709;
inspect its actual guard/cleanup result before continuing from this corrected
source. Required reuse prevents it from silently starting a normal rebuild.

Caller-stack42564599618/c6d660e4 closed1 (original watch6130 exit1), with normal
build/package generation skipped and owned managers/audio/cache retirement passed.
Artifact13651415631 is888974488B, SHA256386b6d3da06073a43e2158f070d4a47da45a1037990f779d9e5c9254d5061465.
GDB core targets reject register writes; the labelled reconstruction produced
three "without a process" errors, so it did not recover a stack or repair the
player. Replace that diagnostic with GDB's supported read-only Python unwinder
for the exact observed x86 PC/RBP boundary. Preserve original automatic stacks
and core bytes; do not infer success from the debugger's exit0 alone.

CPU-frame42563654151/a288d7da closed1 (original watch22431 exit1), with normal
build/package generation skipped and owned display/audio/cache retirement passed.
Artifact13650382491 is888975255B, SHA256da2ca8aa637af74eb1ef509e9ac1a4e1a644e75d613135bdd92a039a5d12bf4c.
The actual saved caller is libgallium base plus866a39. Exact Ubuntu25.2.8-0ubuntu0.24.04.4
ELF build ID198701d4b61dc1afd1949464114e27c1e90498a2 and matching debuginfod
symbols resolve lp_rast_shade_quads_mask_sample, lp_rast.c:473. GDB frame view
prints that caller but bt still starts at the physical JIT frame. Capture a
separately labelled stack from the saved call boundary in GDB's postmortem
register view, preserving the original registers/stacks and unmodified core file.
The native rendering owner above rasterization is still required; do not infer
a driver defect or change the renderer from this single caller alone.

Caller observation42562949898/d4d97b1f closed1 (original watch2191 exit1).
Normal build and packaging remained skipped; owned managers/audio exited and
the original normal objects/cache were retained. Artifact13650412546 is888971785B,
SHA25634756eafa852adba63507364c040d92fb7ef1fd3b5fe2426759e990378920e54.
The observed GDB virtual $fp differs from CPU rbp by392 bytes, so the explicit
caller view read a zero return address from a synthetic frame. Preserve the actual
rbp register before frame selection and inspect that saved frame instead. This
corrects diagnostic evidence only; neither floating-entry nor shutdown recovery
is yet verified. Continue the same retained UI-only investigation without normal
recompilation; final Windows, both Mac architectures and Linux qualifications
remain required before M16 publication.

Synchronous Mesa control42562145851/0e2ca02d closed1 (watch41460 exit1).
Actual renderer-control.json proves zero workers with unchanged normal runtime.
Floating entry still faults, now on the GUI thread: a generated blend routine
loads from rcx plus an invalid signed stride, with SIGSEGV ACCERR at7f9e8a0b5200.
Thus background-worker concurrency does not explain the defect. Its epilogue
uses rbp, but absent JIT unwind metadata hides the native caller. Record saved
frame bytes and a separately labelled GDB caller view before modifying rendering.
Artifact13649224329 is888974321B, SHA2563eaf038f17b8ac9c15293753c0909c4895ae750bdf76ee129dc90a7ea9fcc936.
Owned managers/audio exited; normal objects restored; replacement cache and
retirement passed. No normal compilation, product repair or acceptance is claimed.

UI-only42560992544/c2f69e8a closed1 (original watch72731 exit1). No normal
compilation or packaging ran. Floating entry reproduced the invalid generated
code load (`vmovdqa (%rcx),%xmm9`, rcx7f585fbfe800) while the GUI thread was
uploading MPV video through Mesa. Private fault registers/stacks were recovered;
raw cores stayed private and managers/audio exited. This remains unexplained
memory access, not a verified application repair. The next bounded diagnostic
uses Mesa's supported zero-worker synchronous mode on the identical runtime to
separate worker concurrency from the native transition. It is explicitly UI-only
and cannot qualify packages or alter the normal one-worker acceptance setting.
Artifact13649596685 is888974178B, SHA2560a176dcf5f77ec78ef7f0ef337c67a9f312064d025ec070519dcf63887e78105.
The replacement cache10215072995 (1969746708B) is verified remotely; preceding
same-cohort replacement was retired after save. All final delivery gaps below remain.

UI-only42559436411/a73ca91c closed1 (original watch8107 exit1). Verified normal
runtime reuse skipped normal compilation and package generation. Actual MPV
main/subtitle pictures progressed; floating entry faulted SIGSEGV. GDB exited0
and preserved stacks; private raw cores were not uploaded. The faulting thread
is in unnamed generated code, while the GUI thread is in Mesa Gallium through
MPV gl_timer_start/render. This does not establish a native surface-lifetime
cause: Qt6.4.2 XCB setParent reparents the existing XID without destroying it.
Collect fault registers/instructions/mappings to identify the invalid access
before selecting a renderer correction. No speculative renderer patch is made.
Owned managers/audio exited and the observation browser was released.
Artifact13648811970 is888949243B, SHA256bae62fc97d3a1e9f367e1148ab52658a985f260a5e637f9d19b863d952a25427.
Actual cache replacement10214615909 was verified remotely (1969743287B);
eight superseded same-cohort IDs were retired, leaving that current cohort.
This closes hosted retention execution, not player qualification. The shutdown
join and dark Linux reference configuration remain source-only pending native
verification. Windows final MPV/DV/installer/common-source and both Mac final
common-source qualifications remain required; no release has been published.

Preceding diagnostic history:
UI diagnostic42558981914/06949b69 was scoped-cancelled (watch29272 exit1)
after its reuse guard incorrectly classified the cache-management job permission
as a compiler input and started normal installation/packaging. No UI acceptance
occurred. Artifact13648359094 retains incomplete-build evidence; no new cache
was saved, and remote retirement correctly refused to remove predecessors.
The workflow comparison now excludes job API permissions, preserving every
actual compiler/setup input. Explicit UI-only requests require verified reuse
and fail before normal compilation if unavailable. Focused regression first
reproduced the false binding mismatch, then passed the correction; required
reuse rejection and production/configuration rejection are also exercised.
The next UI fault observation used the original e2 normal payload. The
separate source-only medialibrary join correction remains unverified and is
excluded from that diagnostic revision until the floating crash is understood.

Normal Linux42554480926/e2d83e02 closed1; original watch71579 exit1.
The HTTPS source closure and all five package formats assembled successfully.
TAR/AppImage both-engine checks progressed; DEB MPV then segfaulted after
natural EOF, MPV release and Qt completion while removing medialibrary.
GDB was absent, so the collector masked that original failure. Independently,
the instrumented MPV reached actual main/subtitle pictures, then segfaulted
entering the floating player. Main composed picture909209e7 is inspected and
shows the full test pattern; no floating or complete workflow pass is claimed.
Managers/audio exited and normal diagnostic objects were restored. Artifact
13648345770 is2102551086B, SHA2568c4b796949873b17e350e2f49df0c25af60dd457997115bcbd1a96b4434e5b3d.
Compiler-free package continuation42558309172 closed1 (original watch85471
exit1). It independently recovered and hash-verified that exact artifact without
a compiler. MPV reproduced the shutdown fault in the extracted Snap payload.
Artifact13648014534 is116905B, SHA2564442dad53b74cd9eba0a8a914e91645c4dc52d0487ab24ffb321ab3fcd9f3800.
Its inspected stack shows sqlite3_finalize/FlushStatementCache/Connection
destruction on the main thread while a Qt worker throws DatabaseCorrupt from
UPDATE Media last_position. Managers/audio exited. The ThreadRunner destroy
path cancels queued tasks but returns while running library work continues;
trace and repair that owner lifetime before claiming shutdown recovery.
The cohesive observer correction records the original failure before GDB,
retains a debugger launch error, and captures private UI faults through the
existing native client as well. CI installs GDB only after normal assembly,
outside its compiler/cache binding. Focused regression reproduces the lost
fault record and passes the correction, including credential exclusion. This
test-only source is ready for the retained UI diagnostic continuation; actual
floating-entry stacks, both root-cause repairs and final common-source acceptance remain.

Windows e33d3fc5 run104 completed through owned gate342, group empty and mounts
released; actual compilation67.3s,409 plugin reuse and417 stripped PE/symbol
mappings pass. Current ZIP147147218B,7z82865698B, matching symbols351152780B and
complete source884148378B are assembled. Independently extracted ZIP's native
VLC check passes actual picture, fresh medialibrary, natural EOF, input release,
Qt completion and exit0 on an inactive owned desktop. Final MPV/DV presentation,
installer and common-revision delivery qualification remain outstanding.

Preceding R111 retention inventory: GitHub listed ten snapshots of the same
Linux cohort and no Intel/ARM Mac cache. The latest Linux9ce snapshot is
10212805824/2057376187B; the normal e2 continuation restored it. Earlier Mac
compaction remains verified historical evidence, but its subsequent warm reuse
cannot be claimed because the remote snapshots are gone. The existing compactor
now retires older same-target/toolchain/configuration snapshots only after the
saved replacement is remotely present, with matching branch/cache version and
no other queued/running native workflow. Other cohorts, refs, versions and newer
cache records survive. Exact ID deletion and remote absence are verified through
the documented GitHub cache API; no storage/billing limit is changed. Focused
regression exercises cohort selection, missing/ambiguous replacement rejection,
supported list/ID-delete calls and busy-owner preservation. Hosted retirement
passed in42559436411 above; the final architecture matrix remains outstanding.

Continuation42554226977 atf6284c38 closed1; original watch10660 exit1.
Runner setup's hardcoded HTTP Ubuntu source index timed out on91.189.90.12:80
(IPv6 also unreachable), leaving no deb-src indexes. No cache restoration,
compilation or runtime checks occurred; the previous retained cohort is intact.
Use HTTPS for that exact archive/ports source index, with unchanged suites,
signing key and package graph. Its HTTPS InRelease returns200 in the host probe.
The cohesive source-index/download context correction is source ready for the
retained normal Linux continuation; actual hosted setup/assembly and complete
renderer/picture/lifecycle qualification remain outstanding.

Normal42552305798 at9ce189dd closed1; original watch7320 exit1 observed.
Compilation passed and the HTTPS collector verified/cached ordinary sources
through libopenmpt-modplug, including the previously failing cjson closure.
The next source connection failed with Network is unreachable before player
acceptance. Artifact13646496531 is247660805B, SHA256c0f5e6f319367467a0f361f0737ddd6134d54ae4132e60820fd97dc6fa151b10.
The original compiler objects and549133863B of source inputs were retained;
cache saving and job cleanup passed. The transport exception omitted its URL,
so retain exact source ID/URL at the existing fetch boundary and propagate the
original failure, without retry, timeout, publisher/version substitution or
runtime changes. Source ready for the retained normal continuation: the complete
renderer correction and package/source wiring remain integrated; only source
transport context changes. Require actual package assembly, both-engine picture
and lifecycle evidence before final common-revision qualification/publication.

Normal42550258850 at80a67f13 closed1 (original watch91098 exit1). Compilation
passed; source collection failed when archive.ubuntu.com:80 stopped responding
for cjson1.7.17-1 DSC/original/patch. No actual player acceptance was reached.
Artifact13646040836 is247660808B, SHA2564fde8775bf2ca62743fdfbedd3f09fe046fd23d0913607a2b1e40423e6f44c7f.
Original compiler objects and incomplete package generation were retained in
cache ending42550258850 (1300453680B); no SDK reset or failed-player claim.
Resolve APT's exact source URIs without downloading, upgrade the same public
publisher/path to HTTPS, then fetch through the existing checksum-bound source
helper into the retained cache. Verify the APT/DSC closure before staging and
do not retry failing HTTP or substitute another source version.
The collector now resolves the complete missing source set in two APT metadata
queries, instead of reparsing indexes separately for every source package (the
failed cjson query spent32s before downloading). Downloads use APT-selected
HTTPS URIs through the existing hash-verified fetch helper. The matching cjson
HTTPS DSC endpoint returns200 in a read-only host check; hosted transport and
complete assembly still require execution. Focused cache/transport regression
passes cold acquisition, no-query warm reuse, HTTPS selection, original filenames,
hash/closure rejection and unrelated entries in the metadata batch. This coherent
pipeline patch is source ready for one retained normal Linux continuation; its
production renderer is unchanged from successfully compiled80a67f13.

During80a67f13/42550258850, compilation succeeded before source packaging;
original watch91098 is now closed1 and actual picture/lifecycle checks remain.
Live packaging evidence shows repeated apt-get source downloads into each
generation's .desktop-sources tree. Ordinary Debian originals bypass the retained
corresponding-source-inputs cache used by archived pins. Correct that current
R111 pipeline gap with package/version and APT/DSC SHA256-bound cache reuse,
including corruption/incomplete-closure regressions. The original renderer
compilation remains applicable to its unchanged production source; this
collector repair needs its own real source/package assembly evidence before
the final common-revision matrix. No stage advancement or publication yet.
The integrated collector now stages exact original DSC/archive/patch members
from corresponding-source-inputs/debian/<package>/<encoded-version>. First
acquisition is bound to the signed APT source index's complete SHA256 list;
subsequent reuse checks the retained package/version, every byte/size/hash and
the DSC identity/closure before copying. The binding is atomically committed
only after verification. Focused fixtures pass fresh acquisition, no-download
reuse, epoch paths, archived-source compatibility, changed/missing originals,
wrong identities and a source index missing a declared patch. This source is
ready for real packaging validation alongside the unchanged renderer; no new
normal build is dispatched while42550258850 is still completing.
Control42548876491 at5e2f9f99 closed0; original watch88037 exit0 observed.
The X11 control's actual native and display-rectangle pictures both show the
full test pattern (5f4f525d83fd45db829ce947f1e0f2d4, SHA256da496e604b424f9132c22d7e69a7511fa1b76e8b5e30e0c0d715acfd412d1d95).
The control exits cleanly; private audio/managers exited and normal objects were
restored. Artifact13644249506 is905926161B, SHA2569b4af86027afc7162c1c1e20572088352d7d7dece36d7678ed297e2569d40245.
This isolates the selected native-child composition path, rather than decoding.
Reuse the existing X11 RenderWindow/RenderTask for the platform compositor's
main and floating outputs. Redirect each Quick/video surface explicitly, retain
one event connection per output and transfer video ownership only after the
old render thread releases it and its redirection is acknowledged. Keep opaque
RGB video and transparent UI, and remove the unsuccessful MPV alpha-format
hypothesis and temporary comparison launch. The common Cocoa/Windows paths
retain their native ownership. Source integration is being reconciled; the
affected normal Linux build, actual main/floating/restored pictures, handover,
settings/library preservation and clean exit remain unverified acceptance.
Source readiness for this affected M15 correction: platform main/floating roots
bind the existing X11 render task, RGB video and ARGB Quick clients; each root
owns its connection, each transfer drains old render/damage references and waits
for the X server to release redirection, and unload joins threads before UI or
connection destruction. The original X11 offscreen route remains supported.
Windows/Cocoa platform guards retain their native roots and GL format. The
temporary comparison is removed from the verifier; its complete two-engine
workflow remains. Diff/ownership review passes. Run one normal Linux x86_64
incremental hosted continuation from the commit containing this record, reusing
the retained compiler/dependency cohort, then inspect actual composed main,
floating, expanded and restored pictures plus normal package/installed lifecycle
results. Native compilation and these affected runtime checks are not yet run
for this patch; final cross-platform/source qualification remains required.

X11 diagnostic control42547501609 ate163596c reached its first picture but
the verifier closed the offscreen Quick scene, not its native X11 output.
Its original watch73154 closed1 after scoped cancellation; evidence artifact
13644352051 is905579430B, SHA256b30be38a4f1c0e654a9417cbef44c712ec244894e82e6de2a81eca1d2ebafdd9.
Evidence preservation, compiler continuation retention and job cleanup passed.
This is a diagnostic window-identity defect, not evidence of a player shutdown
deadlock. Resolve render-controlled scenes through QQuickRenderControl's
renderWindowFor before following native parents. This test-only correction is
source ready for the existing UI-only continuation; normal runtime and package
hashes remain unchanged. Require actual native picture and clean control exit
before using the comparison to select the production composition correction.

Normal42543991006 atddda550e closed0; original watch85238 exit0 observed.
All normal Linux formats, real DEB/RPM/strict-Snap both-engine workflows and
the complete instrumented workflows pass; owned managers/audio exited. Artifact
13643053387 is2119491376B, SHA256df43263c35f4ff7a600e31e41ced06f8e8fdb327da0d1777a1e926c456648459.
Actual fresh media-library initialization and its intended storage path pass.
Actual composed pictures remain blank in both engines: the MPV child is now
depth32 with opaque, correct color samples, but the composed root still loses
the picture. The alpha-format hypothesis did not resolve the defect. This
Linux route selects CompositorPlatform, which stacks a transparent Quick child
above native video; upstream's separate X11 compositor instead redirects and
blends video and UI explicitly. Add one first-picture X11 control after the
unchanged complete workflows in the UI-only diagnostic continuation. No new
normal build/package pass is needed for this verifier-only change, and no
picture or shutdown-crash repair is claimed. Retain the current normal cache,
source packages and original failure evidence; final common-revision matrix
and publication remain pending. Spent path fixtures were cleaned through
3c7dbc4382239ed2175f916d33e15ec9:30 members/8831300B, no errors/exclusions.

The Windows regression fixture originally wrote its extracted UTF-8 copyright
line using the host locale. That changed the whole-file checksum despite the
path functions passing. Make all fixture text I/O explicitly UTF-8: the exact
patched source SHA256 is0d4c54031b80faa6824d118a7809e05b6b8faf5efe3192824d345c76374713e0.
The actual C++ regression and GNU patch application pass with that identity.
42543773574 is cancelled during dependency setup, before compilation, because
its earlier expected checksum is known wrong; observe its original watch28163
and native cleanup before dispatching the corrected continuation. Preserve the
normal runtime/objects; this is a fixture/checksum repair, not a player failure.

Normal42543310594 at6b85bda2 closed1 before Qt compilation: git apply returned0
but skipped the dependency file because its extracted source is inside VLC's
ignored work directory. The exact patched-file hash check prevented accepting
that no-op. Use standard patch with the same dry-run and pinned before/after
hashes; do not change paths, recreate SDKs or weaken the content check. Original
watch38923 exit1 observed; the retained compiler cohort and prior normal runtime
are preserved. The actual integrated fixes remain unqualified.

Continuation42542019055 atb3e391a2 closed0 (watch55945 exit0); full native
workflows, settings persistence and original normal-object restoration passed
in both engines, with private managers/audio exited. This is UI-only evidence,
not a final normal package qualification. Captures still fail actual-picture
acceptance. The mkdir trace identifies the pinned library walking
`/home/runner/work/.../home/data/...` as `/home/data/...`, then EACCES. Its actual
C++ path functions reproduce four wrong destinations; the full-root ancestry
patch passes the same five cases, including the ordinary path. Apply this
content-bound correction to Linux's separately built0.14.1 dependency, retaining
its source archive and all build objects. Mac/Windows dependency paths are not
changed by this Linux-only build recipe. MPV's actual X11 child has depth24
under the compositor's depth32 surface; its named backing pixmap has colored
RGB pixels while the composed video's alpha is zero. Request an eight-bit
alpha channel for this X11 GL view; Cocoa and Windows rendering remain unchanged.
The integrated native picture and repaired fresh-library path still require
normal package and real UI verification. A Python observation error handler
also shadowed the imported Xlib error module after BadMatch; its alias is fixed.

Earlier cf65 observation:
UI-only42540568864 (cf65c128, normal32a9544c reused) closed1; watch89948
observed exit1. Diagnostic Qt compilation and normal-object restoration passed;
the native UI reached the open subtitle popup. Its actual track row is exposed
as ListItem34 by Qt6.4 rather than RadioButton45, so the verifier's numeric-role
filter rejected a present actionable row. Select the rendered sibling group of
the unique None choice instead, excluding the separate Add-file group and
rejecting ambiguous groups. The focused regression covers both observed roles.
The actual MPV GL samples contain all seven fixture colors after nine renders,
but both native and composed captures remain blank: picture acceptance fails.
Record the owned XIDs' ancestry, visuals and existing backing-pixmap samples
without changing redirection, plus mkdir/mkdirat-only tracing of this UI-only
continuation to identify why its fresh media-library directory is not created.
No production renderer/path fix is justified yet. Original single shutdown
SIGSEGV remains unexplained; later successful launches are not a repair claim.
All normal Linux formats and installed DEB/RPM/strict-Snap both-engine checks
passed42539593340; do not repeat them for this verifier/observation delta.
The second native compaction now passed42540568864 after the idempotency repair.

**8 November native desktop delivery: M15 — ACTIVE (R111/R112/R113).**
Current553 qualification fixes the normal Linux startup/EOF deadlock. Both Mac
architectures pass normal VLC ZIP/DMG checks and full native workflows. Their
actual VLC/MPV main, floating and restored pictures were separately inspected:
full-size color patterns and selected subtitles render correctly. Original
42525634221 is closed (Intel success; overall failure from Linux). Corrected
Linux x86 run42529791764 at32a9544c closed1 after normal compilation and
TAR/AppImage playback passed. The identical DEB MPV payload reached natural EOF,
released MPV and exited Qt, then crashed while removing the medialibrary module.
Its full UI acceptance never ran; collect the actual shutdown stack from this
exact artifact13640326180 without compilation before changing production code.
Compiler-free42538150472 closed0 and recovered that artifact's complete hash,
but its GDB-attached MPV process exited normally. That is not a repair or package
acceptance. Observe fresh untraced profiles in the owned hosted runner, stopping
at the first failure and inspecting its private core; never upload raw cores or
CI credentials. Preserve the original lifecycle result and restore the runner's
prior core destination after diagnosis.
The untraced42538733629 census closed0: twelve fresh profiles reached EOF,
released MPV and exited Qt normally; no crash was reproduced and no repair is
claimed. The next original native qualification must preserve a failed process's
private core/stack without rerunning that failed launch, and finish independent
UI observations even if package checks fail. Overall qualification stays failed
when either path fails. Test-only reuse binds the complete normal build job and
global environment, not unrelated diagnostic/retention jobs, and must restore
the compact cache's exact runtime archives before the current native UI review.
Linux compaction42538798839 closed0: compiler trees preserved, logical bytes
5,537,147,563 to1,546,590,051; saved cache10208419776 is1,076,498,003 bytes.
Continuation42539593340 atcc2322ec restored that compact cache in13s and
verified/recovered the original32 runtime in19s; normal build was skipped.
All five normal formats and the real DEB/Fedora/strict-Snap checks returned0.
The independent UI preparation then exposed an obsolete precondition: it still
required an expanded package directory before using the verified recovered
application. Select that existing recovery path directly when reuse is present;
preserve the strict single-directory check for ordinary un-compacted builds.
No player/source behavior changed and no normal recompilation is needed.
That run's second compaction also rejected source/symbol copies already moved by
its first verified upload. Re-compaction must validate every retained archive,
status/source binding and the exact prior move receipt, preserve the original
complete-source artifact identity, and allow only those recorded absent copies.
Missing or modified runtime formats still fail before any move. Current focused
tests cover first/second/third compaction, original-source provenance and tamper
rejection. Native UI-only continuation reuses the separately passed normal
package checks; it does not independently qualify packages or a final release.
Both original Linux architectures fail the fuller
UI check because AccessibleCompat discards its assigned ID before Qt6.8; the
visible Subtitles button cannot be addressed. Retain the compatibility property
and change notification while preserving the newer native Accessible.id bridge.
The network dialog also uses per-corner Rectangle properties unavailable in6.4;
retain its rounded top/square bottom with the supported single radius geometry.
The first composed MPV capture is black despite a ready context. Collect its
actual GL buffer samples and owned child-window capture separately from the
top-level drawable and the exact player rectangle on the private CI display;
do not infer picture acceptance from decoded readiness.
Media-library initialization also fails to create its fresh isolated path. The
pinned0.14.1 source confirms recursive mkdir already exists, so adding another
directory creator is not justified; capture the actual ancestor state first.
Windows run103 compiled successfully in68.7s. Original327's later private check
incorrectly expected the prior QML delta; export-only328/c5fc0e29cb4e43518301380fb83cec8c
closed0 with417 PE/symbol mappings,409 plugins, empty group and released mounts.
No recompilation was used to repair that check. The old installer guest is absent,
gate idle, and its stale connection launcher is retired;0x80070002 did not indicate
a missing player. M15 stays ACTIVE, M16 NOT STARTED,1.1.12 unpublished.

Native cache retention repair (same R113 acceptance): previous Linux cache
restore was7,479,321,665 bytes; all553 caches were saved, but the current cache
inventory contains only Intel's4,846,167,616 bytes. The32 Linux run performs
bootstrap/configure and a full plugin rebuild. The account's paid cache-limit
endpoint returns402; no limit/payment setting is changed. Move uploaded
source/symbol/expanded-runtime and Linux packaging duplicates to owned runner
scratch after the artifact upload, preserving all SDK/compiler objects, mtimes,
configuration and normal ZIP/DMG/TAR/AppImage/DEB/RPM/Snap archives. Keep the
existing cache path/version so migration can reuse current objects. Focused
retention/tamper/compacted-runtime tests pass. The bounded compiler-free cache
Intel migration42537219723 closed0: logical retained bytes fell from7,468,937,760
to4,610,656,737, preserving compiler/dependency trees and ZIP/DMG hashes. Saved
cache10208101233 is2,285,653,880 bytes versus original4,846,167,616; an actual
subsequent restoration remains required.
Do not call this pipeline repair accepted until those native receipts pass.

Earlier553 implementation checkpoint:
Normal Mac ZIP/DMG checks at553 cover VLC only; instrumented MPV workflow and
actual pictures are separate evidence. Extend each recovered normal format to
its own VLC and MPV profile/finite-clip EOF check, requiring MPV's own EOF marker.
This is a verifier correction; do not claim the new normal-MPV check passed
from the existing VLC-only result. Final native qualification still owns it.

Trace42524609550 captured the same deadlock twice: the GUI waits in
QRasterPaintEngine::fillRect/QQuickIconImage while pooled SVG readers wait in
the ImageHelper plugin's blocking GUI invocation and static initializer guard.
The provider is constructed by MainUI::setup on the GUI thread; initialize its
SVG handler there before any asynchronous request is possible. This preserves
the global pool, renderer and SVG pixels. The normal package's startup/EOF and
integrated workflows remain unverified after this correction.
The trace's old cleanup waited for the inferior before GDB handled ptrace exit,
so it was cancelled after saving both stacks and is not a passing lifecycle
result. Quit/drain/reap GDB first, then observe the original pidfd and empty
debugger group. Re-run the exact old artifact diagnostically to verify that
cleanup, then qualify the cohesive correction through the normal native matrix.
No release, second ACTIVE stage or external blocker is introduced.

Earlier diagnostic checkpoint:
Compiler-free trace42524059935 recovered the exact original artifact, then its
GDB exec-interrupt acknowledged without a stopped event. bin/vlc.c blocks SIGINT
before interface startup and does not sigwait until afterward; this is a probe
limitation, not the explanation of the Qt stall. Preserve that cancelled trace.
Use a pidfd bound to GDB's actual inferior and SIGSTOP for each observation,
consume it through GDB's nopass policy, resume after the first stack and verify
inferior plus debugger-group exit after diagnosis. Production remains unchanged.

Qualification42519018892 was cancelled for normal Linux playback diagnosis,
not a compiler failure: its one-second VLC input never reached interface/input
readiness. Original cache retention and artifact upload completed. Linux21f1
artifact13634028776 is2088155843B, published SHA256
bb19f56db94124ace23ca63f83a71d965b77e5d5c1e18eb83d71ffec2addc066.
The bounded retrieved stderr stops after Qt theme-provider initialization, with
no QML error; this does not establish the root cause. The queued1ca run42521685024
was cancelled before any job started to avoid replaying that unresolved path.
Use compiler-free, whole-artifact-hash-bound recovery of this exact normal player
to collect live GDB thread observations after the observed theme-provider phase.
Its five-second diagnostic cadence resumes after the first snapshot and never
qualifies/cancels playback on expiry; completion retires only the owned debugger
group after requested stacks are saved. No production workaround is justified
before those stacks. M15 stays ACTIVE; Linux startup and final native acceptance
remain internal blockers. No external blocker or tracked deferral.

Prior qualification checkpoint:
Current recipe candidate is1ca112c0c07ee9b52978e28dc3dc29613493539d;
four-platform run42521685024 is queued behind original qualification42519018892.
The latter's Linux x86 normal packages built and actual UI acceptance is running;
Linux ARM/Intel continue. Mac ARM reproduced the raw-map failure below.
Windows qualification remains bound to21f1d8edb1d77313fe79b647929ebf6670f1d330.
Windows run102/0a9c5196148441189188fe72a2b1b22d closed0,174.46s total,
56.1s player step, unchanged configuration/409 plugins and417 verified stripped
PE/symbol mappings. Current ZIP/7z/source6466 members/symbols417 mappings pass;
fresh P5/P8.1/P8.4 normal placement/presentation/EOF/release pass. NSIS326/
9d0ac24260c542129b0784056a998cda closed0,418.55s, empty Linux group/no OOM.
Current installer SHA2561f9d11f2e99ebf286af481bbee4ca5b9f1d5985e204dde7fce53ab9ac212e94b,
84851492B, passed current21 install/upgrade/profile/extra-file/newer-registration
preservation and uninstall in the original owned guest. Both current installed
engine pictures were inspected, and separate12s natural EOF/resource/UI shutdown
checks passed. The extra long MPV capture wait was interrupted by intentional
guest disposal, not counted passing: MPV ignores VLC's stop-time option. The
exact guest is absent; original6417/protocol65533 ended, gate idle/no recovery.
Small evidence was copied/hash-verified before retiring the spent guest mapping.
Mac recovery42516523219 compiled successfully, then failed in map verification:
Darwin ld emitted a non-UTF-8 symbol byte and read_text raised UnicodeDecodeError.
A UTF-8-mode regression reproduces it. Match exact archive paths in raw map
bytes, retain their SHA256 and preserve the map as failure/qualification evidence.
No SDK reset or player behavior change is involved. UTF-8 red/green archive-link
and source/release-policy diagnostics pass. Actual current native matrix,
corrected Mac link verification and final common package revision binding remain
acceptance blockers; M16 is NOT STARTED and1.1.12 remains unpublished.

Previous qualification checkpoints (historical):
Current normal application candidate is9b0439e8a274083af4fe1d291ad897e24fdd35b3;
the final common delivery revision awaits the native recipe corrections below.
Mac ARM42515010621 fails before player compilation at the new image overlay:
git apply discovers the enclosing checkout, returns success and skips the
checkout-relative patch. A real Git regression reproduces that no-op. Isolate
patch discovery to the exact extracted source; resume the original unprepared
tree only after every file matches the pinned source archive, preserving modified
trees. Four focused source/link/release-policy checks pass; actual Mac resumption
and complete native package/player acceptance remain required. Its original
artifact13630974760 is231842690B,
SHA2565323d5fb8cb0fe6a77a4a2e2c50ac705f9a47a8cb49dfddb07a6bcad51522520.
Linux retained-package review42515871526 at verifier9327e616 compiled its Qt
diagnostics without a normal rebuild, then exposed a real Qt6.4 QML load error:
RedesignTopBar's inline MenuRow was not wrapped as a QQmlComponent. Its Loader
is terminal Error, not pending. The exact run was cancelled for evidence;
cache retention/upload completed, artifact13631634763 SHA256
3198e0b2f410f8efa2bf4123b272a0b9c87047b5c175151582f906cac4fed497.
Explicit Component wrappers now preserve menu/track/library delegate semantics;
the verifier rejects terminal Loader errors. Focused observation/slider checks
pass; actual Qt6.4 player verification remains required. Mac ARM42516523219
is running at41895bc2 with the image-overlay repair and retained dependencies.
Current Windows NSIS324/5498c57e3e9e430995c210e50effb690 closed0/436.78s,
empty group/no OOM; installer d78045efb954e947c3ac4566ebd34d9100f0df99d636e507b59a33220fb50519
passed owned guest install/upgrade/uninstall and profile/payload preservation.
Fresh installed VLC/MPV first-picture/EOF/release pass; the actual MPV picture
is captured and inspected. VLC composed capture and final guest cleanup remain.
The original guest b14112e3-ac10-4283-
91f1-2e72c8e6bc29 was reconnected after client stdin loss; no guest was duplicated.
Windows run101/gate323576d4fa418fe47a097fd8bc122d4e538 closed0/116.56s,
configuration unchanged,417 stripped PE/symbol mappings verified, no OOM,
empty Linux group and released private mounts. Actual portable ZIP extraction,
VLC playback/EOF, source6466 members, matching417 symbols and7z integrity pass.
Fresh private placement and nonactivating normal P5/P8.1/P8.4 presentation/EOF/
release pass after the user unlocked; the earlier blocked launch remains recorded.
Compiler-free Linux9b run42512453152 passes all five formats and actual DEB/
Fedora/strict Snap installation/playback/removal. Full Linux9b run42512868965
built normal packages but its diagnostic Qt module fails to compile: Qt6.4
uses handleWindowActivated; handleFocusWindowChanged starts at6.7. Repair only
that guarded instrumentation and reuse hash-verified normal Linux TAR/source,
restoring normal objects after review. No normal player rebuild is needed for
this verifier-only repair. Artifact13630458436 is2088561756B,
SHA2568bac099c8d66338e0fb0d7dc6c5b18ea6088b2688c1f4e0a3abf7d53bd1f5927.
Mac ARM native recipe recovery, Intel/Linux ARM,
Linux full UI acceptance and current installed Windows picture remain required.
M16 remains NOT STARTED;1.1.12 is not published. No tracked deferrals.
Final native matrix concurrency is four independent hosted runners, retaining
one compiler job per runner and the unchanged local WSL resource limits. The
current Mac/Linux recovery runs retain their original identities/configuration.

Earlier observations and recovery history:
Compiler-free debd6ade run42511680836 verifies all five extracted formats plus
real DEB and strict Snap installation, both engines and2166 identical payload
members. Only actual Fedora playback fails: Qt resolves all dependencies
(ldd-r exit0), but X11 reports missing authorization. The container kept Docker's
default hostname instead of the owned Xauthority local hostname. Bind that
hostname explicitly without changing server authentication, then repeat the
existing immutable artifact. Small evidence artifact13629553584 is275264B,
SHA256d8a2e39f537f118f87705bc3313b529fa9b1cff2c4d666d81e6dfa1189af3541.
Windows99 finished compilation/linking but failed because the continuation reused
the completed immutable symbol manifest. Original320/641d79f1d35a40579837f9f9f812b150
closed1 with empty group/no OOM. Read-only321/4eb928f61823410386bbb05280a9c0bf
closed0. Corrected resume100/e65a8d0a1d884cbfb0bc1245d26893cb closed0/13.68s,
empty group and private mounts released: all3345 objects retained, zero compiled,
configuration unchanged, all417 PE/symbol mappings verified. Separate current
symbols are /scratch/upstream-1.1.12-664f7f65-symbols; prior completed symbols and
the host94526362 export remain intact. No runtime export or native acceptance is
claimed by this assembly repair. Future source-only continuations start at
player with the retained-cohort guard, not configure-player.
Normal664f7f65 workflow42509190883 closed with packaging success and runtime
verification failure. Build/package step ran18:19:34–18:36:55 UTC; cache generation
was already reached18:21:55, so the whole interval is not compilation time.
TAR/AppImage/extracted DEB ran VLC and MPV to natural EOF. RPM payload hashes
match, but its checker used cpio without preserving modification times and thus
invalidated the correct shipped plugin index. Add the timestamp-preservation
option and repeat this artifact through the compiler-free path. Artifact13629128616
is2088275785B, SHA2568fe2d36968b61cc42a17ce1e1e3d484e682d2777aed0b64b36c251af734fe411.
RPM/Snap installation and full native UI acceptance remain unmet.
Windows continuation99/641d79f1d35a40579837f9f9f812b150 is supervised in its
original managed session. Including configure-player unnecessarily compared
against the older configured-source checkpoint and triggered object invalidation;
do not replay completed work. The prior exported94526362 normal runtime remains
intact. No SDK/dependency reset or stable-release mutation occurred.
Spent graphics fixtures transaction56fc56bc6d570e94c40f7c0a956bf373 APPLIED391/
178383B with no exclusions or residuals.
Compiler-free2910611b workflow42506771420 closed1/watch87067; original artifact
SHA256 recovery passed again without compiler/build jobs. Correct review host
libOpenGL makes all portable formats and DEB work on the clean runner. Fedora's
actual ldd/registry proves libOpenGL.so.0 missing; Snap installs/removes strictly
but its namespace has the same missing Qt registration. Artifact13627648664 is
324706B, SHA256224635b64e6efccfee22783164905bcd18c47e61e2e7267bd4eef533ce884862.
Registry evidence also proves every Linux plugin index predates the final ELF
edits. The cohesive packaging correction includes the libOpenGL client ABI in
source/license closure, a separate immutable Linux MPV closure (same compiled
prefix), complete audited DEB/RPM external dependencies, final index generation,
and Snap's gpu-2404/mesa-2404 command chain. Real new-package verification remains
required; no prior-generation installer result is relabeled as passed.
The new background browser observation c2e9b2954e6c4279b850535d4a09cebf released
after its exact disposable tab closed; no desktop controls. Spent package fixture
transaction5903de34f43251a225c79d1f93168820 APPLIED311/173434B, including two
explicit synthetic link leaves without traversal.
Compiler-free workflow42506251116 at17e31084 verified the complete original
Linux artifact SHA256 and recovered all five formats; normal matrix/build jobs
were SKIPPED. Clean-runner TAR playback reproduces the same unknown Qt option,
so the failure is not RPM-specific. Artifact13627970133 retains the failed
observation. The original native audit lists libOpenGL.so.0 as an external host
dependency, absent from the package metadata/review dependency list. Add that
review host library and retain ldd/module-registry evidence on every format to
confirm the loader cause before changing production package dependencies.
Windows run98/gate3197ef9899de04b4627b951c21c229c8983 closed0, zeroOOM,
empty Linux group and released private mounts. Player step524.8s/517.2CPU seconds;
configuration hash/mtime unchanged;2147 of3345 prior object records retained.
Source9452636271d756938501ea4fe25b4e66aa3046dc normal export is1559080960B,
SHA25663f96ea5a7f4248e77644a60f4ebd6bd61b2bfd208ee90fca0e97ab1d849b6c6.
Recovered normal runtime and all417 matching stripped PE/symbol records pass;
actual Windows ABI probe0b873c19 exits0 for zlib1.4/png1.6.59/64-bit offsets
and compression roundtrip. New actual player/package qualification remains open.
Linux42499690300 closed1 after compilation/all five formats/source closure passed.
Artifact13626594448 is2089441469B, SHA256a066a3a078b6bfdf46528403364b7b4fac69b8042bf615f0d82d9ee5def36ae4.
TAR/AppImage/DEB/RPM/Snap extraction and both normal engines' EOF pass; actual
DEB install/playback/removal also pass. Fedora RPM installation preserves the
payload but playback rejects an unknown Qt option; collect its loader/registry
before changing production behavior. Snap seed wait fails access-denied and now
uses required root access on the disposable runner. The945 matrix42504650937 was
cancelled before native compilation to avoid repeating those installer failures;
original watch52457 closed1/all owned hosted jobs completed cancelled.
Add a compiler-free mode to the existing workflow: recover the exact prior
artifact with whole-download SHA256/source binding, restore native modes from
its normal TAR, and rerun only installed-package checks. This is diagnostic
evidence for the old generation, not final common-revision release acceptance.
Spent synthetic fixtures270cf0342ad41f3af6518b11e97b50b7 APPLIED205/47660B.
Original Intel42495424689/watch88464 closed0. Artifact13624983673 is2555619623B,
SHA25657960d76dd6ff0bcf46e6a029786001ee52c275487391b991d28babc0c7c64f9.
Selected-member CRC/SHA retrieval is not whole-artifact verification. The full
6.95MB VLC JSON trace SHA25601aab3b5078e459f8407a44f211c8954f3ad40b1b28d2a4e185835a51db68b04
confirms resume19.38s after start, initially late output dates, and video PTS77
held until audio catches up; restored picture03e260b0 shows frame60/core69.23652.
Output clock reset discarded pause_date although the paused seek's new PCR uses
the frozen pause domain. Gates315/f2fe900bbe294280960e64bf552b0fc6 and
316/3c2b2579bcd3480e857b2de1929856cf closed0/group-empty/zeroOOM. The real native
C regression exits1 on the original clock (paused reset loses the20s resume
shift), and0 with the correction (zero/one/two resets each shift exactly20s).
Original private source/mtime and core DLL were restored after reproduction.
The tested correction is now integrated into production source; candidate SHA256
1ed2ca24e851a7b3bc266d0813f50d4a6937d9ca36d39524b4315ea64950361d.
Real native picture/time qualification remains required.
Linux42499690300/job128792600068 is now running at7758874b, watch27756.
Windows run95/gate313 a72a30c82eaa4aa5b3454e31dfde8bd2 closed1/group-empty/zeroOOM
before image compilation because the two prepared D: archives were absent from
native ext4 scratch and the isolated environment has no DNS. Transfer both exact
SHA512-bound archives; original run96/gate31469ad296a7e0d4de980db44bf57daa6ed
closed1/group-empty/zeroOOM after both new libraries and retained codecs passed.
Libtool nested libz.a inside libvlc_mp4.a because the generated LIBZ was an
absolute archive. Correct LIBZ to the scoped -L/-lz flags and relink its retained
convenience archive when the rule changes; final maps still require exact new
archive members and reject the old SDK. Resume this same failed player step,
runtime and symbols, preserving all completed core/Qt/plugin objects. The
maintained Windows builder now stages those exact archives before invoking the
image helper, with a regression that rejects tampering and preserves mtimes.
The retained configure arguments also prove repeated SDK include/link flag
accumulation. Recover caller flags from config.status rather than generated
Makefiles, remove only configure-owned additions, and preserve arbitrary static
library order. Unchanged source configuration inputs reuse verified configuration;
object invalidation now binds effective flags/config.h content, not incidental
config.status timestamps. Focused regressions pass; real retained-build resumption
and final qualification remain required before any release claim.
Run97/gate3179654f86486b647ee8c0a4de6a3b8c350 closed1 before compilation;
the image consumer checker lost PNG after libtool removed explicitly linked
static archives from dependency_libs. Read-only gate318d5fbb8e3e50e448183a260bbe9112d2a
confirms PNG remains configured and its original bound graph contains it.
Preserve that graph across resumption and re-read each actual DLL identity;
reject missing retained metadata rather than dropping a consumer. The focused
regression reproduces the real metadata transition and passes with this repair.
Completed E: regression fixtures were transactionally retired:0a3747519ad7c4563c563f1844fdd1b5
APPLIED860/509527B, plus1aa8c10cb2ff53a3ee5f75b3342b4854 APPLIED6 synthetic
symlink names without traversal; initial misclassified inventory491f331e was discarded.
Remote codex/native-desktop is verified at7758874b2ec2aa5a2ccd5c05d2a97f7779de5780,
including the978212a4 merge and cohesive dependency/readiness/path repairs.
Linux continuation42499690300 is pending behind the original Intel run; no
second pending workflow is submitted. The Windows normal full-graph continuation
is prepared as D:/VLC-Redesign/build/windows-x64/upstream-1.1.12-images-normal.py,
bound to closed run94 ticket4ff8fef619b745be897b9d15a140019b. Its source bundle
is74ad14a5e60e2cca971024d85f5deeb4dd033aca535c30c0ea2e70a37f8786e9 under
scratch-share/upstream-normal-1.1.12-7758874b. Keep all existing SDK/compiler
objects, MPV/DV and source consumers. This intentional D: native-I/O continuation
and its exported runtime remain recovery inputs until final qualification.
Portable image probe execution on Windows follows actual group-empty completion.
Merge15e96c95229 integrates978212a42d569a8d13fd83eae205e1bff4c7096d locally;
final native/dependency qualification remains outstanding. The new VLC libpng
1.6.59/zlib1.4 sources verify against upstream SHA512; archives are intentional
continuing weekly inputs under D:/VLC-Redesign/build/windows-x64/mpv-source-inputs,
with receipt E:/Temp/vlc-native-desktop-20261108/installed-source-review/
upstream-image-source-inputs.json. Scoped Mac/Windows builds, release flags,
Windows64-bit offset ABI probe and transitive plugin/Qt link-map binding are
wired, including macOS recursive make/link-map rules and packaged archive-link
provenance; their actual native compilation/probe execution and archive-link
evidence remain acceptance blockers. A read-only gate312 ticket
17a7f9e427b34f8484d64055b10f2730 closed0/group-empty/zeroOOM confirms the
retained Windows config already defines _FILE_OFFSET_BITS64; no global ABI flag
change is required. Gate311's missing outer /usr/bin/grep remains an observed
diagnostic failure, not a compiler failure or policy rejection.
Linux42495369060 generated TAR/AppImage/DEB/RPM/Snap and complete source assets.
Its readiness wait then stalled before player startup. The owner cancelled that
exact run; original watch5792 closed1. Build cache save succeeded under key
native-linux-x86_64-e544e33d674986dba16432dc9aa6f65f3740ae4afeb02ae475394588f1c13bfa-50c9385e96f58bfbd137f8ad22153550d18ce1a128cc15f4166d611ca7a241ae-42495369060.
Artifact upload failed on the literal Debian epoch colon in ffmpeg's source
notice directory; no artifact was published for that run. The full job log is
retained as linux-44b811-complete.log in the E: review root. GitHub reports
termination of owned Xvfb/Python/openbox/xcompmgr orphans during runner cleanup.
The buffered-event/socket-wait race is deterministically reproduced and repaired;
XFIXES selection subscriptions/readiness transition evidence and reversible
epoch path encoding are implemented. Focused regressions pass; real Linux
continuation is still required. Intel42495424689/job128782619471 remains active
at44b811, original watch88464; retain it through actual completion.
The four-commit978212a4 delta is now integrated by normal merge history after
Linux44b811 source closure passed and DEB assembly began. Resolve Record's two
overlaps by retaining the fork's existing colorized action and uppercase SVG
placeholder unchanged: upstream's helper deliberately omits macOS icons, while
the fork already applies the same colorization on every platform. The listener
lifetime/nonmovability fix and new png/zlib recipes are retained. Native dependency
bindings and final common-source acceptance remain required; this merge is not
delivery. The optional Figma asset test could not start because its separately
staged fflate dependency is absent from the checkout; no icon artwork changed.
Linux42495369060/job128776496648 (watch5792) and queued Intel42495424689
(watch88464) remain fixed at44b811c8768519510fac886b168423fa72b9bd23;
do not replace these operations with the newer merge.
Fresh upstream inspection at14:43UTC resolves master to
978212a42d569a8d13fd83eae205e1bff4c7096d: four commits beyond the already merged
97-commit2cb78ca89c016df5b15b4f421d8b11e3253cb1a7 snapshot. Their bounded delta is
MediaTreeListener lifetime ordering/nonmovability, colorized Record-menu entry,
libpng1.6.59 and zlib1.4 contrib recipes. Keep current Intel/Linux source-closure
continuations intact; merge the pinned delta after the base native pipeline works
and before the final common-source matrix, preserving theme replacement and
actual installed/pinned dependency provenance. Do not chase a moving upstream
head or restart these owned operations to include the new metadata early.
Intel42489527647/job128759875804 at614f745e closed0 (original watch98184),
including source closure, normal ZIP/DMG strict signing/4193 identical members,
natural EOF, native workflow, cache/artifact and cleanup. Artifact13622158315 is
2553635553B, SHA25642a40108751db6fadaa179d540ddcad3cc817d5b8d6875ca5228ba1420936005.
Retrieved/inspected native VLC/MPV main subtitles, floating and restored pictures
show the Figma interface and video; selected-member CRC/SHA is not whole-artifact
verification. Inspection also finds VLC's restored frame80 versus core/UI68.75s,
CoreAudio late-start messages and repeated input-clock gaps. This remains an
internal native timing acceptance blocker, despite the passing workflow. Enable
the existing JSON tracer in owned tests and retain complete-event timing summaries
before changing production behavior; normal untraced packages remain unchanged.
Linux42490752556/job128769362707 at9c13037e closed1 (original watch8112), after
all ownership checks passed: current Sources no longer lists installed PCRE2
10.42-4ubuntu2.1. Artifact13621724423 is247609989B, SHA256
0c1ebc9cf43271105ebb6a869a8e3d65aef6c770b22a64cd421aa1f2c3c63a26.
The exact Canonical20261101T000000Z descriptor SHA256
6272177be186d6f8ad16b668bb508b2e07645e05b5b8402d446492cb6d18104e and both
listed original/Ubuntu patch archives now verify locally. Focused descriptor
identity/complete-patch rejection, all-event timing summary and prior ownership
checks pass. Native continuation is still required; no newer source substitution,
runtime/library upgrade or cold SDK rebuild is used for this correction.
Guest40's spent installed payload was transactionally retired after guest absence,
profile-copy/hash and original-installer/failure-log preservation:
e09f4dc776407d58f41ed9fcca5c1858 APPLIED,2731 members/370630498B, no errors.
MacARM42473153325/job128709928646 closed0 (watch45548); cache, artifact and
hosted cleanup completed. Normal untraced ZIP/DMG playback/signature/identical
member checks pass. Actual Qt diagnostics select Metal (graphics_api6), and
inspected native captures show picture/subtitles in VLC and MPV main, floating
and restored views. Artifact13614759942 is2498797852 bytes, GitHub SHA256
77c653287a5fb37abf87e8dcc00683283f79431eba565944678248ffefa1b98a.
Selected members pass CRC/SHA; whole-artifact independent verification remains.
MacIntel42475641510/job128717184286 closed1: MPV's Swift View references
MetalLayer while its Vulkan-conditional implementation is absent. The subsequent
Swift-disable attempt42476757091/job128719904911 also closed1: Cocoa clipboard
glue requires the generated Swift header. Preserve both failures and objects.
Replace that failed configuration with the exact source-pinned HAVE_VULKAN
guard in view.swift, preserving Cocoa and all normal libmpv functionality.
Patch/source before/after hashes are recorded in source-portable.json and native
build provenance. The original MPV archive and patch/application source are
retained in corresponding source. Only the exact failed Swift-disable binding
may return to auto; unrelated cache changes remain rejected. A distinct immutable
mpv-runtime-cocoa-guard cohort preserves earlier normal Mac runtime consumers.
Actual patch application, repeat stability, changed-source rejection and narrow
Meson restoration diagnostics pass; native Intel qualification remains required.
Windows run89/gate301 (12ae967adf144be8a5e9c455f6f3cbb4, session16997) closed0:
AOM3.15.3, notices, configure and the full player/plugin assembly passed. The
player step used2088.2s elapsed/2080.5s CPU; whole gate peak3632283648 bytes,
zero OOM, empty Linux group and released private mounts. Export1565859840 bytes
SHA256a9eabc2a6386e727e113f60656527e43ceada39d00d0dc8a781a07312dc62fff
was independently hashed/extracted to D:/Temp/vlc-desktop-1.1.12-20261108/
normal-5fcb86e9 (native I/O exception; retire after delivery/recovery consumers).
All417 stripped PEs and matching separate symbols pass. Normal native VLC with
medialibrary passes picture/EOF/release/no-QML/no-plugin-error checks. Normal MPV
passes separate fresh inactive placement and actual nonactivating offscreen
presentation/EOF/release for SDR/P5/P8.1/P8.4. These checks preserve the input
desktop and issue no desktop controls. Real WASAPI ordinary/start-paused/resume
checks pass after the verifier attaches libVLC's supported log callback in both
cases, rather than assuming a CLI stderr sink for API instances. Preserve the
initial missing-log result; it did not establish a playback failure.
Run90/gate302 (599a257274394e97a754e9a4deca6055, session91033) closed0 in147.71s;
the diagnostic Qt step used121.2s and retained409 non-Qt plugins/416 non-Qt PE
runtime images identical to normal. Integrated handover preserved paused position
and applied/restored backend controls, then the bridge missed MPV's idle-active
event after Stop. A fresh UI-dispatcher snapshot proves native state0/Home with
no QML error; the original pending observation was explicitly cancelled and the
owned player exited0/QApp finished. Preserve the failed observation. Repair the
bridge's native event subscription and reverify stop/idle-switch/restart; this is
a diagnostic-only correction, not an established production playback failure.
That correction is now verified in run91/gate303 at8063ad93: Qt45.3s elapsed,
40.7s CPU, zero OOM, empty Linux group and released mounts. Its diagnostic
assembly explicitly retains the normal416 non-Qt PE images; the two relinked
core DLL metadata changes remain documented separately. Integrated paused and
playing handover, Stop/idle-engine switch/restart, seeking, native backend
controls and real Unicode library edits pass with normal shutdown. The MPV-only
statistics control is disabled; its inactive-desktop hover tooltip was not
observed and is not claimed as verified.
Floating playback passes VLC/MPV at100/150/200 percent, including seek, queue,
restore, close-while-minimized and EOF replay. Selected embedded and external
subtitle cues/timing/navigation pass in both engines. Protected profiles remain
unchanged. Actual offscreen WGC P5/P8.1/P8.4 pictures match independent pinned
software references: maximum channel mean errors2.006/2.001/1.952 on0..255,
below the unchanged3 threshold. P5's mapping-disabled negative exceeds eight
times the positive error; P8's compatible base is not a discriminating negative.
The original failed geometry assertion is preserved: Qt's1922-wide target has
a1-pixel aspect-fit letterbox before the1920-wide native client crop. Correct
that observer geometry, not playback. The earlier inactive-desktop visibility
assertion used a caller on a different desktop; a same-desktop native observer
now proves offscreen/no-activation placement before each actual capture.
Receipts remain private under D:/Temp/vlc-s8-desktop-1.1.12-20261108; DV clips
and frames must never enter release assets. Transactionef058dab799f6433128c47bfb8ad88bc
retired fourteen spent runtime copies (5180085784 logical bytes) with profiles
and evidence preserved; zero residuals/errors. Current consumers remain retained.
The final source-rebind guard also proves the shared Windows AOM policy unchanged
when accepting the reviewed hosted Cocoa build-helper changes. The normal
runtime/symbols remain immutable. Final normal source binding, remaining native
visual/package inspection and final one-revision delivery remain required.

Current remaining acceptance: Intel Mac and both Linux architecture packages,
matching installer execution, Windows normal compilation/native VLC+MPV/DV
regression, and final one-revision qualification. M16 publication remains NOT
STARTED. Linux42476051222/job128718743422 closed1 (watch28845); the pkglibdir
RPATH correction passed. Its final audit exposed flattened ldd output treating
OS graphics-driver children as application edges. The next run42477240335/
job128721307412 at3ce692b7 also closed1 (watch49697): the loader resolves by
absolute path, while libvlccore names it by basename in DT_NEEDED. Resolve both
identities of that same ldd entry, retaining strict missing/outside-app checks.
Focused direct-edge, owned-prefix and interpreter/missing-entry diagnostics pass;
actual Linux qualification remains required. All three hosted caches, artifacts
and cleanup steps completed; reuse their objects rather than cold SDK setup.
The matching RPM probe now installs/runs both engines in an official Fedora
container bound to an inspected image ID; Snap qualification attempts real
snapd/core24 installation with strict interfaces and no devmode/classic fallback.
These new installer paths are implemented and await the Linux workflow; extraction
alone remains insufficient. Preserve each failure, container/process exit and
owned installation retirement evidence.
Artifact13616145027 is247635699 bytes, GitHub SHA256
4d213778bf5babb1dcfa023dc6f098fb1eb13f85b45441beb6c8566cb0cbfd15.
The successful d8 MacARM picture proof predates the optional-Metal source guard;
final delivery must requalify its new runtime cohort at the selected final revision.
Only one pending hosted workflow may be submitted; retain each original identity
through cache/artifact/cleanup completion.
Intel continuation42478095674/job128723887781 (watch91262) closed1 after native
compilation: installed libb2 0.98.1 predates SPDX SBOMs. Artifact13619464601 is
434815502 bytes, SHA256676a2329467c53a813899c0fdbbfe429dc6792093aec3a505079090f79eef89b.
Its original hash-bound recipe and receipt were retrieved and inspected. Collect
that installed recipe's sources/patches through Homebrew's DSL, with exact version
and archive checksum checks; preserve native objects and the original failure.
Linux42478117547/job128751273053 (watch45890) closed1 in source collection: dpkg
registers liblzo2 under/lib, while its physical file resolves under/usr/lib.
The exact installed Ubuntu2.10-2build4 DEB reproduces that recorded path and its
library SHA25667a7624b45b4af0dd0d61122cfe16cf26353533a6b9d443179f6ec72093e0d48
matches the packaged source input. Bind only actual symlink aliases to the same
physical file and retain unique ownership; source archive checks remain strict.
Artifact13620411149 is247609977 bytes, SHA2563dfbbe59556b286a2c80021ea7ba9e9a1c49e7435c290b31e4e836a7ded5b46f.
Intel continuation42487524069 is active atbec7ce258a78b0b9e2364209160a230bef26bea5;
its native compilation/package assembly finished, but source collection rejected
the copied recipe outside Homebrew's permitted roots. Preserve that failure.
Use the original installed Cellar/.brew recipe through the permitted keg loader,
requiring its SHA256 to match the retained receipt-bound copy. Do not relocate a
formula, disable Homebrew's path policy, create a tap or use the current API recipe.
Native continuation/qualification remain required. No release published.
Linux479f continuation42487990886/job128758220196 closed1 at the next source
ownership edge: the older/lib readline alias has .usr-is-merged diversion metadata.
The exact8.2-4build1 DEB's ordinary/usr/lib file matches the actual runtime SHA256
0a079f958147699f7bb5bf228406a5d878dc2387fe9cdc5cce6f3e35e20380fc.
Prefer the physical pathname's unique ordinary owner; query verified aliases only
when that pathname is unregistered. Diversions/multiple-owner rows remain rejected.
Artifact13620823495 is247609923B, SHA256338c6d8b93218a9ea39923659dcadd5aab319c7be8b03fa8bc45eef1f094a35d.
Intel42489527647 at614f745eadb84c8206248f7e424ab8b2007c9316 is active; preserve its
original session and pending source-closure/normal playback qualification.
Linux continuation42490752556 is queued at9c13037e3144b2518c8d4e4e8a6cabb71b89bbbc
behind that Intel run. The canonical-owner, pre-SBOM recipe and strict source-graph
regression checks pass. Preserve original watch sessions98184 (Intel) and8112
(Linux), existing cached objects and each run's source identity; no duplicate
workflow or partial release is authorized by these diagnostics.
Guest41/fb97567652744293a592e92e380d9bd2 lifecycle-only diagnostics exited0 and
released the guest: rejection/install/upgrade/two-install namespace/uninstall and
profile/extra-file preservation all pass. Overall passed and playback_qualified
remain false, as required. Spent archive copies were transactionally retired:
6ab7598ac8defc19ef5278b00cf41439 APPLIED,5470 members/742093750B, no errors;
original archives, profiles and the inactive MPV picture limitation are preserved.
Windows supplementary formats: the installed7z executable is available at
C:/Users/darka/scoop/shims/7z.exe. The maintained package helper can produce7z
from exactly the same stripped, empty-profile portable tree, with one compressor
thread and a32MiB dictionary; actual archive/extraction verification remains at
final packaging. PATH and the successful Everything inventory find no makensis,
wix or candle executable on this host. Record the pinned native toolchain's
installer prerequisite inventory before closing the Windows installer attempt;
do not substitute an unrelated installer or change installed-player integration.
The retained native toolchain does have makensis3.11-1. Its new per-user fork
template/payload verifier and exact nonrecursive uninstall list are implemented;
source-integrity, unexpected-file/profile rejection and NSIS token escaping
diagnostics pass. Actual compiler/guest installation and lifecycle qualification
remain acceptance blockers. The Sandbox gate reports no live owned guest; use
its supported headless route, not the user's desktop.
Run94/gate309 (4ff8fef619b745be897b9d15a140019b) closed0: normal player14.9s,
zero OOM, group empty,417 stripped images/symbols verified. Real ZIP146731202B
and7z82826358B independently extract to the same1637 files and preserve the
native plugin cache. Relocated VLC picture/EOF/shutdown passes; inactive MPV
EOF/release passes but has no Present(S_OK), so picture remains unverified there.
The real NSIS installer is84849026B, SHA256d40b581712b8ae22397842ede63d2b862daa93040e3b18c48701c3c97388935f;
gate310 closed0 with zero OOM/group empty. Guest40/b3f531f6a77a4eae94ee3feefc4e2aed
rejected an unrelated VLC folder (exit2), installed (exit0) and verified all
payload bytes. Its System-context graphics path reported DXGI0x887A0022/D3D9/GL
failures and ceased progressing after first picture. Exact owned stop verified
guest absence, then original uncertain call was acknowledged and lease released.
Preserve its logs/partial outcome; neither playback nor upgrade/uninstall passed.
Use explicit lifecycle-only diagnostics for the remaining installation mechanics;
that mode must retain passed=false/playback_qualified=false. Complete installer
qualification remains blocked by the actual guest graphics requirement, not by
compilation or an assumed permission. No host fallback, vGPU change or replay.
Normal Windows run92/gate304 closed1 after104.8s player/100.5s CPU, zero OOM and
group-empty. Qt linked successfully; the continuation's symbol seed incorrectly
omitted retained hotkeys. Preserve the failed pending/debug outputs. Run93/
gate306 resumes the same assembly with the verified411 immutable mappings and
rebuilds only its six replaced PEs: player20.3s elapsed/18.1s CPU, gate141.8s
including TAR export, zero OOM/group-empty/released mounts. All417 extracted
runtime/symbol mappings pass at0d1f9cd8; export1565163520 bytes SHA256
420c130afb8560caf5180f7a51e2146f6afc8674e4238513b6eb46f304b0fd44.
Native runtime I/O remains at D:/Temp/vlc-desktop-1.1.12-20261108/normal-0d1f9cd8;
no normal package or release has been published. Transaction7e109126e60a80a8d139706b35973c62
is APPLIED:4803101654 logical bytes of spent acceptance copies retired, profiles
and evidence preserved, no residuals. New syntax bytecode was independently
ticketed/removed before completing the original directory ticket.

**Earlier M15 investigation checkpoints (historical; current status above).**
Windows continuation87/gate299 (6700f8f9f8204c8fafde642dcb47218a)
successfully created the fresh candidate and staged MPV, then began AOM3.15.3.
The owner stopped only that group before configure after finding its remaining
3.15.2 assertion and unconditional copy-cache calls. Closed137, group empty,
peak1.05GiB and zero OOM; preserve partial Ninja objects and original run87.
Configure now reads selected codec versions from source recipes and skips both
copy-cache calls when the native-ext4 policy explicitly disables them. Reconcile
the original closed299 report before continuing the same pipeline state.
Windows attempt86/gate296 (37b7521de9b24cd290c7f5c65b39e75b) stopped
before compilation: its fresh-runtime helper was incorrectly given the retained
1.1.11 assembly. That runtime remains unchanged. The source binding reached
5a04d500, the Linux group is empty, private mounts are released and no OOM
occurred. Resume the same failed pipeline state using a fresh1.1.12 candidate
and explicit candidate-specific dependency notices; preserve the immutable
generation check and all SDK/codec/player objects. Package codec versions and
SHA512 identities now follow the delivered source recipes, including AOM3.15.3,
instead of a stale3.15.2 literal. Focused dispatch/provenance diagnostics pass;
normal Windows compilation and native acceptance remain outstanding.
Linux42473774480 (watch36719) is queued at5a04d500; preserve that pending run.
Linux42471682713/job128706586154 closed1 (watch2279), after the full Qt/player
and plugin graph compiled and installed. Raw package closure failed on VLC's
libpl_scale_plugin.so -> libplacebo.so.387, which is present in the owned deps
prefix but absent from that plugin's install RPATH. Scope the declared deps
and VLC install prefixes to raw closure discovery/copying; leave the final
portable audit strict and the global loader environment unchanged. The native
objects/cache/artifact and hosted cleanup are retained. Artifact13613999310 is
135296433 bytes, GitHub SHA256463c7f902a13c87d3a9548bda4cda8f89d9fa02bb23270456a99216d9737bd3c.
Mac42473153325/job128709928646 (watch45548) is running at
d8a53a6231fd7037829c33fa505633078bc832fe with the cohesive native rendering and
subtitle correction. Native qualification remains incomplete.
Mac diagnostic42470993172/job128703252504 closed1 (watch42962); its cache,
artifact and hosted cleanup completed. Artifact13613926596 is2498691378 bytes,
GitHub SHA25617c78ef9a556176ce54a79751d2b3f7fb0cb7a029bbd185fbc27c90219776be8.
The original fault is on the main thread in GLRendererFloat::gldClearDrawBuffer
through Qt QRhi::endFrame, while both decoder threads are elsewhere. Selected
full LLDB/state members pass CRC/SHA; this is not whole-artifact verification.
The actual pending subtitle region is opaque at y16..40 in the600x420 window,
underneath the controls. The coherent correction adds native Metal probing and
a distinct Cocoa probe cache, defaults native desktop subtitles to the video
area while preserving explicit overrides/Windows/mobile behavior, and records
the actual selected Qt graphics API. Untraced normal package qualification is
restored; these corrections still require real native evidence.
Linux continuation42471682713/job128706586154 (watch2279) ran at
e85635baf98678c17dc868bbed5da08bd76c4ea0 with the retained dependency/Qt objects.
It did not include the subsequent native subtitle-default/Metal corrections;
its completed compile and packaging failure are recorded above.
Linux42469710665/job128700161527 closed1 (original watch18174) after its first
Qt/QML compile reached the native X11 compositor. Its display-name assignment
passed constData into VLC's mutable char pointer; use the compositor-owned
QByteArray's data without changing that owner's lifetime or compiler flags.
Cache ending42469710665 and hosted cleanup completed; retain the compiled objects.
Artifact13613985521 is10464379 bytes, GitHub SHA256
768e4c3b993fc2b0aeba996112dbd8f430a0ef39d97cfb142427f693f5892edf.
Linux installer copies also dereferenced internal runtime symlinks. All three
system/DEB/Snap copy boundaries now preserve them; actual filesystem diagnostics
verify the link target and bytes and desktop launchers. Spent fixtures were
retired through transaction61bd06f0d49e58ebdd41734dc92b8501 (51 members, no residual).
The VT ownership probe compiles the actual decoder submission fragment and
reproduces post-callback metadata use; capturing field/PTS values before submission
passes both accepted/rejected callbacks. Native crash causality remains unproven.
Mac diagnostic42470993172/job128703252504 (watch42962) retains the original
normal388310 package and observes subtitle regions; it does not include these
new production changes. Do not overwrite or duplicate that running operation.

Diagnostic continuation42469673266/job128697315895 closed0 (watch89925).
It reused the388310 normal ZIP/DMG, preserving the SDK; traced normal launches
and native workflows passed their state checks. Actual inspected VLC captures
now show frame6 at the paused6s seek. The selected subtitle is still absent in
the main/restored pictures, while the expanded floating picture shows the cue.
That subtitle criterion and the earlier untraced SIGBUS remain unresolved.
Read-only diagnostics now include the actual pending subtitle-region geometry;
normal reuse additionally compares every byte outside its diagnostic guard.
The new Windows full-dispatch regression reproduced a ValueError after removal
of copy-cache steps; its preparation boundary now honors that same disabled
cache contract. Complete simulated dispatch passes without any cache command.
Linux continuation42469710665/job128700161527 is the closed first-compile
attempt described above; its original watch18174 has closed1.
Mac cache ending42469673266 retained4883035818 bytes; hosted cleanup completed.
Artifact13613028580 is2498653117 bytes, GitHub SHA256
91cc137548c038f0f80bdd2f4363dd20101b0a9742cf4c970d5fbe36e07677de.
Selected picture/state members pass CRC/SHA checks, not a whole-artifact digest.

Current normal Mac generation38831022dd32dccf3951323adea2a002ab8a758f built and
sealed successfully, but run42467880197/job128691542687 closed1 (watch80448):
ZIP natural EOF passed; the untraced recovered DMG launch died with SIGBUS10
after VideoToolbox selected its first frame. The one debugger reproduction exited0;
no OS crash report was available. This is not a repaired crash, and the new
paused-seek/SPU pictures were not exercised because the package step failed.
Original diagnostics are independently retrieved under native-388/crash in the
active E: evidence root (selected members CRC/SHA verified, not whole artifact).
Cache ending42467880197 and hosted cleanup completed. Artifact13613130440 is
2474864281 bytes, GitHub SHA25688113fe96cefe6856e2302e5394982389ca097795f22cc21962ee40200705d6d.
The diagnostic continuation traces the original normal launch so a fault's stack
is captured at that occurrence, rejects debugger success after a target fault,
and never treats traced playback as untraced release clearance. Independent
player checks may run after a package failure only when the normal build/reuse
succeeded and the workflow was not cancelled. Production Mac bytes are unchanged;
the current guarded workflow/setup contracts match the retained388310 generation,
so recover its signed normal ZIP rather than rebuild/repackage the SDK/source set.

Linux continuation42468285891/job128695304271 closed1 (watch78636). It restored
the33460305-byte retained cohort, passed raw MPV/libplacebo closure staging and
reached VLC configure. Configure rejected missing QtQml.Models (Qt6.4.2 itself
meets upstream's6.2 minimum). Add the required QtQml/Models/QtQuick/QtTest runtime
modules as one setup correction. No VLC compilation or format/player acceptance
has occurred. Cache ending42468285891 and hosted cleanup completed. Artifact
13612796747 is10460883 bytes, GitHub SHA256104c92ec3cf7022a83633344bd83daa9b3d823febe14e6e7204f99836324a0a0.

Fresh read-only Windows gate295/0490d936b34f47769dde8ab37a1eb88f verifies the
unchanged1.1.11 source/configuration,417 stripped PE/symbol mappings,410 plugins,
runtime hashes and absent next run0086. It closes0 in2.44s, peak611311616 bytes,
no OOM, group empty and private mounts released. AOM3.15.3's6632070-byte original
is retained with upstream SHA512 and SHA25612c01dc731ed7b5a999e28120b45bf58a002ba3435a4ba2cfbc1e084a27c9c04;
its current build consumer/retirement receipt is scratch-share/upstream-ready-1.1.12/dependency-inputs.json.
No local compilation or final publication has started. Earlier run checkpoints
below remain historical evidence and do not override these unmet criteria.

Run42465080818/job128682632633 from02a1e1b0067e301a6a278f16b5d1770c99c3e6db
closed0 (original watch31298). Inspected native captures now show VLC video in
the main, floating and restored views; the main display frame is y41 inside its
600x420 parent. Selected-subtitle handover, image/audio/video replacement,
signed normal ZIP/DMG recovery and natural EOF pass. Two actual-picture criteria
remain: paused seek reports6s but displays frame0 while late-dropping replacement
frames; the main/restored VLC subtitle is missing although the floating cue is
visible. The current cohesive repair excludes paused replacements from running
clock deadlines and preserves local subtitle-region coordinates. Native picture
revalidation is required, not satisfied by the state checks.
Cache ending42465080818 retained4883188718 bytes. Artifact13612425510 is2498387211
bytes, GitHub SHA2563ea6ec7f7cca7c32158cb8b9fff96db79023d41010024eb131d8f58997016aa6.
Selected evidence CRC/SHA checks pass; whole-artifact digest remains unchecked.
Hosted cleanup completed; no local WSL workload or final release has started.
The coherent paused/SPU/staging correction is pushed as38831022dd32dccf3951323adea2a002ab8a758f.
Its original Mac ARM run42467880197/job128691542687 (watch80448) is active;
retain that operation through actual acceptance, cache/artifact and cleanup.

Linux x86_64 run42465448889/job128688224307 at the identical02a1e1b0067 source
closed1 (original watch57923), after retaining cache ending42465448889 and hosted
cleanup. MPV/libplacebo compiled and installed; raw MPV closure staging failed
because ldd could not locate libplacebo.so.387 in the same owned deps/lib prefix.
The correction scopes that prefix to raw staging, retaining strict final portable
audits and unchanged global environment. A focused missing-dependency regression
passes; real Linux staging/package/player acceptance remains required. Preserve
the compiled prefix and resume from it. Artifact13612207045 is10409925 bytes,
GitHub SHA2560f6328810776aa2ad6448dedcad96222401933b8dc789628d78709cb58e09d4a.
Linux format recovery now compares each TAR/AppImage/DEB/RPM/Snap payload to the
normal staged application and exercises both engines through natural EOF on the
owned X/audio session. The DEB path also installs through dpkg, executes its real
system launcher and purges only that owned package. RPM/Snap extraction is
explicitly not matching-distribution/strict-confinement installation acceptance;
those criteria remain unverified. This new verification is not yet run natively.
Verification-only905f7de5b1cf4ec7762c94115bb3fe6f6b727ad3 is pushed without
starting another unchanged Mac run. Explicit Linux continuation42468285891
(original watch78636) is queued behind42467880197 at that exact source.

Read-only Windows gate294/ff242dcdfd54430b97629c17b55dfafb closes0 with34MiB
peak, no OOM, empty Linux group and released private mounts. It verifies the
retained ext4 codec configuration: old AOM3.15.2 used RelWithDebInfo. Preserve
those old recovery objects; the upstream-required new3.15.3 build now selects
Release/O3/g0/NDEBUG and uses the existing native release-policy checker before
compilation, recording actual CMake flags/cache hash. Other unchanged configured
dependencies stay reusable. The new AOM build and full Windows regression remain
unverified; no local compilation has started.
The full pipeline also ignored that cohort's explicit copy-cache disable: it
would call the old release helper against absent mounts, then recreate the NTFS
header-copy cache. Its dependency route now omits those three cache operations
only under the existing explicit disable/reason contract, retaining the enabled
legacy route. Focused command-selection regression passes; real full upstream
Windows qualification remains required.

Run42463140593/job128676618203 from0b39f77834f56a112cb84c71f3db86441c548846
completed successfully (original watch8561 closed0). Both handovers preserve
selected subtitles; native image/audio/video replacement, engine persistence,
normal signed ZIP/DMG recovery and natural EOF pass state checks. Actual MPV
handover picture contains video and selected text. VLC remains blank: read-only
Cocoa evidence shows a healthy displayed640x368 buffer but its display view is
at y461 outside the600x420 parent (floating y196 outside348x196). This establishes
a local/backing coordinate conversion defect. The correction converts lengths
and respects flipped parent coordinates; native picture/placement acceptance
remains pending. A focused regression rejects both observed offscreen frames.
Cache key ending42463140593 is saved with the unchanged installed toolchain;
SDK/compiler objects remain reusable. Artifact13610739350 is2497041235 bytes,
GitHub SHA256469302ce5d8ce6302b4e91f3464579c6aa6b5989537094b574694d9bb590911a.
Selected evidence CRC/SHA256 checks pass; whole-artifact digest is not independently
verified. Hosted cleanup completed. Preserve this build as the next input.

Run42460372344/job128668209191 from8a36a4374536936dc9c3666e34b0fd619c9700bc
completed successfully (original watch82428 closed0). Native cancellation,
original-source assembly, signed normal ZIP/DMG recovery, natural EOF, both
engine workflows, handover, persisted engine and synthetic upstream-profile
preservation pass their state checks. Inspected MPV main/floating/restored
captures show actual video and visible subtitles. Native VLC captures show
subtitles over an empty video area; both directions of handover lose the selected
subtitle. These are internal R112 acceptance blockers, not a passing visual
qualification. Read-only Cocoa layer diagnostics and track-selection restoration
are being integrated with image/audio/video replacement verification.
The generation-retention receipt retired its exact38 obsolete ancestor outputs
and two superseded contrib working trees after replacement hashes passed; retained
SDK/compiler/original sources remain. Saved cache10186190995 is4882991484 bytes
(key ending42460372344), down from9273370301 bytes. Reuse it without a cold SDK
build. Artifact13610410709 is2496502527 bytes, GitHub SHA256
f073e47544ca4b0460371ebf9ed719e3ecc5387a150063475773bd8fa3a16a04.
Selected evidence members were independently retrieved with CRC/SHA256 checks;
the whole artifact digest has not been independently checked. Hosted post-job
cleanup completed. M15 remains ACTIVE; other architectures/formats and Windows
regression remain required before M16's one final release.

Run42458288499/job128661924782 is the original managed continuation from
53a6eeb1a7b9afd35c182f739ddcf76a1cd31264 (watch85565). It carries the
isolated original contrib fetch and verified source-input retention. Actual
original rav1e vendoring, full corresponding-source assembly and normal signed
ZIP/DMG generation pass. Recovered ZIP/DMG strict signatures, byte identity and
natural EOF/exit0 pass. MPV paused6s/60s seeking, selected subtitle, volume/mute,
playback progression, floating queue, restore and dismiss state checks passed.
The workflow then rejected a clipped engine button before dispatch: accessibility
focus did not reveal it in the small viewport. Actual pictures and navigation
diagnosis remain required; VLC workflow/handover have not passed. Original
watch85565 closed1 after cache ending42458288499, artifact13608927064
(2488969500 bytes, SHA2569d4df2ad12be8a70fc44c228e14e433d317ea7f5d4d733b7dc910846fdcec8ad)
and hosted cleanup. Preserve/reuse the signed normal package for test-only
navigation repair after inspecting the captures. All97 upstream commits through2cb78ca89c01 are
already integrated by merge a488ffd10bbd and pushed on codex/native-desktop;
master/release remain the verified1.1.11 until final qualification.
Inspected MPV native captures now show actual initial, floating queue and restored
video. The main plain-text subtitles are hidden by the overlaid controls because
MPV uses letterbox margins; native initialization now confines them to the video.
The handover verifier scrolls the real settings viewport and requires actual
movement before clicking, instead of assuming accessibility focus reveals it.
The saved cache is9273370301 bytes. After complete replacement package hashes
pass, the hosted cache retires only obsolete ancestor-generation output and the
superseded original contrib working trees; SDK/compiler/source inputs remain.
Focused navigation and retention regressions pass. Fresh native pixels,
handover and VLC workflow remain required before advancing.
Spent navigation/cache fixtures were retired through transaction
5eda3f05c881dc39ca0f6ca4ddbea5df (206 members,36169 bytes, no residuals).

Run42456233198/job128655775062 from47c3bac9caa passed both Qt ownership repairs
and collected all44 Homebrew source graphs/notices, including pinned x264.
Original contrib fetch then failed when Cargo inherited the application's
enclosing Cargo.toml for vendor-rav1e-build after the upstream vendor URL404.
The fetch workspace now lives in RUNNER_TEMP outside the application checkout;
original recipes remain unchanged. A real offline Cargo metadata reproduction
fails inside an enclosing workspace and passes through the isolated fetch path.
Original source archives and contrib tarballs now have a continuing consumer
under the retained build cohort, separate from generation-specific assembly.
Focused cache reuse/corruption and Cargo isolation checks pass. Original
watch96276 closed1 after cache ending42456233198 (5432663201 bytes),
artifact13608202824 (414888479 bytes, SHA256
20dcfcd26298ddf6bee528c6ae4278915e5035d77440cc308db989fb79fbf82f)
and hosted cleanup. This attempt's Homebrew assembly was outside its cache and
was not uploaded; it cannot be reused. The new input retention corrects that
gap for subsequent runs. Preserve the compiled objects and old contrib recovery
tree until the corrected isolated fetch passes; then retire the spent source/
selection tree. Native acceptance and complete source assets remain required.
The spent cache/Cargo regression fixtures were retired by transaction
0c13bfe35ebc5b26aba8ab0fc2e85111 (174 members,34865 bytes, no residuals).

Run42454511503/job128650595764 from91c29975de2 passed framework alias ownership,
then stopped at the merged QML directory QtQuick/Controls/impl: the shared
Homebrew directory itself is outside all installed kegs. QML staging now binds
every copied native/QML/resource file to its resolved source and digest; source
collection consumes these leaves rather than assigning a directory owner.
Focused provenance checks pass. Native acceptance did not run. Original
watch71322 closed1 after cache ending42454511503 (5235242199 bytes),
artifact13607581767 (414883512 bytes, SHA256
3e70ea4baffde9cef702cf532c1e66519e5ef8805f09879c7cf4dc80370c4101)
and hosted cleanup. Inspect source metadata before resuming this cohort.
The actual toolchain binding still matches; preserve its incremental objects.
Independent parsing of this run's exact installed metadata passes for all44
runtime/deployment formulae, including checksummed Qt patches and pinned x264
Git source. See [metadata preflight](resources/native-source-metadata-preflight-20261108.json).
It verifies metadata coverage/parsing, not downloaded archives or native playback.
Focused source-owner regression also verifies alias coalescing and rejection
of missing/distinct sources.
Its spent synthetic fixtures were retired by transaction
51656537d5c65715ca658cfc1b7c8d6c (133 members,34308 bytes, no residuals).
QML provenance fixtures/receipt normalizer were retired by transaction
123e9a6f9548b8499461b23bb2eca13b (134 members,34733 bytes, no residuals).

Run42452935265/job128645862846 from4fd004ec32b resumed cache ending42451628822
(4844634063 bytes). Changed normal Qt sources compiled/linked, the input-clock
test and real cancellation probe passed. Source assembly stopped before its
first download because the qt meta-formula's compatibility symlinks duplicated
QtVirtualKeyboardQml.framework's physical module source. The retained installed
qt.rb confirms those aliases. Source discovery now deduplicates resolved paths
while rejecting missing or genuinely distinct sources. Native acceptance did not
run. Original watch21339 closed1 after cache ending42452935265 (5036496647
bytes), artifact13606917198 (414883536 bytes, SHA256
5ab248b2c1d5e390782c1b45c11fef036b74e35e5a945648d6d8a89bf314e2fd)
and hosted cleanup. Resume this cohort incrementally; do not discard its objects.
AppImage source closure is now bound to the actual pinned runtime and original
build39320578745 on both architectures. Independent retrieval verified the
seven component archives, Alpine recipes/patches and notices, including their
original SHA512 checksums. The receipt is
[native-appimage-source-closure-20261108.json](resources/native-appimage-source-closure-20261108.json).
The Linux packager collects that graph before generating formats; native Linux
format/runtime and full corresponding-source asset acceptance remain required.
The spent Git-only source-fetch clone was retired by transaction
899cdc083741e4740ebde570efb8b5df (98 members,65235 bytes, no residuals).
The remaining spent retrieval/test scratch was retired by transaction
e6aeaa7bd303db7c0f106afd6eecbfe1 (371 members,13029110 bytes, no residuals).

Run42451628822/job128641931387 reused the hash-verified signed2f99ff77
normal app and skipped its build/package steps. Both recovered ZIP and DMG
players reached natural EOF/exit0; the earlier SIGBUS did not reproduce and is
not diagnosed or claimed fixed. Crash-triggered LLDB/report capture remains in
the verifier. The instrumented MPV workflow passed paused6s/60s seeking,
subtitle selection, volume/mute and playback progression. Its floating picture
contains the real color pattern and selected subtitle; initial paused main
captures are blank. Expanding Queue exposed synchronous implicit-height
reentry (queueHeight binding loop). The native OpenGL view also wraps the
already Qt-owned video window as a foreign QWindow, losing its exposure
hierarchy. Corrections use queued layout notification and the actual Qt parent;
native regression/picture acceptance remains required. Watch45604 closed1
after cache ending42451628822 (4844634063 bytes), artifact13605589562
(780852279 bytes, SHA256
d07ee09d87ce1905ad6a1a98089add40e1759aa7836cf1701e1d52663211c3ff)
and hosted cleanup. No normal release/master update is qualified.
Native source/notices assembly is merged from localc54c25d3be2. It follows
actual installed Homebrew source/patch SBOMs and dpkg source versions, including
Qt's additional dynamic-library graph and original contrib recipes. Focused
metadata/notice checks pass; real full collection/package closure remains
unverified. The later AppImage retrieval above resolves its source identity
gap, while Linux package assembly still requires native verification. Source diagnostic transaction
3c95bcc4e1e2619762cc7f8a176a4a3e removed all265 members (68326 bytes),
without residuals. M15 remains the only ACTIVE stage.

Run42449524457/job128635581535 from2f99ff77 passed the real Mac cancellation
probe, integrated compilation and the assertion-enabled input-clock test.
Normal ZIP/DMG generation, strict signatures and identical recovered bytes passed;
the ZIP player reached natural EOF/exit0. The DMG-recovered identical player
then died with SIGBUS after VideoToolbox's first frame and a320x180 window-size
request. That is a runtime failure, not a corrupt DMG or proven decoder cause.
Original watch80778 closed1 after cache ending42449524457 (4844695640 bytes),
artifact13605473314 (768130626 bytes, SHA256
8f96a97e64e47f5639e8cbb8a7d3c69cc7fca1d3f38745367e33ae15cf1e4789)
and hosted orphan cleanup without listed surviving processes. Preserve this
cohort and actual failure evidence; the subsequent verification-only result
above does not establish its cause.

Run42449059397/job128634188279 stopped before compilation at the new native
cancellation check: select.kqueue has no context-manager protocol. The owned
command group was killed, but the erroneous `with` prevented the completion
receipt. Explicit close/finally now follows the existing native client pattern;
its focused regression uses a non-context-manager queue and verifies consumed
exit events. Original watch4642 closed1 after cache ending42449059397, artifact
13604218795 (241354427 bytes, SHA256
2c05b0754662e48dd1f079adb09f87cf0d33f252707c12912aff9cd0b0068708)
and post-job cleanup. Actual hosted cancellation acceptance remains required.
Linux DEB/RPM staging now includes /usr/bin, desktop and icon entry points
alongside the unchanged /opt payload. All Linux format scratch is bound to its
source generation, avoiding collisions with retained failed generations.
Focused layout checks pass; native package/install acceptance remains required.
Run42448400173/job128632185163 verified that AOM's actual Release cache passes
and .aom/.luac/.protoc are reused. It was intentionally cancelled during
configure to include the reproduced clock correction before compiling VLC.
Watch42952 closed1; artifact13603839650 (241332535 bytes, SHA256
79f4d5e21dd9b283142b509fd2329e11f6193260c7da622463dca51bc533120f)
was retained. Cache save failed because an orphan configure bash continued
writing; hosted final cleanup terminated pid10470. Cache ending42447292266
remains the verified reusable cohort. Build commands now own a separate process
group, consume cancellation and wait for its native exit before returning;
a ready-event-based native cancellation test precedes the build. Its hosted
result remains required before claiming this supervision repair verified.
The paused-PCR discontinuity is reproduced by compiling the existing clock
test with the actual input_clock.c/clock_internal.c on native Windows GCC,
using the read-only1.1.11 core only for logging. Before correction it reports
three false gaps and fails the no-discontinuity assertion. After correction
it exits0 for paced/unpaced clocks, frozen paused progression, backwards PCRs
and valid resumed progression followed by a real forward gap. Production
pause-date/lateness behavior is preserved. The existing test now keeps its
assertions enabled in Release builds and runs before native installation.
Real native seeking/picture and Windows integrated regressions remain required.
Run42447292266/job128628834386 built and installed AOM3.15.3 as Release,
then rejected its cache because the verification required literal equality.
AOM's verified source appends supported warning/language flags to those cache
values. The check now verifies effective -O3/-g0/NDEBUG in argument order,
rejects later overrides and logs the actual values; the cache is also retained
in failure artifacts. Focused regression checks pass, including rejection of
RelWithDebInfo, disabled optimization, debug symbols and enabled assertions.
The original watch71082 closed1, cache ending42447292266 was saved, artifact
13604721178 (241346971 bytes, SHA256
f81fdffb9e7e0f7c38a9704245aa9ff6f034a87967d1287514226c5bc05f77fb)
was finalized and hosted orphan cleanup completed. No VLC/player had started.
Resume this retained cohort; native runtime acceptance remains outstanding.
Normal merge a488ffd10bbd4873ac768be294bb875a97c270b9 is pushed and includes
the full pinned upstream revision; master and Windows1.1.11 remain unchanged.
Integrated run42446672952/job128626964842 restored the exact previous toolchain
cache ending42444922876 and verified AOM3.15.3's upstream SHA512. Its recipe
selected RelWithDebInfo instead of the required release flags, so that exact run
was cancelled before VLC compilation. Resume with the same retained cohort and
an explicit AOM-only Release override (-O3/-g0/NDEBUG), checked against CMakeCache.
A reproduced interrupted-attempt regression also exposed that source-times.json
can advance before bootstrap: generated bootstrap archives now bind their own
input hashes, with the last successful source revision used for legacy recovery.
The regression fails before the correction and passes afterwards; native build
and player acceptance remain required.
The original watch16097 closed1 after cancellation, cache ending42446672952 was
saved, and artifact13603903564 (241346923 bytes,
SHA256d57d1ffb9bde7aa561d96831a49b994ff9a1b47bd1d12f5b6e8eebad3345c764)
was finalized. Hosted post-job cleanup terminated its remaining clang process;
no VLC/player process had started. Spent upstream-integration diagnostics were
removed by transaction9a599e7eae9a2e9cb3dbf0c8485faab6 (101 members,23286 bytes).
Upstream source integration now includes97 commits through
2cb78ca89c016df5b15b4f421d8b11e3253cb1a7, following verified normal-package
recovery/reuse in run42444922876/job128621768065. That run restored the original
signed68c865 normal app from its hash-verified ZIP and skipped normal build and
packaging. The deployment repair therefore permits upstream integration without
discarding the SDK. Four conflicts preserve both the fork and upstream behavior:
Qt patches, renamed PlayerView resource/build lists, both Qt test registrations,
and lazy ML network roots gated by upstream's explicit discovery opt-out.
Source integration is not runtime acceptance. Native/Windows regression and
final package qualification remain required in this same ACTIVE stage.

The integration retains the exact installed toolchain/compiler and dependency
cohort. Changed configure inputs regenerate bootstrap/configuration in place;
unchanged dependency objects survive. AOM3.15.3 builds as a source-bound overlay
on the original native contrib archive. Reviewed Qt mirror/recipe and unused
Cocoa Xcode-project changes are hash-bound; Homebrew supplies this port's Qt.
Actual integrated native compilation is pending. No cold SDK or local WSL was
started. The test-only software-decoder experiment reproduced the same598s
paused seek defect, so its automatic override was removed; it is not a fix.
The next integrated workflow exercises MPV before VLC, retaining both engines'
complete criteria. Normal-format recovery, source/licenses and remaining
architectures remain acceptance blockers.

Run42444922876/watch63391 closed1 after its targeted diagnostic cancellation,
cache ending42444922876, artifact13603208157 (SHA256
2fd4a0a0ef495aa7fdb69f63a8e2e0362cfd44322478e6b9a401ab4ec921aead)
and post-job process cleanup. Run42444304639/watch70876 previously exposed
actions/cache dropping data-file signature attributes; ZIP recovery corrects
that without re-signing cached bytes. Its artifact13603206533 has SHA256
862fde244413d59afc625dd4d2fb42ba26d0d7f3b4f883f7e75d83bf26491580.
Local fixture transactions59e5c2c67146a9d0bc78693304e43ebc and
e14d7d87855862590b7c7bfd9b1972fb closed with90 members each and no residuals.

Current recovery: run42442546091/job128614678008 from68c865cc536e309e33ba39971db5bdbfa0a1f050
has closed after cache/artifact/post-job process cleanup. Artifact13602498591
(SHA256d872e2d61bd7853a305f66111575c004ab5d16bc9e850023c08ff7b26bc69db6)
preserves the normal packages and failing native evidence. Rendered slider value
0.01 and demux log `seek request to 1.00%` prove the coordinate correction;
core time nevertheless jumps to598.018001 while paused. Read-only health
snapshots successfully reported that unchanged state without cancelling it.
The native picture remains blank and the hosted VM reports an unavailable
AppleM2ScalerParavirtDriver with VideoToolbox. The next native diagnostic uses
explicit software decoding, keeping normal package defaults unchanged. This
isolates decoder capability; it does not establish hardware playback acceptance.
Test-only repairs may now reuse the normal package only after exact installed
toolchain, production-source/workflow contract, archive hashes and strict app
signature checks. The normal source revision remains explicit and distinct
from the diagnostic revision; production/header/QML changes require rebuilding.
Focused reuse/slider/package regressions pass. Actual native recovery remains
required. No upstream merge, local WSL or release occurred.

Previous run42441032772/job128610153859 from141857949d23ae925ad0a267ec90e03a944d3dfd
passed normal Mac packaging and restored the normal objects after preparing its
review app. Its embedded subtitle selection passed. The 600px player has an85px
seekbar: a raw1%-of-widget click falls before its handle center and requests zero,
not the expected six seconds. Requestb035536c986c4389a7e56b8bf6f12696 therefore
could not meet its predicate. The exact run was cancelled for that diagnosed
test defect; original watch12051 exited1 after cache42441032772, artifact13602410234
(SHA25668c5b895be4d4c5b7c2e5998a34c4f9a474959cfbe343e010c461a1b0c7b0d6a)
and post-job cleanup completed. Qt now creates its4.1 Core context and the
local-only launch starts no Bonjour/UPnP/SAP discovery. The inspected native
capture still has a blank video area; this is not picture acceptance. A later
snapshot reports598s while paused after the zero seek, so decoder/presentation
and seek behavior remain unresolved. Corrected test clicks invert Qt's actual
padding/handle geometry. Read-only health snapshots report an unmet predicate
without cancelling, replaying or imposing a completion deadline.

Implement native macOS/Linux plain MPV integration and the desktop build/package
matrix while preserving the verified Windows backend and Figma interface.
Native workflow `.github/workflows/desktop-packages.yml` is on the isolated
`codex/native-desktop` branch; master and normal1.1.11 remain unchanged.
Initial diagnostic run42424025878 from41d03952a9381115b067382209d57ab417c364b2
compiled stock MPV0.42.0 on Apple Silicon using native libplacebo7.387.0.
Its macOS ARM job128558356622 failed in packaging at Brotli's declared
`@rpath/libbrotlicommon.1.dylib`; cached outputs were retained. The resolver now
uses LC_RPATH and inherited runpaths; native rerun remains required. The original
run closed with failure after all four native jobs completed; its retained caches
remain recovery inputs, and it produced no qualified package.
Resume run42425638801/job128563241022 fromb23b86fcf35fd0ae7c7474084af81db1580f01c5
reused the Apple Silicon objects and exposed read-only Homebrew library modes in
the partial staging directory. The focused regression reproduces that failure;
staging now restores owned destination write permissions before replacement.
Its retained cache and uploaded failure evidence remain recovery inputs; actual
closure and player compilation still require the repaired native run.
Run42426072377/job128564552335 from66a64c1bd3b25343bd7d8f710a12c94a53e4d075
completed the native MPV closure and fetched/relocated the pinned VLC codec
archive. VLC configuration then identified its missing matching Lua bytecode
compiler. The driver now uses the existing contrib `.luac`/`.protoc` recipes and
retains those generators. The Mac package also derives its minimum OS from the
actual Mach-O deployment targets (the native MPV Swift objects require15.0).
Run42426649287/job128566297996 from91c16ad3c5a80dbf7310a900c893a43af4cbe48b
compiled and linked the redesigned Qt player, native compositor and MPV backend.
The remaining VLC plugin build stopped at ncurses: its prebuilt pkg-config link
flags referred to the producer's absent MacOSX26.2 SDK. The build now binds only
that SDK argument to `xcrun --show-sdk-path`, preserving its libraries and the
configured plugin graph. Run/cache42426649287 and artifact13596194838
(SHA256 a5bd28af9450399f93996a4a7ccf23118e605602b9b4de3e1645e6f83e37d20f)
are retained; its watch exited1 after the job completed. This is not native
playback acceptance. The next run restores generated bootstrap files/mtimes,
resumes the same configured objects, and prepares a separate instrumented
Mac review app while restoring normal release objects byte-for-byte. Native
client checks and composed pictures remain pending actual execution.
Run42429162484/job128574013698 from728bd4c6934edf7f971ee99ad00d0d6e8be7c8fe
reused the native objects, reconstructed bootstrap files without reconfiguring,
and linked ncurses against the selected SDK. Its next link failure was Vulkan's
C plugin consuming static glslang/SPIRV C++ objects without libc++; the make-time
binding now preserves static pkg-config dependencies and supplies that runtime.
Its watch closed1; cache ending42429162484 and artifact13597032189
(SHA256 54acc3913f553d0c2560941dad0dd25f36a17859ba845beb533aa04c5b42d9c58)
remain recovery inputs. No native package/player acceptance passed yet.
Linux review now has a prepared owned Xvfb/window-manager/compositor and private
audio session, with event-based readiness and exit verification; actual native
execution remains required. Its explicit test prerequisites start a new bound
Linux toolchain cohort, preserving the earlier incomplete caches separately.
Continuation run42429910111/job128576343268 from53ca7849e21d4e7c15ec7dddb68b5a11b2c4e973
passed the remaining Vulkan C++ linkage, full VLC build and install using the
retained configured cohort. It is assembling the macOS app in macdeployqt;
packaging completion and native player acceptance remain pending on this same
managed run/watch. That original run/watch has now closed with failure after
retaining cache ending42429910111 and artifact13597747894
(SHA25617d89485ad93955639baec50a0d0ad78878982670e5788397816b8eebbf1e666).
macdeployqt recursively copied unrelated QML sibling modules (StateMachine,
Qt3D, virtual keyboard), then codesign rejected installed libtool `.la` metadata
under Frameworks. The corrected packager stages only Qt's scanned import graph,
resolves source-relative QML runpaths before copying, excludes build-only plugin
archives, signs the outer app last and copies the immutable MPV closure after
Qt deployment. Focused graph/resource/runpath/SDK-preservation regressions pass;
actual repaired native packaging remains required. New package generations bind
to source commits without overwriting the failed app or resetting compiler
objects. No local WSL or second concurrent build was launched.
Run42432058949/job128582944544 fromf9ade7f2fe1c90f44477b68ff0338b56eeb0a69c
restored that exact toolchain/configuration cohort and reached Qt deployment.
Its original watch49320 closed1 after cache/artifact preservation. Signing stopped
at unsigned plugins.dat; Qt also could not resolve PDF/virtual-keyboard plugin
frameworks from Homebrew's separate module directories. Cache ending42432058949
and artifact13598810910 (SHA2561add4397eba97eaf177d8dc73f3650f7cf48827f042c1512bdc6bb4fc51768e5)
are the preserved recovery inputs. Packaging/player acceptance has not passed.
The next cohesive package correction retains the complete VLC plugin graph in
source-bound staging, presents only its Qt interface to macdeployqt, then merges
the remaining relocated plugins. Qt6.12's deployment source confirms that it
otherwise rewrites every discovered library for each Qt dependency. This removes
unrelated deployment work without omitting plugins or rebuilding dependencies.
The same correction signs compiled Lua and Blu-ray Java runtime code, preserves
their signatures in the separate review copy, rebuilds the plugin index from
final signed plugin bytes and seals the app last. Whole-package architecture and
dependency checks reject accidental resolution against the runner SDK. Focused
packaging regressions pass; native execution is still required before acceptance.
Continuation42433818249/job128588303324 frome4a26b2425ca2bb9fa1a7fd2acd4502e30bb72ee
reused the build and reached the new whole-package audit. It correctly rejected
an external Homebrew QtSvg dependency; PDF/virtual-keyboard @rpath resolution
also remained unresolved. The added -libpath flags were insufficient: Qt6.12
handles @rpath earlier, and its automatic plugin deployment loses each plugin's
original loader-relative module paths. The next pass stages the GUI/network/image
Qt plugins on owned copies, resolves their source RPATH before movement, and
provides them as explicit macdeployqt inputs with automatic plugin copying off.
Fresh source-bound bundles also no longer force repeated framework overwrites.
The complete VLC plugin graph and installed SDK remain unchanged. Dependency
audit failures now identify every unresolved origin in a preserved JSON census.
Watch85496 closed1 after retaining cache ending42433818249 and artifact13598694669
(SHA25609ba2d61376e25f7caa5e26f0c45fbc00339f0a2b351f7a0900ab332d9978ed2).
Focused staging/closure regressions pass; repaired native execution remains
required. CI evidence uploads now select only the current source generation;
older failed packages remain in their original recovery artifacts/cache.
Run42435184969/job128592430975 from83ddc1f6ff7c60a51e6550e0d6261faaba2b8d8c
executed the staged Qt plugin correction without deployment-resolution errors.
The full dependency census found exactly one remaining origin: vlc-qt-check,
whose twelve Qt framework references were outside the bundle. macdeployqt's
default executable root is only the main vlc binary; the corrected inputs now
include all shipped native helper executables in that same relocation pass.
The original watch11254 closed1 after retaining cache ending42435184969 and
artifact13598853311 (SHA256ae03159eab323569fbf481142d9e6bb924692df060ee197b1e4efc7045249006).
Signing, native launch and playback remain unverified; no stage or release closes.
Run42436046775/job128595024471 frome76fa9e34fb4b13f14f0408a3fba55b479b031a1
passed complete macOS ARM app/ZIP/DMG generation, native dependency/architecture
audit, strict code-signature verification and immutable MPV runtime checks.
The review plugin then failed linking mpvHistoryReady: its driver rebuilt only
mainui, omitting diagnostic controller implementations and Qt MOC metadata.
The corrected review driver uses the existing configured MOC recipe and rebuilds
only the native diagnostic translation units, preserving/restoring every affected
normal object, dependency record, generated metadata and library with exact hashes
and mtimes. Native verification also checks same-profile engine persistence and
synthetic upstream-profile preservation. These runtime criteria remain pending.
Watch52016 closed1 after cache ending42436046775 and artifact13599688685
(SHA256829a992f886b46b76348459c0b0d094c1a6712cd7cb289d660030eb5c9fbc597)
were retained. M15 remains ACTIVE; no release is qualified by the package pass.
Run42437395669/job128599121258 (29747937d77d9cecbdc6a7196bb4ad9d40247768)
passed normal packages and review-plugin linking/signing, then the first actual
launch exited1 before UI initialization: stderr reports unknown --language=en.
The test launcher now uses the native locale environment and omits Windows/DBus
one-instance and disabled UPDATE_CHECK options instead of passing unavailable
switches. Request progress and failure stderr are printed for direct diagnosis.
Watch15558 closed1; cache ending42437395669 and artifact13599813927
(SHA25649599a23c26b2bafe028cafedea8ef957d66e11ba9a2348703b931c89681ac5f)
preserve recovery. Normal-object restoration passed. Actual native Qt/playback
acceptance remains unsatisfied; this launcher correction is not a playback fix.
Run42438592554/job128602810253 (a23f477c866fb2fd45a207fd6fb07b1a1bf142c9)
opened the actual Qt redesign, paused/seekable VLC playback and subtitle menu.
The embedded-subtitle test incorrectly also exposed its matching mux-input
sidecar; that input is now outside the playback directory. Watch5691 closed1
after cache/artifact13601270401 preservation (SHA256
26a92a34bfd04d88358e00a863a67e0ad038f8367547618ff7fc06f358639ec4).
Inspection of native capture871c03dfd1024205be153725cdc22116 exposed a local-network
permission dialog covering the picture; stderr traces it to unconditional ML
Bonjour/UPnP/SAP startup. Qt also failed its 3.0 Core probe and selected software
rendering on Cocoa. The cohesive correction enables ML network discovery only
for configured/explicit network roots and requests Cocoa's supported 3.2 Core
profile. Actual repaired picture/workflows remain required; the obscured capture
is not picture acceptance. Bounded artifact-member retrieval validates selected
members only, not the complete package digest.
Continuation42440467166/job128608441252 (b2946aba20caf48a65f6ce496050324db792cf02)
restored cache ending42438592554 and compiled the corrected Qt graphics probe.
The ML translation unit then failed because its new exception handlers omitted
the explicit medialibrary/filesystem/Errors.h include; that include is added.
Watch62479 closed1 after retaining cache ending42440467166 and artifact13601403315
(SHA256d911bfbaf6e841d2b06539914df69c6d304593b9df73ed0e20a55100fee74fac).
No native player ran on that failed compile. Installed Homebrew metadata
collection itself passed. The next pass also recovers each normal ZIP/DMG app
in isolated runner storage, verifies exact bundle identity/signatures and runs
normal Qt playback through natural EOF; these format checks are prepared,
not yet native-verified. Spent local inspection/test files were retired through
transaction967e2a31684622d6aeefaf279133b2db (96 members/458,199 bytes, no residuals).
Temporary fixtures underE:/Temp/vlc-native-desktop-20261108/package-checks were
retired after their test consumer exited (57members/10,985bytes, no residuals).
The Intel job128558356606 found libplacebo7.360.1 on its native image, below
MPV0.42's required7.387.0. Linux x86 job128558356559 found the missing GLAD2
submodule in the source archive; Linux ARM job128558356675 confirmed the same
GLAD failure. Native input pins now include upstream
libplacebo7.387.0 plus its exact GLAD/fast_float/Jinja/MarkupSafe submodules;
these fixes remain pending native execution. The initial matrix inadvertently
included every target; its selector is corrected to run only the requested rows.
The port includes native library identity checking, OpenGL view/context ownership,
native audio gain/mute, engine selection and the shared floating-player QML.
These paths are implemented, not yet native playback-verified. Package dependency
closure, source/licenses, actual rendering/handover and each format's installation
acceptance remain internal completion blockers. No tracked deferrals; one ACTIVE
implementation stage only.

| Stage | Status | Acceptance satisfied | Acceptance remaining | Blockers/deferrals |
| --- | --- | --- | --- | --- |
| M15 Native desktop engines and packages | COMPLETE | Application608ac3c4/upstream72d7d1e qualified across Windows x64, both Mac architectures and Linux x86_64/aarch64. All required package formats, actual installed lifecycle/data preservation/removal, both-engine native pictures/workflows, clean exit, complete corresponding sources, symbols and runtime/license/architecture audits pass. Compiler-free Linux continuations preserve exact runtime bytes. M15-reconciliation-608.json binds the inspected receipts. | None. | No current acceptance blockers or deferrals. Historical unreproduced Intel shutdown fault is disclosed without a cause/repair claim; direct user instruction rejects a blanket release hold. |
| M16 Integrated desktop release | COMPLETE | Normal1.1.12 published across all five native targets; all35 independent downloads hash-verified, fresh delivered Windows lifecycle and actual-picture reuse reconciled; retained native/weekly binding, README references/screenshots and transactional retirement verified. | None for this delivery. | Historical Intel incident disclosed; M6 native cleanup limitation remains explicitly recorded. |

Upstream sync requested8 November after deployment-pipeline repair. Fetch
verifies origin Darkaxt/vlc, upstream videolan/vlc and upstream default master.
The normal-package recovery/reuse gate passed in run42444922876. The working
branch now integrates all97 missing commits through
upstream2cb78ca89c016df5b15b4f421d8b11e3253cb1a7 by normal merge history;
master remains at the independently verified Windows1.1.11 delivery. M15 remains
the sole ACTIVE stage. Integrated native/Windows qualification is still required
before final publication. The application version is reserved as1.1.12 before
that qualification, avoiding a later version-only rebuild.
The pinned delta includes AOM3.15.3 and Qt rendering/model changes: preserve
unchanged caches, update only affected dependency bindings and repeat affected
acceptance against the final integrated revision.

The prepared Homebrew provenance collector retains each installed keg's actual
recipe, install receipt and SBOM with hashes, separately from the unchanged
compiler-cache key. A focused read-only SDK preservation check passes. Native
collection and complete corresponding-source/license assembly remain required;
the current API formula metadata alone is not an installed recipe snapshot.

Preserve historical M6's exact native-cleanup limitation. S9 Rust has not started.
Creator contact remains pending until usable macOS delivery; the selected X
conversation was read and released without composing or sending a message.

**7 November stabilization logging: M14 — COMPLETE (R110); normal1.1.11 delivered.**
Windows automatic local diagnostics default on, with saved/CLI opt-out and
user-managed explicit destinations. Retention keeps today and the preceding two
UTC dates, pruning on launch/day/size rotation, capped at eight4MiB files.
Native production-header retention/concurrency and real-player default/off/
unwritable cases pass. Stable startup timing avoids the Windows initialization
clock switch; preparser and cachegen remain opted out. Full30s startup attribution
is still unknown; this release supplies evidence, not an unproven startup cure.
VLC playback, MPV SDR/P5 picture, all four independently retrieved assets,
417 stripped PEs,410 plugins/603 modules, profiles, native retained/weekly binding
and superseded1.1.10 retirement pass. Normal276/run85 closed0/group empty;
private mounts released. Next normal pipeline directory0086. Current player:
`D:/VLC-Redesign/releases/1.1.11/Modern-VLC-Fork-1.1.11-win64-portable/vlc.exe`.
[R110 reconciliation](resources/m14-1.1.11-verification.json). No M14 blockers or
deferrals. Historical M6 native-cleanup capability remains parked; S9 not started.

**7 November delivery: M13 — COMPLETE; normal1.1.10 is published and independently verified.**
R109 ships a native index for the exact410 stripped plugins, with matching ZIP
timestamps, native603-module parity, relocation and changed-plugin validation.
Native core initialization/teardown measured about0.52s indexed versus1.0–1.6s
unindexed. Cold-profile window-show observations were2.812→2.281s (VLC) and
3.500→3.172s (MPV); these are not first-paint measurements and do not establish
the cause of the entire user-reported10+s first launch. No OS caches were flushed.
All four assets were independently retrieved and checked. Downloaded VLC starts
without cache generation, plays and exits normally; normal MPV SDR/P5 actual
presentation and downloaded lifecycle pass. Existing profiles are unchanged.
Normal271/run81 and read-only272 closed0/group empty/private mounts released;
the weekly task binds1.1.10 and the next native pipeline directory is0082.
Superseded1.1.9 entry/assets/local packages and exited intermediates are retired,
with tags/history and read-back G: evidence preserved. Current usable player:
`D:/VLC-Redesign/releases/1.1.10/Modern-VLC-Fork-1.1.10-win64-portable/vlc.exe`.
[R109 reconciliation](resources/m13-1.1.10-verification.json). No M13 blockers or
deferrals remain. Historical M6 cleanup capability remains parked; S9 has not started.

**7 November delivery: M10 — COMPLETE; normal1.1.9 is published and verified.**
Tag `redesign-v1.1.9` binds `dbb446b6ccb8619d46ba2244ac12bd4f3eb88e32`.
M7/M8/M9/M11/M12 and their integrated R97–R108 outcomes are COMPLETE under the
explicit taskbar-size scope revision. The normal optimized package, complete
source, matching symbols and checksums were independently downloaded and checked;
native VLC and MPV lifecycle pass, with actual normal SDR/P5 picture evidence.
Protected profiles remain unchanged. Local usable player:
`D:/VLC-Redesign/releases/1.1.9/Modern-VLC-Fork-1.1.9-win64-portable/vlc.exe`.
Normal268 and read-only270 closed0/group empty/private mounts released. The weekly
automation now binds1.1.9/native ext4 inputs. Superseded1.1.8 release/assets/local
packages and exited Windows intermediates are retired; Git tags/history remain.
Raw acceptance evidence is archived/read-back on G: with a compact local index;
release folders contain deliverables and compact verification, not test runtimes.
M6's historical native-cleanup backend limitation remains BLOCKED as recorded;
no Linux deletion bypass or Rust stage was started. See the M10 delivery ledger.

Historical M8 contrast implementation checkpoint:
The user reports the current remaining issue is muted controls blending into the
bright video. Apply bright original glyphs on compact translucent dark backing,
preserving focus/hover/pressed feedback. Native geometry repair below passes;
do not repeat unchanged geometry qualification solely for this palette delta.
The user confirms dragging and hover work. The subsequently reported Restore
defect came from VideoSurface retaining local geometry while another surface
changed the shared renderer. Provider attachment now invalidates full state.
Diagnostic76 from7c8396f400189acfefd40892c9d65b05494c9641 closes0/group empty,
private mounts released, no max/OOM events. Both engines at100/150/200% pass
full hover/drag/seek/queue workflows and compact/expanded repeated restoration:
the published main size/position equals the actual surface at each DPI. Profiles
are unchanged and every player exits0. Review launchers now bind runtime-restore;
normal-desktop miniplayer and restored-main pictures remain externally required.
No compilation is running. See resources/m8-1.1.9-verification.json for bindings.

Historical hover checkpoint:
Diagnostic75 from0addc211e9df5857ae3d7802cd888c544bef006e closes0/group empty,
private mounts released, no max/OOM events. Both engines at100/150/200% pass
compact/expanded playing/paused hover enter/exit, metadata/header/empty-queue
drag dispatch, seek exclusion, queue actions and restore; protected profiles are
unchanged and every owned player exits0. Preserve the unsupported-opacity client
failure and short-fixture natural EOF separately; same-binary resumed evidence
passes. The longer retained synthetic fixture removes the EOF race.
The previous source-bound ordinary review was `floating-m8-review/runtime-hover`; its
launchers use an isolated profile and600-second synthetic video. User launch and
actual composed-picture capture remain required because inactive Qt grabs do not
capture the separate video visual or prove physical Windows movement. M8 cannot
close and dependent M10 cannot start until that external observation passes in
both engines. No compilation remains running. No further consolidation finding.

The following repair checkpoints are historical:
The user confirmed MPV floating video works, then reported that the expanded
queue could not drag. Its header has no drag handler; only the picture does.
The toolbar also inherits24-unit glyphs instead of the reference's smaller,
muted icons beside the item-count text. Repair these as one R103 change, then
verify real queue interactions, native drag dispatch and original-style rendering.
Desktop controls remain prohibited; actual composed picture evidence remains
separate. R105/M9 stays COMPLETE and unchanged except the shared button's
default-preserving configurable glyph size.
The subsequent review clarifies that video dragging works in both compact and
expanded modes; the gap is surrounding UI coverage, not a demonstrated native
move failure. Use one card-wide drag owner for text/background, retain seekbar
and control grabs, and disable list flicking when the queue fits. The affected
check includes compact/expanded metadata, header, empty queue and seek exclusion.
Diagnostic74 from8601fa088416d1853b460b7a99fbff270a342877 closed0/group empty;
both engines at100/150/200% pass those gestures, queue actions and preserved
profiles. The user additionally reports hover controls missing during playback.
VideoSurface accepts hover before the ancestor handler, unlike the main player's
surface-owned hover tracking. Apply that same ownership to the miniplayer and
verify enter/exit while playing/paused in both queue states before M8 closure.
M7 is COMPLETE under the user's explicit withdrawal of further taskbar resizing.
The current blue MPV running button was captured and inspected by the user;
its native icon and Shell resource/identity are verified. The10–15% enlargement
was not achieved and the failed numeric size comparison remains false, preserved
at `D:/Temp/vlc-s8-taskbar-style-1.1.9-20261106/taskbar-review/result.json`.
No further enlargement experiments or review launches are required. R97/R98/R100
retain original artwork, engine identity, independent saved palettes and native
DPI evidence. R99 README now includes the credited Figma/YouTube comparisons
and actual synthetic-audio seekbar scope capture with per-file provenance.
R102 passes both engines at100/150/200%, restart/direct file/HTTP/folder,
main/library transitions and no database/indexing. R104 passes all four live
in-bar modes, inversion, seek/pause/reset/disable, no-audio and engine handover;
the original visualizer/EQ dropdown icons also pass native rendering inspection.
Evidence: `inversion-m7-native/result.json` and
`visualizer-options-native/result.json` under the retained M7 native root.
Their owned players exited0 and protected profiles match. Diagnostic63 closed0
with Linux group empty/private mounts released; no build remains running.
M7 closure assessment found no additional required abstraction or refactor.
M8 owns R103: real floating video on minimize, Figma compact/queue/hover/seek/
metadata/replay controls, both engines, monitor bounds and restore/dismissal.
Diagnostic65 from `9da1ae6ef4c4c8eec24fd761692dea1bb828cac6` closed0, with
Linux group empty, private mounts released and no max/OOM events. It repairs
diagnostic64's incorrect Qt title signal. The first native M8 case failed:
main-window minimization and playback continued but no floating window opened.
Its snapshot proves the visualizer's "Disable" row is selected; the existing
hasAudioVisualization getter incorrectly counted any selected row as active.
Correct the getter to exclude row zero and resume affected Qt acceptance.
Preserve `floating-m8-native/result.json` and its original failure evidence.
This earlier failure is historical. Current native workflow evidence passes; actual
composed-picture verification remains blocked as recorded above.
Diagnostic66 closed0/group empty after the disabled-choice correction. Its native
case progressed into floating composition, where Windows returned E_INVALIDARG.
The floating target was being assigned a root from the main window's different
device. Bind the root to the floating Qt device, share only the video child,
and commit mutations on each owning device. Preserve the original native failure
in `floating-m8-native-eligibility/result.json`; its exited runtime copy is retired.
Diagnostic67 closes0/group empty and opens the floating window. Native evidence
confirms seek submission/preroll; VLC's non-seeking paused clock is intentionally
stale, so acceptance checks the selected UI point followed by resumed real time.
The next pass verifies pause/seek/queue/resize/restore/reopen, then exposes main
auto-raise on next input/vout. Suppress only those automatic raises while floating;
explicit user Restore/Raise stays intact. The old checker also incorrectly awaited
an MPV-only snapshot key in VLC; use its actual playback state and video tracks.
Preserve both failed observation records, including supported cancellation and
native exit0; no user window or desktop was controlled.
M9 player-panel Figma parity (R105) is COMPLETE. Original selected two-tone
artwork, reference control/group/slider/footer styling and real VLC/MPV timing
bindings pass native100/150/200% acceptance. Actual Qt captures were inspected
against the supplied Figma panels, and README includes a source-bound comparison.
[Verification](resources/m9-1.1.9-verification.json) records the original unexpected
minimize, scoped same-binary completion, truthful unsupported controls and clean
profile/lifecycle results. No production minimize workaround was added.
M10 normal1.1.9 release remains NOT STARTED until M8, M9 and newly requested
M11/R106 inline subtitle synchronization pass. M6's exact native
cleanup capability blocker remains parked; S9 Rust is NOT STARTED.

The following earlier M7 checkpoints are historical; current status is above.
Normal60 closed0/group empty (63a4ef6196a64cd68b2f95cac30e4e6c), reused409 plugins,
and passed stripped packaging/source/symbols, native VLC and actual MPV SDR/P5
presentation. Its scoped taskbar-button rebind ran once but did not fix the actual
pixel mismatch; remove that failed hypothesis rather than retaining a workaround.
The user also exposed the review launcher's `--no-media-library` branch into the
upstream UI. Correcting the launcher restores Figma; R102 additionally requires
fixing the application's capability-to-layout coupling. Record typed QML models
without creating a backend; instantiate/query them only when a library exists.
R102 source now keeps PlayerLibraryDisplay without a backend and lazily creates
only available library models; direct URL playback uses the native queue. The
both-engine/DPI/no-database acceptance remains incomplete. Diagnostic61 compiled
in476s, closed0 with group empty/private mounts released and no OOM/max events.
Its native run verified VLC disabled-library navigation at100/150/200%, Settings
and private-profile restart/direct-file/HTTP/folder playback without a database.
The compact video-to-library check used a full-library-only selector; the rendered
tree instead shows the correct compact library/mini player. Its checker is fixed;
MPV and the full return-to-video workflow remain required. R104's
normal60 inactive-desktop reproduction closed0 with resources released: the
visualizer starts but requests a second vout, rejected by the occupied Qt
compositor and handled by a separate window. Its output placement during video
is now specified as an animated effect inside the seek track. Original
four visualizer and18 EQ-preset icon assets are extracted from the canonical
archive and integrated through native-value mappings and the existing accent
colorizer; source/hash and bounded rendering checks pass, native dropdown
acceptance remains unmet. The replacement now has source wiring from a bounded
pass-through PCM observer on the held main-player audio output, through the
original VLC FFT, to the existing seek track; it requests no additional video
output or decoder. Spectrometer/scope/spectrum/waveform use the original option
icons, with explicit unavailability for MPV/no audio. DSP diagnostics establish
silence, tone frequency/amplitude, unchanged PCM, multichannel capture and reset;
the first real native spectrometer now produces changing PCM frames inside the
unchanged seek track with exactly one vout, and freezes on pause. The paused seek
observation was cancelled explicitly after a read-only snapshot showed submitted
seek0.285 with the old clock/sample image. The new filter listened to an existing
seek signal emitted only by jumpToPos; the position setter and core seek callback
now emit that same signal, so paused UI samples clear immediately without changing
native seek semantics. Full four-mode, inversion, seek/disable/handover and MPV
acceptance remains required; no failed overall result is relabeled as passed.
Probe logs/results and isolated profile are retained
outside its spent copied runtime. No further compilation before these coherent
repairs are integrated. The class-icon diagnostic rules out Qt's class icon as
the old MPV image source (it is the generic class icon); current WM_GETICON pixels
contain the derived MPV artwork. One teardown read was rejected and is retained
as a diagnostic limit, not a failed player lifecycle: native exit0/resources
closed. Source now corrects the documented metadata ordering during runtime
changes by clearing only the owned window's explicit AppID before its relaunch
metadata, then restoring the same stable engine AppID. The old rebind mechanism
remains removed; actual taskbar pixel acceptance is still unmet. The existing
volatile passive-window option now retains APPWINDOW alongside NOACTIVATE so
normal package taskbar checks can run without focus or desktop controls. The
diagnostic61 private placement and actual offscreen MPV picture passed, but no
taskbar button appeared. Native Show events establish the reason: Qt replaced
the style and discarded APPWINDOW after the earlier identity update. Source now
sets/preserves both flags together in the existing Show/STYLECHANGING policy,
removing the redundant taskbar-widget style mutation; this scoped lifetime repair
still needs its incremental assembly and actual button pixels. No Shell/pin/cache
mutation or normal interactive-window policy change was introduced.
The diagnostic62 no-library workflow also passes both engines at100/150/200%,
Settings, restart/direct file/HTTP/folder, no database/indexing and video/library
mini/return. A checker previously clicked MPV Back during OPENING; it now waits
for actual paused/video readiness before testing the playing-video browse path.
Evidence is `inversion-m7-native/result.json`, including exact hash-bound reused
completed cases and preserved false historical results. Protected profiles match.
Normal59 qualification passed, but its user-opened actual taskbar capture still
matches the pre-optical icon (old48-to36 RGB error5.59 versus new48-to36 error29.24).
Both actual HWND HICONs and both Shell file-icon extraction routes contain the
new artwork; the Shell file-cache indexes are distinct. No pinned shortcuts or
second VLC process explain the stale group. R98/R100/R101 therefore remain
unmet. The tested ITaskbarList DeleteTab/AddTab hypothesis failed and has been
removed from the working source. Preserve AppIDs, pins and global caches while
tracing the actual group image; do not retain or repeat the failed mechanism.
The user's normal-window review confirms the colored taskbar icon is present.
R101 adds the requested optical size/edge correction before final publication:
derive display frames from the256px original after removing only transparent
padding, preserve the extracted originals, and apply the same artwork everywhere.
The first taskbar checker incorrectly compared only native ICO sizes against a
36px Shell rendering; its captured pixels/failure are retained. Fix the reference
scaling, not its error threshold. Normal57 remains valid pre-R101 evidence and
unpublished; no stale package may be released after this added requirement.
Diagnostic58 (`baaeddc12f10406082832b835c7c9ee9`) closed0/group empty, with
released private mounts and no memory/OOM events. The larger frames pass actual
header/idle/window/Shell-resource checks at100/150/200% and the complete separate
engine-palette workflow (`engine-icon-pixels-optical/result.json` and
`engine-accents-optical-quantized/result.json`). Preserve the failed checker:
30 near-white pixels had only one RGB level of chroma, making hue unstable;
visible chroma still uses the unchanged hue tolerance. The failed assertion kept
a Pillow ICO handle open after player exit0; the isolated profile is hash-verified
in its recovery record. No native player remained. Normal59, refreshed package
qualification, actual larger taskbar pixels and publication remain required.
The user's later R100 request adds independent saved engine accents and matching
custom-colored app/taskbar artwork to this same stage. Existing1.1.9 packages are
unpublished qualification output, not delivery. Their native playback passes;
passive offscreen presentation passed but intentionally created no taskbar button,
so R98 visible-button acceptance remains unmet. No visible user-window launch or
Shell cache/pin mutation is authorized by that failed proof. Complete R100 before
one coordinated affected acceptance/normal release pass. The earlier hue-only
check proved replacement but missed the wrong dark-purple source; preserve it
as limited evidence, not visual acceptance. No other stage is activated.
Integrated4076261 passes separate VLC/MPV palette Save/Cancel/restart/default
restoration, all12 menu accent hues and visible default purple details, original
and custom MPV header/idle pixels, native HICON and Windows-readable generated
Shell resources. Default extracted artwork also passes100/150/200% actual Qt
pixel comparison. Protected VLC/Nuvio profiles remain unchanged; owned players
exit0. Evidence: `engine-accents-fit/result.json`, `engine-icon-pixels-accent/result.json`
and `engine-accent-unit/result.json` under the M7 native root. The first palette
attempt was rejected before Customize dispatch because its small viewport clipped
the target; its failure/exit0 is preserved. The corrected viewport applies before
opening the menu. Actual taskbar-button pixels and final normal delivery remain
unmet; these native property checks do not close R98.
R97–R99 are authorized by the user's installed-MPV icon/taskbar report and
subsequent README request. After functional acceptance, update actual-player and
Figma side-by-side screenshot references/credits before final delivery.
Prerequisite normal1.1.8 is independently verified; M6 remains BLOCKED only on
its native cleanup capability. This is the sole ACTIVE stage, with no Rust work.
The running1.1.8 player changes its HWND icon but has no explicit Shell AppID or
relaunch icon. Previous acceptance only inspected WM_GETICON and did not prove
the taskbar group. The local MPV202611051247 PE has one icon group with original
16/24/32/48/64/256px payloads; extraction preserves every payload and modifies
neither installation. Complete the icon resources, native/Shell lifecycle and
packaging together, then verify both-engine switch/restart, DPI artwork and actual
taskbar presentation before a single normal1.1.9 release. Preserve live user
windows/profiles and existing pins; no desktop input or icon-cache reset.
Build239/run51 passed optimized Qt assembly in170.8s (whole managed operation201.8s),
closed0/group empty/private mounts released. The complete native workflow then
reproduced the pinned Qt image-format limitation: direct ICO decoding is not
supported. Its failed result remains at the task root's `engine-icons/result.json`;
owned player exit0 and protected-profile preservation pass. Preserve the original
ICO for Shell and use pixel-identical decoded native-size PNG frames for Qt;
no SDK/dependency change is needed. MSAA read-only taskbar enumeration also
identifies the existing VLC running group, which UIA's pane-only tree omitted.
Required gaps: repaired Qt artwork acceptance, Shell visible-button acceptance,
README refresh and final delivery. No tracked deferral. Read-only extraction
and HWND/Shell inspection use `E:/Temp/vlc-mpv-icons-1.1.9-20261106`.

PNG240/run52 passed; its nine real handover/restart/idle workflows at100/150/200%
preserve profiles and actual HWND/Shell properties. Visual comparison rejected
the24px texture being scaled at high DPI despite selection of a larger source
frame (mean RGB errors14.9/14.4 at150/200%). DPR241/run53 then proved physical
decode sizing exposes Qt6.8.3 IconImage's automatic Pad fill-mode override: it
crops the high-DPI PNG. Qt's `qquickiconimage.cpp` source confirms this mechanism.
Use plain Image for the colored raster emblem, with physical decode size and
PreserveAspectFit; keep existing tintable SVG controls unchanged. The native
PNG pixel assertion remains failed until the corrected actual pixels pass.
Original failed checker/format/pixel evidence remains retained; no product crash
or build failure is claimed. Unchanged handover/storage/Windows identity evidence
is reusable; verify the affected actual header/idle pixels once at all three DPIs.

Raster242/run54 completed0 with an empty Linux group, no OOM and released private
mounts. Corrected plain-Image header and idle artwork now pass actual pixel
acceptance at100/150/200% against the original extracted frames, with protected
profiles unchanged and all owned players exited0. At150%, the capture's measured
half-pixel origin is accounted for deterministically; the old magnified/cropped
renders still fail the unchanged detail threshold. The rejected enlarged image
remains historical failure evidence. Selected actual empty-player screenshots and
the user-provided Figma menu comparison now accompany the README credits (R99).
Remaining: actual Shell taskbar-button pixels, normal stripped qualification,
publication and independently verified1.1.9 delivery. M7 stays ACTIVE.

**6 November current reconciliation: normal1.1.8 delivered; M6 BLOCKED only on native cleanup.**
R90–R95 pass complete native workflows and are published in
[normal1.1.8](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.8)
from `4c8c98e6a269b852afc8f40e362580172f303ff9`. The four assets were independently
downloaded and verified. Native VLC picture/EOF/release, MPV SDR/P5 actual
presentation and media/engine workflows pass. Downloaded MPV lifecycle was
checked separately; its presentation evidence is reused only through identical
whole-package hashing. No actual picture is claimed for the inactive downloaded
MPV run. Font navigation, still-image/video/animation replacement, saved engine
selection, actual HWND title/HICON and two-tone accents pass. Wizard layout and
navigation pass at100/150/200%; VLC/Nuvio profiles remain unchanged.

R96 native ext4 migration, retained build and weekly binding pass. Normal236
`c08d05c518ae4dcab33b604ddfed06f9` reused the original SDK/MPV/codecs/objects and
409 unchanged plugins, with `-O3/-g0`, NDEBUG and QML debugging disabled. Qt
compile/link took105.6 seconds; the entire managed Linux operation took267.3
seconds. It exited0 with an empty group, no OOM and private mounts released.
Read-only237 `b028ce36e0314fb6abfd7eb1522dc809` verifies clean source, configured
inputs, all417 stripped PE mappings,410 plugins and exact codec/runtime bindings,
without another build. The existing weekly schedule/status is preserved and now
uses `VLC-Build-20261106`, `/toolchain` and the1.1.8 symbol carrier. Evidence is
retained at `D:/VLC-Redesign/releases/1.1.8/verification`.

Windows retirement passed: three signed transactional cleanup applications removed
35,436,609,671 logical bytes, with zero exclusions/errors. The old NTFS toolchain,
old runtime/pipeline mirrors, task scratch and obsolete local1.1.7 are gone.
The older remote release entry/assets were retired; its Git tag/history and
verified recovery archive remain. An initial overlapping-root review failed before
ticketing or deletion; its diagnosed duplicate-key boundary is retained, and a
new disjoint-root review/inspection/application passed. Current runtime/pipeline,
native compiler objects, source inputs, private fixtures and1.1.8 are preserved.

Remaining R96 acceptance is native spent-output retirement through the installed
transactional helper. A concrete helper limitation blocks removal of
1,587,759,102 logical bytes of spent native output: installed cleanup0.9.0 supports
Windows handle deletion and Android, rejects UNC paths and has no native Linux
backend. Read-only238 `cb28bc8f95ce40cab4da485c80d9fa18` inventoried
`/toolchain/scratch/runtime`, `/toolchain/scratch/compilation` and
`/toolchain/scratch/preview-1.1.8/normal-symbols`; it exited0/group empty with
private mounts released. No native deletion was attempted. A supported native
transactional backend is the resolution condition; do not substitute `rm`, UNC,
drive mappings or deletion of the active VHDX. This blocks M6 closure, not the
already verified1.1.8 delivery. [Reconciliation](resources/m6-1.1.8-verification.json).
No operation remains running. Required deferrals0; S8 COMPLETE; S9 NOT STARTED.

Earlier checkpoints below are historical. Their pending/paused descriptions apply
only to the recorded operation, not the current delivery or execution state.

**6 November: M6 execution resumed for authorized R96 storage migration.**
R90–R95 and final1.1.8 delivery remain assigned to the same sole ACTIVE M6 stage.
R96 is necessary recovery/integration work before compilation resumes: freeze
and copy the current pinned cohort once; import a VLC-only WSL2 filesystem at
`D:/VLC-Redesign/build/wsl-native-20261106`; verify contents/symlinks/object and
input mtimes, unchanged configure inputs, native ext4 execution and measured
metadata/header/preprocessor performance; then resume run44 under its original
pipeline identity with the exact225/137 interruption report. Keep the existing
resource limits and one job, use native files without the Windows-header RAM
cache, and observe host I/O/memory. The existing NTFS cohort is rollback, not
another compilation destination. Preserve the current Windows checkout, dirty
test/doc changes and untracked AGENTS.md. Storage copy/content/configuration and
bounded equivalent filesystem checks now pass; native player acceptance, normal
delivery, retained/weekly binding and legacy retirement remain pending. No
external blocker or tracked deferral is claimed.
No second ACTIVE stage, dependency reinstall, whole-WSL stop or premature
release is introduced. The earlier explicit-pause record below remains history.

Current acceptance producer is `c9fbd50e4dd3b1f2e222a1ff957005a20537fca3`.
Managed235 (`afa2749d350546a7831e4c28fa1ef7e4`), pipeline49, completed0
with an empty cgroup, no max/OOM events and private mounts released. Its affected
Qt compile/link took27.0 seconds; the full managed operation took59.2 seconds.
Full media/engine acceptance and100/150/200% wizard navigation now pass at
`D:/Temp/vlc-s8-preview-1.1.8-mpv-photo-20261106`. A checker-only animation
observation was corrected: the pinned MPV sparse GIF clock reports actual frame
PTS6.0, not a continuous6.2 sample. Independent native rendering at6.0 confirms
the second frame; the original failed result remains retained, passed VLC cases
were reused, and no production change/rebuild followed that checker repair.
Cached/corrupt font acceptance and main-agent inspection of the actual native
wizard/artwork/accent captures now also pass. Protected VLC/Nuvio profile
snapshots are unchanged. Normal stripped assembly, delivery verification and
the retained native weekly binding remain pending. The scoped closure review
found no additional abstraction or refactoring required for R90–R95; existing
font, engine, settings, icon and build ownership paths remain authoritative.
No new dependency, compiler flag, stage or external blocker was introduced.

R96 migration execution: original snapshot227 was scoped-stopped after its
complete prefix was independently recovered and content-verified. Request228
`0bdd72532c6e4f6d8de1e9c730321ecb` completed the remaining traversal,
preserving the verified78,194-entry prefix and original run44 objects. The
snapshot reader now uses one metadata lookup and fixed numeric ownership;
the stdlib's repeated filesystem/user lookups were measured before this repair.
A43,898,880-byte prerequisite image was selected from the pinned snapshot;
Windows imported only this small bootstrap. Full restoration229
`6e46abebad6c4c36bce4766b2b893d99` and verification230
`b87d98bb1b5644aead89635dccb2f886` completed0/group empty. Every173,649 entry,
23,660,168,873 source bytes, non-platform file/link timestamp, link and configured
input matched; private mounts released. Native binding
`83d35faf-0581-4379-97be-4484c904eed4` identifies the ext4 `/toolchain` root.
The256-header workload improved23.69x and identical Windows-header preprocessing
improved9.87x (7.50s to0.76s); these bounded measurements do not predict full-build
speed or establish the historical freeze's cause. All original VM/cgroup limits,
Ubuntu/Docker/default bindings and `.wslconfig` are unchanged. Exact reviewed
cleanup `e8af615ceda22b21d030bd5b56bc9a1e` removed four spent migration TARs,
47,981,839,360 bytes, with0 exclusions/errors; manifests/receipts and both
toolchains remain. Managed continuation231
`8bf1849c8bcb40eabaa5b0bf3b2fa1e9`, original session53009, completed the interrupted
player step as pipeline attempt45 on ext4, one job, preserving all SDK/MPV/codec
objects and409-plugin reuse. Qt compile/link took343.3 seconds; the managed
operation completed0/group empty, no OOM, and private mounts released. The
original `/work` paths remain inside the private pinned chroot.

R91 acceptance caught a real photo classification defect before publication:
the separate preparser retains its ten-second metadata; the untimed playback
demux reports zero length, which core replaces with that cached item duration.
The GUI incorrectly required a nonpositive player length. Read-only packaged
DLL probes verified the instance option becomes minus one after Qt starts;
the native JPEG has no seek capability. Preview classification now follows the
effective instance policy and playback capability, preserving timed options.
Original failed native acceptance and cancellation evidence are retained at
`D:/Temp/vlc-s8-preview-1.1.8-20261105/media-previews`. M6 remains ACTIVE:
fresh complete native feature acceptance and final1.1.8 delivery are pending.

Native repair232 completed0/group empty with no OOM; affected Qt compile/link
took55.7 seconds. Fresh R91 classification and hidden controls pass. R94 then
failed at the actual HWND title: Qt reported `still.jpg — VLC Media Player`,
while Windows read `still.jpg — VLC Media Player - VLC media player`.
The pinned Qt `QPlatformWindow::formatWindowTitle` appends the application
display name unless the requested title ends with that exact case-sensitive
name. Aligning the existing display name with the selected engine resolves the
underlying mismatch; actual title/icon/switch/restart acceptance remains required.
Failed checks remain false and their owned processes exited0/resources closed.

R94 native title and actual HICON now pass. The complete photo/PNG/video and
animated-input workflows also pass their affected checks, including photo
survival beyond11 seconds. Checker-only focus targeting, visible repeated-icon
selection and a three-frame GIF observation fixture were corrected without
rebuilding production. R92 then exposed a real idle-switch regression:
`completeEngineSwitch` re-emits STOPPED after clearing the switch guard, so
MainInterface returns to the library and destroys the centered placeholder.
Preserve the original started state and only report a final stop for an active
handover; an already-idle engine change must retain its player view. This same
M6 acceptance criterion remains an internal advancement blocker until verified.

R92 idle switching and the complete VLC photo/replacement/animation, native
branding, restart/explicit override and timed-image EOF cases now pass. MPV's
photo case exposed its forced lavf/image2 blacklist. Read-only native probes of
the unchanged pinned DLL confirm `mf` decodes JPEG, but the video libplacebo
filter emits no single-frame output. Native mf plus its unfiltered image path
renders correctly; target peak203 preserves the synthetic JPEG patches within
one channel value, whereas the video peak100 brightens them. Apply these as
entry-local image options after header/animation detection; the next video/GIF
restores the existing lavf/DV filter/peak100. No MPV/FFmpeg/SDK rebuild or runtime
pin change is needed. Native JPEG/PNG survival, video/GIF replacement and final
SDR/P5 presentation remain required before delivery.

**M6 Font navigation, media preview and engine identity: ACTIVE (5 November).** R90–R95 are newly authorized. Investigation identified unconditional theme/font/shortcuts navigation, VLC's ten-second image-demux default, a fixed centered cone, session-only engine selection and an unthemed amber Playback-tab SVG. M5 cleanup and delivery closure passed; only M6 receives implementation. Acceptance: available-font forward/back bypass plus unchanged missing/corrupt/download/fallback flow; untimed still-image behavior across both engines and image/video replacement, preserving animation and explicit timed playback; engine-aware centered/window/taskbar identity; saved engine selection and restart in both directions without changing a failed selection; theme-aware two-tone accents with original artwork preserved; one normal1.1.8 release with independent delivered-package verification. These implementable gaps block M6 acceptance; no external blocker or tracked deferral. No M5 criterion is deferred into M6. These new requirements are not delivered in 1.1.7.

M6 coherent source is integrated before compilation. Native checks cover both-engine photo survival/replacement/animation/timed override, centered and HWND identity, successful selection/restart/explicit override, rejected switch/failed save and actual two-tone icon pixels. Available-font forward/back/reopen checks use the real cached font service. Fresh acceptance remains pending. Reuse the verified Ubuntu-hosted private toolchain namespace and Qt-only409-plugin guard; preserve all SDK/MPV/codec objects, optimized flags and native state. Task control is `E:/Temp/vlc-preview-1.1.8-20261105`; sustained native/build I/O uses exact `D:/Temp/vlc-s8-preview-1.1.8-20261105` and retained `scratch-share/preview-1.1.8`. Cleanup transaction `b4da9d0b04c7eb47593c482da9cfea68` registers these exact outputs. This is an intermediate source freeze, not verified completion or publication.

**M6 execution paused at explicit user request (5 November):** the user reported a frozen Windows desktop and requested all chat activity pause. Supported gate stop cancelled only original225/request `b8aa2029e76d416b8770072015525a2e`; session68674 ended1 with Linux137, freshly verified `populated=false`, peak charged1,176,899,584 bytes and no max/OOM events. This is a requested cancellation, not a diagnosed compiler crash or explanation of the desktop freeze. Source freeze `278d9f346ce33fa95cee63c8b326334ac7caa080`, completed objects, run44 and test-only draft changes are preserved. The namespace-wrapper receipt was not refreshed by the forced stop; its previous exit0 is historical. Wait for explicit resume, then reconcile namespace/cache state and resume the same pipeline with the exact interrupted report. M6 remains ACTIVE with execution paused and all fresh acceptance/release criteria pending;1.1.7 remains the verified delivery. No new acceptance, normal assembly,1.1.8 publication, broader WSL stop or desktop action occurred.

**M5 Onboarding and interface shortcuts: COMPLETE (5 November).** R88–R89 are delivered in normal [1.1.7](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.7) from `e9caba476b64c27817ef935532d22921bae28f43`. The complete wizard capture/Unset/Cancel/Escape/conflict/reassignment/Finish/restart/failed-save workflow passes at 100%, with layout, capture cancellation and Finish/restart also verified at 150/200%; no Preferences or Hotkeys window opens. Interface shortcuts including Stream are searchable/editable; saved Stream dispatch passes after restart. The four-field appearance profile contract and separate live blur getter are preserved. Actual native layouts inspected; optimized normal artifacts, VLC/MPV SDR/P5 presentation, independent downloads, retained/weekly bindings and obsolete-output cleanup pass. [Reconciliation](resources/m5-1.1.7-verification.json). Blockers0; required deferrals0; S9 remains NOT STARTED. Earlier compiler/checker failures remain in retained original evidence; all unaffected completed checks were reused against identical production blobs.

**M4: COMPLETE — normal1.1.6 delivered and independently verified.** Tag `redesign-v1.1.6` binds application source `bf45ca9748427279b08b995755c52f164f78e60d`. Current VLC/MPV SDR/P5 presentation, safe placement, foreground/lifecycle, all417 stripped mappings, four downloaded assets, retained/weekly binding and exact obsolete-output cleanup pass. The user explicitly waived additional manual review of minor UI details; no new Record/control pixels are claimed manually accepted. R83–R87 reconcile under that authorized release boundary. [Evidence](resources/m4-1.1.6-verification.json). Blockers0; tracked deferrals0. S8 remains COMPLETE; S9 remains NOT STARTED. Historical checkpoints below retain their original meaning.

**5 November delivery instruction: target1.1.6.** The user requests full
publication now and declines further minor-UI review. Finish the current coherent
Record/blur-degree delta, bump the packaged application identity, run automated
release/native presentation checks, and publish one normal1.1.6 release with all
four assets and independent delivery verification. New manual UI review is
explicitly waived, not falsely recorded as passed. Earlier composed evidence
retains its actual source identity. M4 remains the only ACTIVE stage until final
delivery/retention verification completes;1.1.5 remains an unpublished candidate.

**M4 Settings and menu parity: ACTIVE (2 November 2026).** User authorized
implementation of the complete thirteen-category live Figma audit. This is the
only ACTIVE stage; S9 remains NOT STARTED. M2/M3 delivery remains historical
evidence, not acceptance of the newly identified settings/menu defects.

**5 November current repair (R83-R87): ACTIVE.** Normala8 compilation/linking
succeeded in214/run37; its completed-symbol-manifest guard failed before symbol
processing. Exact411 unchanged mappings were verified and seeded in a new symbol
directory. Symbol-only215/run38 completed0 without a compiler/linker, with417
stripped mappings and group-empty/mount-release evidence. The eight artifact/native
qualification checks passed. User-launched normal Settings now visibly shows
content blur and smooth corners, but its context Record icon is still magenta:
the SVG's#f0f token does not match the colorizer's#FF00FF contract. Preserve that
actual rejection and repair the asset; strengthen native icon-pixel acceptance.
The user also authorized R87's Interface blur-degree control. Finish both in one
cohesive change before any further build. Verify0/default50/100, Cancel, Save,
restart and both rendering paths; reuse unchanged evidence honestly. M4 remains
the only ACTIVE stage, and1.1.5 is unpublished.

The resumed SDR placement verifier stopped before launching: the user review
created portable/vlc/vlc-qt-interface.ini beside its executable, so the package
clone's empty-profile assertion correctly rejected it. Preserve the live review
and its profile. Subsequent native qualification must clone a pristine extraction
of the verified ZIP, never a currently running review directory. Original failed
preflight and earlier completed checks remain evidence; no placement proof or
actual-picture clearance was produced by that preflight.

**5 November current continuation (R83-R86): ACTIVE.** Source `80a891c4`
passed the combined native menu/engine/transport and sidebar workflows in both
engines. All31 declared video backgrounds were bound before presentation; the
MPV purple/header emblem and restored custom VLC accent were inspected. Native
session49106 closed0 and protected profiles remained unchanged. The exact normal
pipeline213/run0036 completed0; its terminal immediate/original plugin-manifest
assertion closed the controller1 and was separately reconciled against all417
stripped PE mappings without changing bytes or repeating compilation.

Normal qualification26288 passed package/source/symbol checks, native VLC with
and without the library, and fresh private SDR placement. Its actual SDR run
presented video and closed0 but failed all-window placement: the upstream acrylic
`Static`/`dummy` helper was observed at `[0,0,6,6]`. Do not repeat that input-desktop
launch. Source created the helper at the origin, showed it, then cloaked it.
The owned inactive `acrylic-host-probe` reproduces the origin placement and proves
that owner-bound placement plus cloaking before ShowWindow succeeds. Its process
closed0/resources closed, and its desktop never became the input desktop.
The cohesive repair changes only that helper's production creation/cleanup and
the passive observer/private placement check; all non-Qt plugin/SDK/MPV inputs
remain retained. Complete one same-mode incremental normal Qt continuation,
fresh whole-window SDR/P5 placement/presentation, actual composed menu/panel
pictures and final1.1.5 delivery. M4 remains ACTIVE; no deferral or second stage.

**4 November paused-overlay diagnosis (R83-R86).** Normal211
(`66f86108cd684ef7b46ba49cd1baec45`) was scoped-stopped after the actual gear-panel
capture rejected sharp video under its translucent fill. Its original session
closes137/group empty/no OOM; retained SDK, QtGui, MPV, codecs and409-plugin cohort
remain intact. No compiler failure, second stage or release is implied.
The user-launched observation player independently shows correct native region
metadata but sharp paused video; after the user resumes/pauses, actual captures
show the intended blur. The small Windows probe reproduces the exact late-copy
failure after ResizeBuffers without Present, and proves that binding the same
clipped background before the resize preserves its picture. Keep those receipts
at `native-player-panel-owned-profile/manual-observation` and
`panel-swapchain-probe/{paused-resize,early-bound}` in the existing D: task root.
Source now materializes the declared QML backgrounds and prebinds their native
copies before the vout's first presentation, retaining hidden instances instead
of allocating by currently visible ordinal. The combined native pass above now
covers this lifecycle; actual composed normal blur remains required.
R85 source uses the unchanged official pinned MPV gradient SVG and the sampled
reference purple#420042 as an effective accent; stored VLC/custom colors remain
unchanged. R86 uses Qt's outside-parent dismissal rule with the control bar as
the gear popup parent: transport retains the panel; Escape/outside/gear/another
panel dismiss it. The original captured layout root and geometry are preserved.
Startup/live engine identity, custom-color restoration and real Play/Pause
retention passed in the combined native workflow above. The remaining window,
actual composed-picture and delivery criteria remain internal acceptance blockers.

**Latest4 November normal826 review: REJECTED.** The user's actual screenshots
show mismatched native/painted radii with white edge pixels, a slow blank opaque
video context menu, absent content blur and classic cone artwork. Preserve
`D:/Temp/vlc-s8-settings-1.1.5-20261102/composed-rejection-826438e2/review.json`.
These are internal R83/R84 repair/acceptance blockers; no user approval is pending.
Current review now shows the intended underlying-content blur and clean Settings
corners; the exact source20265f45/Qt14387b62 WGC capture is retained at
`backdrop-review-native-current/composed-settings` with unchanged foreground.
The user confirms it works. This is diagnostic-source visual proof, not normal
release qualification. Context capture found the popup already closed; preserve
the user's root-menu screenshot and still inspect the submenu/normal package.
The same review exposes Record's magenta template color: the QAction bypasses
the existing ColorizedSvgIcon path. Archived Record variants are gray#8f8f8f
(default) and orange#d37918 (active). Route this action through the same palette
colorizer as adjacent actions. Normal210 was stopped before completion using its
exact owned ticket; exit137/group empty/no max/OOM, dependencies/objects retained.
This new bounded icon correction must be included before final normal acceptance.
Focused209 (`ec97458032ea41e39a46ec4196151eff`, source20265f45) now closes0,
Linux group empty/private mounts released, peak1715535872bytes, no max/OOM.
Current diagnostic Qt is14387b6263ad5075f8abb3266832691da44ba609ae1338f1b9202ef8deacaff6.
Original native session71930 now closes0: both-engine context/deferred-submenu,
live handover, real WASAPI volume and menu teardown pass. Complete Settings at
100/150/200%, icons and both-engine idle/customization/audio/video/EOF pass.
All three current category contact sheets, full General at each scale, Controls
and Playback at100%, the populated context bitmap and four idle/audio/video
captures were inspected. These establish widget layouts, not compositor pixels.
Current reconciliation is `native-content-checker-acceptance.json` plus
`native-content-widget-picture-review.json` in the existing M4 control directory.
Unchanged policy/playback/profile/preview/first-run/lifetime receipts retain their
producer identities; guarded source equality and fresh affected workflows bind
them to20265f45. No duplicate native acceptance is needed for this unchanged code.
The checker corrections are test-only: this Windows host rejects border-color
readback although setting it returns S_OK, and the context parent is VLCMenu,
not QMenu. The standalone border probe and original failed results are retained.
The attempted composed capture remains FAILED: its inactive-desktop preflight
finds missing WS_EX_NOACTIVATE on the test dialog, so no input-desktop launch or
capture occurs. Preserve `native-content-composed/private-metadata-fix/result.json`.
The user-started `backdrop-review-native-current/review-settings.cmd` binds the
current optimized diagnostic-source runtime with diagnostic transport disabled
and its own profile. It is a visual review input, not normal release qualification.
Normal package preparation and its exact actual composed-picture gate remain required;
neither native graph readiness nor QWidget PNGs qualify actual blur/corners.
Build207 (sourcee4d65439) closed0, group empty and private mounts released,
peak1718808576bytes, no max/OOM, with409 retained non-Qt plugins. Its first
complete menu workflow verifies real WASAPI controls and live MPV handover,
then rejects native content composition with E_INVALIDARG. Exit0 and protected
profiles are verified; this is a failed product acceptance, not a crash.
The standalone Windows API probe reproduces invalid existing-root parenting,
legacy-mode shared-thumbnail updates and restoration of a still-parented visual.
Detaching/reparenting in one commit, retaining ENABLE3D on updates, and removing
the UI child before restoration each return S_OK in that same probe. Apply these
ownership/protocol corrections together, then repeat affected acceptance using
only the changed effects object and GUI link. The repaired QtGui archive and all
other compiled objects stay retained. No SDK/codec/configuration rebuild is needed.
Actual native/composed acceptance and normal delivery remain required.
The focused208 continuation closes1/group empty without max/OOM before GUI
link: Qt's QStringBuilder expression needs materializing as QString for QVariant
property conversion. Correct that diagnostic label and resume the affected object;
the API protocol repair and all retained dependency/object inputs remain intact.
The12 passed underlying normal205 checks remain historical applicable evidence,
not acceptance of the rejected composed picture. A standalone retained-Qt probe
compares animation with direct popup presentation; it does not rebuild VLC/Qt.
The cohesive source repair is prepared: live app-window content beneath each
native UI, one exact DPR-scaled clip, no system acrylic tint/border/rounding or
Qt fade/roll substitute, deferred context submenus and MPV right-click dispatch.
Every Qt brand alias now uses the existing flat cone; the vector preserves all
original paths/transforms and rasterizes pixel-identically to the current app PNG.
The Qt integration patches only one backing-store implementation file, publishing
an opted-in typed RHI/swapchain pair; no header/API/ABI or global flags change.
Source syntax, bounded patch applicability and the icon comparison pass. Actual
native integration, composed picture/timing, affected regression workflows and
normal delivery remain internal blockers. Reuse the retained QtGui object graph
and exact409 non-Qt plugin cohort; no SDK/bootstrap or codec rebuild. M4 stays
ACTIVE;1.1.5 is unpublished and no later stage or partial release is authorized.

**4 November composed-window review: REJECTED; M4 stays ACTIVE.** The user
reviewed the current normal Qt63bb package, accepted the other Settings styling,
and again rejected jagged gray corners and absent content blur. Read-only live
inspection confirms a WS_EX_LAYERED raster window with a complex integer region;
DWM type3/S_OK did not prove the required picture. Repair actual composition,
then apply the same glass background to all application menus as now requested.
Hide empty reference disclosures in Library/Recording and every equivalent
category, preserving native Search. Trace the real volume widget with a real
audio output; the isolated visual launcher currently selects a dummy output.
The cohesive source repair, affected native workflows and bounded manual
widget/menu picture review now pass as recorded below. Normal stripped assembly,
fresh safe presentation and actual Windows-composited corners/blur remain
acceptance blockers; no release is running. Preserve the former rejected review
package and all applicable prior evidence until the qualified replacement exists.

**4 November idle/customization correction:** normal assembly has not started.
The user reported the music placeholder after leaving Customize Player without
media. Player.qml selected audio solely from the absence of embedded video;
require started audio tracks without video tracks and provide the black/cone
idle canvas. Build204 (`8daad442430e4df88f37fc51febbadb5`, sourcee5558c75)
closed0/group empty/private mounts released, peak1715175424 bytes, no max/OOM.
The complete both-engine idle/customization/audio/video/Stop/EOF acceptance now
passes. Cancel/Escape/Save show the cone when empty; paused audio keeps its
artwork. Four focused native pictures were manually inspected. MPV video pixels
are outside its Qt Quick grab and still require the normal presentation gate.
Original pre-dispatch target, MPV terminal-notification and clipped-viewport
checker failures remain recorded; only unfinished closed cases were resumed,
without rebuilding the unchanged binary. The canonical acceptance binds the
fresh idle proof and unchanged203 menu/settings/texture owners explicitly.
Normal optimized assembly, actual composed blur/corners and final delivery
remain M4 blockers;1.1.5 is unpublished.

**Build203 native/widget reconciliation:**203
(`0929686267e2488684f6fb180b5140a0`, session53743, sourceaa654113)
closed0/group empty/private mounts released, peak1715171328 bytes, no max/OOM.
The complete main/Recent/Profile/Playback/audio/subtitle/queue/native-command
workflow passes, including real WASAPI volume and live engine handover. Nested
native QMenus have composition-only D3D surfaces, no integer regions or legacy
layered bitmaps, and the smooth-corner preference. The separate quit-with-menu-
open check initially hit its own clipped default viewport before Settings
dispatch, then resumed only that closed case using the reference viewport; exit0
proves callback teardown is repaired. Preserve the original failed checker result.
Six successful202 workflows retain their original producers/hashes under the
bounded owner-only source guard. Seven affected Settings pictures and ten menu
pictures were manually inspected, using an already settled queue capture rather
than its transition-start frame; this is explicitly not composed blur evidence.
The normal placement observer also records immediate native ancestry, accepting
DirectUIHWND only as an observed same-process child of the exact System32
InputSwitch indicator. Fresh normal SDR/P5 placement remains required. Keep M4
ACTIVE until the normal/composed and final delivery gates pass.

**Build202 affected reconciliation:**202
(`c2d6271488f44e3497ee53996dcb6877`, session28450, source2a9ec390)
closed0, group empty/private mounts released, peak1713422336 bytes, no max/OOM.
The retained-object green probe now measures attach1/detach0/old-window0/new1/
final0. The thirteen-category native composition survey, complete affected
Settings input/save/restart at100/150/200%, both-engine sidebar transitions,
first-run teardown and actual reported-media preview workflows pass. The native
menu workflow reaches real WASAPI volume, live engine switching and all Quick
panels, then its new checker wrongly reads a visibility field absent from the
already-visible widget list. Its resulting quit with the native commands menu
open exposes a real teardown access violation in VLCVarChoiceModel's callback
removal. Preserve the closed failure and dump. The parentless Preferences dialog
survives DialogsProvider destruction and keeps interface callbacks after the
interface-close cleanup returns; destroy that owned dialog before releasing its
interface dependencies. Correct the checker and require quit with the native
menu open. Reuse202's unchanged successful workflows under explicit source
guards; repeat the affected complete menu workflow after this cohesive repair.
Actual composed normal-package blur/corners and final delivery remain required;
M4 stays ACTIVE and1.1.5 unpublished.

**Build199 rejected native result:**199
(`a2fb8f51b3a342e58db04517132d8f82`, session96841, source942cb9a26b)
closed0/group empty/mounts released, peak1715392512 bytes, no max/OOM.
The four coordinated affected workflows still reject the same native flag and
texture-detachment paths; the source942 repair is not accepted. A never-visible
Windows probe on an owned inactive desktop proves NOREDIRECTIONBITMAP remains
fixed to its CreateWindowEx value: direct SetWindowLongPtr and both native
message return paths cannot add/remove it. Replace the ineffective style filter
with a scoped Qt creation policy before native QWidget creation, preserving
explicit overrides and ordinary/GL windows. Source tracing also finds that the
texture observer overwrites its old window before disconnecting its render
callback, then never initializes one on the replacement window. A bounded
retained-object native probe200 (`231cb71793f54aa9b2ded03fc221e311`,
session12672) compiled, but its standalone link omitted the observer's configured
atomic library.201 (`e119e21cbd2143fa8b2ec15c32e5a131`, session60116)
resumed only that link, closed0/group empty/mounts released, no max/OOM. Its real
native red result is exact:0→1 consumers on attach, still1 after detach and0
on the replacement window. All probe windows remained hidden; native resources
closed with the input desktop unchanged. The integrated correction scopes the
Qt native creation policy at widget polish, restores its exact prior environment,
and rebinds the observer before replacing its captured window. The failed style
filter and live-QML workaround are removed. Green lifecycle proof, affected
native/player picture acceptance and normal/composed delivery remain required.
Preserve199's failed receipts and200/201's diagnostic producer identities. M4
remains ACTIVE.

**Build196 locality correction:** original196
(`85c6b3fe8f0f400db79602557c11e1d0`, session56256) was stopped deliberately
through the supported exact-owner control after dependency evidence showed an
avoidable62-dialog invalidation from the popup helper declaration. It closed137,
group empty, peak966803456 bytes and no max/OOM events. This is not a compiler
failure or pause. Keep the helper wholly in Qt startup and restore the two
shared dialog files byte-for-byte to their qualified67fb contents. For only
those reverted files, verify original Git-blob identities and normalize their
source timestamps to their last content commit, recording that restoration.
Preserve every completed object and resume the same failed player step after
the exact closed196 interruption; no SDK/configuration/cache reset.

**Build197 compiler repair:** original197
(`fcf4b17cc1ba4b4897a18c264c90279a`, session30205) closed1 with an empty
group, released private mounts, peak1501159424 bytes and no max/OOM events.
The failed player step reports the pinned MinGW headers' missing
`WS_EX_NOREDIRECTIONBITMAP` macro in win32windoweffects_module.cpp. Use the
same numeric flag value already used by this module. Retain all successful
objects and resume this failed step under its original pipeline; do not reset
the SDK or replay acceptance before the complete assembly exists.

**Build198 native repair reconciliation:**198
(`e11275d257224055894824bb9354cd3f`, session94754, source4a195f2968)
closed0, group empty/private mounts released, peak1715757056 bytes, no max/OOM.
Real WASAPI keyboard/mouse volume and paused VLC→MPV→VLC handover pass in the
menu workflow; both-engine paused/playing sidebar transitions pass. The first
volume observation was a checker-focus error (Right sought ten seconds under
OtherFocus), cancelled explicitly with clean exit and preserved; real Tab focus
corrected it without an application rebuild. The complete affected native pass
then identified two internal blockers: no native no-redirection bit after show,
and stale texture observations during popup/view teardown. The initial
style-regeneration/non-live-chain hypotheses produced199, whose native rejection
and corrected creation/observer diagnosis are recorded above. Preserve the
original failed receipts rather than treating those hypotheses as acceptance.
Actual native/composed and final delivery gates remain unsatisfied.1.1.5 is
still unpublished.

**4 November normal-package qualification:** application source
`67fb8cd807d4cdaf010ed7706561eab380699513` has passed packaged VLC playback
with/without the media library, normal MPV lifecycle, fresh inactive placement
and actual offscreen SDR/P5 presentation with natural EOF and clean release.
Portable/source/symbol archives, all417 stripped PE/symbol mappings, the410-plugin
cohort,121 dependency sources, unsigned policy and full protected-profile
comparison pass. No diagnostic hooks ship.193 completed Qt compile/link but
failed when re-splitting an already-stripped retained plugin without its symbol
record.195 (`25f6b217118f4e168522122b559bb73b`) resumed symbol packaging only,
closed0 with empty group/released private mounts and no max/OOM events; no
compiler/linker ran during recovery. The409 exact retained mappings are restored.
Qualifier case-name/source-carrier errors and the first inactive InputSwitch
child-window observation remain preserved. A fresh ancestry probe identified
the same-process OS indicator child and passed strict placement before any
input-desktop launch. No accepted playback or full UI matrix was repeated.

R83/R84's **actual composed Settings blur/corners was rejected by the user**. The
current normal package's isolated, user-operated review launcher is
`D:/Temp/vlc-s8-settings-1.1.5-20261102/backdrop-review-rendering/review-settings.cmd`.
Its binding records Qt SHA256
`63bb4d2c8349a06ed5a441b4714b6f8386f8495caecc839a50152b1f8764847b`.
It opened synthetic media using a separate profile; the supplied composed
screenshot is failure evidence. No agent desktop control or real profile change
is authorized. Raw widget alpha/DWM readback is insufficient. Complete the
cohesive rendering/menu repair before incremental Qt-only build and affected
acceptance. Reuse unchanged qualification evidence where applicable, then
publish one normal1.1.5, independently verify delivery, and complete
retained/weekly rebinding and obsolete-output retirement.1.1.5 is unpublished;
the stage and overall outcome remain incomplete.

**4 November repair acceptance:** managed192
(`038e53e23ca24049ad584a3d09dc8d2f`) compiled source
`c1380668f2f89dcc6531cd3e0e9dfe3cfa784d18` and closed0 with an empty Linux
group, released private mounts and no max/OOM events. The affected native
Settings workflow and manual widget review now pass: formatted font-size
Save/restart, native original snapshot dimensions, mouse/Tab/mouse focus,
Privacy without an extra disclosure, staged Save/Cancel/locked-file rollback,
both-engine restart persistence, missing fonts and history. The fresh full
protected-profile comparison passes. Successful unchanged category layouts,
menu/profile/playback/policy evidence retain their original producer identities.
Original focus-proxy/disclosure checker failures and a concurrent external
Nuvio profile-write comparison remain false in preserved receipts; they were
diagnosed without another player build or excluding protected paths. Its normal
assembly/playback/artifact gates have subsequently passed as recorded above.
Actual composed blur remains unverified and1.1.5 unpublished.

**3 November actual-window rejection:** M4 remains ACTIVE. The user's composed
General/Controls/Playback captures reject the gray corners, absent blur, wrong
track/font input types, numeric alignment/steppers, popup foreground, action
typography and expanded Advanced Options treatment. Earlier paint/layout checks
remain historical evidence with their original producer identity; they do not
establish current visual acceptance. The normal1.1.5 candidate remains unpublished.
The verified source repair configures native alpha before handle creation, restores
the reference field/disclosure styles and input types, preserves editable native
values and exposes extra native settings through Search and General's themed
commands. Reuse the core, codecs, MPV and409 non-Qt plugins; no second stage,
SDK initialization or full dependency rebuild is needed.

The original rendering continuation190 was deliberately stopped after source
review found a keyboard-focus owner error. Its supported continuation191
(`8aaae126db2d4a179ee6188682aa257b`, source `ef1ac620`) closed0 with an empty
Linux group, released private mounts and no max/OOM events, retaining the409
non-Qt plugins and SDK/core/codec/MPV inputs. Its native mouse/Tab/mouse pixels
were0/14/14: keyboard focus was visible, but mouse return wrongly retained its
outline. The Qt window attribute is sticky, so querying its correct owner is
insufficient.192 tracks the category view's actual focus/key/mouse events locally;
fresh100/150/200% checks now clear the mouse outline while preserving keyboard
focus. The original failed receipt is retained. The menu and
both prior-profile workflows pass on191; the popup checker now observes the
actual roll-animation/list-visibility transition without a fixed delay. No
normal1.1.5 release is claimed by those historical191 results.

The same assembly's custom125% font-size value fails a later Save because its
numeric-only validator/parser rejects the displayed unit. Manual review of all
thirteen100% category pages also identified an extra Privacy disclosure (absent
from original frame3062:11911) and Snapshot Original size incorrectly rendered
as Custom(-1×-1); upstream documents -1/-1 as the original dimensions. Correct
these with the focus treatment in the same Preferences.cpp batch. The native
browser's1542 rows correctly exclude231 source-declared shortcut options from
the1773-key inventory; its earlier equality assertion was a checker error, not
a missing native setting. Preserve completed layout evidence and the original
failed results. The remaining150/200% matrix, missing-font preservation and
history checks have now finished with clean native exits; the original font and
focus failures remain false. All13 basic pages,12 applicable expanded pages and
representative DPI/theme/popup images have been manually inspected. The four
bounded source corrections and affected input/save/focus/Privacy regression are
verified through192 and the affected native continuation. Composed normal
presentation and final delivery remain required.

| Stage | Status | Acceptance satisfied | Remaining criteria / blockers | Deferrals |
|---|---|---|---|---|
| M4 Settings and menu parity | COMPLETE | Normal1.1.6 delivered and independently verified; R83–R87 reconciled under the explicit minor-UI manual-review waiver. Current native playback/presentation, packaging, source/symbol mappings, preservation, retained/weekly binding and obsolete cleanup pass. | None. | None. |
| M5 Onboarding and interface shortcuts | COMPLETE | R88–R89 verified through native wizard/editor/restart/dispatch, optimized artifacts and independently retrieved normal1.1.7. | None. | No blockers or tracked deferrals. |
| M6 Font navigation, media preview and engine identity | BLOCKED | R90–R95 native workflows and independently downloaded normal1.1.8 pass; R96 ext4 migration, optimized build, retained cohort, weekly binding and Windows retirement pass. | External helper capability: retire the three exact spent native output roots through a supported Linux transactional backend. Active runtime/pipeline/objects remain preserved;1.1.8 delivery is verified. | None. |
| M7 Runtime engine icon parity | COMPLETE | R97–R100 original/custom artwork, saved engine palettes, actual colored running-button review, README/credits; R102 both-engine no-library and R104 live in-bar effects/original dropdowns pass. R101 further enlargement explicitly withdrawn by user; failed size evidence retained. | None within revised scope. Normal final delivery belongs to M10. | None. |
| M8 Figma floating miniplayer | COMPLETE | Both-engine100/150/200% lifecycle, hover/drag/seek/queue and full published geometry after repeated restore pass; user confirms surrounding-area dragging/hover. Original16-unit muted toolbar inspected. | None. Actual floating/main pictures inspected in both engines; normal final delivery belongs to M10. | None. |
| M9 Player-panel Figma parity | COMPLETE | Original selected two-tone icons/effective palettes; reference four-tab groups/controls/sliders/footer; both-engine delays, equalizer enable/None/expand and inspected native100/150/200% pictures; README comparison. | None within R105. Final publication remains M10. | None. |
| M11 Inline subtitle synchronization | COMPLETE | R106 inline cue/navigation/timing layout, unchanged bar height, both-engine100/150/200 pointer/keyboard workflows, custom top/narrow layouts and track states pass. | None within R106; final normal delivery belongs to M10. | None. |
| M10 Final1.1.9 delivery | COMPLETE | Normal four-asset release/tag/source/hashes, downloaded native behavior, actual SDR/P5 presentation, protected profiles, retained/weekly binding and Windows retirement verified. | None within R97–R108. Historical M6 native cleanup remains explicitly parked. | None. |
| M12 Engine-accent volume and miniplayer dismissal | COMPLETE | R107 default/custom gradient, handover, volume/mute and R108 background-only dismissal/next input/restore/new minimize pass both engines100/150/200 percent. | None within R107/R108; final delivery belongs to M10. | None. |
| M13 Startup optimization and1.1.10 delivery | COMPLETE | R109 measured/indexed native startup, exact module parity/extraction/relocation/stale checks, normal four-asset publication/download, native VLC/MPV/DV, profiles, retained/weekly binding and retirement verified. | None within R109. | None. |

Use the existing Qt/native configuration controls and player/library owners.
Reuse retained SDK/MPV/codecs/objects. Earlier M4 integration affected core
history, saved options, subtitle rendering and MMDevice volume and used the full
incremental MPV path. The current bounded Preferences.cpp repair uses the
verified Qt-only409-plugin reuse guard. The integrated libass style
API requires the documented 0.13.0 minimum; the pinned 0.17.5 input already
satisfies it. Refresh only affected configuration inputs; do not initialize
the VM or rebuild unchanged dependencies. Final
delivery remains the established normal four-asset release, with debug/COFF
symbols outside the portable player. The user resolved the release-directory
size question; do not reorganize its requested artifacts under this task.

The existing review deliverable and thirty reference captures are at
`D:/VLC-Redesign/verification/settings-parity-20261102`. Its explicit retention
contract covers this repair. Stage closure requires actual rendered comparisons
and real actions, not merely exposing all native option keys in module groups.

**M4 source checkpoint:** all thirteen ordered categories are now represented by
219 distinct reference views backed by shared native draft values. Native
specialist options remain searchable under Advanced Options / All VLC options;
the main menu has the twelve reference rows, with remaining native commands in
General's themed advanced route. The source includes the original active icons,
black header/rounded exterior, reference slider/startup-volume/equalizer layouts,
dependent controls and real history, shortcuts, add-on and plugin-cache actions.
Previously unconsumed compact/fullscreen-control/tree preferences now have
active interface/queue bindings; folder presentation preserves native queue
identity/order. Native filter/appearance help preserves the established VLC-only
engine boundary. Shared speed/delay defaults also initialize MPV.

C/C++ history/parser portability diagnostics and the catalog declaration/unique
identities pass. All-category native layout/scroll/theme/DPI and settings
behavior/rollback/restart acceptance subsequently passed on70dd, with original
producer identities retained. Fresh affected menu/handover/profile checks passed
on d214. Remaining blockers are actual composed backdrop, final release and
independent delivery/binding/cleanup.
No deferrals or second ACTIVE stage are introduced. Version1.1.5 is reserved for
the final verified outcome; no M4 release has been published.

Assembly187 closed0 with an empty Linux group, released private mounts, no OOM
and409 retained non-Qt plugins. Its affected native census closed1 with clean
player exits. Recent model creation succeeded; its test wrongly required an
absolute URL. The playing handover's3.10-second position delta spanned5.50 seconds
on the actual application clock at1.21x, so the fixed3-second assertion counted
real menu/capture time as a seek error. Paused handovers preserved positions.
Use the measured application-clock/rate bound for playing media and retain the
exact paused-position criterion. Both prior-profile cases also exposed the
existing manual setup action missing from the redesigned menu route. Restore
it inside General's themed advanced commands, then recheck these affected paths;
the original passed settings matrix remains bound to70dd and unchanged rendering.

Continuation188 (`bff94711ca7c4139acdc7790b59df726`) closed0 from
`d214cc6f2c95f0616500d226b8e2da4fcd7eb280`, with409 non-Qt plugins retained,
empty Linux group, released mounts and no OOM/max events. The complete affected
native outcome passed: twelve-row menu/Recent, direct Settings, manual setup in
both engines, paused/playing and idle handovers, saved profiles, MPV history,
privacy and volume. The integrated verifier was corrected to follow the themed
advanced route and stage the actual native `interact` checkbox before testing
the reference's conditionally visible Save/Cancel footer. Earlier terminal
verifier failures remain false records; final owned session67713 exited0 with
clean player shutdown. Fresh native menu/Playback/advanced-popup captures were
manually inspected. Original settings proof retains its70dd producer identity.

README now credits/links the YouTube video, interactive Figma project and
upstream foundations, preserving the upstream text. Optional comparison images
are omitted because the available widget captures cannot prove the composed
backdrop. Normal packaging and SDR/P5 picture checks subsequently passed;
actual composed Settings verification remains required. No1.1.5 release has
been published and M4 remains ACTIVE.

Normal assembly189 (`8bc054e68da6455996fabc4bc3a4dd66`) closed0 from
`e9b168f3d0074b9745e7569a25b4ae4805414d95`, with409 unchanged non-Qt
plugins reused,417 stripped PE mappings, no OOM/max events, an empty Linux
group and released private mounts. The local portable/source/symbols/checksum
artifacts pass their archive and unsigned-policy checks. The Windows PowerShell
signature probe initially selected an incompatible inherited PowerShell7 module;
loading that host's bundled module repaired the probe without an OS or payload
change. The original false result remains recorded.

The first private placement check rejected saved DPR1.5 geometry under its
explicit DPR1.0 environment, before any input-desktop launch. The already
completed same-package normal private launch supplied matching DPR1.0 geometry.
Fresh SDR/P5 private placement proofs and subsequent nonactivating offscreen
actual presentation passed, with clean natural EOF and native/observer exits.
The failed receipt remains false. Original session53349 closed0; all twelve
normal preparation/picture checks pass. Actual composed Settings blur is still
unverified. A user-launched isolated review is prepared at
`D:/Temp/vlc-s8-settings-1.1.5-20261102/backdrop-review/review-settings.cmd`,
bound to the normal Qt SHA256
`732998066b13f62fb21cc779761cb587e2d7e07f8aac1c61f6a4734bdb49615f`.
No desktop controls, focus requests or OS transparency changes are authorized.

Managed assembly177 (`8f96080bd4ad4446a82a9f9e7ccb1c70`) bound source
`3fcb63600b0783666a500e850e5cd8ffbd7fea9a` and reached configuration. It was
explicitly stopped before player compilation after source comparison identified
remaining slider help glyphs, equalizer spacing and scrollbar field alignment.
Its closed report records exit137, OOM0 and an empty Linux group. These source
corrections and a native Windows region check were integrated before
resuming the same candidate/pipeline, preserving all retained dependency objects.
No native acceptance or final release is claimed.

Final M4 delivery also includes the user's3 November README request: credit/link
the original YouTube redesign video, Figma project and upstream foundations.
Prepare a reference/current-player screenshot comparison only from the finished
verified UI, excluding private media. Complete this before the final release.

Continuation178 (`3158d645aea64ff6b9f20ce752c08991`) completed configuration
successfully, then failed compiling the new primary subtitle alignment guard:
absolute placement belongs to `subpicture_region_t`, not `subpicture_t`. The
guard now reads the same region owner as existing placement/overlap code, so
authored absolute regions remain unaffected. Its closed report records exit1,
OOM0, an empty group and released private mounts. Resume the original candidate
at the failed player step; do not regenerate the passed configuration or discard
completed objects. Native acceptance remains pending.

Continuation179 (`1b6d635dea154e08b34deb3a83579360`) linked core/libVLC and
executables and completed the full frontend object/QML error census. Seven
preferences errors shared one cause: QStringBuilder expressions were not
materialized as QString at QVariant/conditional boundaries. The cohesive source
correction uses concrete QString values. Original-frame comparison additionally
corrected per-row information glyphs, the 320x36 rounded accent housing and
per-view custom-color identities; native acceptance now checks glyph presence,
locked-file rollback/retry and missing-font preservation. Catalog C++17 and
source syntax diagnostics pass; they are not native acceptance. Report179 is
closed with exit1, OOM0, empty group and released cache/private mounts. Preserve
all successful objects and resume only the failed player step after binding the
correction. Configuration remains passed; no SDK/dependency rebuild is required.

Continuation180 (`0a2389b2fd794d39bcb8b224dcbe9671`) completed the optimized
player and full410-plugin assembly at `8626b9016d9ceb9326c3700f932584dcac70213e`.
The appended native chrome test build failed because QSignalSpy was undeclared;
its correction waits directly for the existing state-change event. Report180
is closed with exit1, OOM0, an empty group and released private mounts. Native
acceptance has not run. A confirmed remaining settings-icon resampling path
(fixed24px pixmap reused at18px) is corrected by rendering the original SVG at
Qt's requested size/DPR, with original/old/current pixel comparisons. Continue
this same candidate through the guarded Qt-only incremental path, retaining
all409 non-Qt plugins and the completed core/SDK/MPV/codecs. This does not
reopen configuration or authorize rebuilding unchanged dependencies. Complete
native behavior and visual acceptance remains an internal M4 blocker.

Continuation181 (`438579acc3884b0b86f6b86911572dec`) retained409 non-Qt
plugins, then rejected two stale bitmap captures in the new vector disclosure
buttons. Both now select the existing source-derived up/down SVGs before native
rasterization. The failed player step took576.9s wall/33.4s CPU; the closed
whole-group report records605.7s wall/35.3s CPU, no throttling/OOM and released
private mounts. Read-only inspection directly observed cc1plus in disk sleep at
`p9_client_rpc`, with `/mnt/d` on9p/DrvFS. This explains the dominant I/O wait;
Qt Makefile changes also regenerated unchanged QML dependency/resource steps.
Preserve those generated outputs and completed objects while resuming the same
failed step. Native acceptance and the final normal release remain unverified.

Continuation182 (`bf69734f8dfb47c19a71261aff1e8941`) completed the optimized
Qt-only assembly and native policy/SVG test programs from `6c507440a4`, retaining
all409 non-Qt plugins. Its inspected closed report records exit0, an empty group,
released private mounts and no OOM/throttling. The player step used1277.9s wall
but104.9s CPU; measured compiler/linker9p waits explain the gap. Unchanged QML
generation rules already preserve identical outputs and do not require repair.
No toolchain, filesystem, VM or Windows-native migration has been performed.

The coordinated native pass verified the unchanged policy/SVG programs and
captured all thirteen settings categories, basic/expanded/scrolling, dark/light,
normal/narrow at100%. It did not pass overall: verifier navigation and leading
`--` text handling needed correction; a later external input-desktop transition
masked already completed native cleanup. The verifier now retains both the
actual exit/closure evidence and any desktop-preservation failure.

Actual reference/pixel inspection also rejected shrunken fields, accumulated
row-spacing drift, blank default choices, subtitle color fields and extension
toolbar presentation. The cohesive correction restores expanding320px fields,
original row/control metrics, editable native-language selection, validated RGB
hex/swatch fields, disclosure arrows and the responsive add-on toolbar. The new
geometry assertion demonstrably rejects the prior258px log editor. Source
diagnostics pass; corrected native rendering/behavior remains unverified. M4
stays ACTIVE, with complete affected acceptance and final delivery still required.

Continuation184 (`797d2e21f29e4c179700b4396e6f2c0d`) completed the guarded
Qt-only assembly from `2ceb2a07af` after183 was deliberately stopped before Qt
compilation for a toolbar-width correction. Report184 records exit0, an empty
group, released private mounts and no OOM; player1236.9s wall/100.3s CPU. Native
acceptance95498 closed with exit1 and clean player exit: the new width assertion
found a separate90px maximum in VLC's integer/float control factories. A bounded
diagnostic survey then inspected all thirteen categories on that same assembly;
it is explicitly not acceptance. The survey also exposed an unregistered closed
disclosure resource and small accumulated row-height drift.

The complete correction removes the legacy width cap only in reference views,
uses the archived right-chevron component `71:875` with registered/distributed
resource provenance, preserves native editable track indexes behind Automatic,
and restores source field/section dimensions and Browse geometry. The pinned
Qt6.8.3 stylesheet source confirms that polish reapplies CSS minimum geometry;
the view's exact dimensions therefore use designable QSize properties after
that geometry step. Original artwork generation/source-resource diagnostics
pass, with all existing artwork unchanged. Fresh native behavior/pixels, final
normal delivery and independent verification remain internal M4 blockers.

Continuation185 (`144d69b1492f4c2490b90ab9fe22725d`) passed the exact409-plugin
reuse assembly from `7e03e19df29c7781d338be09677b05b37a141445`. It closed0 with
empty Linux group, released private mounts, no OOM/max events and1712173056
bytes peak RAM; player1532.3s wall/142.0s CPU. Native8780 stopped on an overly
strict fixed-widget constraint assertion: the Interface slider wrapper actually
renders at the original47px through its child layout. The corrected check now
verifies that rendered47px height. Native38520 subsequently exposed a genuine
367px combo width. A single all-category survey6686 measured129 expanded form
editors and found five long native combo content hints, including below-viewport
rows. The shared reference adapter now uses the existing bounded combo hint
policy while preserving every native label/value.

Continuation186 (`7307e18849cb4703b436edf1138b5d54`) passed the guarded
assembly from `70dd7b60c2ef17868093f48f1e938c29e9d09ceb`, retaining409 non-Qt
plugins. The inspected report records exit0, empty Linux group, released private
mounts, no OOM/max events and1714921472 bytes peak RAM; player1251.5s wall/
122.7s CPU. Original native acceptance session62989 is running under
`E:/Temp/vlc-settings-implementation-20261102/accept-settings.py
--resume-combo-hints`, with results in `settings-native-6`. All thirteen dark/
light, normal/narrow100% categories and staged edit/rollback checks passed;
VLC/MPV saved-option restart and explicit-command-line precedence passed.
The150% layout/scroll matrix also completed, but62989 closed1 because the input
desktop changed before its clean player exit0. A bounded150% lifecycle probe
reproduced that same equality-check failure. Both original results are preserved
in `settings-native-6/result-before-desktop-change.json` and
`result-lifecycle-before-desktop-transition-handling.json`; neither is relabeled
as passed. Native actions separately reject foreground ownership, and the
owned desktop is never switched. The verifier now records input-desktop names
and preservation truthfully, rejects the owned test desktop becoming input,
and allows unrelated user lock/unlock transitions. The default strict check for
other native helpers is unchanged. Managed continuation23465 rechecks the150%
owned lifecycle and resumes200%/unfinished workflows while reusing the completed
unchanged100/150% layouts. No compilation or duplicate layout matrix is active.

The200% matrix and missing-font preservation passed. History navigation exposed
a verifier assumption that EOF always mounted `fullLibrary`; the actual narrow
window mounts `compactLibrary`. A first attempted Expand observation was also
rejected before dispatch because that observation target did not yet exist.
Both failed records are retained. The corrected test observes the actual mounted
library owner without changing its layout. Managed continuation90147 passed the
complete settings outcome, including real Recent history Cancel/confirm, native
database retention/reset and unchanged media/profile hashes. Its original
controller continues with the main menu, onboarding and affected player paths.
`settings-native-6/result.json` is now a closed passed result; its historical
desktop/navigation failures remain separate evidence, not relabeled passes.

Main-menu, first-run/shortcuts, playback/subtitles and the actual reported4K
seek-preview workflow passed on70dd. Handover then found a production regression
with `--no-media-library`: `RedesignTopBar.qml` declared `MLRecentMediaModel`
inline even though VLC registers that type only when the backend is available.
Its inactive Loader guard could not prevent the parent QML parse failure. The
model is now in a separately loaded declarative component, retaining the same
history/backend availability guard and native Recent behavior. This is a current
R83/R84 advancement blocker until the affected native workflows pass.

The controller also selected the wrong fixture for the older integrated/prior-
profile programs:12-second `control.mkv` has one audio stream and no subtitles,
while those programs require the120-second multi-track input. Reused the existing
`generate-s7-fixtures.py` into the exact task-owned `s7-fixtures` directory on D:
(native media I/O exception); its synthetic media/CC0 manifest is retained only
through this acceptance and then cleaned. No user media is generated or altered.
Bind the complete QML/test correction once, retain all409 non-Qt plugins and
unchanged settings/backend evidence, then recheck Recent with/without the media
library, real handover and both prior-profile paths. No whole SDK/configuration
rebuild or repeat of the completed thirteen-category matrix is justified.

All thirteen current normal/basic captures were visually inspected. The user's
backdrop observation remains an explicit acceptance gap: original frame999:5047
has#0e0e0e/95% tint and50px background blur. The native PNG has alpha242; an
owned inactive-desktop readback31264 returns S_OK/type3 for requested Windows
acrylic, with rounded physical bounds and clean player exit. Neither proves
composed blur over player content. The OS transparency setting is enabled and
unchanged. Preserve this distinction in final verification and README imagery;
do not replace actual backdrop evidence with a widget-only screenshot. M4 remains
ACTIVE and1.1.5 remains unpublished.

**M3 Weekly upstream maintenance (2 November 2026): COMPLETE.** Remotes/default
branch and exact revisions were refreshed: local/remote master was
`b155f371592ca830678624b457e79c134b671a5a`, upstream master is
`8a47770f6333df6b60181329db5fdaad318bdb44`, with one incoming HEIF grid-offset
overflow fix. The isolated branch `codex/weekly-upstream-20261102` merges it
without conflicts. Normal release
[1.1.4](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.4) is delivered
and independently verified from app source
`6288be3623fdeefb505f3f0c5ea5fd24bf0fcf2d`. Untracked AGENTS.md, installed
player/profiles, source history/tags and active build inputs are preserved.
No other implementation stage is ACTIVE; S9 remains NOT STARTED.

| Stage | Status | Acceptance satisfied | Remaining criteria / blockers | Deferrals |
|---|---|---|---|---|
| M3 Weekly upstream maintenance | COMPLETE | R71/R72: pinned upstream merge; optimized coherent assembly; native HEIF guard/grid decode; default and passive focus styles; fresh SDR/P5 actual presentation, EOF, release and foreground preservation; four normal published artifacts independently downloaded/hash/native verified; matching retained runtime/pipeline read-only verification175; persisted weekly binding; obsolete1.1.3 remote/local retirement; exact spent-output cleanup and final reconciliation. | None. | None. |

Original controls were `E:/Temp/vlc-weekly-20261102-1.1.4`; sustained native/build
I/O used `D:/Temp/vlc-s8-weekly-20261102-1.1.4`. Those exact spent roots and
`D:/VLC-Redesign/build/windows-x64/scratch-share/weekly-1.1.4` are removed.
Current runtime and matching compilation state were promoted together into
`D:/VLC-Redesign/build/windows-x64/scratch-share`; read-only gate175
(`516f6f89459f4041934df321287ed937`) passes with no rebuild, zero OOM/max events,
empty group and released mounts. The next pipeline directory is `run-0004`.
The weekly automation's schedule/target/status remain unchanged and its prompt
binds1.1.4. Obsolete1.1.3 release records/assets/local outputs are retired,
preserving Git tags/history. Seven reviewed cleanup transactions removed
15372647844 logical bytes without exclusions/errors; all exact retired roots
and one-shot launchers are absent. Required qualification and original control
snapshots remain under `D:/VLC-Redesign/releases/1.1.4/verification`.
[Final reconciliation](resources/m3-1.1.4-verification.json) records every gate,
artifact identity, evidence-reuse boundary and cleanup receipt. No blockers or
tracked deferrals remain. The closure refactoring assessment found no material
debt obstructing current acceptance; no later-stage work was opened.

Historical failed attempts below retain their original results and are resolved
by the final native bridge/desktop protocol; they are not current blockers.

Original gate169/session66178 is closed0, with an empty Linux group, released
mounts, zero OOM/max events and1703432192 bytes peak charged RAM. The one-commit
HEIF merge assembled successfully. Native arithmetic boundaries reject the old
guard and pass the fixed guard; actual packaged HEIF grid playback exports a
nonblank1024x256 frame and exits normally. Normal VLC playback also passes.
Qualification session74020 closed1 because the SDR offscreen MPV run acquired
foreground ownership despite correct offscreen placement and actual Present(S_OK).
All native processes exited0. This was an internal R71 acceptance blocker:
the normal launch protocol lacked enforced no-focus flags. Its raw failed
receipt is preserved. The explicit volatile passive option/native-style gate
were added through the guarded Qt-only cohort path, retaining completed
HEIF/non-Qt objects and unchanged decoder/runtime image evidence.

Qt-only continuation170 (`0ae8671ae2a647e19a9462af41673585`, source
`0515f2f2cffb2a7ee49357d1a9fa76078f455894`) closed0 with409 non-Qt plugins
retained,417 stripped mappings,1704787968 bytes peak RAM, zero OOM/max events and
released mounts/group. Qualification22762 passed normal VLC and default focus
style, then its passive **inactive-desktop** proof failed the native-style check.
No offscreen launch followed. Installed Qt6.8.3 source confirms that its no-focus
flag does not create `WS_EX_NOACTIVATE`; add the required Windows lifecycle bridge
without weakening that criterion. This intermediate internal blocker was resolved
in source6288 below; both failures and unchanged HEIF evidence are preserved.

Native bridge assembly174 (`0d7c81b6fc964abdae3a4e2e08dda36a`, app source
`6288be3623fdeefb505f3f0c5ea5fd24bf0fcf2d`) closed0, with zero OOM/max events,
1701789696 bytes peak RAM, empty group and released mounts. Only
`mainctx_win32.cpp` recompiled for that repair;409 other plugins remained bound.
Its default and passive native-style checks pass. Qualification3587 reached EOF
without a picture marker; a subsequent binding read found worker `Default` but
input `Screen-saver`. That run does not establish active-desktop presentation.
The host verifier now refuses a startup/input-desktop mismatch before copying or
launching, checks again at readiness and records actual desktop identities.
The negative guard test launches no player. With both desktops observed as
`Default`, continuation93701 passes fresh private placement and actual SDR/P5
Present(S_OK), EOF, release and no foreground ownership with the same binaries.
No rendering change or rebuild was needed for the desktop condition. The failed
receipts remain historical evidence. Portable/source/symbol/checksum artifacts
are verified; the portable ZIP is145033709 bytes. Normal publication and
independent delivery/native verification subsequently passed. The downloaded
MPV inactive-desktop lifecycle reuses actual presentation only after identical
whole-ZIP and Qt/geometry/monitor bindings; it makes no new picture claim.

**M2 First-run usability and fork identity is COMPLETE (2 November2026).**
[Modern VLC Fork1.1.3](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.3)
delivers the full Figma main-menu/Playback-panel correction and the reported
preview, original-icon sampling and window/sidebar sizing repairs. Application
source is `6cba6f96e3b341acac3886c97597b7aa74c6c169`; the final closure changes only
host verification tools, documentation and evidence. S0/D1/S1-S8/M1/M2 are
COMPLETE, including the recurring M3 maintenance above. No stage is ACTIVE.
S9 is NOT STARTED and remains planning scope.

| Stage | Status | Acceptance satisfied | Remaining criteria / blockers | Deferrals |
|---|---|---|---|---|
| M2 First-run usability and fork identity | COMPLETE | R52/R65/R73-R82: native Figma menu/submenus/keyboard and direct Global Settings from player/library; Playback panel, plain VLC/MPV choices, control order/time/toggle; welcome/remapping, no-root indexing, flat application icon, quiet update errors/manual retry, both engines/drop/geometry/fullscreen, original SVG pixels at100/125/150/200%, subtitle track/cue/timing/handover/restart, sidebar transitions and actual4K preview pixels/cache/latest/replacement/cancellation. Normal optimized release and four independently downloaded assets pass; retained weekly build/binding verified; older releases and spent D: output retired. | None. | None. |

[Final requirement/delivery reconciliation](resources/m2-1.1.3-verification.json)
records exact asset hashes, native evidence applicability, preservation and limits.
[Native acceptance](resources/m2-1.1.3-native-acceptance.json) binds the optimized
production tree and the complete corrected workflows, with original host failures
preserved locally. Actual native captures are under `resources/m2-1.1.3`.
The reported4K VP9 file decodes a cold5:11 preview in77.1686ms and publishes its
cached image in0.0005ms. These are decode/publication metrics, not full GUI latency.
Previews use keyframes and require VLC. Original transport silhouettes are retained;
native DPR rasterization avoids the second filtering pass. Window autoresize is
disabled by default; the explicit opt-in remains bounded to available screen space.

Normal managed ticket166 exited0 with an empty Linux group, released mounts and
zero OOM/max events. The consistent application profile is --disable-debug,
-O3/-g0, NDEBUG and QML debugger off. All303 generated QML objects have no debug
sections;417 shipped PE images are stripped and matched to separate symbols.
The current409 non-Qt plugins, SDK, MPV and codecs were verified and retained.
Normal VLC playback/EOF/teardown, MPV SDR/P5 actual Present(S_OK), native media
library startup and flat executable/window icons pass. Private placement preceded
each nonactivating offscreen MPV run; input desktop/foreground were preserved.
The independently downloaded player passes VLC playback and MPV lifecycle checks;
MPV actual presentation is reused only after identical whole-package SHA256 and
unchanged Qt/geometry/display binding. The release-build checker now uses ordered
unconditional teardown instead of an NDEBUG-only object-name log. Its original
failed receipt and negative controls remain retained; no extra player build was needed.

The usable portable player and four assets are in `D:/VLC-Redesign/releases/1.1.3`.
The portable ZIP is145034239 bytes; symbols are a separate optional download.
Local qualification, original Figma/native captures, failed observations and
recovery receipts are retained in `verification`. The build remains at
`D:/VLC-Redesign/build/windows-x64`; runtime AND matching compilation state were
promoted together. Read-only gate168 (`1ca995994a4f4826a2ef88f0e68f6a13`) verifies
source/configuration/417 PE mappings/410 plugins/dependencies and next run0015,
with no rebuild/initialization, no OOM, an empty group and released mounts.
The existing Monday09:00 heartbeat now binds to1.1.3 and that verified cohort.
UI-only changes may use normal-mpv-current's exact reuse guard; relevant global
flags/API/core changes require normal-mpv-full. Preserve unchanged dependency inputs.

Older release entries/assets and local1.1.1/1.1.2 directories were explicitly
retired after new delivery and retained/weekly verification. Git tags/history,
the installed `D:/Tools/Modern VLC`1.1.2, profiles and reusable inputs remain.
Historical release URLs below record their original delivery; retired versions
remain traceable through their preserved Git tags and committed reconciliation.
[Historical1.1.2 qualification](resources/m2-verification.json) retains its original scope.
No shutdown, desktop control or installed-player replacement was performed.

**M1 Upstream sync and optimized release is COMPLETE (1 November 2026).**
[Modern VLC Fork 1.1.1](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.1)
is the normal published update from application commit
`b84e7326e3d3e554120f3866fbe1c1acfa5ec6cc`, incorporating 243 incoming
commits through upstream `c7834066e27cf07a2a15f1e8aab17c12df97e5d4`.
[Final requirement reconciliation](resources/m1-verification.json) records R71-R72.

| Stage | Status | Acceptance satisfied | Remaining criteria / blockers | Deferrals |
|---|---|---|---|---|
| M1 Upstream sync and optimized release | COMPLETE | R71-R72: normal upstream merge; coherent 410-plugin assembly; required dependency/API updates and complete source/notices; integrated engine/handover, state, library, recovery, input and presentation workflows; P5/P8.1/P8.4/SDR/HDR10 pixel comparisons; three selected native upstream regressions; normal package and independently downloaded VLC/MPV actual playback/EOF/teardown; unchanged protected profiles; all 417 PE binaries stripped with matching separate symbols; four published assets independently checked; retained build and weekly binding verified; exact spent scratch removed. | None. | None. |

The portable folder is 329,720,825 bytes, 78.518% smaller than 1.1.0 without
removing engines or plugins. Runtime sections and MPV identity are preserved.
Corresponding source covers the application and 121 dependency archives;
124 notice entries distinguish those sources from 3 host-only inputs and
include AOM PATENTS. Matching symbols are a separate optional download.

The affected integrated acceptance covers 19 functional workflows, five real
color comparisons, native visual review and the real medialibrary 38-to-39
migration. Selected Windows upstream regressions cover audio-output
flush/resampling, video blending and Qt CSD. The entire POSIX-oriented upstream
suite and optional absent Qt Quick Test are not claimed. Normal-package
VLC SDR/HDR10 and MPV SDR/P5 checks pass; independently downloaded VLC and MPV P5
checks also pass. The signed Windows InputSwitch indicator classification in
the private-desktop placement receipt is documented in REPRODUCTION.md;
subsequent actual-picture checks passed the unchanged strict offscreen guards.

Reusable source/configuration/objects, SDK, MPV prefix, the separately prefixed
medialibrary 0.14.1 and codec updates, and private validation inputs remain at
`D:/VLC-Redesign/build/windows-x64`. The read-only retained check 142 verified
source b84e7326, the promoted canonical runtime and dependency bindings without
building or initializing a VM. All managed Linux groups exited with no OOM;
private mounts were released. The existing Monday 09:00 Europe/Bucharest
automation retains its cadence and now binds this verified release/cohort.
Current-release qualification is intentionally retained at
`D:/VLC-Redesign/releases/1.1.1/verification`; private frames remain local.

Both exact task roots `D:/Temp/vlc-s8-release-1.1.1-20261031` and
`E:/Temp/vlc-release-1.1.1-20261031` are absent following fully inspected
transactional cleanup. Installed VLC/Nuvio data, protected AGENTS, prior releases
and unrelated WSL bindings are preserved. Shutdown attempts remain cancelled.
No implementation stage is ACTIVE. S8 stays COMPLETE and S9 NOT STARTED;
this maintenance did not implement Rust migration or additional UI scope.

**S8 MPV and Dolby Vision integration is COMPLETE (31 October 2026).**
[Modern VLC Fork 1.1.0](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.1.0)
is a normal published release from application commit
`c8a1cdfd31a97e7ecc0bda772d4148f1f87a6b26`, with portable Windows x64 binary,
complete corresponding source and checksums. Independently downloaded artifacts
match the verified archives and pass real normal MPV Dolby Vision and VLC playback.
[Final release and requirement reconciliation](resources/s8/final-release.json)
supersedes the pre-release status in the original native acceptance snapshot.

S0, D1, S1-S8 and M1 maintenance above are COMPLETE. No stage is ACTIVE.
S9 remains NOT STARTED and planning scope only. Remaining S8 criteria, blockers
and tracked deferrals: none. Installed VLC/Nuvio data and Windows language state
are unchanged; root AGENTS.md and the prior verified 1.0.0 release are preserved.
Separate installation over existing VLC remains outside scope.

The verified reusable build is `D:/VLC-Redesign/build/windows-x64` for the existing
Monday 09:00 Europe/Bucharest weekly consumer. Its source/configuration/runtime
check originally passed through gate 126; M1's current source/runtime binding
passed through read-only gate 142, with an empty Linux group and released mounts.
Exact temporary roots `D:/Temp/vlc-s8-20261029` and
`E:/Temp/vlc-s8-finalization-20261031` are absent after reviewed cleanup.
The [specification](SPECIFICATION.md) governs all stages. S7 remains COMPLETE;
[its published 1.0.0 delivery](https://github.com/Darkaxt/vlc/releases/tag/redesign-v1.0.0)
and [requirement evidence](resources/s7/specification-reconciliation.json) remain available.

**Verified S6 outcome:** actual six-zone drag/drop, removal/reinsertion, keyboard movement, empty/narrow recovery, Reset/Cancel/Save and moved playback/seek; named snapshots covering layout, theme, accent, Grid/List and time display, with Save/switch/restore/rename/delete/restart and media preservation; first-run onboarding, preview/Skip/reopen/Finish/restart, native folder acknowledgement, invalid/excluded-root preservation and real core/interface write-failure rollback/retry. Malformed/newer/oversized/wrong-type/empty state stays read-only and preserved; absent state stays absent after Cancel. Figma geometry, Inter typography, source colors, light/dark 100/150/200%, keyboard/scroll/long Unicode text and native dialog appearance are recorded in [S6 evidence](resources/s6-verification.json). All nine accents pass measured primary-label contrast, preserving source default orange. Repaired native library signal, diagnostic seek observation, Qt palette ordering and literal-ampersand targeting are covered by actual regressions.

The normal review folder is `D:/VLC-Redesign/S6`, independently file-hash checked and verified for real picture, natural EOF, input release, media-library startup, Qt event-loop completion and exit 0. Diagnostic markers are absent; its portable folder was returned to empty isolation after verification. Installed VLC profile hashes and Windows language state remain unchanged. App-owned native events used inactive desktops, without OS input, desktop switching or foreground ownership. UI grabs exclude separate video and physical desktop backdrop pixels; they are not whole-engine/device acceptance.

**Resource/storage closure:** the approved S6 disk move to D: preserved its distribution identity and unrelated bindings. Heavy work used the installed WSL gate with measured 4 GiB VM, 3.5 GiB workload, 512 MiB swap, one CPU/compiler and empty final cgroups, with no OOM events. The normal build peaked at 3,676,135,424 bytes. After verified delivery, the temporary disk was removed through an inspected cleanup ticket and only its empty registration was retired. Ubuntu/Docker bindings are unchanged. Its allocation was 30,312,235,008 bytes; measured D: free space rose 30,312,226,816 bytes across retirement, with concurrent-volume-write attribution explicitly limited. No rollback package is retained. One current review folder and compact source-linked evidence are intentional outputs. Both `D:/Temp/vlc-s6-20261028` and `E:/Temp/vlc-s6-20261025` are absent; all inspected cleanup transactions are APPLIED without exclusions or errors. [Cleanup evidence](resources/s6/cleanup.json) records exact scope and logical counts.

**Former S6 deferral resolved in S7:** actual upstream WASAPI startup-paused ordering failed before the correction and passes afterward; both startup modes now pass resume, advancing clock, natural EOF and normal exit. The cross-process Windows pipe collision is independently reproduced and corrected. [Native integrated evidence](resources/s7/native-integrated-verification.json).

**Stage-closure refactoring assessment:** no current-acceptance finding remains. QML owns the validated layout draft/catalog; existing native owners retain settings, playback and library state. Native event subscriptions have explicit completion/cancellation/destruction lifetimes. No generalized engine/provider framework or speculative consolidation is introduced. The S7 audio lifecycle issue is resolved and verified.

| Stage | Status | Scope and requirement ownership | Acceptance evidence |
|---|---|---|---|
| S0 Specification and references | COMPLETE | R60 reference attribution/provenance; R63 repository registration | Fork parent verified; authoritative specification and plan committed; original Figma hash matches; every archive entry inventoried and embedded images decode; editable Figma access linked; derivative PDF/PNGs omitted; links resolve; uploaded files verified by independent HTTP retrieval at commit 327b3fd94a9f4bb26676429010fee3c489e98dff. |
| D1 Design source readiness | COMPLETE | R64; R60 export provenance | [Locked offline tooling](../../tools/design-source/README.md), fresh decode/inventory checks and semantic round-trip; selected SVG/PNG exports and source hashes verified; native Figma comparison inspected for both screens; renderer limits and fallback documented. [Export evidence](resources/d1-verification.json). |
| S1 Unmodified baseline | COMPLETE | R01, R02 baseline, R03 upstream capability inventory, R04 preservation contract | Windows x64 source build, native H.264/AAC callbacks and Qt/Direct3D11 playback with normal exit verified; source unchanged; capability inventory and configuration preservation contract recorded. [Assessment](BASELINE.md), [recipe](../../tools/windows-baseline/README.md), [evidence](resources/windows-baseline-verification.json). |
| S2 Working redesigned player | COMPLETE | R10-R14 player portion; R04 relevant persistence; R52 player quality | [Native S2 evidence](resources/s2-verification.json): real playback/seek/tracks/queue/resume/privacy/fullscreen/keyboard; composed light/dark 100/150/200% and resize checks; normal build with no diagnostic hooks; normal EOF/shutdown; temporary cleanup. |
| S3 Tracks effects and media tools | COMPLETE | R15, R20-R25; R04 and R52 relevant behavior | [Native S3 evidence](resources/s3-verification.json): real workflows for all three subtitle providers, local matching/presets/timing/effects, bounded analysis, timer, recovery and six theme/scale variants. Product acceptance, normal runtime, cleanup and source synchronization are verified. |
| S4 Library and media entry | COMPLETE | R30-R33 library/open portion; R04 and R52 relevant behavior | Real indexed library navigation -> enqueue -> playback; persistent pins/playlists/home; real network playlist and open actions. |
| S5 Preferences bookmarks and shortcuts | COMPLETE | R03 capability reconciliation, R14 menu/resume completion, R33 conversion/streaming dialogs, R40-R43; R04 and R52 relevant behavior | [Native S5 verification](resources/s5-verification.json): complete native option/action reachability, typed settings/reset/recovery, real bookmark/chapter/shortcut/extension/transcode workflows, representative Figma Widgets/QML comparison, normal package, preservation, cleanup and source synchronization. |
| S6 Customization and onboarding | COMPLETE | R50-R51; R04 and R52 relevant behavior | [Native S6 verification](resources/s6-verification.json): actual layout/profile/onboarding/persistence/recovery workflows, Figma and native appearance matrix, normal isolated review delivery, preservation, resource retirement, cleanup and source synchronization. |
| S7 Integrated verification | COMPLETE | R01-R04 final reconciliation; R52 complete interface quality; R60 production asset audit; R61-R62; R65 first-run font download | Product criteria, normal published 1.0.0 binary/source delivery, independent native/readback checks, preservation and exact cleanup pass. Remaining criteria, blockers and tracked deferrals: none. |
| S8 MPV and Dolby Vision integration | COMPLETE | R67-R70; Windows x64, NuvioDV reference, optional engine and real DV rendering | All assigned native/color/normal/delivery/preservation/reproduction criteria pass; published 1.1.0 independently downloaded and verified. No remaining criteria, blockers or tracked deferrals. |
| Proposed S9 Profiling and selective Rust migration | NOT STARTED | R66; after S8 and the completed existing plan | Release-bound resource baseline, justified bounded component selection, explicit FFI/preservation contract, one integrated migration and equivalent before/after evidence; retain only demonstrated benefits, then deliver/verify any retained implementation. |

**S8 MPV and Dolby Vision integration** is **COMPLETE**, after completed S7. The user selected `Darkaxt/mpv-android-libdovi`, confirmed NuvioDV as the successful behavioral reference and delegated the output choice. Follow R67-R70; correct video colors/display are required, with actual output capability reported and no unverified native Dolby Vision/FEL promise.

Proposed **S9 Profiling and selective Rust migration** is **NOT STARTED**, after S8.
The user authorized recording this improvement scope on 29 October and instructed
continued current work. Follow the specification's R66/S9 contract: profile the
completed delivered application, choose one bounded component with a concrete
safety/maintenance/resource justification, define its interfaces and acceptance
thresholds, integrate it through the real workflow, and compare equivalent native
and Rust release builds. Preserve Qt/QML, Figma, engine integrations, settings and
capability reachability. Candidate parsing/archive/configuration/job-lifetime work
does not authorize a wholesale rewrite or guarantee lower RAM/CPU. Record losses
as well as gains; return to the verified native implementation if the experiment
does not justify retention. A retained change requires normal release/readback.
All execution criteria remain unverified; no external blocker is identified and
no implementation is active for S9. This proposed later scope does not block S7.

Execution order is S0 -> D1 -> S1 -> S2 -> S3 -> S4 -> S5 -> S6 -> S7. D1 is a preparatory design step before VLC product implementation; D1, S1 and S2 closed at their requested stops; the user subsequently authorized S3. D1 now establishes bounded offline source readiness; it does not establish a complete Figma replacement or pixel-identical screen rendering. Cross-stage requirements are cumulative: each stage verifies its touched behavior; S7 reconciles the whole result. This does not permit a stage to omit its assigned acceptance criteria. Missing required behavior is an advancement blocker unless a valid named-stage deferral applies; implementable gaps keep their stage ACTIVE until its own criteria pass.

Continuation after the completed redesign is S8 -> S9. S8 is COMPLETE; no stage is ACTIVE.
S9 remains planning scope until its prerequisites and execution authority apply.

## S8 execution and acceptance contract

Status: **COMPLETE**, verified 31 October 2026. The user selected
`Darkaxt/mpv-android-libdovi` and NuvioDV as the behavior reference, required live
engine switching, and requested a resumable compilation pipeline. All R67-R70
criteria are satisfied; no blocker or tracked deferral remains.

| Requirement | Verified outcome | Remaining criteria / blockers / deferrals |
|---|---|---|
| R67 optional MPV/live selection | VLC remains default. Both live handover directions preserve current queue identity, position and paused/playing state. Pending HTTP input/queue-change cancellation and missing/incompatible app-local runtime recovery pass. | None. |
| R68 Dolby Vision rendering | Actual composed P5/P8.1/P8.4 pixels pass same-DLL software-reference comparisons with an intentionally incorrect P5 control; SDR/HDR10 regressions pass. Metadata survives D3D11VA copy-back through libplacebo reshape/conversion. | None under the stated SDR output contract. |
| R69 integrated workflows | Native local/network playlists, controls, seeking/rate, Windows audio-session volume/mute/restart, tracks/delays, external SRT first/restart, history/privacy/library, fullscreen/keys, EOF/error recovery and representative light/dark 100/150/200% appearance pass. | None. |
| R70 delivery/reproduction/preservation | Normal source-bound1.1.0 portable binary, all 116 corresponding library sources and checksums published once; independent downloads/hash/native checks pass. Profiles preserved, source synchronized, reusable build binding/weekly schedule verified and exact D/E scratch retired. | None. |

[Source-bound native acceptance](resources/s8/native-integrated-verification.json)
records the selected real workflows, positive/negative pixels and applicable
evidence reuse. It is a pre-release snapshot; its historical ACTIVE/remaining
fields are superseded by [final delivery](resources/s8/final-release.json).
Original failed attempts remain diagnostic evidence and are not counted as passes.

The shipped MPV SHA-256 is
`7ca5086cd73b6188f2e1181ac28dbc5ab8e757cd881c2255591909f24f612e2a`.
Output is full-range BT.709/sRGB SDR on the actual HDR-capable/SDR display setup.
Native Dolby Vision signaling and full Profile 7 FEL reconstruction are not claimed.
Advanced tools requiring VLC remain reachable and explicitly identify that need.

Normal run 20/ticket 125 exited 0 with no OOM, an empty Linux group and released
private mounts; peak charged memory was 1,822,052,352 bytes. The final Qt plugin
SHA-256 is `eab816bf0c122d3ee6865bc7acb38aa96274eb6cb3e9a4c21c24b9ea2d8b995f`.
Normal VLC, normal MPV SDR and normal MPV P5 show actual pictures, natural EOF and
ordered teardown. Independent downloaded-package MPV P5 and VLC checks also pass.
The normal package has no diagnostic hooks and its delivered portable profile is empty.

Inactive-desktop MPV cannot prove actual presentation. Normal MPV acceptance used
public synthetic saved offscreen geometry, nonactivating startup, and passive
owned-window events after private-desktop placement proof. Every visible owned
window remained outside the displays; no foreground ownership/input-desktop
change occurred. No OS input, desktop switching or Coordinator UI controls were used.

The existing source/build/dependency objects are retained at
`D:/VLC-Redesign/build/windows-x64`, with the same-volume identities and a verified
continuing consumer, `vlc-weekly-upstream-sync-and-release`. Gate 126 checked the
new binding read-only: clean exact c8 source, valid configuration/runtime hashes,
no initialization/rebuild, empty group and released mounts. Three bounded private
DV clips serve only local weekly acceptance; never publish them or their frames.
The existing Monday 09:00 Europe/Bucharest schedule was updated and read back.

The final D: cleanup ticket removed 14,312 members/6,458,996,106 logical bytes;
the E: controller ticket removed 28 members/24,038,804 bytes, without exclusions
or errors. Earlier closed native/normal copies were cleaned at their last-use
checkpoints. Current local release qualification and original control provenance
are retained at `D:/VLC-Redesign/releases/1.1.0/verification`; full media/frames and
spent test copies are absent. Frozen controls retain original paths for provenance,
not as relocatable installed launchers. [Reproduction](REPRODUCTION.md) records
the supported current build binding and evidence limitations. Historical assembly
details remain in the c8 Git version of this plan and the bounded local receipts.

Preserve the canonical checkout/AGENTS, installed profiles, original settings,
prior releases and unrelated WSL distributions. Use the installed WSL gate with
the 4 GiB shared VM, 3.5 GiB workload/512 MiB swap, one CPU/compiler. Do not repeat cold
SDK setup or configure unchanged inputs, reinitialize retained inputs, import a
distribution, migrate a VM disk, stop all WSL, raise budgets or control the desktop.
Resume each owned operation by its original identity; reuse unchanged acceptance
evidence. Validate coherent integrated behavior, not a build after every edit.

Closure assessment: existing VLC queue/history/configuration/audio owners remain
authoritative. MPV is bounded to the required app-local engine path; no general
provider framework, speculative refactoring or new persisted volume store was added.
No native code changed during final documentation closure; no additional build is needed.

## Earlier-stage reconciliation and current stage boundary

- S0 satisfied: `Darkaxt/vlc` is a GitHub fork of `videolan/vlc`; baseline pinned; application source unchanged; specification and stage map registered; intact Figma archive, archive/design inventories, attribution and editable-access links preserved. All 18 relative links resolve. ZIP contents and hashes passed, and offline semantic decode round-trip passed. All eight changed files were independently retrieved from GitHub at registration commit `327b3fd94a9f4bb26676429010fee3c489e98dff` and matched the local bytes, including the original Figma SHA-256. Remote master matched the registration commit. Derivative repository copies and temporary decoding files were removed through reviewed cleanup; the user's original Downloads files remain untouched.
- S0 remaining: none.
- D1 satisfied: fresh pinned-source decode and semantic round-trip; registered component/variant identities verified; two selected screens rendered offline; three custom icon variants exported as actual SVG vectors and PNG; original source and output hashes checked; both screens visually compared with native Figma after user sign-in. Clean unpatched locked dependencies were used, and exports succeeded with `fetch` disabled. Source layout/appearance is recoverable, with the documented renderer differences retained as limitations and Figma fallback.
- D1 remaining acceptance criteria: none. The bounded comparison did not require pixel-identical reconstruction; font metrics, blur/shadows and some transformed/clipped icon geometry differ. Hosted Figma remains necessary for affected exact exports. Full-project reconstruction and VLC playback are not claimed.
- D1 acceptance verification closed at 2026-10-17T01:06:10Z; work started at the user turn 2026-10-17T00:43:38Z. Elapsed agent wall time through acceptance/documentation: 22.5 minutes, including investigation, implementation, dependency setup, native reference access and validation. Final commit/synchronization/temporary cleanup are delivery overhead reported separately if material. This is not measured human labor or an estimate for the whole VLC fork. A repeat selected export took 11.09 seconds; first-run setup is excluded from that export duration.
- D1 refactor assessment: no unrelated refactoring or general-purpose Figma infrastructure needed. The instance/style adapter exists only to resolve observed failures on the selected source. No production assets or application source were changed.
- S1 satisfied: R01 upstream provenance and unchanged VLC source; R02 pinned Windows x64 build and successful real native playback; R03 public module/options and source menu/dialog inventories; R04 unchanged installed profile and documented persistence/migration/recovery preservation contract. Fresh native acceptance verified changing video, nonzero PCM, natural end-of-stream, the missing-file negative control, Qt/Direct3D11 first picture, input release, finished Qt event loop and normal process exit. Plugin-cache generation and inventory exited normally; no plugin-load errors remained. See [acceptance evidence](resources/windows-baseline-verification.json).
- S1 remaining acceptance criteria: none. Dependency-only static unwind linkage and the accepted MinGW 12 process-exit backport resolve the observed loader/shutdown failures; libtool startup-object selection was regenerated and verified. PE imports and ASLR/high-entropy/NX flags passed. The original VLC source and contrib archive remain unchanged. Target Qt package/qconfig metadata is 6.8.3, with host qmake and the archive's separate qtcoreversion header reporting 6.8.0; the recipe records these separately.
- S1 acceptance closed at 2026-10-17T03:42:46Z. Recorded work began at 01:11:49Z: approximately 151 minutes of agent wall time through acceptance, including setup, downloads, builds, dependency diagnosis/correction, documentation and validation. The initial source build took 41 minutes 26 seconds. This is measured first-run effort, not human labor or an estimate for redesign implementation. Cleanup/commit/synchronization are delivery overhead.
- S1 refactor assessment: no unrelated refactoring, new application abstraction, persisted state or UI behavior was needed. Build/inspection tools and the isolated runtime backport serve this baseline only. Minimized Qt and decoded PCM evidence do not establish complete interactive UX, physical speakers, every device or every network/disc capability.
- S1 cleanup: transaction `1687b77b32547b9bb412e762e97ba901` is APPLIED, with all 859 reviewed members and 29,592,019,339 logical bytes removed, no errors/exclusions, and the exact E: scratch root confirmed absent. The temporary `VLC-S1-20261017` WSL registration was removed; Ubuntu and Docker remain registered. Compact evidence and reproduction tools are preserved in the fork. Cleanup/retirement completed at 04:09:58Z, about 27 minutes after acceptance; exFAT content review and removal revalidation account for most of that overhead.
- Product stages: S0, D1 and S1-S8 are COMPLETE. No stage is ACTIVE under the current contract above; S9 remains NOT STARTED. S7's final release delivery and the earlier resource recovery/cleanup are verified. Separate installation over existing VLC remains outside scope.
- Blockers: none for S0, D1 or S1. S3 acceptance and delivery are verified; it has no remaining blocker.
- Tracked deferrals: none. The former startup-paused WASAPI defect was resolved and verified in S7/R61; it is not an open S8 requirement. S8 has no remaining acceptance gap, blocker or tracked deferral.

## S7 execution and acceptance contract

Authorization is `already_authorized`; this is one integrated final stage. The user requested the S9 plan addition and continuation of S7, without activating S8/S9.

| Acceptance unit | Satisfied and verified in S7 | Remaining acceptance |
|---|---|---|
| R01-R04 provenance/capabilities/state | Exact fork commit bound to normal binaries and corresponding source; every baseline module role and option/type preserved. Prior-profile/restart tests preserve malformed state, appearance, selected audio and unknown font. Final installed configuration/database and language comparison is unchanged. | None. |
| R61 integrated playback | Both startup modes; real local audio/video, multiple tracks, text/bitmap subtitles, local/HTTP playlists, nonseekable/missing media, keyboard/fullscreen, library/queue, natural EOF and process exit. Native WASAPI and cross-process pipe red/green regressions pass. Actual downloaded normal package passes picture/EOF/input release/library/Qt shutdown. | None. |
| R52 presentation | Inspected player, native preferences, library and font-page matrices in light/dark at DPR 1/1.5/2; Figma chrome geometry, Inter typography, contrast, resize/focus/long Unicode and Greek native labels. Earlier unchanged workflows retain applicable source-bound acceptance. | None. |
| R60 provenance/licenses | 199 Qt production inputs, 80 design vectors, 37 loose/skin assets and locale catalogs audited. Actual delivered notices and 106 matching dependency source archives checked. Full required licenses retained; no downloaded Delicious font or private test data shipped. | None. |
| R65 first-run font download | Real publisher HTTPS download and validated profile cache; actual native skins2 consumption; offline FreeSans fallback, cancel/retry/corrupt-cache preservation and restart/reopen without another download. Both font paths also pass with normal final binaries. | None. |
| R62 reproducibility/recovery/source/final release | Verified implementation pushed to existing public fork, exact source-bound normal build/revision relink, documented packaging/recovery/upstream sync, published 1.0.0 binary/source/checksums, independently downloaded manifests/hashes/version/PE/signature state and native behavior. Owned VM, D: scratch and E: cleanup controller absent; Ubuntu/Docker/default bindings preserved. | None. |

Current evidence: [release](resources/s7/final-release.json), [normal native runtime](resources/s7/final-normal-native.json), [source identity](resources/s7/final-source-parity.json), [resource-bounded builds](resources/s7/final-build.json), [preservation](resources/s7/final-preservation.json), [asset audit](resources/s7/final-runtime-assets.json), [VM retirement](resources/s7/owned-wsl-retirement.json), [scratch cleanup](resources/s7/final-scratch-cleanup.json). Every requirement is mapped in [the reconciliation ledger](resources/s7/specification-reconciliation.json).

The final normal build and revision relink exited 0 with empty cgroups, zero OOM events and the measured 4 GiB VM / 3.5 GiB workload / 512 MiB swap / one CPU limits. Their peaks were 3,692,720,128 and 643,239,936 bytes. The final source packager-only change required revision/core/launcher relinking; unchanged normal Qt bytes were verified. Gettext's generated catalog normalization is checked for semantic equivalence before restoring tracked source bytes; a genuinely changed Greek message is rejected by the negative control. Both final archives bind to the exact application commit, not a diagnostic overlay on upstream HEAD.

Historical build/test failures remain failures in their named evidence files. Earlier temporary mirror, archive-reader, native filesystem, Qt driver and locale-environment issues have verified corrections. No unresolved S7 acceptance criterion, blocker or tracked deferral remains. [Final controller cleanup](resources/s7/final-control-cleanup.json) is APPLIED with every inspected member removed and the exact root absent. Native UI checks used app-owned events on inactive desktops; captures exclude separately composed video/physical backdrop and establish no physical-listening or Dolby Vision output claim. The delivered Windows binaries are unsigned and report NotSigned; no signing claim is made. No separate installation over the user's VLC occurred.

The Rust improvement scope is R66/S9 after S8. Planning is satisfied; implementation remains NOT STARTED, with no profiling result or resource saving claimed. No S7 acceptance is deferred to those proposed stages.

## S2 execution and acceptance contract

Authorization is already granted. Preserve the reference design and existing VLC controllers; no new playback engine, web replica or general automation framework is needed.

- **R10 / S2 player:** derive source dimensions, spacing, type and colors from the retained Figma nodes before editing. Integrate compact transport/volume, seek between transport and volume in the same bottom row, title/window controls above, separate track/queue entries, and real open/play/pause/stop/previous/next/volume/mute/seek/fullscreen. Keep both light and dark appearance.
- **R11 / visibility:** top/bottom activation regions drive fullscreen chrome from actual pointer, focus and menu state. Retain controls while focused or a menu is open, hide upon leaving, and provide a discoverable hide-all command/shortcut. No delay-based visibility synchronization.
- **R12 / queue:** picker and drag/drop add actual files; remove/reorder preserve playback identity/order; current item and known total duration are visible. Verify edits, next/previous, empty queue and unknown duration separately from stored playlists.
- **R13 / tracks:** separate subtitle/audio entry points, audio-device selection and reachable video tracks; verify real multiple tracks, disabling subtitles, actual device selection and no-track states.
- **R14 / menus and resume:** keep main/context menus and their existing actions reachable, show resume near playback when actual history exists, preserve privacy and keyboard mappings. Later S5 reorganizes broader settings/shortcuts; required S2 player/menu/resume behavior is not deferred there.
- **R04 / state:** reuse existing configuration/queue/history owners and identities; record any necessary new setting's defaults, persistence, migration, reset and recovery before acceptance. Native verification uses isolated E: profiles; compare the installed profile without publishing its contents. Verify restart with representative prior configuration for any changed stored state.
- **R52 / visual acceptance:** establish a concrete source-node/layout contract, inspect rendered native Qt screenshots and measured item geometry against Figma at source aspect/viewport and resized windows, in light/dark and 100/150/200 percent scaling. Check focus, labels, contrast, long text, clipping and open sidebar/menu states. Do not accept the offline renderer's known font/effect/icon errors as design intent. Use original vectors or verified native Figma exports for affected assets; retain licenses/provenance for assets added in this stage.

Execution stays within this single stage: reference/geometry and source integration analysis -> coherent Qt/QML player/queue/track/visibility implementation -> real native workflow and visual acceptance -> reconciliation/cleanup/commit/synchronization. Test-first checks target behavioral contracts where useful; formal acceptance applies to the integrated player, not isolated controls. Add only missing diagnostics needed for these checks and reuse native Qt/accessibility/testing support.

**Current acceptance:** S2 is COMPLETE. Its functional, visual and normal-runtime criteria are verified, and temporary cleanup is complete. The integrated diagnostic build has passed the real player workflow and visual contract:

- R10/R12: actual advancing playback, pause, slider seek, Stop, next/previous after queue edits, picker addition, Qt URL drop, sort/remove preserving the current input, known and mixed unknown-duration totals, and final-item removal to the visible empty queue. The actual localhost stream advanced with unknown length and disabled seeking; its server and the player exited normally.
- R11/R13: native fullscreen edge regions independently reveal their chrome; leaving hides it; keyboard focus, an open native main menu and track popup retain the relevant chrome. Ctrl+Shift+H/Escape hide/restore. Real alternate audio/subtitle selection, subtitle disabling, explicit output-device selection, reachable video tracks, no-audio/no-subtitle video, no-video audio, and constrained popup scrolling are verified. A final 200% dark run verifies pointer coordinates, keyboard focus, accessible labels, popup scrolling and queue fit.
- R14/R04: real history is saved, restored after full process restart, and resumed at the stored engine position after the clock advances. Escape dismisses the suggestion. With existing `save-recentplay` disabled and restore policy Never, no prompt appears and stored progress remains unchanged. No new persisted setting or migration was introduced. Installed configuration hashes still match the pre-test snapshot.
- R52: actual composed video captures pass in light/dark at 100/150/200%, both reference aspect and 680×420 logical resized windows. Source 100% geometry is 1920×1080, title 40px, single-row controls 54px and seek 1238px. A 472px compact window retains all actions and an operable seek target. The retained Figma vectors, Inter font, source colors and single-action resume banner are used. Long multilingual metadata elides within the queue. Focus/accessible labels are inspected; source colors are preserved without claiming a WCAG certification.
- Native blur is verified on actual composed pixels: the video swapchain copies sit above the unfiltered video and are clipped to chrome/resume bounds. The regression rejects both the earlier unblurred chrome and whole-picture blur. The main picture remains sharp. The Figma radius-to-Gaussian-sigma conversion is a visually checked renderer mapping, not a mathematical pixel-identity claim.

**Remaining acceptance and internal blockers:** none for S2. All player functional, visual and normal-runtime acceptance checks pass. The final normal build has no diagnostic markers; its actual delivered path passes plugin-cache generation, first picture, natural EOF, input release, Qt event-loop exit and process exit 0 with no QML runtime warnings. Named QObject callbacks resolved the EOF teardown failure, preserving queued initialization while cancelling it at owner destruction. The installed profile remains unchanged. Reviewed temporary cleanup is complete; the verification record is ready for the final source commit and authorized synchronization. Those delivery actions follow this reconciliation. S3-S7 remain NOT STARTED; there is no external impediment or tracked deferral.

**Root-cause corrections:** the unavailable QtQuick.Shapes import was replaced with original Figma volume SVGs; video hover and the observing keyboard filter now preserve the actual input paths; cached media-name notification exposes the filename fallback correctly. The pinned UPnP 1.14.31 MinGW aliases rewrote inline POSIX functions into recursion, causing the first media-library shutdown to fail; the source guard, native URL regression and subsequent normal media-library exits verify the repair. Blur ordering and all four clip bounds are corrected and pixel checked. A diagnostic-only wheel timestamp now shares the real pointer clock; the failing high-DPI scroll check passes after that correction. Normal EOF also exposed unguarded delayed callbacks in the existing miniplayer/navigation UI; binding each queued method to its QObject owner removes the shutdown warnings, verified by the same normal-runtime regression. Failed/cancelled observations remain failures and are not substituted for acceptance evidence.

All build/test scratch has been removed through reviewed cleanup. Main transaction `ea5ea5bb69e8f9e4ffa5e07924eed0c3` is APPLIED; the separately reviewed process scratch transaction `db07f6ec02e235106bba4b8007f20ef4` is APPLIED. The exact E: scratch root is absent and the owned `VLC-S2-20261018` WSL registration is removed; Ubuntu and Docker remain. Review-runtime test preferences were cleaned through `b9e15e2659e5cc42d065fdfd084045a8` and `2c84125cbb0201d97c47e557ba2c37e0`, preserving its intentional portable directory. The earlier source-side bytecode cleanup `fd6dc72114129dc3880187b207ca625f` is APPLIED. No helper deletion error remains.

Compact [S2 acceptance evidence](resources/s2-verification.json) records the actual workflows, source/build identities, history/privacy results and visual matrix. The normal local review artifact is `E:/VLC-Redesign/S2`, with native captures and fuller evidence in `review`. No derivative design PNG/PDF exports were added to Git. See the [inspection and normal-runtime regression contract](../../tools/windows-player/README.md).

S2 refactor assessment: playback, history, queue and configuration remain with their existing VLC owners. The new chrome and bounded Windows compositor helper serve the current design requirement. The owner-bound queued methods resolve the concrete EOF lifetime failure without a general scheduler or null fallback. Existing shared controls remain for other views; no speculative engine abstraction or additional refactoring stage is warranted.

S2 closure is limited to the working player. The user has now authorized S3 below; S4-S7 and proposed S8 remain NOT STARTED. This does not declare the full redesign complete.

## Stage operation

Activate only one stage after implementation is authorized. Record acceptance criteria satisfied and remaining, blockers with their resolution conditions, and any tracked deferral with its exact later-stage owner and final verification. Close a stage only after inspected verification covers all its criteria. Prioritize the earliest actionable blocked required stage and retain the one-ACTIVE-stage limit.


## S3 execution and acceptance contract

Status: **COMPLETE**, already_authorized on 18 October 2026. Native acceptance, cleanup and source synchronization are verified. Execution is paused before S4.
Use the existing player/controllers and the archived Figma Controls variants
(`498:2937` video, `536:1059` audio, `763:1958` subtitles, `2238:9432`
playback, `2139:8124` waveform, `3744:12361` subtitle timeline), plus the
400-wide effect panels and 1048×800 matching dialogs. Source geometry,
Inter typography, icons and light/dark styles remain authoritative.

| Acceptance unit | Implementation and required verification | Current result / advancement blocker |
|---|---|---|
| R20/R22/R23 subtitle workflow | Real local file/folder/queue matching, ambiguous/unmatched/manual correction, persistence, missing/moved paths; live subtitle appearance/delay and supported text cue timeline; group presets with explicit precedence; consecutive episodes and restart. Preserve upstream image-subtitle playback with an explicit unavailable timeline. | Native file/folder/queue matching, manual corrections, association recovery/isolation, live appearance, SRT/ASS timing/seek/restart, embedded PGS playback, show precedence, restart and reset/removal are verified. Final integrated/normal-runtime reconciliation passes. |
| R24 audio/video effects | Figma sidebars bound to existing real filters, their ranges, presets, reset and live effects; capability-based HDR/resolution. | Native invert/crop/reset pixels, equalizer PCM gain/reset, pitch frequency and exact upstream preset/band/two-pass behavior are verified. Ranges and HDR/source-resolution capability reflect the engine. Final normal-runtime reconciliation passes. |
| R15 previews/waveform | Actual input/time thumbnails and decoded audio waveform; bounded storage/work; invalidation, responsive seek/playback and explicit unsupported/nonseekable states. | Distinct input/time previews, actual quiet/loud and selected-audio waveforms, unchanged-hover reuse, input invalidation, cancellation and unavailable HTTP/audio-only cases are verified. Native v21 also proves repeated seeking and advancing primary playback while waveform decoding is active. Final normal-runtime reconciliation passes. |
| R25 playback tools | Actual speed/reverse capability, cancellable sleep timer with explicit restart policy, analysis/timeline toggles and actual metadata. | Native engine speed, unavailable reverse, real timer expiry/cancel/restart, visibility persistence, keyboard toggles, statistics and source metadata are verified. Final normal-runtime reconciliation passes. |
| R21 remote subtitles | Document provider contract before implementation, visible network/auth/error states, real authorized search/download/association. | The user-selected OpenSubtitles.com, SubDL and SubSource workflows pass real native search/download/selection/save, ZIP64/season archive choice, errors, cancellation/input changes, meaningful names, multiple additions and restart. The authorized free OpenSubtitles consumer remains in the user account. Keys are session-only; encrypted audit material was removed during reviewed cleanup. No credentials or subtitle payloads are published. |
| R04/R52 integrated quality | Preserve installed profile; define versioned new state/defaults/manual precedence/reset/recovery; legacy configuration and restart; Figma light/dark, representative scaling/resizing/keyboard/long labels; normal build without debug hooks; clean scratch and verified commit/source sync. | Legacy defaults and byte preservation, corrupt/newer-version/oversized recovery, Figma light/dark 100/150/200 percent, all four pages, resizing, long fields and keyboard focus/toggles are verified. All accepted snapshots resolve their assets without QML errors. The normal build/runtime, source/evidence reconciliation, installed-profile preservation, cleanup and authorized commit/source synchronization also pass. |

No blockers or tracked deferrals remain. Every assigned acceptance unit is verified. The temporary root `E:/Temp/vlc-s3-20261018`, registered before creation with cleanup transaction `9b32d58f2f97f14de58debdd3b6be417`, is now absent.
Normal S2 review output is preserved independently at `E:/VLC-Redesign/S2`.

Final S3 reconciliation (19 October; native acceptance, normal runtime, cleanup and source delivery verified):

- **R15 satisfied:** distinct real input/time previews, unchanged-hover reuse, aligned quiet/loud and selected-track waveforms, bounded one-job/one-image/fixed-bin storage, cancellation/input invalidation and unavailable nonseekable/audio-only cases. Primary playback and repeated seeks work during active decoding; the second identical seek returns from 28.084 s to 24.646 s. The corrected slider binding also passes volume mouse/Tab/arrow/repeated-click checks.
- **R20/R22/R23 satisfied:** file/folder/queue matching, ambiguity and manual correction, saved associations, missing/changed identities and moved-media isolation; live font/color/outline/size/position pixels; adjustable cue offset and SRT/ASS FPS/delay alignment after seek/restart; preserved embedded PGS pixels with unavailable text timeline. Show defaults, most-specific folder presets, manual input choices, consecutive episodes, restart and reset/removal are verified. Native WebVTT keeps original timing and disables its unsupported FPS override.
- **R21 satisfied:** real native HTTPS search/download/selection/save for OpenSubtitles.com, SubDL and SubSource; valid ZIP64 and explicit five-episode archive choices; authentication error preservation; cancellation/input change without stale association. Meaningful filenames preserve original member/release, public provider reference, canonical language and actual format. Compact track labels put title/episode first. Three additions remain distinguishable and labels restore correctly after restart. Credentials and downloaded subtitle payloads are excluded from source delivery.
- **R24 satisfied:** actual invert/crop/reset pixels; equalizer PCM gain/reset; octave pitch change; exact upstream preset bands/preamp/two-pass behavior. Backend ranges and source HDR/resolution capabilities remain authoritative. The fixes refresh preset initialization coherently and preserve signed fractional gains.
- **R25 satisfied:** actual speed and reverse capability, real sleep expiry/cancel/restart policy, persistent visibility flags, actual statistics/metadata and keyboard toggle behavior.
- **R04/R52 product acceptance satisfied:** legacy font/size and configuration preservation; missing defaults; corrupt/newer-version/oversized stores preserved byte-for-byte; rejected mouse/keyboard toggles retain accepted state and visible recovery status. All four sidebars pass light/dark 100/150/200 percent, resized focus and real Tab navigation, with resolved assets and no QML errors. At 100 percent the panel is 400 by 946 with a 769-pixel body; other scales use a 1920 by 1080 physical viewport and the documented height clamp. Native runtime and original installed-profile preservation are verified; the prior isolated working profile was restored.
- **Normal-runtime acceptance satisfied:** the actual `E:/VLC-Redesign/S3` package passes plugin-cache generation, first picture, natural EOF, input release, Qt event-loop completion and exit 0, with no plugin-load/QML errors and no diagnostic transport or hooks. Windows/chroot implementation sources match; final LF normalization changes only evidence JSON line endings.
- **Refactoring assessment:** the existing VLC controllers own playback/track/filter state; the new store owns only S3 associations/presets/toggles. Bounded analysis and three explicit providers serve current requirements. No additional architecture or remediation stage is needed.

[Verification](resources/s3-verification.json), [workflow measurements](resources/s3/workflow-metrics.json), [native observations](resources/s3/native-observations.json), [theme/scale review](resources/s3/scale-matrix.png), [track names](resources/s3/subtitle-names.png), [subtitle appearance](resources/s3/subtitle-appearance.png) and [timing pixels](resources/s3/subtitle-timing.png) preserve compact evidence. The original Figma and exported-icon hashes still match their registered provenance.

**Cleanup satisfied:** transactions `9b32d58f2f97f14de58debdd3b6be417`, `87c5398ed57f434b64c0891f782ee8fe` and `c55f34ee4edb5ce5e62d809e6a4a09a2` are APPLIED with no errors/exclusions. All 11,060 reviewed members and 14,297,318,943 logical bytes were removed. The exact E: scratch and generated bytecode roots are absent; the disposable WSL instance is retired, Ubuntu/Docker remain, and the normal review runtime has a fresh empty portable profile. These are logical deletion counts, not a physical-free-space claim.

**S3 COMPLETE:** all assigned acceptance criteria and required integration are satisfied and verified. No blocker or tracked deferral remains. Implementation commit `523d4146fe2678239126cc0b14fbff3315a6265f` was independently matched to `origin/master` after the authorized source push; this documentation records that completed delivery. The final documentation head is checked separately after synchronization. The normal review runtime remains at `E:/VLC-Redesign/S3`. S4-S7 and proposed S8 remain NOT STARTED; no installation or release occurred.


## S4 execution and acceptance contract

- **R30:** Figma library chrome, discoverable title/sidebar entry, compact library alongside playback, full library/miniplayer/queue; real item drag into queue preserves current playback.
- **R31:** real indexed videos/folders/music/network/playlists/recents/home; breadcrumbs/address/search/grid/list/detail/sort/watched filters; music songs/albums/artists/genres; missing metadata and empty categories.
- **R32:** stored playlist create/manage/add from other views; persistent folder/playlist pins; recent/resumable home respecting history/privacy; restart and queue independence.
- **R33 open portion:** file/folder/disc/network URL and playlist/capture/clipboard/recent entry points; one real network playlist; preserve upstream actions without bundled third-party channel lists. S5 retains conversion/stream configuration organization.
- **R04/R52:** existing state owners and installed profile preservation; document any new persisted key's defaults/precedence/migration/reset/recovery; real native light/dark, scale/resizing/keyboard/long text Figma comparisons; affected S2/S3 regressions; normal runtime without hooks; reviewed cleanup and verified source delivery.

All assigned S4 acceptance criteria are satisfied and verified. No blocker or tracked deferral remains. S4 closes at its requested stop; S5-S7 remain NOT STARTED.


S4 reconciliation checkpoint (23 October):

- **R30 native acceptance verified:** indexed local/HTTP playback; title/sidebar entry; compact/full library, miniplayer and queue transitions. Held internal drag adds real media while the same input keeps playing and its clock advances. The final first-unselected-row case passes after moving selection commitment out of the held gesture. The complete miniplayer moves and fits after resize. These are Qt framework events without OS foreground ownership; desktop OLE routing is not claimed.
- **R31 native acceptance verified:** Unicode/# indexed roots and subfolders, complete breadcrumbs/direct empty-folder addresses, folder/root search, Grid/List/Details, title/order/watched sorting, watched/unwatched roundtrip and partially watched filtering. Mixed native media models expose all audio files when browsing from the current audio title, preserving paused input/time. Songs/albums/artists/genres use actual metadata, including a file without metadata. The native root/subfolder APIs return all children, so search/sort/cache pagination are applied explicitly.
- **R32 native acceptance verified:** stored playlist create/fill/rename/delete/remove-selection without queue/input changes; folder/playlist pins and view persistence across restart. Home uses native Continue Watching, Listen Again and history-ranked Frequently Visited Folders. Actual resume advances from the stored 0.749809 position to 90.016 and 90.140 seconds. History-disabled views instantiate no history models and exit normally; clearing history empties all three shelves. A 1340-unit playlist name survives pin/restart with a bounded 1024-unit cached shortcut, resolving its full native name on opening; the owned fixture was unpinned and deleted.
- **R04 state acceptance verified:** the existing interface owns only `redesign/library-v1` pins/details; existing `MainCtx.gridView` remains the Grid/List owner. Malformed/newer/oversized/legacy-grid/wrong-identity stores remain read-only and byte-preserved through normal exit. Reset removes own pins/details while preserving the existing List preference; a missing key remains absent. Installed-profile hashes have matched the original baseline; final post-runtime comparison remains.
- **R33 open acceptance verified:** actual HTTP M3U expansion and decoded first video. File/folder/disc/network/capture/clipboard and recent entry points remain reachable, including narrow menu scrolling/keyboard focus. Existing upstream advanced actions remain available; S5 owns conversion/stream configuration organization. No physical disc/capture device, global clipboard read or third-party channel-list claim is made.
- **R52 visual acceptance verified:** Home/Network edge fragments are absent. Original signed Figma matrices and cached Boolean outlines are preserved. Native Home headers/cards/shelves, rounded artwork, compact navigation and source icons pass measured source geometry in light/dark and representative 100/150/200 percent scaling. Long/narrow breadcrumbs, Home/form focus reveal, bounded menus and miniplayer resize pass. Final network/context glass matches source fill/corners/blur; its resources exist only during a visible popup. Qt's cached-shader manager status is not a valid completion predicate; resolved textures, shader errors and actual pixels govern readiness. All four existing S3 media-tools pages open with resolved assets and no QML errors. Final composed player pixels show real video in both themes; a glyph-free light-theme sample has 38 blurred chrome levels versus six in the sharp picture.

**S4 COMPLETE:** native product acceptance, normal runtime at the actual review path, source parity (with recorded line-ending-only normalization), installed-profile preservation, reviewed cleanup and verified implementation source synchronization pass. [Verification](resources/s4-verification.json), [native evidence](resources/s4/native-observations.json) and [workflow metrics](resources/s4/workflow-metrics.json) retain the reconciliation. The normal review runtime is `E:/VLC-Redesign/S4`. Implementation commit `091137df2081df5e3cf2a8886463e8400a9050a3` was independently matched to `origin/master`; this closure documentation is synchronized afterward. S5 has not started.

The pinned Windows baseline completed at 2026-10-23T01:16:28Z in disposable `VLC-S4-20261023`, under the registered E: root. Fresh overlay mtimes are required to regenerate changed MOC/QML inputs. A history-disabled native assertion was traced to a null ML owner, corrected and revalidated. Two failed test launches were retained as failures: an unsupported theme CLI option and an overlapping profile restart; neither caused a product workaround. The HTTP fixture server has exited normally.

CDB cleanup transactions `ae534ace91986e0dd81c8659381acc47` and `5dfc5dc1f78fe9422b5d85372d35eb54` removed exactly nine new symbol files (7,008,256 logical bytes) and eleven new empty directories. Their exact paths are independently absent; pre-existing cache entries were preserved. Main E: cleanup transaction `9be92acd7bbe74e138e0666a6e919364` is APPLIED with 5987 members and 10,000,747,691 logical bytes removed, no exclusions/errors, and the exact scratch root absent. Normal-review profile transaction `56af18723805dfc73d1b38d39cd243be` is APPLIED with ten members and 606,799 logical bytes removed; a fresh empty portable directory is the intentional review deliverable. Ubuntu/Docker and prior S2/S3 review runtimes remain. These are logical counts, not physical free-space claims. No intermediate application release or installation occurs.

**Closure refactoring assessment:** existing VLC controllers and ML models retain playback/library identity ownership. The new store owns only pins/details, and existing Grid/List state remains authoritative. Shared popup glass serves two current source designs with visible-lifetime ownership. No material required consolidation, new abstraction or additional implementation stage is warranted.


## S5 execution and acceptance contract

S5 is COMPLETE. Every assigned product, verification, preservation, cleanup and implementation-source delivery criterion is satisfied.

- **R03/R14/R33:** reconcile the native capability/action inventory; preserve all commands and resume/privacy behavior; make conversion and streaming configuration distinct from ordinary opening.
- **R40:** direct bookmark action and conflict-checked shortcut, native bookmark/chapter sidebar with real seeks, editing/removal and restart persistence. Retain native media identity/storage.
- **R41:** directly accessible shortcuts, real mappings/conflict handling/remapping, input-field focus, action feedback/preferences.
- **R42/R43:** Figma preferences categories, integrated basic/advanced sections, visible help, real native option metadata/defaults/ranges/restart/persistence, complete option reachability, separate installable add-ons/extensions and internal module settings; real supported extension verification.
- **R04/R52:** explicit changed-state contract, installed-profile preservation, prior-setting/restart/reset/recovery behavior and actual native Figma comparison at representative theme/scale/resize states including Widgets.

**S5 COMPLETE (24 October):** all assigned acceptance criteria were satisfied and verified. No S5 blocker or tracked deferral remained. At that close, S6-S7 and proposed S8 had not started and authority stopped after S5. The subsequent S6 authorization and current completion are recorded above; no intermediate application release or installation occurred.

| Acceptance unit | Satisfied and verified | Remaining / blockers / tracked deferrals |
|---|---|---|
| R03/R14/R33 | All 1755 public native option keys match the UI, with one Qt configuration owner. Main/context menus retain upstream builders. Real resume and history-disabled privacy pass. Distinct native Convert/Save and Stream paths reach actual configuration; real default H.264/MP3 output finalizes, independently probes as 90.076 seconds and reopens with both tracks and an advancing clock beyond 86 seconds. | None. |
| R40 | Native bookmark add/seek/rename/remove, embedded chapters, Unicode title/restart, media isolation, no-chapter/no-ML/nonseekable states. Real native database refresh preserves the timestamp-selected bookmark and unsaved rename draft. Test bookmarks are removed afterward; the original three remain. | None. |
| R41 | Reserved shortcut rejection, explicit conflict/assignment/Cancel, remapping/restart, real play/bookmark/jump actions, native and Quick field focus, feedback options/defaults/range and shortcut-only Reset staging/Cancel/Save/restart preserving unrelated settings. | None. |
| R42/R43 | Thirteen actual source categories, native metadata/help/defaults/ranges, lazy module search and typed settings Save/restart. Legacy views 0/1/2 and invalid accent preservation; locked Save/Reset byte and memory rollback, Cancel/retry and confirmed full Reset. Read-only language lookup preserves the absent installer key through startup/open/Cancel/unchanged Save/full Reset. Supported VLSub activation/configuration/search/info and native add-on manager work; internal modules remain in category advanced sections. | None. |
| R04/R52 | Native recovery Yes/No/unanswered state and existing storage owners. Scoped native config/PCR/Qt lifetime regressions pass. Actual final Widgets/QML captures and measured source geometry pass representative night/day 100/150/200-percent, keyboard, Unicode and narrow file-editor cases. Current source/build parity and installed-profile/registry preservation pass. The actual normal package passes native ML startup, first picture, natural EOF, input release, finished Qt event loop and exit 0, with no QML/plugin-load errors or diagnostic hooks. Exact reviewed cleanup and verified implementation-source synchronization pass. | None. |

Native regression evidence preserves false config-save success returns, the late-track PCR assertion and cursor invariant, shortcut/recovery owner-lifetime errors and MinGW timer/regex TLS teardown failures. Their corrections use existing native owners; no timer waits, allocator poisoning, disabled JIT, replacement bookmark schema or substitute settings database is introduced. Functional observations from older failed-exit runs remain separate from verified normal exits. Duplicate plug-in discovery, mislabeled category traversal, overlapping launch, premature output probe and a test launch without its companion DLL are excluded from acceptance.

Native QWidget captures are actual app-rendered pixels; they omit separately composed video and do not prove desktop backdrop blur pixels. Fully offscreen WGC returned a uniform grey frame and is rejected as visual evidence. Source tint/corners are verified in the widget renderer; the existing provider supplies platform backdrop effects where supported. S6 retains its R50 theme/accent lifecycle acceptance, including previously created native dialogs.

[Native observations](resources/s5/native-observations.json), [option inventory](resources/s5/native-options.json), [visual contract](resources/s5/visual-contract.json), [source parity](resources/s5/source-parity.json), [lifecycle regression](resources/s5/lifecycle-regression.json) and [normal-runtime verification](resources/s5-verification.json) retain compact evidence. Actual native matrices cover [all categories at night/100%](resources/s5/categories-night-100.png), [representative day/150%](resources/s5/light-150.png) and [night/200% with narrow forms](resources/s5/dark-200.png). Full native PNGs remain in `E:/VLC-Redesign/S5/review`, rather than duplicating Figma exports.

**Cleanup:** all three [transactions](resources/s5/cleanup.json) are APPLIED with no errors/exclusions: 9949 exact members and 10,465,729,731 logical bytes removed. The exact scratch root is absent, disposable WSL registration `VLC-S5-20261023` is retired and Ubuntu/Docker remain. The normal review package at `E:/VLC-Redesign/S5` has a fresh empty portable profile; prior S2/S3/S4 packages and the installed profile are preserved. These are logical deletion counts, not physical free-space measurements.

**Source delivery:** implementation commit `8cb127eb16689a4905822abf57d4e418b764c33d` was independently matched to `origin/master` after push. Every maintained implementation blob matches the verified build-source hash manifest, including the native files outside the sparse-checkout definition. This closure documentation is synchronized afterward and the final head checked separately. No intermediate release or installation occurred.

**Closure refactoring assessment:** native ConfigControl/metadata/config and interface settings retain their owners. The presentation groups current options and exposes existing extension/module capabilities. Native ML owns bookmarks; selection/draft state is transient UI state keyed by native timestamp. Shared native styling serves the currently required dialogs. Config/PCR/Qt dependency corrections address reproduced current-stage failures with focused native regressions. No additional architecture, abstraction, remediation stage or required consolidation is warranted.
