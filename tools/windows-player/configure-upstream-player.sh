#!/bin/sh
# Reconcile changed Autotools/manifests without resetting the retained objects.
set -eu
source_root=${1:?source}
build_root=${2:?build}
previous_source=${3:-}
medialibrary=$(sed -n 's/^MEDIALIBRARY_VERSION := \([0-9.]*\)$/\1/p' "$source_root/contrib/src/medialibrary/rules.mak")
test -n "$medialibrary"
export VLC_PLAYER_UPSTREAM_PREFIX=/work/upstream-medialibrary-$medialibrary/prefix
export VLC_PLAYER_UPSTREAM_CODEC_PREFIX=/work/upstream-codecs-1.1.1/prefix
export PATH="/work/build/contrib/bin:$PATH"
export AUTOM4TE="$source_root/tools/windows-player/autom4te-force.sh"
test -x "$AUTOM4TE"
# moc/uic/rcc/qmlcachegen outputs are regenerated only when their inputs change, not
# when Qt itself does; output of another Qt version fails to compile ("The moc has
# changed too much"). Clean the Qt module's generated files and objects once per Qt.
reconcile_qt_outputs() {
    qt_version=$(/work/build/contrib/bin/qmake6 -query QT_VERSION)
    case "$qt_version" in 6.*.*) ;; *) echo "unparsed Qt version: $qt_version" >&2; return 2 ;; esac
    stamp="$build_root/modules/gui/qt/.qt-generated-version"
    if test "$(cat "$stamp" 2>/dev/null)" != "$qt_version"; then
        make -C "$build_root/modules/gui/qt" clean
        printf '%s\n' "$qt_version" > "$stamp"
        printf '{"qt_generated_outputs_cleaned_for":"%s"}\n' "$qt_version"
    fi
    # The static Qt libraries are not link dependencies of libqt_plugin.la, so a
    # suite rebuilt from a new recipe (same version, new patches) needs a relink.
    identity=$(sed -n 's/^  "identity": "\([0-9a-f]*\)",$/\1/p' "/work/build/contrib/qt-suite-$qt_version.json")
    test -n "$identity"
    linked="$build_root/modules/gui/qt/.qt-suite-identity"
    if test "$(cat "$linked" 2>/dev/null)" != "$identity"; then
        rm -f "$build_root/modules/gui/qt/libqt_plugin.la"
        printf '%s\n' "$identity" > "$linked"
        printf '{"qt_plugin_relink_for_suite":"%s"}\n' "$identity"
    fi
}
if test -n "$previous_source"; then
    changed=0
    python3 "$source_root/tools/windows-player/release_profile.py" \
        --source "$source_root" --unchanged-since "$previous_source" || changed=$?
    case "$changed" in
        0)
            python3 "$source_root/tools/windows-player/configure-player.py" \
                --source "$source_root" --build "$build_root" --verify-only
            reconcile_qt_outputs
            exit 0 ;;
        3) ;; # Actual configuration inputs changed; preserve objects and reconcile.
        *) exit "$changed" ;;
    esac
fi
cd "$source_root"
/bin/sh ./bootstrap
cache_enabled=${VLC_PLAYER_COMPILE_CACHE:-1}
if test "$cache_enabled" != 0; then
    python3 "$source_root/tools/windows-player/cache-toolchain.py" create --qt-build
else
    test -n "${VLC_PLAYER_COMPILE_CACHE_REASON:-}"
fi
configure_result=0
python3 "$source_root/tools/windows-player/configure-player.py" --source "$source_root" --build "$build_root" || configure_result=$?
if test "$cache_enabled" != 0; then
    python3 "$source_root/tools/windows-player/cache-toolchain.py" release
fi
if test "$configure_result" = 0; then reconcile_qt_outputs; fi
exit "$configure_result"
