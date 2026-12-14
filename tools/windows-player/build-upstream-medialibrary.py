"""Build VLC's newly required medialibrary in a separate, source-bound prefix.

medialibrary 0.15 needs utf8proc, which the pinned SDK does not provide. It is
built first from upstream's exact contrib archive and patch, static, into the
same prefix, so pkg-config resolves medialibrary's Requires from that prefix.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile


def extract(archive, top, destination):
    with tarfile.open(archive) as tar:
        for item in tar:
            parts = Path(item.name).parts
            assert parts[0] == top and '..' not in parts, item.name
            if item.name.startswith('pax_global_header'):
                continue
            assert item.isfile() or item.isdir(), 'Unexpected source link'
            if len(parts) == 1:
                continue
            target = destination.joinpath(*parts[1:])
            if item.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(item).read())


def pinned(source, package, variable, template):
    rules = (source / 'contrib/src' / package / 'rules.mak').read_text()
    version = re.search(r'^' + variable + r' := ([0-9.]+)$', rules, re.M).group(1)
    name = template.format(v=version)
    expected = dict((line.split()[1], line.split()[0]) for line in
        (source / 'contrib/src' / package / 'SHA512SUMS').read_text().splitlines() if line.strip())[name]
    archive = Path('/scratch/mpv-source-inputs') / name
    with archive.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha512').hexdigest() == expected, name
    return version, name, expected, archive


def build_utf8proc(source, base, prefix, env):
    version, name, expected, archive = pinned(source, 'utf8proc', 'UTF8PROC_VERSION', 'utf8proc-{v}.tar.gz')
    patches = re.findall(r'\$\(SRC\)/utf8proc/(\S+\.patch)', (source / 'contrib/src/utf8proc/rules.mak').read_text())
    src, build = base / 'utf8proc-source', base / 'utf8proc-build'
    record = {'archive': name, 'sha512': expected, 'patches': {patch: hashlib.sha256(
        (source / 'contrib/src/utf8proc' / patch).read_bytes()).hexdigest() for patch in patches}}
    if not src.exists():
        src.mkdir(parents=True)
        extract(archive, 'utf8proc-' + version, src)
        for patch in patches:
            with (source / 'contrib/src/utf8proc' / patch).open('rb') as stream:
                subprocess.run(['patch', '-p1', '--fuzz=0', '--no-backup-if-mismatch'], cwd=src, stdin=stream, check=True)
        (base / 'utf8proc-extracted.json').write_text(json.dumps(record))
    assert json.loads((base / 'utf8proc-extracted.json').read_text()) == record
    toolchain = base / 'utf8proc-toolchain.cmake'
    toolchain.write_text('set(CMAKE_SYSTEM_NAME Windows)\nset(CMAKE_SYSTEM_PROCESSOR x86_64)\n'
        'set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc)\nset(CMAKE_CXX_COMPILER x86_64-w64-mingw32-g++)\n'
        'set(CMAKE_RC_COMPILER x86_64-w64-mingw32-windres)\nset(CMAKE_AR x86_64-w64-mingw32-gcc-ar)\n'
        'set(CMAKE_RANLIB x86_64-w64-mingw32-gcc-ranlib)\n')
    if not (build / 'build.ninja').exists():
        subprocess.run(['cmake', '-S', str(src), '-B', str(build), '-G', 'Ninja',
            '-DCMAKE_TOOLCHAIN_FILE=' + str(toolchain), '-DCMAKE_BUILD_TYPE=RelWithDebInfo',
            '-DCMAKE_INSTALL_PREFIX=' + str(prefix), '-DCMAKE_INSTALL_LIBDIR=lib',
            '-DBUILD_SHARED_LIBS=OFF', '-DUTF8PROC_INSTALL=ON', '-DUTF8PROC_ENABLE_TESTING=OFF'], env=env, check=True)
    subprocess.run(['cmake', '--build', str(build), '--parallel', '1'], env=env, check=True)
    subprocess.run(['cmake', '--install', str(build)], env=env, check=True)
    pc = (prefix / 'lib/pkgconfig/libutf8proc.pc').read_text()
    assert 'Version: ' + version in pc and '-DUTF8PROC_STATIC' in pc, pc
    library = prefix / 'lib/libutf8proc.a'
    return dict(record, version=version, library_sha256=hashlib.sha256(library.read_bytes()).hexdigest())


def main():
    assert Path('/proc/self/cgroup').read_text().split('::', 1)[1].strip().startswith('/llm-coordinator/')
    source = Path(__file__).resolve().parents[2]
    version, name, expected, archive = pinned(source, 'medialibrary', 'MEDIALIBRARY_VERSION', 'medialibrary-{v}.tar.bz2')
    base = Path('/work/upstream-medialibrary-' + version)
    src, build, prefix = base / 'source', base / 'build', base / 'prefix'
    if not src.exists():
        src.mkdir(parents=True)
        extract(archive, 'medialibrary-' + version, src)
        (base / 'extracted.json').write_text(json.dumps({'archive': name, 'sha512': expected}))
    assert json.loads((base / 'extracted.json').read_text()) == {'archive': name, 'sha512': expected}
    # Reuse the established Windows CRT/SDK, without MPV's separate FFmpeg prefix.
    cross = Path('/work/mpv-runtime/cross.meson').read_text()
    cross = cross.replace("'-B/work/mpv-runtime/prefix/lib/', ", '')
    cross = cross.replace("'-I/work/mpv-runtime/prefix/include', ", '')
    cross = cross.replace("'-L/work/mpv-runtime/prefix/lib', ", '')
    cross_path = base / 'cross.meson'
    if cross_path.exists():
        assert cross_path.read_text() == cross
    else:
        cross_path.write_text(cross)
    sdk = '/work/build/contrib/x86_64-w64-mingw32'
    own = str(prefix / 'lib/pkgconfig')
    env = dict(os.environ, PKG_CONFIG_LIBDIR=own + ':' + sdk + '/lib/pkgconfig',
        PKG_CONFIG_PATH=own + ':' + sdk + '/lib/pkgconfig', PKG_CONFIG_SYSROOT_DIR='/',
        CMAKE_BUILD_PARALLEL_LEVEL='1', CARGO_BUILD_JOBS='1')
    utf8proc = build_utf8proc(source, base, prefix, env)
    if not (build / 'build.ninja').exists():
        subprocess.run(['meson', 'setup', str(build), str(src), '--cross-file', str(cross_path),
            '--prefix', str(prefix), '--libdir', 'lib', '--default-library', 'static',
            '--buildtype', 'debugoptimized', '--wrap-mode', 'nodownload',
            '-Dlibvlc=disabled', '-Dtests=disabled', '-Dlibtool_workaround=true'], env=env, check=True)
    subprocess.run(['ninja', '-C', str(build), '-j1'], env=env, check=True)
    subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild'], env=env, check=True)
    pc = prefix / 'lib/pkgconfig/medialibrary.pc'
    assert 'Version: ' + version in pc.read_text() and (prefix / 'lib/libmedialibrary.a').is_file()
    receipt = {'schema': 'vlc_redesign.upstream_medialibrary_build.v1', 'version': version,
        'archive': name, 'sha512': expected, 'prefix': str(prefix),
        'library_sha256': hashlib.sha256((prefix / 'lib/libmedialibrary.a').read_bytes()).hexdigest(),
        'cross_sha256': hashlib.sha256(cross.encode()).hexdigest(), 'utf8proc': utf8proc}
    (base / 'build-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
