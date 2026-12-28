"""Build selected upstream codec updates without modifying the retained SDK."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile


# contrib rules.mak names whose version variable is not <COMPONENT>_VERSION.
VERSION_VARIABLES = {'iconv': 'LIBICONV_VERSION', 'ffmpeg': 'FFMPEG_MAJVERSION',
    'librist': 'LIBRIST_VERSION', 'libplacebo': 'PLACEBO_VERSION'}
# Archives that the delivered VLC plugins/core actually link, per library cohort.
# Each consumer's GNU linker map must select the overlay member and not the SDK's.
MULTI_CONSUMERS = {
    'iconv': {'libiconv.a': ['vlccore', 'libass', 'zvbi']},
    'fribidi': {'libfribidi.a': ['freetype', 'libass', 'skins2']},
    'freetype2': {'libfreetype.a': ['aribcaption', 'freetype', 'libass', 'libbluray', 'qt', 'skins2']},
    'ffmpeg': {'libavcodec.a': ['avcodec', 'qt'], 'libavformat.a': ['avcodec', 'qt'],
        'libavutil.a': ['avcodec', 'qt', 'swscale', 'postproc', 'soxr', 'stream_out_chromaprint'],
        'libswscale.a': ['swscale'],
        # 1.1.20: upstream enables swresample; with merged FFmpeg the channel
        # mixer is built into the avcodec plugin (no separate swrmixer plugin).
        'libswresample.a': ['avcodec']},
    'librist': {'librist.a': ['rist', 'access_output_rist']},
    # 1.1.21: only the Vulkan renderer compiles shaders to SPIR-V.
    'glslang': {'libglslang.a': ['placebo_vk'], 'libglslang-default-resource-limits.a': ['placebo_vk']},
    'libplacebo': {'libplacebo.a': ['placebo', 'placebo_vk', 'placebo_gl', 'glsampler_builtin', 'pl_scale']},
}
# SDK archives an overlay merged or dropped: no recorded consumer may still link
# a member of these old ones. glslang 16 merged its parser and SPIR-V parts into
# libglslang.a; only the default resource limits libplacebo asks for stay separate.
RETIRED_ARCHIVES = {
    'glslang': ['libSPIRV.a', 'libMachineIndependent.a', 'libGenericCodeGen.a', 'libOSDependent.a',
        'libOGLCompiler.a', 'libSPVRemapper.a'],
}
# The pinned Jinja2 the MPV build also uses (modules/gui/qt/player/mpv/source.json).
JINJA = ('/scratch/downloads/jinja2-3.1.6.tar.gz',
    '0137fb05990d35f1275a587e9aee6d56da821fc83491a0fb838183be43f66d6d')


def pkg_static(path):
    """Flatten private pkg-config fields as VideoLAN contrib's pkg-static.sh does."""
    fields, order = {}, []
    lines = path.read_text().splitlines()
    for line in lines:
        match = re.match(r'^(Libs|Requires)(\.private)?:\s*(.*)$', line)
        if match:
            fields.setdefault(match.group(1), []).append(match.group(3).strip())
    output = []
    for line in lines:
        match = re.match(r'^(Libs|Requires)(\.private)?:', line)
        if not match:
            output.append(line)
        elif match.group(1) not in order:
            order.append(match.group(1))
            output.append(match.group(1) + ': ' + ' '.join(item for item in fields[match.group(1)] if item))
    path.write_text('\n'.join(output) + '\n')


def contrib_version(rules, component):
    text = rules.read_text()
    if component == 'ffmpeg':
        # The released archive is named by the major version alone.
        assert re.search(r'^FFMPEG_VERSION := \$\(FFMPEG_MAJVERSION\)$', text, re.M)
    variable = VERSION_VARIABLES.get(component, component.upper() + '_VERSION')
    # librist tags its releases with a leading v (LIBRIST_VERSION := v0.2.21).
    return re.search(r'^' + variable + r' := v?([0-9.]+)$', text, re.M).group(1)


def sha(path, algorithm='sha256'):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def prepare_placebo_inputs(repo, base, prefix):
    """Install fast_float's headers and the pure-Python generators libplacebo runs."""
    host = base / 'placebo-host-python'
    records = []
    for component, member, target in (('fast_float', 'include/fast_float', prefix / 'include/fast_float'),
                                      ('glad', 'glad', host / 'glad')):
        rules_dir = repo / 'contrib/src' / component
        version = contrib_version(rules_dir / 'rules.mak', component)
        name = component + '-' + version
        archive = Path('/scratch/mpv-source-inputs') / (name + '.tar.gz')
        expected = {line.split()[1]: line.split()[0] for line in
            (rules_dir / 'SHA512SUMS').read_text().splitlines() if line.strip()}[archive.name]
        assert sha(archive, 'sha512') == expected
        extract_tree(archive, name + '/' + member, target)
        records.append({'library': component, 'version': version, 'archive': archive.name, 'sha512': expected,
            'archive_sha256': sha(archive), 'prefix': str(target.parent), 'patches': {},
            'use': 'Headers compiled into libplacebo' if component == 'fast_float' else 'Generates the OpenGL loader libplacebo compiles'})
    jinja = Path(JINJA[0])
    assert sha(jinja) == JINJA[1]
    extract_tree(jinja, 'jinja2-3.1.6/src/jinja2', host / 'jinja2')
    return host, records


