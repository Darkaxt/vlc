"""Create a fresh upstream candidate from retained nonbinary resources and notices."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', required=True, type=Path)
    parser.add_argument('--notices', required=True, type=Path)
    args = parser.parse_args()
    assert Path('/proc/self/cgroup').read_text().split('::', 1)[1].strip().startswith('/llm-coordinator/')
    repo = Path(__file__).resolve().parents[2]
    baseline = Path('/scratch/runtime')
    assert baseline != args.runtime and not any((baseline / 'portable').iterdir())
    identity = {'schema': 'vlc_redesign.fresh_upstream_runtime.v1', 'baseline': str(baseline),
        'source_commit': subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()}
    binding = json.loads(Path('/scratch/source-binding.json').read_text())
    assert binding['source_commit'] == identity['source_commit']
    identity['upstream_commit'] = binding['upstream_commit']
    marker = args.runtime / 'UPSTREAM-ASSEMBLY.json'
    if args.runtime.exists():
        assert json.loads(marker.read_text()) == identity
    else:
        args.runtime.mkdir(parents=True)
        for path in baseline.rglob('*'):
            relative = path.relative_to(baseline)
            # build-player.sh installs the complete Lua cohort from this source; the
            # baseline's copy still has scripts that upstream fixed or removed since.
            if relative.parts[0] in ('plugins', 'portable', 'lua') or path.suffix.lower() in ('.exe', '.dll', '.pdb', '.debug'):
                continue
            if path.name in ('MPV-BUILDINFO.json', 'RELEASE-SYMBOLS.json', 'VLC-PLUGIN-BUILDINFO.json'):
                continue
            # The in-place Qt 6.8 backing-store repair record describes the retained
            # libraries; the Qt suite is now rebuilt from source with that patch
            # (rebuild-qt-suite.sh), so the record does not apply to a fresh candidate.
            if path.name == 'VLC-QT-BACKINGSTORE-REPAIR.json':
                continue
            assert not path.is_symlink()
            if path.is_file():
                target = args.runtime / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
        (args.runtime / 'portable').mkdir()
        marker.write_text(json.dumps(identity, indent=2) + '\n')
    old = Path('/scratch/dependency-notices-s8')
    subprocess.run([sys.executable, '-B', str(repo / 'tools/windows-player/inventory-dependency-notices.py'),
        '--sources', '/scratch/mpv-source-inputs', '--merge-existing', baseline / 'licenses/dependencies',
        '--output', str(old), '--verify-existing'], check=True)
    sources = Path('/scratch/mpv-source-inputs')
    overrides, inventoried = [], []
    for library, archive_name, upstream_sha512, version, prefix, patches, replaces in source_overrides(repo):
        archive = sources / archive_name
        with archive.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha512').hexdigest() == upstream_sha512, archive_name
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        inventoried.append((archive, digest))
        if library:
            overrides.append({'library': library, 'version': version, 'archive': archive.name, 'sha256': digest,
                'upstream_sha512': upstream_sha512, 'prefix': prefix, 'patches': patches, 'replaces': replaces})
    if args.notices.exists():
        saved = json.loads((args.notices / 'manifest.json').read_text())
        assert saved['vlc_dependency_overrides'][:len(overrides)] == overrides
        return
    shutil.copytree(old, args.notices)
    manifest = json.loads((args.notices / 'manifest.json').read_text())
    for archive, digest in inventoried:
        notices = []
        with tarfile.open(archive) as tar:
            for item in tar:
                if not item.isfile() or not re.match(r'(?i)^(license|licence|copying|copyright|notice|authors)([._-]|$)', Path(item.name).name):
                    continue
                assert '..' not in Path(item.name).parts and not Path(item.name).is_absolute()
                blob = tar.extractfile(item).read()
                target = args.notices / digest[:16] / item.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blob)
                notices.append({'archive_path': item.name, 'file': target.relative_to(args.notices).as_posix(),
                    'bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()})
        assert notices, archive.name
        assert not any(item['archive'] == archive.name for item in manifest['archives']), archive.name
        manifest['archives'].append({'archive': archive.name, 'sha256': digest, 'bytes': archive.stat().st_size,
            'release_archive_class': 'corresponding-source', 'notices': notices,
            'notice_coverage': 'Named source license/copyright/notice/authors files; complete archive also delivered.'})
    manifest['vlc_dependency_overrides'] = overrides
    (args.notices / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'fresh_runtime': str(args.runtime), 'inventoried_archives': len(manifest['archives']),
        'corresponding_sources': sum(item['release_archive_class'] == 'corresponding-source' for item in manifest['archives']),
        'overrides': {item['library']: item['version'] for item in overrides},
        'no_baseline_plugin_binaries_copied': True}), flush=True)


def contrib_version(repo, package, variable):
    rules = (repo / 'contrib/src' / package / 'rules.mak').read_text()
    return re.search(r'^' + variable + r' := v?([0-9.]+)$', rules, re.M).group(1)


def qt_version(repo):
    main = (repo / 'contrib/src/main.mak').read_text()
    major = re.search(r'^QTBASE_VERSION_MAJOR := ([0-9.]+)$', main, re.M).group(1)
    return major + re.search(r'^QTBASE_VERSION := \$\(QTBASE_VERSION_MAJOR\)(\.[0-9]+)$', main, re.M).group(1)


def upstream_sha512(repo, package, archive):
    return {line.split()[1]: line.split()[0] for line in
        (repo / 'contrib/src' / package / 'SHA512SUMS').read_text().splitlines() if line.strip()}[archive]


def source_overrides(repo):
    """Libraries the candidate links from sources newer than the pinned SDK."""
    medialibrary = contrib_version(repo, 'medialibrary', 'MEDIALIBRARY_VERSION')
    utf8proc = contrib_version(repo, 'utf8proc', 'UTF8PROC_VERSION')
    qt = qt_version(repo)
    prefix = '/work/upstream-medialibrary-' + medialibrary + '/prefix'
    sdk = '/work/build/contrib/x86_64-w64-mingw32'
    def patches(package):
        names = re.findall(r'\$\(SRC\)/' + package + r'/(\S+\.patch)', (repo / 'contrib/src' / package / 'rules.mak').read_text())
        return {name: hashlib.sha256((repo / 'contrib/src' / package / name).read_bytes()).hexdigest() for name in names}
    rows = [('medialibrary', 'medialibrary-' + medialibrary + '.tar.bz2', 'medialibrary', medialibrary, prefix, {},
             'SDK medialibrary 0.13.0; its archive remains as historical SDK input, not selected for new linkage'),
            ('utf8proc', 'utf8proc-' + utf8proc + '.tar.gz', 'utf8proc', utf8proc, prefix, patches('utf8proc'),
             'New medialibrary ' + medialibrary + ' dependency; not in the SDK')]
    for module, package in (('qtbase', 'qt'), ('qtdeclarative', 'qtdeclarative'), ('qtsvg', 'qtsvg'), ('qtshadertools', 'qtshadertools')):
        # qtshadertools only provides build-host shader tools; its source is still delivered.
        rows.append((None if module == 'qtshadertools' else module, module + '-everywhere-src-' + qt + '.tar.xz', package, qt, sdk,
                     patches(package), 'SDK Qt module of the previous minor version, rebuilt in the SDK prefix by rebuild-qt-suite.sh '
                     'because VLC requires Qt ' + qt + '; its archive remains as historical SDK input'))
    return [(library, archive, upstream_sha512(repo, package, archive), version, prefix, found, replaces)
            for library, archive, package, version, prefix, found, replaces in rows]

if __name__ == '__main__':
    main()
