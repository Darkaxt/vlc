#!/bin/sh
# Rebuild the target Qt suite (qtbase, qtshadertools tools, qtdeclarative, qtsvg)
# in the pinned Windows SDK from upstream's exact contrib recipe and patches.
#
# The SDK image ships host Qt tools of an older minor version in /opt/tools, so
# contrib builds matching host tools into /work/build/contrib (its default
# BUILDPREFIX, already first on PATH in configure-upstream-player.sh). Only the
# Qt packages are built: every other SDK dependency stamp is held as already
# satisfied, and a dry run is audited before anything is compiled. Idempotent:
# a matching receipt for the same recipe/patch identity skips the rebuild.
set -eu
source_root=${1:-/work/src}
contrib_build=${2:-/work/build/contrib/contrib-win64}
archive_dir=${3:-/scratch/mpv-source-inputs}
prefix=/work/build/contrib/x86_64-w64-mingw32
host=/work/build/contrib
contrib="$source_root/contrib/src"
test -f "$contrib_build/Makefile"
version=$(sed -n 's/^QTBASE_VERSION_MAJOR := \([0-9.]*\)$/\1/p' "$contrib/main.mak").$(sed -n 's/^QTBASE_VERSION := $(QTBASE_VERSION_MAJOR)\.\([0-9]*\)$/\1/p' "$contrib/main.mak")
case "$version" in 6.*.*) ;; *) echo "unparsed Qt version: $version" >&2; exit 2 ;; esac
identity=$(cd "$contrib" && cat main.mak qt/rules.mak qt/*.patch qt/SHA512SUMS qtshadertools/rules.mak \
    qtshadertools/SHA512SUMS qtdeclarative/rules.mak qtdeclarative/SHA512SUMS qtsvg/rules.mak qtsvg/SHA512SUMS \
    "$source_root/tools/windows-player/rebuild-qt-suite.sh" | sha256sum | cut -d' ' -f1)
receipt="$host/qt-suite-$version.json"
# Qt 6.12 moved the package version from Qt6ConfigVersion.cmake into the
# Qt6ConfigVersionImpl.cmake it includes; older SDKs keep it in the former.
cmake_version_matches() {
    grep -qs "^set(PACKAGE_VERSION \"$version\")$" "$prefix/lib/cmake/Qt6/Qt6ConfigVersionImpl.cmake" "$prefix/lib/cmake/Qt6/Qt6ConfigVersion.cmake"
}
if test -f "$receipt" && grep -q "\"identity\": \"$identity\"" "$receipt"; then
    test "$("$host/bin/qmake6" -query QT_VERSION)" = "$version"
    cmake_version_matches
    printf '{"qt_suite":"%s","reused_receipt":"%s"}\n' "$version" "$receipt"
    exit 0
fi
for module in qtbase qtshadertools qtdeclarative qtsvg; do
    name=$module-everywhere-src-$version.tar.xz
    rules=${module#qtbase}; rules=${rules:-qt}
    test -f "$archive_dir/$name"
    (cd "$archive_dir" && grep " $name\$" "$contrib/$rules/SHA512SUMS" | sha512sum --check --strict -)
done
export JOBS=1 CMAKE_BUILD_PARALLEL_LEVEL=1 MESON_BUILD='-j 1' CARGO_BUILD_JOBS=1
cd "$contrib_build"
# The SDK's Qt stamps and unpacked tree describe the previous Qt minor version
# (built with the image's host tools); the new recipe must rebuild them. Trees
# already unpacked at this exact version belong to an interrupted rebuild of this
# suite: keep them and their stamps so contrib and ninja continue incrementally.
module_version() {
    sed -n 's/^set(QT_REPO_MODULE_VERSION "\([0-9.]*\)")$/\1/p' "$1/.cmake.conf" 2>/dev/null
}
stale=
test -d qt || stale=yes
for module in qt qtshadertools qtdeclarative qtsvg; do
    if test -d "$module" && test "$(module_version "$module")" != "$version"; then
        stale=yes
    fi
done
if test -n "$stale"; then
    rm -f .qt .sum-qt .qt-tools .sum-qt-tools .dep-qt .dep-qt-tools \
        .qtshadertools-tools .sum-qtshadertools .sum-qtshadertools-tools .dep-qtshadertools-tools \
        .qtdeclarative .qtdeclarative-tools .sum-qtdeclarative .sum-qtdeclarative-tools .dep-qtdeclarative .dep-qtdeclarative-tools \
        .qtsvg .sum-qtsvg .dep-qtsvg
    rm -rf qt qtshadertools qtdeclarative qtsvg
else
    printf '{"qt_suite":"%s","continuing_interrupted_rebuild":true}\n' "$version"
fi
# The fork's Qt patches (applied by contrib after upstream's series).
fork_patches='0001-Mingw-own-animation-timers-in-QThreadStorage.patch
0002-Mingw-own-regex-JIT-in-QThreadStorage.patch
0003-Expose-the-existing-backing-store-swapchain.patch
0004-Mingw-skip-released-thread-data-at-thread-exit.patch'
# A receipt of this version with another identity: the suite was completed from
# an older recipe. Apply the fork patches its qtbase tree lacks and drop the .qt
# stamp, so contrib reconfigures (CMAKECLEAN removes only the cache) and rebuilds
# incrementally; the dependent modules follow through their .dep-qt stamps.
if test -z "$stale" && test -f "$receipt"; then
    for name in $fork_patches; do
        if ! (cd qt && patch --dry-run --reverse --fuzz=0 -p1 < "$contrib/qt/$name" > /dev/null); then
            (cd qt && patch --forward --fuzz=0 -p1 < "$contrib/qt/$name")
            rm -f .qt
            printf '{"qt_suite":"%s","applied_to_completed_tree":"%s"}\n' "$version" "$name"
        fi
    done
fi
# fxc2 (a Windows-only qtshadertools dependency) is installed in the SDK but not
# on PATH, so contrib would otherwise rebuild it; hold it like the other deps.
test -f "$prefix/bin/fxc2.exe"
targets='.qt-tools .qtshadertools-tools .qtdeclarative-tools .qt .qtdeclarative .qtsvg'
qt_packages=' qt qt-tools qtshadertools qtshadertools-tools qtdeclarative qtdeclarative-tools qtsvg '
held=
for round in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
    # make -n still executes recipe lines marked '+' or naming $(MAKE) (upstream's
    # '+$(CMAKEBUILD)' among them), so the planning pass replaces those build
    # commands with ':'; only the printed plan is used.
    plan=$(make -n TARBALLS="$archive_dir" CMAKEBUILD=: MAKEBUILD=: MAKEBUILDDIR=: MESONBUILD=: \
        $held $targets)
    extra=$(printf '%s\n' "$plan" | sed -n 's/^touch \(-r [^ ]* \)\{0,1\}\.dep-\([^ ]*\)$/\2/p' | sort -u |
        while read -r package; do
            case "$qt_packages" in *" $package "*) ;; *) printf '%s\n' "$package" ;; esac
        done)
    test -z "$extra" && break
    for package in $extra; do
        # Only hold packages the SDK already built or found.
        test -e ".$package" || test -e ".dep-$package" || test "$package" = fxc2
        held="$held -o .dep-$package"
    done
done
test -z "$extra"
if printf '%s\n' "$plan" | grep -E '(^| )(curl|wget|git clone)( |$)'; then
    echo 'refusing a networked contrib plan' >&2
    exit 3
fi
printf '{"qt_suite":"%s","held_dependencies":"%s"}\n' "$version" "$held"
make -j1 TARBALLS="$archive_dir" $held $targets
test "$("$host/bin/qmake6" -query QT_VERSION)" = "$version"
cmake_version_matches
test -f "$prefix/lib/libQt6Network.a"
grep -q 'schannel' "$prefix/mkspecs/modules/qt_lib_network.pri"
for library in Core Gui Widgets Network Qml Quick QuickControls2 QuickLayouts Svg; do
    test -f "$prefix/lib/libQt6$library.a"
done
# The fork's MinGW lifetime and backing-store patches must be in the built tree.
for name in $fork_patches; do
    (cd qt && patch --dry-run --reverse --fuzz=0 -p1 < "$contrib/qt/$name" > /dev/null)
done
printf '{\n  "schema": "vlc_redesign.qt_suite.v1",\n  "version": "%s",\n  "identity": "%s",\n  "host_prefix": "%s",\n  "held_dependencies": "%s"\n}\n' \
    "$version" "$identity" "$host" "$held" > "$receipt"
printf '{"qt_suite":"%s","receipt":"%s"}\n' "$version" "$receipt"