def extract_tree(archive, member, target):
    """Write the regular files below one archive folder, replacing nothing that differs."""
    count = 0
    with tarfile.open(archive) as tar:
        for item in tar:
            path = Path(item.name)
            if not item.isfile() or not path.is_relative_to(member):
                continue
            assert '..' not in path.parts
            output = target / path.relative_to(member)
            data = tar.extractfile(item).read()
            if output.exists():
                assert output.read_bytes() == data, output
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(data)
            count += 1
    assert count, (archive, member)


def finish_placebo_pkg_config(repo, prefix):
    """Name the static dependencies as contrib does, without the SDK's retired glslang parts."""
    path = prefix / 'lib/pkgconfig/libplacebo.pc'
    # Flatten first: the rewrite only covers archive paths in the public Libs field.
    pkg_static(path)
    subprocess.run(['python3', '-B', str(repo / 'contrib/src/pkg-rewrite-absolute.py'), '-i', str(path)], check=True)
    text = path.read_text()
    line = re.search(r'^Libs: .*$', text, re.M).group(0)
    retired = {'-l' + name.removeprefix('lib').removesuffix('.a') for name in RETIRED_ARCHIVES['glslang']}
    tokens = [token for token in line.split() if token not in retired]
    # libplacebo calls GetDefaultResources(), so its provider must follow it.
    assert '-lstdc++' in tokens, tokens
    for provider in ('-lglslang', '-lglslang-default-resource-limits'):
        assert tokens.index('-lplacebo') < tokens.index(provider), tokens
    path.write_text(text.replace(line, ' '.join(tokens)))
    # configure.ac builds the Vulkan and OpenGL renderers only when these are set.
    for name in ('vulkan', 'vk_proc_addr', 'opengl', 'gl_proc_addr', 'glslang', 'dovi'):
        assert re.search(r'^pl_has_' + name + r'=1$', text, re.M), name


def stage_image_sources(repo, archives, retained, include_archive=False):
    """Stage the selected pinned source archives into native ext4 storage."""
    spec = importlib.util.spec_from_file_location('image_source_inputs',
        repo / 'tools/desktop-player/image_dependencies.py')
    images = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(images)
    definitions = images.definitions(repo, ('zlib', 'png', 'libarchive')) if include_archive else images.definitions(repo)
    for item in definitions:
        target = archives / item['archive']
        if target.exists():
            if sha(target, 'sha512') != item['sha512']:
                raise RuntimeError('Retained native image source differs: ' + str(target))
            continue
        original = retained / item['archive']
        if sha(original, 'sha512') != item['sha512']:
            raise RuntimeError('Prepared image source differs: ' + str(original))
        shutil.copy2(original, target)
        if sha(target, 'sha512') != item['sha512']:
            raise RuntimeError('Native image source transfer differs: ' + str(target))


def main():
    assert Path('/proc/self/cgroup').read_text().split('::', 1)[1].strip().startswith('/llm-coordinator/')
    repo = Path(__file__).resolve().parents[2]
    policy_spec = importlib.util.spec_from_file_location(
        'native_release_policy', repo / 'tools/desktop-player/build-native.py')
    policy = importlib.util.module_from_spec(policy_spec)
    policy_spec.loader.exec_module(policy)
    base = Path('/work/upstream-codecs-1.1.1')
    prefix = base / 'prefix'
    sdk = Path('/work/build/contrib/x86_64-w64-mingw32')
    crt = Path('/work/runtime-crt-only')
    base.mkdir(exist_ok=True)
    cross = (Path('/work/mpv-runtime/cross.cmake').read_text()
        .replace('/work/mpv-runtime/prefix', str(prefix)))
    cross += '\nset(CMAKE_STATIC_LINKER_FLAGS_INIT "")\n'
    cross_path = base / 'cross.cmake'
    if cross_path.exists():
        assert cross_path.read_text() == cross
    else:
        cross_path.write_text(cross)
    meson_cross = Path('/work/mpv-runtime/cross.meson').read_text().replace('/work/mpv-runtime/prefix', str(prefix))
    meson_cross_path = base / 'cross.meson'
    if meson_cross_path.exists():
        assert meson_cross_path.read_text() == meson_cross
    else:
        meson_cross_path.write_text(meson_cross)
    env = dict(os.environ, CMAKE_BUILD_PARALLEL_LEVEL='1',
        PKG_CONFIG_LIBDIR=str(sdk / 'lib/pkgconfig'),
        PKG_CONFIG_PATH=str(sdk / 'lib/pkgconfig'), PKG_CONFIG_SYSROOT_DIR='/')
    image_work = base / 'image-dependencies'
    stage_image_sources(repo, Path('/scratch/mpv-source-inputs'),
        Path('/mnt/d/VLC-Redesign/build/windows-x64/mpv-source-inputs'), include_archive=True)
    subprocess.run(['python3', '-B', str(repo / 'tools/desktop-player/image_dependencies.py'),
        '--repo', str(repo), '--work', str(image_work), '--prefix', str(prefix),
        '--archives', '/scratch/mpv-source-inputs', '--toolchain', str(cross_path)],
        env=env, check=True)
    images = json.loads((image_work / 'build-receipt.json').read_text())
    archive_work = base / 'archive-dependencies'
    subprocess.run(['python3', '-B', str(repo / 'tools/desktop-player/image_dependencies.py'),
        '--repo', str(repo), '--work', str(archive_work), '--prefix', str(prefix),
        '--archives', '/scratch/mpv-source-inputs', '--toolchain', str(cross_path), '--archive-only'],
        env=env, check=True)
    archive_record, = json.loads((archive_work / 'build-receipt.json').read_text())['libraries']
    patches = {
        'aom': ['0001-Do-not-force-_WIN32_WINNT.patch'],
        'mad': ['0001-CMake-case-of-AND-test.patch'],
        'mpg123': ['0001-ports-cmake-Fix-detecting-asm-align-directives-in-cm.patch',
            '0002-ports-cmake-Fix-building-ARM-assembly-for-Windows-fo.patch',
            '0003-libmpg123-select-the-NEON64-dct36-on-aarch64.patch',
            'cmake_arm64_more_than_just_apple.patch'],
        'zvbi': ['zvbi-ssize_max.patch', 'zvbi-fix-static-linking.patch', 'zvbi-win32.patch',
            'zvbi-fix-clang-support.patch', '0001-configure-hardcode-liconv-instead-of-the-full-path.patch',
            '0009-fix-Android-usage-of-pthread.patch',
            '0001-src-remove-the-GPL-2-only-packet-8-30-and-PDC-code.patch'],
        # Upstream security fixes for the Matroska demuxer's parsers.
        'ebml': ['0001-EbmlBinary-use-readFully-to-read-the-data.patch'],
        'matroska': ['0001-KaxBlock-throw-an-exception-when-encountering-a-larg.patch'],
        'nfs': [],
        # Upstream AV1 decoder version update; VideoLAN carries no patches.
        'dav1d': [],
        # Upstream 1.1.18 contrib version updates.
        'iconv': ['bins.patch', '0001-Use-CreateFile2-in-UWP-builds.patch'],
        'gme': [],
        'fribidi': [],
        'freetype2': ['0001-hvf-Add-tvOS-watchOS-and-visionOS-to-availability-ch.patch',
            '0002-hvf-Honor-the-named-instance-index-in-hvf_face_init.patch'],
        'ffmpeg': ['dxva_vc1_crash.patch', 'h264_early_SAR.patch',
            '0001-avcodec-dxva2-add-support-for-HEVC-RExt-DXVA-profile.patch',
            '0001-avcodec-mpeg12dec-don-t-call-hw-end_frame-when-start.patch',
            '0002-avcodec-mpeg12dec-don-t-end-a-slice-without-first_sl.patch',
            '0001-fix-mf_utils-compilation-with-mingw64.patch',
            '0011-avcodec-videotoolboxenc-disable-calls-on-unsupported.patch',
            'avcodec-fix-compilation-visionos.patch',
            '0001-swscale-jit-disable-VirtualProtect-usage-in-WUP-buil.patch'],
        # Upstream 1.1.19 RIST update; VideoLAN carries no patches.
        'librist': [],
        # Upstream 1.1.20 mysofa update (spatialaudio's HRTF reader).
        'mysofa': ['0001-Only-link-with-MATH-library-if-it-s-found.patch',
            '0002-Always-build-the-static-library-with-position-indep.patch'],
        # Upstream 1.1.21 GPU renderer update.
        'glslang': ['glslang-win32.patch', 'glslang-apple.patch'],
        'libplacebo': ['0001-vulkan-meson-add-the-clang-gcc-C-runtime.patch',
            '0001-meson-allow-overriding-python3-path.patch',
            '0001-meson-look-for-glslang-in-the-Vulkan-SDK-too.patch',
            '0001-convert-print-the-integers-without-std-to_chars-when.patch'],
    }
    # contrib applies patches with patch -fp1; libiconv 1.19.1 needs its fuzz.
    fuzzy_patches = {'iconv'}
    # A changed patch set for an unchanged release builds in a new home.
    revisions = {'zvbi': '-r2', 'freetype2': '-r2', 'ffmpeg': '-r2'}
    # Static consumers that are not named after their library.
    consumers = {'ebml': ('mkv', ['modules/demux/mkv/mkv.cpp']),
        'matroska': ('mkv', ['modules/demux/mkv/mkv.cpp']),
        'nfs': ('nfs', ['modules/access/nfs.c']),
        'librist': (None, ['modules/access/rist.c', 'modules/access/rist.h', 'modules/access_output/rist.c']),
        'mysofa': ('spatialaudio', ['modules/audio_filter/channel_mixer/spatialaudio.cpp']),
        'gme': ('gme', ['modules/demux/gme.c']),
        'glslang': (None, []),
        'libplacebo': (None, ['modules/video_output/libplacebo/utils.h', 'modules/video_output/libplacebo/utils.c',
            'modules/video_output/libplacebo/instance.h', 'modules/video_output/libplacebo/instance.c',
            'modules/video_output/libplacebo/instance_opengl.c', 'modules/video_output/libplacebo/instance_vulkan.c',
            'modules/video_output/libplacebo/display.c', 'modules/video_output/opengl/pl_scale.c',
            'modules/video_output/opengl/sampler.c', 'modules/video_output/vulkan/platform.h']),
        'iconv': (None, ['src/extras/libc.c', 'modules/codec/libass.c', 'modules/codec/zvbi.c']),
        'fribidi': (None, ['modules/text_renderer/freetype/text_layout.c', 'modules/gui/skins2/src/ft2_font.cpp']),
        'freetype2': (None, ['modules/text_renderer/freetype/freetype.h',
            'modules/text_renderer/freetype/ftcache.c', 'modules/text_renderer/freetype/text_layout.c',
            'modules/text_renderer/freetype/fonts/win32.c', 'modules/gui/skins2/src/ft2_bitmap.hpp',
            'modules/gui/skins2/src/ft2_err.c', 'modules/gui/skins2/src/ft2_font.hpp',
            'modules/codec/libass.c', 'modules/codec/arib/libaribcaption.c', 'modules/access/bluray.c']),
        'ffmpeg': (None, ['modules/codec/avcodec/avcommon.h', 'modules/codec/avcodec/avcommon_compat.h',
            'modules/codec/avcodec/avcodec.h', 'modules/codec/avcodec/chroma.h', 'modules/codec/avcodec/va.h',
            'modules/codec/avcodec/va_surface.h', 'modules/codec/avcodec/directx_va.h',
            'modules/codec/avcodec/audio.c', 'modules/codec/avcodec/avcodec.c', 'modules/codec/avcodec/chroma.c',
            'modules/codec/avcodec/d3d11va.c', 'modules/codec/avcodec/directx_va.c', 'modules/codec/avcodec/dxva2.c',
            'modules/codec/avcodec/encoder.c', 'modules/codec/avcodec/fourcc.c', 'modules/codec/avcodec/subtitle.c',
            'modules/codec/avcodec/va.c', 'modules/codec/avcodec/video.c', 'modules/access/avio.h',
            'modules/access/avio.c', 'modules/demux/avformat/avformat.c', 'modules/demux/avformat/demux.c',
            'modules/demux/avformat/mux.c', 'modules/packetizer/avparser.h', 'modules/packetizer/avparser.c',
            'modules/video_chroma/swscale.c', 'modules/video_filter/postproc.c',
            'modules/gui/qt/player/embedded_subtitles.hpp',
            'modules/audio_filter/channel_mixer/swresample.c', 'modules/audio_filter/channel_mixer/swresample.h'])}
    names = {'aom': ('libaom-{v}.tar.gz', 'libaom.a', 'aom'),
        'mad': ('libmad-{v}.tar.gz', 'libmad.a', 'mad'),
        'mpg123': ('mpg123-{v}.tar.bz2', 'libmpg123.a', 'libmpg123'),
        'zvbi': ('zvbi-{v}.tar.gz', 'libzvbi.a', 'zvbi-0.2'),
        'ebml': ('libebml-{v}.tar.xz', 'libebml.a', 'libebml'),
        'matroska': ('libmatroska-{v}.tar.xz', 'libmatroska.a', 'libmatroska'),
        'nfs': ('libnfs-{v}.tar.gz', 'libnfs.a', 'libnfs'),
        'dav1d': ('dav1d-{v}.tar.xz', 'libdav1d.a', 'dav1d'),
        'iconv': ('libiconv-{v}.tar.gz', 'libiconv.a', None),
        'gme': ('game-music-emu-{v}.tar.gz', 'libgme.a', 'libgme'),
        'fribidi': ('fribidi-{v}.tar.xz', 'libfribidi.a', 'fribidi'),
        'freetype2': ('freetype-{v}.tar.xz', 'libfreetype.a', 'freetype2'),
        'ffmpeg': ('ffmpeg-{v}.tar.xz', 'libavcodec.a', 'libavcodec'),
        'librist': ('librist-v{v}.tar.gz', 'librist.a', 'librist'),
        'mysofa': ('libmysofa-{v}.tar.gz', 'libmysofa.a', 'libmysofa'),
        'glslang': ('glslang-{v}.tar.gz', 'libglslang.a', None),
        'libplacebo': ('libplacebo-v{v}.tar.gz', 'libplacebo.a', 'libplacebo')}
    placebo_python, build_inputs = prepare_placebo_inputs(repo, base, prefix)
    records = []
    # iconv precedes zvbi, which compiles against its header; glslang precedes libplacebo.
    for component in ('iconv', 'mpg123', 'zvbi', 'mad', 'aom', 'ebml', 'matroska', 'nfs', 'dav1d',
                      'gme', 'fribidi', 'freetype2', 'ffmpeg', 'librist', 'mysofa', 'glslang', 'libplacebo'):
        rules_dir = repo / 'contrib/src' / component
        version = contrib_version(rules_dir / 'rules.mak', component)
        template, library, pc = names[component]
        archive = Path('/scratch/mpv-source-inputs') / template.format(v=version)
        expected = {line.split()[1]: line.split()[0] for line in
            (rules_dir / 'SHA512SUMS').read_text().splitlines() if line.strip()}[archive.name]
        assert sha(archive, 'sha512') == expected
        home = base / (component + '-' + version + revisions.get(component, ''))
        source, build = home / 'source', home / 'build'
        identity = {'archive': archive.name, 'sha512': expected,
            'patches': {name: sha(rules_dir / name) for name in patches[component]}}
        marker = home / 'prepared.json'
        print('UPSTREAM CODEC START ' + component + ' ' + version, flush=True)
        if not marker.exists():
            assert not home.exists(), 'Inspect interrupted source preparation before changing it'
            source.mkdir(parents=True)
            with tarfile.open(archive) as tar:
                links, regular = [], set()
                for item in tar:
                    parts = Path(item.name).parts
                    assert not Path(item.name).is_absolute() and '..' not in parts
                    if item.issym():
                        links.append(item)
                        continue
                    assert item.isdir() or item.isfile(), 'Unexpected archive member: ' + item.name
                    if len(parts) <= 1:
                        continue
                    target = source.joinpath(*parts[1:])
                    if item.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(tar.extractfile(item).read())
                        target.chmod(0o755 if item.mode & 0o111 else 0o644)
                        regular.add(os.path.normpath(os.path.join(*parts[1:])))
                # Symlinks (mysofa's share/default.sofa, which its install step needs)
                # become copies of the regular archive file they name inside the same
                # tree; a link to another link fails whatever the member order.
                for item in links:
                    parts = Path(item.name).parts
                    resolved = os.path.normpath(os.path.join(*parts[1:-1], item.linkname)
                                                if len(parts) > 2 else item.linkname)
                    assert not os.path.isabs(item.linkname) and not resolved.startswith('..'), \
                        'Archive link leaves its tree: ' + item.name
                    assert resolved in regular, 'Archive link to a non-file: ' + item.name
                    origin = source / resolved
                    target = source.joinpath(*parts[1:])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(origin, target)
            for name in patches[component]:
                patch = rules_dir / name
                if component in fuzzy_patches:
                    with patch.open('rb') as stream:
                        subprocess.run(['patch', '-fp1', '--no-backup-if-mismatch'], stdin=stream,
                                       cwd=source, check=True)
                    continue
                subprocess.run(['git', 'apply', '--check', str(patch)], cwd=source, check=True)
                subprocess.run(['git', 'apply', str(patch)], cwd=source, check=True)
            if component == 'zvbi':
                configure = source / 'configure.ac'
                text = configure.read_text().replace('AM_GNU_GETTEXT_VERSION([0.21])',
                    'AM_GNU_GETTEXT_VERSION([0.19])')
                text = text.replace('AC_FUNC_MALLOC', 'dnl AC_FUNC_MALLOC').replace('AC_FUNC_REALLOC', 'dnl AC_FUNC_REALLOC')
                configure.write_text(text)
                (source / 'README').touch()
            marker.write_text(json.dumps(identity, indent=2) + '\n')
        assert json.loads(marker.read_text()) == identity
        # Homes prepared before archive modes were kept need their executable scripts restored.
        with tarfile.open(archive) as tar:
            for item in tar:
                parts = Path(item.name).parts
                if item.isfile() and item.mode & 0o111 and len(parts) > 1:
                    target = source.joinpath(*parts[1:])
                    if target.is_file() and not target.stat().st_mode & 0o100:
                        target.chmod(0o755)
        build.mkdir(exist_ok=True)
        autotools_env = dict(env, CC='x86_64-w64-mingw32-gcc -B' + str(crt) + '/',
            CXX='x86_64-w64-mingw32-g++ -B' + str(crt) + '/',
            AR='x86_64-w64-mingw32-gcc-ar', RANLIB='x86_64-w64-mingw32-gcc-ranlib',
            CFLAGS='-O3 -g0 -DNDEBUG -I' + str(prefix / 'include') + ' -I' + str(sdk / 'include'),
            CPPFLAGS='-I' + str(prefix / 'include') + ' -I' + str(sdk / 'include'),
            LDFLAGS='-L' + str(crt) + ' -L' + str(prefix / 'lib') + ' -L' + str(sdk / 'lib') + ' -static-libgcc')
        if component == 'iconv':
            if not (build / 'Makefile').exists():
                subprocess.run([str(source / 'configure'), '--host=x86_64-w64-mingw32',
                    '--build=x86_64-linux-gnu', '--prefix=' + str(prefix), '--disable-shared', '--enable-static',
                    '--disable-nls'], cwd=build, env=autotools_env, check=True)
            for target in ([], ['install']):
                subprocess.run(['make', '-j1', *target], cwd=build, env=autotools_env, check=True)
        elif component == 'ffmpeg':
            # The exact configuration VideoLAN's Windows contrib build recorded in
            # the retained SDK's libavutil, with only the local paths/tools bound.
            if not (build / 'ffbuild/config.mak').exists():
                subprocess.run([str(source / 'configure'), '--prefix=' + str(prefix),
                    '--enable-static', '--disable-shared',
                    '--extra-ldflags=-L' + str(crt) + ' -L' + str(sdk / 'lib'),
                    '--extra-cflags=-I' + str(sdk / 'include'),
                    '--cc=x86_64-w64-mingw32-gcc -B' + str(crt) + '/', '--host-cc=gcc', '--host-cflags=-O2',
                    '--host-cppflags=', '--pkg-config=pkg-config', '--disable-doc',
                    '--disable-encoder=vorbis', '--disable-decoder=opus', '--enable-libgsm',
                    '--enable-libopenjpeg', '--disable-debug', '--disable-avdevice', '--disable-devices',
                    '--disable-avfilter', '--disable-filters', '--disable-protocol=concat', '--disable-bsfs',
                    '--disable-bzlib', '--disable-libvpx', '--enable-bsf=vp9_superframe',
                    '--enable-swresample', '--disable-iconv', '--disable-avisynth', '--disable-nvenc',
                    '--disable-linux-perf', '--enable-libmp3lame', '--enable-cross-compile',
                    '--disable-programs', '--cross-prefix=x86_64-w64-mingw32-', '--arch=x86_64',
                    '--target-os=mingw32', '--enable-w32threads', '--disable-d3d12va', '--enable-dxva2',
                    '--nm=x86_64-w64-mingw32-gcc-nm', '--ar=x86_64-w64-mingw32-gcc-ar',
                    '--ranlib=x86_64-w64-mingw32-gcc-ranlib'], cwd=build, env=env, check=True)
            subprocess.run(['make', '-j1'], cwd=build, env=env, check=True)
            subprocess.run(['make', '-j1', 'install-libs', 'install-headers'], cwd=build, env=env, check=True)
        elif component in ('fribidi', 'freetype2', 'librist', 'libplacebo'):
            options = {'fribidi': ['-Ddocs=false', '-Dbin=false', '-Dtests=false'],
                'freetype2': ['-Dpng=disabled', '-Dbzip2=disabled', '-Dharfbuzz=disabled',
                    '-Dbrotli=disabled'],
                # contrib's Windows GPL configuration: nettle/gnutls from the SDK.
                'librist': ['-Dbuilt_tools=false', '-Dtest=false', '-Dhave_mingw_pthreads=true',
                    '-Duse_nettle=true', '-Duse_mbedtls=false'],
                # contrib's options, with the features the SDK's 5.264.1 had named explicitly.
                'libplacebo': ['-Dpython-path=/usr/bin/python3', '-Dprefer_static=true',
                    '-Dvulkan=enabled', '-Dvk-proc-addr=enabled', '-Dvulkan-sdk=' + str(prefix),
                    '-Dvulkan-registry=' + str(sdk / 'share/vulkan/registry/vk.xml'),
                    '-Dopengl=enabled', '-Dgl-proc-addr=enabled', '-Dglslang=enabled', '-Dshaderc=disabled',
                    '-Dd3d11=disabled', '-Ddovi=enabled', '-Dlibdovi=disabled', '-Dlcms=disabled',
                    '-Dxxhash=disabled', '-Dunwind=disabled', '-Ddemos=false', '-Dtests=false']}[component]
            meson_env = dict(env, PYTHONPATH=str(placebo_python)) if component == 'libplacebo' else env
            if not (build / 'build.ninja').exists():
                subprocess.run(['meson', 'setup', str(build), str(source), '--cross-file', str(meson_cross_path),
                    '--prefix', str(prefix), '--libdir', 'lib', '--buildtype', 'release', '-Ddebug=false',
                    '-Db_ndebug=true', '-Ddefault_library=static', *options, '--wrap-mode=nofallback'],
                    env=meson_env, check=True)
            subprocess.run(['ninja', '-C', str(build), '-j1'], env=meson_env, check=True)
            subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild'], env=meson_env, check=True)
        elif component == 'zvbi':
            if not (source / 'configure').exists():
                subprocess.run(['autoreconf', '-fiv', '-I', 'm4'], cwd=source, env=env, check=True)
            # The overlay libiconv precedes the SDK's for this rebuilt release.
            zvbi_env = autotools_env
            if not (build / 'Makefile').exists():
                subprocess.run([str(source / 'configure'), '--host=x86_64-w64-mingw32',
                    '--build=x86_64-linux-gnu', '--prefix=' + str(prefix), '--disable-shared', '--enable-static',
                    '--disable-dvb', '--disable-bktr', '--disable-nls', '--disable-proxy', '--without-doxygen'],
                    cwd=build, env=zvbi_env, check=True)
            for target in ([], ['install']):
                subprocess.run(['make', '-j1', 'bin_PROGRAMS=', 'noinst_PROGRAMS=', *target],
                    cwd=build, env=zvbi_env, check=True)
        elif component == 'dav1d':
            if not (build / 'build.ninja').exists():
                subprocess.run(['meson', 'setup', str(build), str(source), '--cross-file', str(meson_cross_path),
                    '--prefix', str(prefix), '--libdir', 'lib', '--buildtype', 'release', '-Ddebug=false',
                    '-Db_ndebug=true', '-Ddefault_library=static', '-Denable_tests=false',
                    '-Denable_tools=false', '--wrap-mode=nofallback'], env=env, check=True)
            subprocess.run(['ninja', '-C', str(build), '-j1'], env=env, check=True)
            subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild'], env=env, check=True)
        else:
            options = {'aom': ['-DCONFIG_RUNTIME_CPU_DETECT=1', '-DCONFIG_MULTITHREAD=1',
                '-DENABLE_DOCS=OFF', '-DENABLE_APPS=OFF', '-DENABLE_EXAMPLES=OFF',
                '-DENABLE_TOOLS=OFF', '-DENABLE_TESTS=OFF', '-DCONFIG_LIBYUV:STRING=0', '-DCONFIG_AV1_ENCODER=1'],
                'mad': ['-DEXAMPLE=OFF'],
                # utfcpp comes from the retained SDK; never fetch it at build time.
                'ebml': ['-DFETCHCONTENT_FULLY_DISCONNECTED=ON'],
                'matroska': [],
                'nfs': ['-DENABLE_TLS=OFF', '-DENABLE_TESTS=OFF', '-DENABLE_UTILS=OFF',
                    '-DENABLE_EXAMPLES=OFF', '-DENABLE_DOCUMENTATION=OFF'],
                'mpg123': ['-DBUILD_LIBOUT123=OFF', '-DBUILD_PROGRAMS=OFF'],
                'gme': ['-DENABLE_UBSAN=OFF'],
                'mysofa': ['-DBUILD_TESTS=OFF', '-DCMAKE_POLICY_VERSION_MINIMUM=3.5'],
                'glslang': ['-DENABLE_GLSLANG_BINARIES=OFF', '-DGLSLANG_TESTS=OFF', '-DENABLE_OPT=OFF']}[component]
            # contrib builds glslang's parser without its debug tables.
            cxx_defines = ' -DYYDEBUG=0' if component == 'glslang' else ''
            if not (build / 'CMakeCache.txt').exists():
                subprocess.run(['cmake', '-S', str(source / 'ports/cmake' if component == 'mpg123' else source),
                    '-B', str(build), '-G', 'Ninja', '-DCMAKE_TOOLCHAIN_FILE=' + str(cross_path),
                    '-DCMAKE_INSTALL_PREFIX=' + str(prefix), '-DCMAKE_INSTALL_LIBDIR=lib',
                    '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_FLAGS_RELEASE=-O3 -g0 -DNDEBUG',
                    '-DCMAKE_CXX_FLAGS_RELEASE=-O3 -g0 -DNDEBUG' + cxx_defines,
                    '-DBUILD_SHARED_LIBS=OFF', *options], env=env, check=True)
            if component == 'aom':
                policy.verify_aom_release_flags((build / 'CMakeCache.txt').read_text())
            subprocess.run(['cmake', '--build', str(build), '--parallel', '1'], env=env, check=True)
            subprocess.run(['cmake', '--install', str(build)], env=env, check=True)
        for pc_name in {'gme': ['libgme'], 'fribidi': ['fribidi'], 'freetype2': ['freetype2'],
                        'ffmpeg': ['libavcodec', 'libavformat', 'libavutil', 'libswscale', 'libswresample'],
                        'librist': ['librist'], 'mysofa': ['libmysofa']}.get(component, []):
            pkg_static(prefix / 'lib/pkgconfig' / (pc_name + '.pc'))
        if component == 'libplacebo':
            finish_placebo_pkg_config(repo, prefix)
        pc_version = version
        if component == 'freetype2':
            # pkg-config reports the libtool version; the header names the release.
            header = (prefix / 'include/freetype2/freetype/freetype.h').read_text()
            assert '.'.join(re.search(r'^#define FREETYPE_' + part + r'\s+(\d+)', header, re.M).group(1)
                            for part in ('MAJOR', 'MINOR', 'PATCH')) == version, header
            pc_version = re.search(r'^Version:\s*(\S+)', (prefix / 'lib/pkgconfig/freetype2.pc').read_text(), re.M).group(1)
        elif component == 'ffmpeg':
            assert (prefix / 'include/libavutil/ffversion.h').read_text().count('"' + version + '"') == 1
            numbers = {}
            for text in ((source / 'libavcodec/version_major.h').read_text(), (source / 'libavcodec/version.h').read_text()):
                numbers.update(re.findall(r'^#define LIBAVCODEC_VERSION_(MAJOR|MINOR|MICRO)\s+(\d+)', text, re.M))
            pc_version = '.'.join(numbers[part] for part in ('MAJOR', 'MINOR', 'MICRO'))
        elif component == 'iconv':
            major, minor = map(int, version.split('.')[:2])
            assert re.search(r'^#define _LIBICONV_VERSION 0x%04X\b' % (major << 8 | minor),
                             (prefix / 'include/iconv.h').read_text(), re.M | re.I)
            pc_version = None
        elif component == 'mysofa':
            # libmysofa's CMake writes PROJECT_VERSION (major.minor) into its pkg-config file.
            pc_version = '.'.join(version.split('.')[:2])
        elif component == 'glslang':
            # glslang installs no pkg-config file; its header names the release.
            header = (prefix / 'include/glslang/build_info.h').read_text()
            assert '.'.join(re.search(r'^#define GLSLANG_VERSION_' + part + r'\s+(\d+)', header, re.M).group(1)
                            for part in ('MAJOR', 'MINOR', 'PATCH')) == version, header
            pc_version = None
        if component == 'nfs':
            # libnfs release tags differ from the library version its pkg-config reports.
            pc_version = re.search(r'AC_INIT\(\[libnfs\],\s*\[([0-9.]+)\]',
                (source / 'configure.ac').read_text()).group(1)
        if pc:
            pc_path = prefix / 'lib/pkgconfig' / (pc + '.pc')
            assert re.search(r'^Version:\s*' + re.escape(pc_version) + r'\s*$', pc_path.read_text(), re.M), pc_path
        assert (prefix / 'lib' / library).is_file()
        record = dict(identity, library=component, version=version, prefix=str(prefix),
            archive_sha256=sha(archive), static_library=library,
            library_sha256=sha(prefix / 'lib' / library), pkg_config=pc, pkg_config_version=pc_version)
        if component in consumers:
            plugin, record['source_consumers'] = consumers[component]
            if plugin:
                record['plugin'] = plugin
        if component in MULTI_CONSUMERS:
            record['links'] = {name: {'sha256': sha(prefix / 'lib' / name), 'consumers': targets}
                               for name, targets in MULTI_CONSUMERS[component].items()}
            if component in RETIRED_ARCHIVES:
                record['retired_archives'] = RETIRED_ARCHIVES[component]
        if component == 'aom':
            record['release_flags'] = policy.verify_aom_release_flags((build / 'CMakeCache.txt').read_text())
            record['cmake_cache_sha256'] = sha(build / 'CMakeCache.txt')
        (home / 'build-receipt.json').write_text(json.dumps(record, indent=2) + '\n')
        records.append(record)
        print('UPSTREAM CODEC DONE ' + json.dumps(record), flush=True)
    records.append(dict(archive_record, library='archive', pkg_config='libarchive',
        source_consumers=['modules/stream_extractor/archive.c',
            'modules/gui/qt/player/subtitle_search.cpp',
            'modules/gui/qt/maininterface/legacy_font_setup.cpp']))
    receipt = {'schema': 'vlc_redesign.upstream_codec_build.v1', 'libraries': records, 'build_inputs': build_inputs,
        'cross_sha256': sha(cross_path), 'meson_cross_sha256': sha(meson_cross_path), 'sdk_unchanged': True, 'image_dependencies': images}
    (base / 'build-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
