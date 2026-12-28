"""Focused diagnostics for native package closure and immutable MPV staging."""
import ast
import hashlib
import importlib.util
import json
import io
import os
import shutil
import shlex
import stat
from pathlib import Path
import subprocess
import sys
import uuid
import zipfile
import tarfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_package', HERE / 'package-native.py')
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class NativePackagingTest(unittest.TestCase):
    def test_mac_review_reuses_verified_normal_archive_link_inputs(self):
        spec = importlib.util.spec_from_file_location('native_review', HERE / 'prepare-native-review.py')
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)
        work = Path(sys.argv_scratch) / ('review-archive-' + uuid.uuid4().hex)
        qt = work / 'vlc-build/modules/gui/qt'
        qt.mkdir(parents=True)
        # A configured build without a Qt archdata override needs no metatypes flag.
        (work / 'vlc-build/Makefile').write_text('QMAKE6 = qmake6\n')
        overlay = work / 'native-contrib-overlays/archive'
        overlay.mkdir(parents=True)
        prefix = work / 'selected'
        (prefix / 'lib').mkdir(parents=True)
        archive, b2 = prefix / 'lib/libarchive.a', prefix / 'lib/libb2.dylib'
        archive.write_bytes(b'normal archive')
        b2.write_bytes(b'normal selected dependency')
        (qt / 'Makefile').write_text('QT_LIBS = -larchive -lb2 -framework QtCore\n')
        record = dict(prefix=prefix.as_posix(), static_library=archive.name,
            library_sha256=review.digest(archive), dependency_bindings=[
                dict(flag='-lb2', file=b2.as_posix(), sha256=review.digest(b2))])
        (overlay / 'build-receipt.json').write_text(json.dumps({'libraries': [record]}))
        expected = shlex.join(['-Wl,' + archive.as_posix(), '-Wl,' + b2.as_posix(), '-framework', 'QtCore'])
        binding = work / 'native-link-bindings.json'
        binding.write_text(json.dumps({'qt_archive_consumer_libs': expected}))
        flags = review.review_make_flags(work, mac=True)
        self.assertIn('QT_LIBS=' + expected, flags)
        self.assertNotIn('-lb2', flags[-1])
        self.assertEqual(review.review_make_flags(work, mac=False), flags[:2])
        binding.write_text(json.dumps({'qt_archive_consumer_libs': '-lb2'}))
        with self.assertRaisesRegex(RuntimeError, 'normal Qt archive link binding'):
            review.review_make_flags(work, mac=True)
        binding.write_text(json.dumps({'qt_archive_consumer_libs': expected}))
        b2.write_bytes(b'changed dependency')
        with self.assertRaisesRegex(RuntimeError, 'normal archive dependency changed'):
            review.review_make_flags(work, mac=True)

    def test_appimage_source_recovery_requires_both_index_and_current_pin(self):
        spec = importlib.util.spec_from_file_location('source_recovery', HERE / 'resume-linux-source-inputs.py')
        recovery = importlib.util.module_from_spec(spec); spec.loader.exec_module(recovery)
        value = b'original pinned zlib source'
        checksum = hashlib.sha512(value).hexdigest()
        member = 'appimage-runtime/zlib/' + checksum[:16] + '-zlib.tar.gz'
        pins = dict(runtime_commit='a' * 40, source_built=[], alpine=[dict(name='zlib',
            source=dict(filename='zlib.tar.gz', sha512=checksum), recipe_files=[])])
        runtime = dict(commit='a' * 40)
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as writer:
            writer.writestr(member, value)
        work = Path(sys.argv_scratch) / ('appimage-source-' + uuid.uuid4().hex)
        with zipfile.ZipFile(archive) as reader:
            rows = recovery.seed_appimage_originals(reader, {member: hashlib.sha256(value).hexdigest()},
                                                   pins, runtime, work)
            self.assertEqual(Path(rows[0]['cache']).read_bytes(), value)
            with self.assertRaisesRegex(RuntimeError, 'differs from its current pin'):
                recovery.seed_appimage_originals(reader, {member: '0' * 64}, pins, runtime, work)
            pins['alpine'][0]['source']['sha512'] = checksum[:16] + '0' * 112
            with self.assertRaisesRegex(RuntimeError, 'differs from its current pin'):
                recovery.seed_appimage_originals(reader, {member: hashlib.sha256(value).hexdigest()},
                                                pins, runtime, work)

    def test_package_continuation_keeps_original_native_bytes_and_source(self):
        root = Path(sys.argv_scratch) / ('package-resume-' + uuid.uuid4().hex)
        work = root / '.desktop-build'
        source, producer = 'a' * 40, 'b' * 40
        out = work / 'packages' / source
        app = out / 'Modern-VLC-Fork-1.1.12-linux-x86_64'
        app.mkdir(parents=True)
        (root / '.desktop-toolchain').mkdir()
        (root / '.desktop-toolchain/binding.json').write_bytes(b'exact SDK')
        (work / 'toolchain-binding.json').write_bytes(b'exact SDK')
        (work / 'native-build.json').write_text(json.dumps({'source_commit':source,'architecture':'x86_64'}))
        (work / 'package-output.json').write_text(json.dumps({'source_commit':source,'directory':str(out)}))
        binary = app / 'player'; binary.write_bytes(b'\x7fELFunchanged original native player')
        (app / 'NATIVE-PACKAGE.json').write_text(json.dumps({
            'state':'architecture and dependency closure verified','errors':[],
            'architecture':'x86_64','members':[{'file':'player'}]}))
        def git_output(*argv):
            if 'show' in argv:
                return '#define VERSION "1.1.12"'
            if 'diff' in argv:
                return 'tools/desktop-player/package-native.py'
            return producer
        with patch.object(package,'ROOT',root), patch.object(package,'MAC',False), \
                patch.object(package.platform,'machine',return_value='x86_64'), \
                patch.object(package,'output',side_effect=git_output), \
                patch.object(package,'run') as run, \
                patch.object(package,'finish_linux_packages') as finish, \
                patch.object(package,'finish_package_status') as status:
            package.resume_linux_packages(work,source)
            finish.assert_called_once_with(work,app,out,'1.1.12','x86_64')
            status.assert_called_once_with(work,out,'1.1.12','x86_64',source,producer)
            run.assert_called_once_with('git','-C',root,'merge-base','--is-ancestor',source,'HEAD')
            receipt = json.loads((work / 'package-continuation.json').read_text())
            self.assertFalse(receipt['compiler_invoked'])
            self.assertEqual(receipt['source_commit'],source)
            self.assertEqual(binary.read_bytes(),b'\x7fELFunchanged original native player')
            (out / 'PACKAGE-STATUS.json').write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'Completed or ambiguous'):
                package.resume_linux_packages(work,source)

    def test_package_continuation_rejects_changed_player_source(self):
        # The successful fixture above exercises real files. This boundary must
        # fail before reading or changing any staged native payload.
        root = Path(sys.argv_scratch) / ('package-resume-reject-' + uuid.uuid4().hex)
        work = root / '.desktop-build'; work.mkdir(parents=True)
        source = 'a' * 40; out = work / 'packages' / source
        (root / '.desktop-toolchain').mkdir()
        (root / '.desktop-toolchain/binding.json').write_bytes(b'exact SDK')
        (work / 'toolchain-binding.json').write_bytes(b'exact SDK')
        (work / 'native-build.json').write_text(json.dumps({'source_commit':source,'architecture':'x86_64'}))
        (work / 'package-output.json').write_text(json.dumps({'source_commit':source,'directory':str(out)}))
        with patch.object(package,'ROOT',root), patch.object(package,'MAC',False), \
                patch.object(package.platform,'machine',return_value='x86_64'), \
                patch.object(package,'run'), \
                patch.object(package,'output',return_value='modules/gui/qt/qt.cpp'), \
                patch.object(package,'finish_linux_packages') as finish:
            with self.assertRaisesRegex(RuntimeError,'Player/configuration source changed'):
                package.resume_linux_packages(work,source)
            finish.assert_not_called()

    def test_archived_source_recovery_requires_current_pinned_bytes(self):
        spec = importlib.util.spec_from_file_location('source_recovery',HERE / 'resume-linux-source-inputs.py')
        recovery = importlib.util.module_from_spec(spec); spec.loader.exec_module(recovery)
        value = b'original descriptor'
        checksum = hashlib.sha256(value).hexdigest()
        member = 'debian/example/1.0/example.dsc'
        pin = {'source_package':'example','version':'1.0','descriptor':{
            'url':'https://snapshot.ubuntu.com/ubuntu/date/pool/example.dsc','sha256':checksum},'files':[]}
        work = Path(sys.argv_scratch) / ('source-seed-' + uuid.uuid4().hex)
        data = io.BytesIO()
        with zipfile.ZipFile(data,'w') as archive:
            archive.writestr(member,value)
        with zipfile.ZipFile(data) as archive:
            copied = recovery.seed_part(archive,{member:checksum},[pin],work)
        self.assertEqual(len(copied),1)
        self.assertEqual(Path(copied[0]['cache']).read_bytes(),value)
        with zipfile.ZipFile(data) as archive:
            with self.assertRaisesRegex(RuntimeError,'differs from the current dependency pin'):
                recovery.seed_part(archive,{member:'0' * 64},[pin],work)

    def test_recovered_originals_require_current_authenticated_apt_hashes(self):
        spec = importlib.util.spec_from_file_location('source_recovery',HERE / 'resume-linux-source-inputs.py')
        recovery = importlib.util.module_from_spec(spec); spec.loader.exec_module(recovery)
        spec = importlib.util.spec_from_file_location('source_collector',HERE / 'collect-native-sources.py')
        collector = importlib.util.module_from_spec(spec); spec.loader.exec_module(collector)
        root = Path(sys.argv_scratch) / ('source-consumer-' + uuid.uuid4().hex)
        value = b'complete original, not a truncated network transfer'
        checksum = hashlib.sha256(value).hexdigest()
        descriptor = ('Source: example\nVersion: 1.0\nChecksums-Sha256:\n '
                      + checksum + ' ' + str(len(value)) + ' example_1.0.orig.tar.gz\n').encode()
        members = {'debian/example/1.0/example_1.0.dsc':descriptor,
                   'debian/example/1.0/example_1.0.orig.tar.gz':value}
        expected = {name:hashlib.sha256(data).hexdigest() for name,data in members.items()}
        data = io.BytesIO()
        with zipfile.ZipFile(data,'w') as archive:
            for name,content in members.items(): archive.writestr(name,content)
        with zipfile.ZipFile(data) as archive:
            copied = recovery.seed_debian_originals(archive,expected,root)
        self.assertEqual(len(copied),2)
        cache = root / 'corresponding-source-inputs/debian/example/1.0'
        self.assertFalse((cache / 'source-binding.json').exists())
        self.assertFalse((cache / 'example_1.0.dsc').exists())
        rows = {Path(name).name:{'sha256':expected[name],'bytes':len(content)}
                for name,content in members.items()}
        indexes = 'Package: example\nVersion: 1.0\nChecksums-Sha256:\n' + ''.join(
            ' ' + row['sha256'] + ' ' + str(row['bytes']) + ' ' + name + '\n'
            for name,row in rows.items())
        uris = '\n'.join("'https://archive.ubuntu.com/ubuntu/pool/main/e/example/" + name
                         + "' " + name + ' ' + str(row['bytes']) + ' SHA256:' + row['sha256']
                         for name,row in rows.items())
        destination = root / 'staged'; destination.mkdir()
        with patch.object(collector,'retrieve',side_effect=AssertionError('No network needed')):
            collector.collect_debian_source('example','1.0',destination,cache,(indexes,uris))
        self.assertEqual((destination / 'example_1.0.orig.tar.gz').read_bytes(),value)
        # A different current APT identity cannot consume the historical bytes.
        other = root / 'other'; other.mkdir()
        with zipfile.ZipFile(data) as archive:
            recovery.seed_debian_originals(archive,expected,other)
        other_cache = other / 'corresponding-source-inputs/debian/example/1.0'
        with patch.object(collector,'retrieve',side_effect=OSError('different authenticated input')):
            with self.assertRaisesRegex(RuntimeError,'different authenticated input'):
                collector.collect_debian_source('example','1.0',destination,other_cache,
                    (indexes.replace(checksum,'0'*64),uris))

    def test_ci_release_sources_use_the_original_asset_without_retry_or_fallback(self):
        import source_transport as transport
        target = Path(sys.argv_scratch) / ('transport-' + uuid.uuid4().hex) / 'exact.download'
        url = 'https://github.com/libass/libass/releases/download/0.17.5/libass-0.17.5.tar.xz'
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true', 'GH_TOKEN':'test-token'}, clear=True), \
                patch.object(transport.subprocess, 'run') as run, \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            transport.retrieve(url, target)
            run.assert_called_once_with(['gh', 'release', 'download', '0.17.5', '--repo',
                'libass/libass', '--pattern', 'libass-0.17.5.tar.xz', '--output', str(target)], check=True)
            direct.assert_not_called()
            run.reset_mock()
            run.side_effect = subprocess.CalledProcessError(1, ['gh'])
            with self.assertRaises(subprocess.CalledProcessError):
                transport.retrieve(url, target)
            self.assertEqual(run.call_count, 1)
            direct.assert_not_called()
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'read-only GitHub token'):
                transport.retrieve(url, target)
            run.assert_not_called()
        with patch.dict(transport.os.environ, {}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            transport.retrieve(url, target)
            direct.assert_called_once_with(url, target)

    def test_ci_release_retry_replaces_a_partial_transfer_left_by_a_failed_job(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('stale-transfer-' + uuid.uuid4().hex)
        root.mkdir(parents=True)
        body = b'the pinned archive'
        served = [b'<html>not the archive</html>', body]
        record = {'id': 'zlib', 'sha512': hashlib.sha512(body).hexdigest(),
                  'url': 'https://github.com/madler/zlib/releases/download/v1.3.2/zlib-1.3.2.tar.gz'}
        archive = root / (record['sha512'][:16] + '-zlib-1.3.2.tar.gz')
        partial = archive.with_name(archive.name + '.download')
        partial.write_bytes(b'left by the failed job')
        def gh(command, check):
            # gh release download --output fails when the file exists.
            with Path(command[command.index('--output') + 1]).open('xb') as stream:
                stream.write(served.pop(0))
        transport = sys.modules[sources.retrieve.__module__]
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true', 'GH_TOKEN':'test-token'}), \
                patch.object(transport.subprocess, 'run', side_effect=gh):
            with self.assertRaisesRegex(RuntimeError, r'checksum differs: zlib \(28 bytes, starting'):
                sources.fetch_source(dict(record), root)
            self.assertFalse(partial.exists())
            self.assertFalse(archive.exists())
            self.assertEqual(sources.fetch_source(dict(record), root), archive)
        self.assertEqual(archive.read_bytes(), body)
        self.assertFalse(partial.exists())

    def test_ci_upstream_sources_retry_the_same_url_only_after_transient_failures(self):
        import source_transport as transport
        target = Path(sys.argv_scratch) / ('transport-' + uuid.uuid4().hex) / 'exact.download'
        url = 'https://downloads.sourceforge.net/project/freetype/freetype2/2.14.3/freetype-2.14.3.tar.xz'
        timeout = transport.urllib.error.URLError(TimeoutError(60, 'Operation timed out'))
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.time, 'sleep') as sleep, \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            direct.side_effect = [timeout, None]
            transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(url, target)] * 2)
            sleep.assert_called_once_with(60)
            direct.reset_mock(); sleep.reset_mock()
            direct.side_effect = transport.urllib.error.HTTPError(url, 404, 'Not Found', None, None)
            with self.assertRaises(transport.urllib.error.HTTPError):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_count, 1)
            sleep.assert_not_called()
            direct.reset_mock()
            direct.side_effect = timeout
            with self.assertRaises(transport.urllib.error.URLError):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_count, 3)
        with patch.dict(transport.os.environ, {}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            direct.side_effect = timeout
            with self.assertRaises(transport.urllib.error.URLError):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_count, 1)

    def test_ci_gnu_redirector_sources_fall_back_to_the_gnu_primary_and_kernel_mirror(self):
        import source_transport as transport
        target = Path(sys.argv_scratch) / ('transport-' + uuid.uuid4().hex) / 'exact.download'
        url = 'https://ftpmirror.gnu.org/gettext/gettext-1.0.tar.gz'
        primary = 'https://ftp.gnu.org/gnu/gettext/gettext-1.0.tar.gz'
        kernel = 'https://mirrors.kernel.org/gnu/gettext/gettext-1.0.tar.gz'
        certificate = transport.urllib.error.URLError('certificate verify failed')
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True),                 patch.object(transport.time, 'sleep') as sleep,                 patch.object(transport.urllib.request, 'urlretrieve') as direct:
            direct.side_effect = [certificate, None]
            transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(url, target), unittest.mock.call(primary, target)])
            direct.reset_mock()
            direct.side_effect = certificate
            with self.assertRaisesRegex(transport.urllib.error.URLError, 'certificate'):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(u, target) for u in (url, primary, kernel)])
            sleep.assert_not_called()

    def test_ci_musl_sources_fall_back_to_the_debian_and_ubuntu_archives(self):
        import source_transport as transport
        target = Path(sys.argv_scratch) / ('transport-' + uuid.uuid4().hex) / 'exact.download'
        url = 'https://musl.libc.org/releases/musl-1.2.5.tar.gz'
        debian = 'https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5.orig.tar.gz'
        ubuntu = 'http://azure.archive.ubuntu.com/ubuntu/pool/universe/m/musl/musl_1.2.5.orig.tar.gz'
        unreachable = transport.urllib.error.URLError('[Errno 101] Network is unreachable')
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.time, 'sleep') as sleep, \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            direct.side_effect = [unreachable, None]
            transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(url, target), unittest.mock.call(debian, target)])
            direct.reset_mock()
            direct.side_effect = unreachable
            with self.assertRaisesRegex(transport.urllib.error.URLError, 'unreachable'):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(u, target) for u in (url, debian, ubuntu)])
            # Anything other than a release tarball has no archive copy.
            direct.reset_mock()
            with self.assertRaisesRegex(transport.urllib.error.URLError, 'unreachable'):
                transport.retrieve('https://musl.libc.org/releases/musl-1.2.5.tar.gz.asc', target)
            self.assertEqual(direct.call_count, 1)
            sleep.assert_not_called()

    def test_ci_ubuntu_pool_sources_use_the_runner_mirror_after_a_global_failure(self):
        import source_transport as transport
        target = Path(sys.argv_scratch) / ('transport-' + uuid.uuid4().hex) / 'exact.download'
        url = 'https://archive.ubuntu.com/ubuntu/pool/main/a/acl/acl_2.3.2-1build1.1.debian.tar.xz'
        mirror = 'https://azure.archive.ubuntu.com/ubuntu/pool/main/a/acl/acl_2.3.2-1build1.1.debian.tar.xz'
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve') as direct:
            transport.retrieve(url, target)
            direct.assert_called_once_with(url, target)
            direct.reset_mock()
            direct.side_effect = [OSError('HTTP Error 403: Forbidden'), None]
            transport.retrieve(url, target)
            self.assertEqual(direct.call_args_list, [unittest.mock.call(url, target),
                                                     unittest.mock.call(mirror, target)])
            direct.reset_mock()
            direct.side_effect = OSError('both unavailable')
            with self.assertRaisesRegex(OSError, 'both unavailable'):
                transport.retrieve(url, target)
            self.assertEqual(direct.call_count, 2)
            # A named Debian source adds Launchpad's librarian as the last transport.
            launchpad = ('https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/acl/1%3A2.3.2-1build1.1/'
                         'acl_2.3.2-1build1.1.debian.tar.xz')
            direct.reset_mock()
            direct.side_effect = [OSError('HTTP Error 403: Forbidden'), OSError('HTTP Error 503'), None]
            transport.retrieve(url, target, ('acl', '1:2.3.2-1build1.1'))
            self.assertEqual(direct.call_args_list, [unittest.mock.call(url, target),
                                                     unittest.mock.call(mirror, target),
                                                     unittest.mock.call(launchpad, target)])
            direct.reset_mock()
            direct.side_effect = OSError('all unavailable')
            with self.assertRaisesRegex(OSError, 'all unavailable'):
                transport.retrieve(url, target, ('acl', '1:2.3.2-1build1.1'))
            self.assertEqual(direct.call_count, 3)
            # Percent-encoded pool names map to the decoded Launchpad filename once.
            encoded = 'https://archive.ubuntu.com/ubuntu/pool/main/f/freetype/freetype_2.13.2%2bdfsg.orig-ft2demos.tar.xz'
            direct.reset_mock()
            direct.side_effect = [OSError('HTTP Error 403'), OSError('HTTP Error 502'), None]
            transport.retrieve(encoded, target, ('freetype', '2.13.2+dfsg-1ubuntu0.2'))
            self.assertEqual(direct.call_args_list[-1], unittest.mock.call(
                'https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/freetype/2.13.2+dfsg-1ubuntu0.2/'
                'freetype_2.13.2+dfsg.orig-ft2demos.tar.xz', target))
        # Outside hosted CI, and for other hosts, the original URL stays the only transport.
        with patch.dict(transport.os.environ, {}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve', side_effect=OSError('offline')) as direct:
            with self.assertRaises(OSError):
                transport.retrieve(url, target)
            direct.assert_called_once_with(url, target)
        snapshot = 'https://snapshot.ubuntu.com/ubuntu/20261101T000000Z/pool/main/p/pcre2/pcre2_10.42.orig.tar.bz2'
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve', side_effect=OSError('offline')) as direct:
            with self.assertRaises(OSError):
                transport.retrieve(snapshot, target)
            # Snapshot pool URLs are requested once more, then from Launchpad when the source is named.
            self.assertEqual(direct.call_args_list, [unittest.mock.call(snapshot, target)] * 2)
            direct.reset_mock()
            direct.side_effect = [OSError('HTTP Error 500'), OSError('HTTP Error 503'), None]
            transport.retrieve(snapshot, target, ('pcre2', '10.42-4ubuntu2'))
            self.assertEqual(direct.call_args_list, [
                unittest.mock.call(snapshot, target), unittest.mock.call(snapshot, target),
                unittest.mock.call('https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/pcre2/10.42-4ubuntu2/'
                                   'pcre2_10.42.orig.tar.bz2', target)])
            # A 5xx outage on every transport retries the whole list after bounded waits.
            outage = transport.urllib.error.HTTPError(snapshot, 503, 'Service Unavailable', None, None)
            direct.reset_mock()
            direct.side_effect = [outage] * 6 + [None]
            with patch.object(transport.time, 'sleep') as wait:
                transport.retrieve(snapshot, target, ('pcre2', '10.42-4ubuntu2'))
            self.assertEqual(direct.call_count, 7)
            self.assertEqual(wait.call_args_list, [unittest.mock.call(60), unittest.mock.call(180)])
            direct.reset_mock()
            direct.side_effect = outage
            with patch.object(transport.time, 'sleep'), self.assertRaises(transport.urllib.error.HTTPError):
                transport.retrieve(snapshot, target, ('pcre2', '10.42-4ubuntu2'))
            self.assertEqual(direct.call_count, 9)
            # A non-5xx failure is final after the first pass.
            direct.reset_mock()
            direct.side_effect = transport.urllib.error.HTTPError(snapshot, 404, 'Not Found', None, None)
            with patch.object(transport.time, 'sleep') as wait, self.assertRaises(transport.urllib.error.HTTPError):
                transport.retrieve(snapshot, target, ('pcre2', '10.42-4ubuntu2'))
            self.assertEqual(direct.call_count, 3)
            wait.assert_not_called()
        # Other snapshot paths keep the original URL as the only transport.
        other = 'https://snapshot.ubuntu.com/ubuntu/dists/noble/Release'
        with patch.dict(transport.os.environ, {'GITHUB_ACTIONS':'true'}, clear=True), \
                patch.object(transport.urllib.request, 'urlretrieve', side_effect=OSError('offline')) as direct:
            with self.assertRaises(OSError):
                transport.retrieve(other, target)
            direct.assert_called_once_with(other, target)

    def test_debian_source_fetch_names_the_package_for_encoded_pool_urls(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('debian-fetch-' + uuid.uuid4().hex)
        body = b'ft2demos'
        seen = []
        def download(url, destination, source=None):
            seen.append(source)
            Path(destination).write_bytes(body)
        with patch.object(sources, 'retrieve', side_effect=download):
            sources.fetch_source({'id': 'freetype=2.13.2+dfsg-1ubuntu0.2/freetype_2.13.2+dfsg.orig-ft2demos.tar.xz',
                'url': 'https://archive.ubuntu.com/ubuntu/pool/main/f/freetype/freetype_2.13.2%2bdfsg.orig-ft2demos.tar.xz',
                'sha256': hashlib.sha256(body).hexdigest()}, root)
            sources.fetch_source({'id': 'other', 'url': 'https://example.org/other.tar.gz',
                'sha256': hashlib.sha256(body).hexdigest()}, root)
        self.assertEqual(seen, [('freetype', '2.13.2+dfsg-1ubuntu0.2'), None])

    def test_incomplete_compaction_preserves_the_valid_retention_receipt(self):
        spec = importlib.util.spec_from_file_location('native_cache', HERE / 'compact-native-cache.py')
        cache = importlib.util.module_from_spec(spec); spec.loader.exec_module(cache)
        root = Path(sys.argv_scratch) / ('retention-noop-' + uuid.uuid4().hex)
        work = root / '.desktop-build'; work.mkdir(parents=True)
        original = b'{"state":"compacted","uploaded_artifact":123,"source_commit":"original"}\n'
        receipt = work / 'native-cache-retention.json'; receipt.write_bytes(original)
        env = {'GITHUB_ACTIONS':'true', 'GITHUB_WORKSPACE':str(root), 'RUNNER_TEMP':str(root)}
        for state in ('No package generation; original compiler continuation preserved',
                      'Incomplete new package; original compiler continuation preserved'):
            with patch.object(cache, 'ROOT', root), \
                 patch.object(cache, 'os', SimpleNamespace(name='posix', environ=env)), \
                 patch.object(cache, 'compact', return_value={'state':state}), \
                 patch.object(sys, 'argv', ['compact-native-cache.py', '--work', str(work),
                    '--uploaded-artifact', '456', '--normal-source', 'f' * 40]):
                cache.main()
            self.assertEqual(receipt.read_bytes(), original)
            attempt = json.loads((work / 'native-cache-compaction-attempt.json').read_text())
            self.assertEqual(attempt['state'], state)
            self.assertEqual(attempt['uploaded_artifact'], 456)

    def test_remote_cache_retirement_is_exact_to_the_saved_cohort(self):
        spec = importlib.util.spec_from_file_location('native_cache', HERE / 'compact-native-cache.py')
        cache = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cache)
        prefix = 'native-linux-x86_64-' + 'a' * 64 + '-' + 'b' * 64 + '-'
        ref = 'refs/heads/codex/native-desktop'
        def row(identifier, suffix, **values):
            return dict(id=identifier, key=prefix + suffix, ref=ref, version='v1',
                        created_at='2026-11-09T01:00:00Z', **values)
        current = row(2, '200')
        current['created_at'] = '2026-11-09T02:00:00Z'
        previous = row(1, '100-compact-150')
        other_ref = row(3, '99'); other_ref['ref'] = 'refs/heads/master'
        other_version = row(4, '98'); other_version['version'] = 'other-path-binding'
        other_cohort = row(5, '97'); other_cohort['key'] = other_cohort['key'].replace('a' * 64, 'c' * 64)
        newer = row(6, '201'); newer['created_at'] = '2026-11-09T03:00:00Z'
        unrelated = row(7, 'notes')
        rows = [current, previous, other_ref, other_version, other_cohort, newer, unrelated]
        self.assertEqual(cache.retirement_candidates(rows, current['key'], ref, 'linux-x86_64'), [previous])
        with self.assertRaisesRegex(RuntimeError, 'saved cache'):
            cache.retirement_candidates(rows[1:], current['key'], ref, 'linux-x86_64')
        with self.assertRaisesRegex(RuntimeError, 'saved cache'):
            cache.retirement_candidates(rows + [current], current['key'], ref, 'linux-x86_64')
        with self.assertRaisesRegex(RuntimeError, 'cohort'):
            cache.retirement_candidates(rows, current['key'], ref, 'macos-arm64')
        responses = iter([rows, rows, [item for item in rows if item is not previous]])
        def api(command, **kwargs):
            endpoint = command[-1]
            if '/runs?' in endpoint:
                return json.dumps([{'workflow_runs': []}])
            self.assertTrue(endpoint.endswith('actions/caches?per_page=100'), endpoint)
            return json.dumps([{'actions_caches': next(responses)}])
        with patch.dict(os.environ, GITHUB_REF=ref, GITHUB_RUN_ID='200'), \
                patch.object(cache.subprocess, 'check_output', side_effect=api), \
                patch.object(cache.subprocess, 'run') as remove, \
                patch.object(Path, 'write_text') as receipt:
            cache.retire_saved_cache(cache.ROOT / '.desktop-build', current['key'], 'linux-x86_64')
        remove.assert_called_once_with(['gh', 'api', '--method', 'DELETE',
            'repos/Darkaxt/vlc/actions/caches/1'], check=True)
        self.assertEqual(json.loads(receipt.call_args.args[0])['retired'], [1])
        def busy_api(command, **kwargs):
            if '/runs?' in command[-1]:
                return json.dumps([{'workflow_runs': [{'id': 201}]}])
            return json.dumps([{'actions_caches': rows}])
        with patch.dict(os.environ, GITHUB_REF=ref, GITHUB_RUN_ID='200'), \
                patch.object(cache.subprocess, 'check_output', side_effect=busy_api), \
                patch.object(cache.subprocess, 'run') as remove, \
                patch.object(Path, 'write_text') as receipt:
            cache.retire_saved_cache(cache.ROOT / '.desktop-build', current['key'], 'linux-x86_64')
        remove.assert_not_called()
        self.assertEqual(json.loads(receipt.call_args.args[0])['retired'], [])

    def test_subtitle_choice_selection_uses_the_rendered_group_on_each_qt_version(self):
        spec = importlib.util.spec_from_file_location('native_ui', HERE / 'verify-native-player.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        for role in (34, 45):
            common = {'visible': True, 'enabled': True, 'selected': False,
                      'actions': ['Press'], 'role': role}
            observation = {'tree': [
                dict(common, node=1, parent=10, name='None'),
                dict(common, node=2, parent=10, name='eng — subrip'),
                dict(common, node=3, parent=20, name='Add subtitle file…')]}
            self.assertEqual([row['node'] for row in verifier.subtitle_choices(observation)], [2])
        observation['tree'].append(dict(common, node=4, parent=30, name='None'))
        with self.assertRaisesRegex(RuntimeError, 'Expected one subtitle None choice'):
            verifier.subtitle_choices(observation)

    def test_native_cache_retains_objects_and_runtime_without_package_duplicates(self):
        spec = importlib.util.spec_from_file_location('native_cache', HERE / 'compact-native-cache.py')
        cache = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cache)
        for archive_name in ('Modern-VLC-Fork-1.1.12-macos-arm64.zip',
                             'Modern-VLC-Fork-1.1.12-linux-x86_64.tar.xz'):
            root = Path(sys.argv_scratch) / ('cache-selection-' + uuid.uuid4().hex)
            work = root / '.desktop-build'; work.mkdir(parents=True)
            generation = 'a' * 40
            output = work / 'packages' / generation; output.mkdir(parents=True)
            for relative in ('vlc-build/object.o', 'vlc-build/config.status',
                             'deps/lib/libmpv', 'deps-src/mpv/source.c', 'sources/mpv.tar.gz'):
                path = work / relative; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(relative.encode())
            protected = {path.relative_to(work).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
                         for path in work.rglob('*') if path.is_file()}
            formats = ([archive_name, archive_name.removesuffix('.zip') + '.dmg'] if archive_name.endswith('.zip')
                       else [archive_name, *(archive_name.removesuffix('.tar.xz') + '.' + suffix
                                            for suffix in ('AppImage', 'deb', 'rpm', 'snap'))])
            names = (*formats, 'NATIVE-SOURCE-ASSETS.json', 'source-part.zip', 'symbols.zip', 'extra.dmg')
            for name in names:
                (output / name).write_bytes(name.encode())
            (output / 'expanded-app').mkdir()
            (output / 'expanded-app/player').write_bytes(b'expanded runtime duplicate')
            status = {'source_commit': generation, 'assets': [
                {'name': name, 'sha256': package.sha(output / name)} for name in names]}
            (output / 'PACKAGE-STATUS.json').write_text(json.dumps(status))
            (work / 'package-output.json').write_text(json.dumps({
                'source_commit': generation, 'directory': str(output.resolve())}))
            for name in ('linux-package-staging', 'corresponding-contrib'):
                (work / name).mkdir(); (work / name / 'copy').write_bytes(b'uploaded generated copy')
            destination = root / 'runner-temp/retired'; destination.parent.mkdir()
            result = cache.compact(work, destination)
            self.assertEqual({path.name for path in output.iterdir()},
                             {*formats, 'NATIVE-SOURCE-ASSETS.json', 'PACKAGE-STATUS.json'})
            for relative, (content, modified) in protected.items():
                self.assertEqual((work / relative).read_bytes(), content)
                self.assertEqual((work / relative).stat().st_mtime_ns, modified)
            self.assertEqual((destination / 'packages' / generation / 'source-part.zip').read_bytes(), b'source-part.zip')
            self.assertTrue((destination / 'packages' / generation / 'expanded-app/player').is_file())
            self.assertTrue((destination / 'linux-package-staging/copy').is_file())
            self.assertGreater(result['before_bytes'], result['after_bytes'])
            self.assertEqual(result['retained_runtime_archive'], archive_name)
            result['uploaded_artifact'] = 123
            (work / 'native-cache-retention.json').write_text(json.dumps(result))
            repeated = cache.compact(work, root / 'runner-temp/retired-again')
            self.assertEqual(repeated['moved'], [])
            self.assertEqual(repeated['complete_source_artifact'], 123)
            self.assertIn('source-part.zip', repeated['previously_archived_assets'])
            repeated['uploaded_artifact'] = 456
            (work / 'native-cache-retention.json').write_text(json.dumps(repeated))
            third = cache.compact(work, root / 'runner-temp/retired-third')
            self.assertEqual(third['complete_source_artifact'], 123)
            (output / archive_name).write_bytes(b'changed retained runtime')
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                cache.compact(work, root / 'runner-temp/tampered')
            self.assertFalse((root / 'runner-temp/tampered').exists())

    def test_native_cache_rejects_changed_package_before_moving_anything(self):
        spec = importlib.util.spec_from_file_location('native_cache', HERE / 'compact-native-cache.py')
        cache = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cache)
        root = Path(sys.argv_scratch) / ('cache-reject-' + uuid.uuid4().hex)
        work = root / '.desktop-build'; output = work / 'packages' / ('b' * 40)
        output.mkdir(parents=True)
        archive_name = 'Modern-VLC-Fork-1.1.12-macos-arm64.zip'
        (output / archive_name).write_bytes(b'changed runtime')
        (output / 'NATIVE-SOURCE-ASSETS.json').write_bytes(b'original source index')
        (output / 'PACKAGE-STATUS.json').write_text(json.dumps({'source_commit': 'b' * 40,
            'assets': [{'name': archive_name, 'sha256': '0' * 64},
                       {'name':'NATIVE-SOURCE-ASSETS.json', 'sha256':package.sha(output / 'NATIVE-SOURCE-ASSETS.json')}]}))
        (work / 'package-output.json').write_text(json.dumps({
            'source_commit': 'b' * 40, 'directory': str(output.resolve())}))
        with self.assertRaisesRegex(RuntimeError, 'changed'):
            cache.compact(work, root / 'runner-temp')
        self.assertTrue((output / archive_name).is_file())
        self.assertFalse((root / 'runner-temp').exists())

    def test_compacted_mac_reuse_requires_both_normal_formats_and_source_index(self):
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reuse)
        root = Path(sys.argv_scratch) / ('compacted-reuse-' + uuid.uuid4().hex)
        work = root / '.desktop-build'; work.mkdir(parents=True)
        generation = 'a' * 40
        directory = work / 'packages' / generation; directory.mkdir(parents=True)
        for name in ('bootstrap-generated.tar', 'source-times.json', 'toolchain-binding.json'):
            (work / name).write_text('{}')
        (root / '.desktop-toolchain').mkdir()
        (root / '.desktop-toolchain/binding.json').write_text('{}')
        (work / 'native-build.json').write_text(json.dumps({'source_commit':generation, 'architecture':'arm64'}))
        (work / 'package-output.json').write_text(json.dumps({'source_commit':generation, 'directory':str(directory.resolve())}))
        formats = ('Modern-VLC-Fork-1.1.12-macos-arm64.zip', 'Modern-VLC-Fork-1.1.12-macos-arm64.dmg', 'NATIVE-SOURCE-ASSETS.json')
        for name in formats:
            (directory / name).write_bytes(name.encode())
        archived = 'Modern-VLC-Fork-1.1.12-darwin-arm64-corresponding-source-01.zip'
        (directory / 'PACKAGE-STATUS.json').write_text(json.dumps({'source_commit':generation,
            'assets':[{'name':name, 'sha256':package.sha(directory / name)} for name in formats]
                      + [{'name':archived, 'sha256':'0' * 64}]}))
        for relative in ('tools/desktop-player/install-ci-dependencies.sh', '.github/workflows/desktop-packages.yml'):
            target = root / relative; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((HERE.parents[1] / relative).read_bytes())
        def git(argv, **kwargs):
            if argv[:2] == ['git', 'diff']:
                return ''
            if argv[:2] == ['git', 'show']:
                return (root / argv[2].split(':', 1)[1]).read_text()
            raise AssertionError(argv)
        builder = SimpleNamespace(sha=package.sha, bind_source_mtimes=lambda _: {},
            prepare_bootstrap_sources=lambda *args: None, output=lambda *args, **kwargs: 'b' * 40)
        loader = SimpleNamespace(loader=SimpleNamespace(exec_module=lambda _: None))
        with patch.object(reuse, 'ROOT', root), patch.object(reuse.platform, 'system', return_value='Darwin'), \
                patch.object(reuse.platform, 'machine', return_value='arm64'), \
                patch.object(reuse.subprocess, 'check_output', side_effect=git), \
                patch.object(reuse.importlib.util, 'spec_from_file_location', return_value=loader), \
                patch.object(reuse.importlib.util, 'module_from_spec', return_value=builder), \
                patch.object(reuse, 'recover_signed_app', return_value=root / 'recovered.app'), \
                patch.dict(os.environ, {'RUNNER_TEMP': str(root)}):
            result = reuse.reusable(work)
            self.assertEqual(set(result['verified_retained_assets']), set(formats))
            self.assertEqual(result['other_assets_in_original_artifact_not_reverified'], [archived])
            dmg = directory / formats[1]
            dmg.rename(directory / 'missing-dmg')
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                reuse.reusable(work)
            (directory / 'missing-dmg').rename(dmg)
            (directory / 'NATIVE-SOURCE-ASSETS.json').write_bytes(b'changed index')
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                reuse.reusable(work)

    def test_linux_gl_client_closure_preserves_the_prior_runtime(self):
        work = Path(sys.argv_scratch) / ('linux-gl-client-' + uuid.uuid4().hex)
        prefix = work / 'deps/lib'; prefix.mkdir(parents=True)
        library = prefix / 'libmpv.so.2'; library.write_bytes(b'unchanged compiled MPV')
        client = prefix / 'libOpenGL.so.0'; client.write_bytes(b'vendor-neutral client ABI')
        legacy = work / 'mpv-runtime'; legacy.mkdir()
        (legacy / 'retained-normal').write_bytes(b'protected old runtime')
        with patch.object(package, 'MAC', False), patch.object(package, 'run'), \
                patch.object(package, 'dependencies', side_effect=lambda path, **_: [str(client)] if path == library else []):
            package.stage_mpv(work, work / 'deps')
            runtime = package.mpv_runtime_directory(work)
        self.assertNotEqual(runtime, legacy)
        self.assertEqual((legacy / 'retained-normal').read_bytes(), b'protected old runtime')
        self.assertEqual((runtime / client.name).read_bytes(), client.read_bytes())
        self.assertEqual({row['name'] for row in json.loads((runtime / 'runtime.json').read_text())},
                         {library.name, client.name})

    def test_snap_uses_connected_external_graphics_and_preserves_player_payload(self):
        work = Path(sys.argv_scratch) / ('snap-gpu-' + uuid.uuid4().hex)
        app = work / 'normal'; app.mkdir(parents=True)
        (app / 'normal-player').write_bytes(b'unchanged normal payload')
        snap = work / 'snap'; snap.mkdir()
        package.stage_linux_snap_payload(app, snap, '1.1.12', 'amd64')
        self.assertEqual((snap / 'player/normal-player').read_bytes(), (app / 'normal-player').read_bytes())
        self.assertTrue((snap / 'gpu-2404').is_dir())
        metadata = (snap / 'meta/snap.yaml').read_text()
        self.assertIn('default-provider: mesa-2404', metadata)
        self.assertIn('target: $SNAP/gpu-2404', metadata)
        self.assertIn('command-chain: [bin/gpu-runtime]', metadata)
        self.assertIn('confinement: strict', metadata)
        self.assertEqual((snap / 'bin/gpu-runtime').read_bytes(),
                         (package.ROOT / 'tools/desktop-player/snap-gpu-runtime.sh').read_bytes())

    def test_linux_installer_metadata_covers_audited_host_opengl(self):
        audit = {'members': [{'dependencies': [
            {'os_dependency': '/lib/x86_64-linux-gnu/libc.so.6'},
            {'os_dependency': '/lib/x86_64-linux-gnu/libOpenGL.so.0'},
            {'os_dependency': '/lib/x86_64-linux-gnu/libGLX.so.0'}]}]}
        dependencies = package.linux_host_dependencies(audit)
        self.assertIn('libopengl0', dependencies['deb'])
        self.assertIn('libglx0', dependencies['deb'])
        self.assertIn('libOpenGL.so.0()(64bit)', dependencies['rpm'])
        self.assertIn('libGLX.so.0()(64bit)', dependencies['rpm'])
        audit['members'][0]['dependencies'].append({'os_dependency': '/lib/libUnknownDriver.so.1'})
        with self.assertRaisesRegex(RuntimeError, 'Unmapped Linux host dependency'):
            package.linux_host_dependencies(audit)

    def test_package_only_recovery_selects_one_exact_normal_generation(self):
        spec = importlib.util.spec_from_file_location('linux_recovery', HERE / 'recover-linux-packages.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        source = 'a' * 40
        name = 'Modern-VLC-Fork-1.1.12-linux-x86_64'
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            for kind in ('tar.xz', 'AppImage', 'deb', 'rpm', 'snap'):
                archive.writestr('.desktop-build/packages/' + source + '/' + name + '.' + kind, b'package')
            archive.writestr('.desktop-build/packages/' + source + '/symbols.zip', b'symbols')
        with zipfile.ZipFile(data) as archive:
            actual, entries = recovery.package_entries(archive, source, 'linux-x86_64')
            self.assertEqual(actual, name)
            self.assertEqual(set(entries), {'tar.xz', 'AppImage', 'deb', 'rpm', 'snap'})
            with self.assertRaisesRegex(RuntimeError, 'source-bound normal Linux TAR'):
                recovery.package_entries(archive, 'b' * 40, 'linux-x86_64')
            with self.assertRaisesRegex(RuntimeError, 'exact source revision'):
                recovery.package_entries(archive, '../escape', 'linux-x86_64')

    def test_snap_seed_wait_uses_required_installer_privilege(self):
        spec = importlib.util.spec_from_file_location('linux_packages', HERE / 'verify-linux-packages.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        case = Path(sys.argv_scratch) / ('snap-command-' + uuid.uuid4().hex)
        case.mkdir(parents=True)
        def command(*argv, **kwargs):
            if argv == ('snap', 'debug', 'confinement'):
                kwargs['stdout'].write('strict\n')
            return SimpleNamespace(returncode=0)
        verify = MagicMock()
        with patch.object(verifier.shutil, 'which', return_value='/usr/bin/snap'), \
                patch.object(verifier.subprocess, 'run', return_value=SimpleNamespace(returncode=1)), \
                patch.object(verifier, 'run', side_effect=command) as invoked, \
                patch.object(Path, 'exists', return_value=False):
            verifier.verify_snap_installation(Path('owned.snap'), case, verify)
        self.assertIn((('sudo', '-n', 'snap', 'wait', 'system', 'seed.loaded'), {}),
                      [(call.args, call.kwargs) for call in invoked.call_args_list])
        self.assertIn((('sudo', '-n', 'snap', 'remove', '--purge', 'modern-vlc-fork'), {}),
                      [(call.args, call.kwargs) for call in invoked.call_args_list])
        verify.assert_called_once()

    def test_windows_image_sources_stage_exact_archives_without_overwriting_tampering(self):
        spec = importlib.util.spec_from_file_location('codec_builder', HERE.parent / 'windows-player/build-upstream-codecs.py')
        codecs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(codecs)
        root = Path(sys.argv_scratch) / ('image-transfer-' + uuid.uuid4().hex)
        retained, archives = root / 'prepared', root / 'native'
        retained.mkdir(parents=True)
        archives.mkdir()
        (retained / 'image.tar.xz').write_bytes(b'prepared')
        inputs = [{'archive': 'image.tar.xz', 'sha512': codecs.sha(retained / 'image.tar.xz', 'sha512')}]
        with patch.object(codecs.importlib.util, 'module_from_spec', return_value=SimpleNamespace(definitions=lambda _: inputs)), \
             patch.object(codecs.importlib.util, 'spec_from_file_location', return_value=SimpleNamespace(loader=SimpleNamespace(exec_module=lambda _: None))):
            codecs.stage_image_sources(HERE.parents[1], archives, retained)
            self.assertEqual((archives / 'image.tar.xz').read_bytes(), b'prepared')
            stamp = (archives / 'image.tar.xz').stat().st_mtime_ns
            codecs.stage_image_sources(HERE.parents[1], archives, retained)
            self.assertEqual((archives / 'image.tar.xz').stat().st_mtime_ns, stamp)
            (archives / 'image.tar.xz').write_bytes(b'changed')
            with self.assertRaisesRegex(RuntimeError, 'native image source differs'):
                codecs.stage_image_sources(HERE.parents[1], archives, retained)
            self.assertEqual((archives / 'image.tar.xz').read_bytes(), b'changed')

    def test_mac_image_archive_linkage_is_required_and_content_bound(self):
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        images = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(images)
        root = Path(sys.argv_scratch) / ('mac-images-' + uuid.uuid4().hex)
        work, prefix, build = root / 'images', root / 'prefix', root / 'build'
        (prefix / 'lib').mkdir(parents=True)
        (build / 'modules/.libs').mkdir(parents=True)
        libraries = []
        for name, archive in (('zlib', 'libz.a'), ('png', 'libpng16.a')):
            path = prefix / 'lib' / archive
            path.write_bytes(name.encode())
            libraries.append({'name': name, 'prefix': str(prefix), 'static_library': archive,
                              'library_sha256': images.digest(path)})
        rules = images.mac_link_rules(work, prefix)
        self.assertIn('override LIBZ = -L' + str(prefix / 'lib') + ' -lz', rules.read_text())
        self.assertIn('libvlc_mp4.la: ' + str(rules), rules.read_text())
        self.assertIn('-Wl,-map,', rules.read_text())
        self.assertNotIn('-Wl,-Map,', rules.read_text())
        stamp = rules.stat().st_mtime_ns
        images.mac_link_rules(work, prefix)
        self.assertEqual(rules.stat().st_mtime_ns, stamp)
        (work / 'build-receipt.json').write_text(json.dumps({'libraries': libraries}))
        plugin = build / 'modules/.libs/libpng_plugin.dylib'
        plugin.write_bytes(b'actual test plugin')
        link_map = work / 'link-maps/png.map'
        link_map.write_text(str(prefix / 'lib/libz.a') + '(inflate.o)\n')
        with self.assertRaisesRegex(RuntimeError, 'both updated'):
            images.verify_mac_links(work, build)
        # Darwin ld emits raw symbol bytes; archive provenance is byte-oriented.
        link_map.write_bytes(link_map.read_bytes() +
                             (str(prefix / 'lib/libpng16.a') + '(png.o)\n').encode() +
                             b'0x1000 0x10 [1] raw-symbol-\xfb\xff\n')
        receipt = images.verify_mac_links(work, build)
        self.assertEqual(receipt['links'][0]['unstripped_plugin_sha256'], images.digest(plugin))
        (prefix / 'lib/libz.a').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'changed after compilation'):
            images.verify_mac_links(work, build)

    def test_mac_archive_dependencies_keep_cmake_selected_paths(self):
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        dependencies = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dependencies)
        root = Path(sys.argv_scratch) / ('archive-deps-' + uuid.uuid4().hex)
        root.mkdir()
        libraries = {}
        for name in ('archive.a', 'z.a', 'bz2.tbd', 'b2.dylib', 'lz4.a', 'zstd.dylib'):
            path = root / ('lib' + name)
            path.write_bytes(name.encode())
            libraries[name.split('.')[0]] = path
        cache = '\n'.join(key + ':FILEPATH=' + str(libraries[name]) for key, name in (
            ('ZLIB_LIBRARY', 'z'), ('BZIP2_LIBRARY_RELEASE', 'bz2'),
            ('LIBB2_LIBRARY', 'b2'), ('LZ4_LIBRARY', 'lz4'), ('ZSTD_LIBRARY', 'zstd')))
        cache = cache.replace('ZLIB_LIBRARY:FILEPATH=', 'ZLIB_LIBRARY:UNINITIALIZED=')
        flags = ['-Lmissing-default-search-directory', str(libraries['archive']),
                 '-lz', '-lbz2', '-lb2', '-llz4', '-lzstd']
        resolved, bindings = dependencies.mac_archive_dependencies(flags, cache)
        self.assertEqual(resolved[1:], [str(libraries[name]) for name in
                         ('archive', 'z', 'bz2', 'b2', 'lz4', 'zstd')])
        self.assertEqual([row['flag'] for row in bindings], flags[2:])
        self.assertEqual(bindings[2]['sha256'], dependencies.digest(libraries['b2']))
        with self.assertRaisesRegex(RuntimeError, 'No unique CMake-selected archive dependency'):
            dependencies.mac_archive_dependencies(flags, cache.replace('LIBB2_LIBRARY', 'OTHER'))
        with self.assertRaisesRegex(RuntimeError, 'CMake-selected archive dependency is missing'):
            dependencies.mac_archive_dependencies(flags, cache.replace(str(libraries['b2']),
                                                  str(root / 'absent/libb2.dylib')))

    def test_mac_qt_check_rebinds_qmake_archive_libraries_in_place(self):
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        dependencies = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dependencies)
        root = Path(sys.argv_scratch) / ('qt-archive-deps-' + uuid.uuid4().hex)
        qt = root / 'modules/gui/qt'
        qt.mkdir(parents=True)
        flags = ['-F/usr/local/lib', '-L/selected/lib', '-larchive', '-lz', '-lbz2', '-lb2',
                 '-llz4', '-lzstd', '-framework', 'QtSvg', '-framework', 'QtCore']
        (qt / 'Makefile').write_text('QT_LIBS = ' + shlex.join(flags) + '\n')
        record = dict(prefix='/selected', static_library='libarchive.a', dependency_bindings=[
            dict(flag='-l' + name, file='/cmake-selected/lib' + name + '.dylib')
            for name in ('z', 'bz2', 'b2', 'lz4', 'zstd')])
        resolved = shlex.split(dependencies.mac_qt_libraries(root, record))
        self.assertEqual(resolved, flags[:2] + ['-Wl,/selected/lib/libarchive.a'] +
            ['-Wl,' + row['file'] for row in record['dependency_bindings']] + flags[-4:])
        self.assertNotIn('-lb2', resolved)
        self.assertEqual(dependencies.mac_linker_inputs(['/SDK/lib/libbz2.tbd', '/brew/lib/libzstd.dylib']),
                         ['-Wl,/SDK/lib/libbz2.tbd', '-Wl,/brew/lib/libzstd.dylib'])
        with self.assertRaisesRegex(RuntimeError, 'linker separator'):
            dependencies.mac_linker_inputs(['/unsafe,path/libarchive.a'])
        (qt / 'Makefile').write_text('QT_LIBS = -framework QtCore\n')
        with self.assertRaisesRegex(RuntimeError, 'qmake Qt archive dependency is missing'):
            dependencies.mac_qt_libraries(root, record)

    def test_archive_overlay_requires_exact_pin_and_actual_mac_archive_linkage(self):
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        dependencies = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dependencies)
        pin, = dependencies.definitions(HERE.parents[1], ('libarchive',))
        self.assertEqual(pin['version'], '3.8.11')
        self.assertEqual(pin['archive'], 'libarchive-3.8.11.tar.xz')
        self.assertEqual(pin['sha512'],
            '7e9145c51d389ae5fa4e64c9a791dcbe4960ae064ebefa40d73d6079180af17795d7d0f9dffc939f9d050b9be2669f45115bb89a9466f43617e731edab57ccf1')
        root = Path(sys.argv_scratch) / ('archive-link-' + uuid.uuid4().hex)
        work, prefix, build = root / 'archive', root / 'prefix', root / 'build'
        work.mkdir(parents=True)
        (prefix / 'lib').mkdir(parents=True)
        (build / 'modules/.libs').mkdir(parents=True)
        library = prefix / 'lib/libarchive.a'
        library.write_bytes(b'new selected archive')
        (work / 'build-receipt.json').write_text(json.dumps({'libraries': [dict(pin,
            prefix=str(prefix), static_library=library.name,
            library_sha256=dependencies.digest(library),
            static_link_flags=[str(library), '-lz', '-lbz2'])]}))
        rules = dependencies.mac_link_rules(work, prefix, archive_only=True)
        line = next(line for line in rules.read_text().splitlines() if line.startswith('override ARCHIVE_LIBS = '))
        self.assertEqual(shlex.split(line.split(' = ', 1)[1]), ['-Wl,' + str(library), '-lz', '-lbz2'])
        plugin = build / 'modules/.libs/libarchive_plugin.dylib'
        plugin.write_bytes(b'actual archive consumer')
        qt = build / 'modules/gui/qt/.libs/libqt_plugin.dylib'
        qt.parent.mkdir(parents=True)
        qt.write_bytes(b'actual Qt archive consumer')
        link_map = work / 'link-maps/archive.map'
        link_map.write_text('/old-sdk/libarchive.a(archive_read.o)\n')
        with self.assertRaisesRegex(RuntimeError, 'No updated archive member'):
            dependencies.verify_mac_links(work, build, archive_only=True)
        link_map.write_text(str(library) + '(archive_read.o)\n')
        with self.assertRaisesRegex(RuntimeError, 'Archive consumer did not link'):
            dependencies.verify_mac_links(work, build, archive_only=True)
        qt_map = work / 'link-maps/qt.map'
        qt_map.write_text('/old-sdk/libarchive.a(archive_read.o)\n')
        with self.assertRaisesRegex(RuntimeError, 'No updated archive member'):
            dependencies.verify_mac_links(work, build, archive_only=True)
        qt_map.write_text(str(library) + '(archive_read.o)\n')
        result = dependencies.verify_mac_links(work, build, archive_only=True)
        self.assertEqual(result['links'][0]['unstripped_plugin_sha256'], dependencies.digest(plugin))
        library.write_bytes(b'changed after compilation')
        with self.assertRaisesRegex(RuntimeError, 'changed after compilation'):
            dependencies.verify_mac_links(work, build, archive_only=True)

    def test_image_dependency_policy_rejects_debug_and_preserves_both_source_pins(self):
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        images = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(images)
        self.assertEqual([(row['name'], row['version']) for row in images.definitions(HERE.parents[1])],
                         [('zlib', '1.4'), ('png', '1.6.59')])
        cache = ('CMAKE_BUILD_TYPE:STRING=Release\nCMAKE_C_FLAGS:STRING=\n'
                 'CMAKE_C_FLAGS_RELEASE:STRING=-O3 -g0 -DNDEBUG -D_FILE_OFFSET_BITS=64\n')
        images.verify_release(cache)
        for bad in (cache.replace('-O3', '-O0'), cache.replace('-g0', '-g'),
                    cache.replace('-DNDEBUG', '-UNDEBUG')):
            with self.assertRaises(RuntimeError):
                images.verify_release(bad)

    def test_image_patch_isolated_from_parent_git_and_resumes_pristine_source(self):
        import io
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        images = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(images)
        root = Path(sys.argv_scratch) / ('image-patch-' + uuid.uuid4().hex)
        home = root / 'overlay'; source = home / 'library-1'
        source.mkdir(parents=True)
        target = source / 'CMakeLists.txt'; target.write_bytes(b'before\n')
        archive = root / 'source.tar.xz'
        with tarfile.open(archive, 'w:xz') as output:
            entry = tarfile.TarInfo('library-1/CMakeLists.txt'); entry.size = 7
            output.addfile(entry, io.BytesIO(b'before\n'))
        patch_file = root / 'fix.patch'
        patch_file.write_text('diff --git a/CMakeLists.txt b/CMakeLists.txt\n'
            '--- a/CMakeLists.txt\n+++ b/CMakeLists.txt\n@@ -1 +1 @@\n-before\n+after\n', newline='\n')
        item = {'name': 'zlib', 'patches': {'fix.patch': images.digest(patch_file)}}
        environment = dict(os.environ, GIT_DIR=str(HERE.parents[1] / '.git'), GIT_WORK_TREE=str(root))
        # Reproduce Git's successful no-op when source sits below its worktree.
        subprocess.run(['git', 'apply', '--check', str(patch_file)], cwd=source, env=environment, check=True)
        subprocess.run(['git', 'apply', str(patch_file)], cwd=source, env=environment, check=True)
        self.assertEqual(target.read_bytes(), b'before\n')
        images.prepare_source(archive, home, source, item, root, environment)
        self.assertEqual(target.read_bytes(), b'after\n')
        self.assertTrue((home / 'prepared.json').is_file())
        stamp = target.stat().st_mtime_ns
        images.prepare_source(archive, home, source, item, root, environment)
        self.assertEqual(target.stat().st_mtime_ns, stamp)
        target.write_bytes(b'changed\n')
        with self.assertRaisesRegex(RuntimeError, 'binding changed'):
            images.prepare_source(archive, home, source, item, root, environment)

    def test_image_preparation_preserves_modified_interrupted_source(self):
        import io
        spec = importlib.util.spec_from_file_location('image_dependencies', HERE / 'image_dependencies.py')
        images = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(images)
        root = Path(sys.argv_scratch) / ('image-interrupted-' + uuid.uuid4().hex)
        home = root / 'overlay'; source = home / 'library-1'
        source.mkdir(parents=True)
        target = source / 'CMakeLists.txt'; target.write_bytes(b'preserve changed source\n')
        archive = root / 'source.tar.xz'
        with tarfile.open(archive, 'w:xz') as output:
            entry = tarfile.TarInfo('library-1/CMakeLists.txt'); entry.size = 7
            output.addfile(entry, io.BytesIO(b'before\n'))
        with self.assertRaisesRegex(RuntimeError, 'pristine'):
            images.prepare_source(archive, home, source, {'name': 'zlib', 'patches': {}}, root, os.environ.copy())
        self.assertEqual(target.read_bytes(), b'preserve changed source\n')

    def test_image_link_plan_covers_transitive_plugins_and_native_qt(self):
        spec = importlib.util.spec_from_file_location('image_links', HERE.parent / 'windows-player/verify-upstream-codec-links.py')
        links = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(links)
        root = Path(sys.argv_scratch) / ('image-links-' + uuid.uuid4().hex)
        source, build, base = root / 'src', root / 'build', root / 'codec-build'
        for name in ('codec/png.c', 'demux/mkv/mkv.hpp', 'demux/mp4/libmp4.c',
                     'services_discovery/sap.c', 'stream_filter/inflate.c'):
            path = source / 'modules' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('/* retained source consumer */\n')
        metadata = "dlname='{name}.dll'\ndependency_libs='-L/old-sdk/lib -lz -lm'\n"
        for name in ('libpng_plugin', 'libavcodec_plugin', 'libqt_plugin'):
            parent = build / ('modules/gui/qt' if name == 'libqt_plugin' else 'modules')
            parent.mkdir(parents=True, exist_ok=True)
            (parent / (name + '.la')).write_text(metadata.format(name=name))
        (build / 'modules/convenience.la').write_text("dlname=''\ndependency_libs='-lz'\n")
        (build / 'config.h').write_text('#define _FILE_OFFSET_BITS 64\n')
        prefix = base / 'prefix'
        (prefix / 'lib').mkdir(parents=True)
        libraries = []
        for name, filename in (('zlib', 'libz.a'), ('png', 'libpng16.a')):
            path = prefix / 'lib' / filename
            path.write_bytes(name.encode())
            libraries.append({'name': name, 'prefix': str(prefix), 'static_library': filename,
                              'library_sha256': links.sha(path)})
        receipt = {'image_dependencies': {'libraries': libraries}}
        links.prepare_images(source, build, base, receipt)
        plan = json.loads((build / 'player-image-inputs.json').read_text())
        self.assertEqual([row['target'] for row in plan['targets']],
                         ['libavcodec_plugin.la', 'libpng_plugin.la', 'libqt_plugin.la'])
        rules = (build / 'player-image-links.mk').read_text()
        self.assertIn('LIBZ = -L' + str(prefix / 'lib') + ' -lz', rules)
        self.assertIn('libvlc_mp4.la: ' + str(build / 'player-image-links.mk'), rules)
        self.assertIn('libavcodec_plugin.la: LDFLAGS += -Wl,-Map,', rules)
        stamp = (build / 'player-image-links.mk').stat().st_mtime_ns
        # Libtool omits static archives from dependency_libs after they have
        # been linked explicitly. A resumed build must retain its bound graph.
        (build / 'modules/libpng_plugin.la').write_text(
            "dlname='libpng_plugin.dll'\ndependency_libs='-lm'\n")
        (build / 'modules/gui/qt/libqt_plugin.la').write_text(
            "dlname='libqt_plugin.dll'\ndependency_libs='-lm'\n")
        links.prepare_images(source, build, base, receipt)
        self.assertEqual((build / 'player-image-links.mk').stat().st_mtime_ns, stamp)
        self.assertEqual(json.loads((build / 'player-image-inputs.json').read_text())['targets'], plan['targets'])
        (prefix / 'lib/libz.a').write_bytes(b'changed')
        with self.assertRaises(AssertionError):
            links.prepare_images(source, build, base, receipt)

    def test_debian_source_epochs_have_reversible_portable_paths(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        path = sources.debian_source_path('ffmpeg', '7:6.1.1-3ubuntu5')
        self.assertEqual(path.as_posix(), 'ffmpeg/7%3A6.1.1-3ubuntu5')
        self.assertEqual(sources.urllib.parse.unquote(path.name), '7:6.1.1-3ubuntu5')
        self.assertNotIn(':', path.as_posix())

    def test_linux_readiness_consumes_events_buffered_by_owner_queries(self):
        module_spec = importlib.util.spec_from_file_location('linux_review', HERE / 'run-linux-review.py')
        review = importlib.util.module_from_spec(module_spec)
        with patch.dict(sys.modules, {'Xlib': SimpleNamespace(X=SimpleNamespace(), display=None)}):
            module_spec.loader.exec_module(review)
        class Connection:
            ready = False
            buffered = False
            armed = False
            def get_selection_owner(self, atom):
                if atom == 2 and self.armed and not self.ready:
                    self.buffered = True
                return SimpleNamespace(id=atom) if self.ready else None
            def pending_events(self):
                self.armed = True
                return int(self.buffered)
            def next_event(self):
                self.buffered = False
                self.ready = True
        connection = Connection()
        events = SimpleNamespace(select=MagicMock(side_effect=AssertionError('Buffered event was stranded')))
        observations = []
        review.wait_for_managers(connection, [1, 2], events, observations.append)
        self.assertTrue(connection.ready)
        self.assertEqual(observations[-1], [1, 2])

    def test_native_timing_observation_keeps_all_render_events(self):
        spec = importlib.util.spec_from_file_location('native_verifier', HERE / 'verify-native-player.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        root = Path(sys.argv_scratch) / ('timing-observation-' + uuid.uuid4().hex)
        root.mkdir()
        rows = [{'Timestamp': str(index), 'Body': {'type': 'RENDER', 'id': 'audio/2',
                 'mode': 'realtime', 'pts': str(index * 1000), 'drift': str(20 - index)}}
                for index in range(1001)]
        (root / 'native-timing.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
        (root / 'stderr.log').write_text('main generic warning: clock gap, unexpected stream discontinuity:\n')
        verifier.retain_timing_observation(root)
        report = json.loads((root / 'timing-observation.json').read_text())
        group = report['groups']['RENDER|audio/2|realtime|']
        self.assertEqual(group['count'], 1001)
        self.assertEqual(group['ranges']['pts'], [0, 1000000])
        self.assertEqual(group['last'], rows[-1])
        self.assertEqual(report['input_clock_gap_warnings'], 1)

    def test_debian_source_cache_reuses_exact_originals_and_rejects_damage(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('debian-cache-' + uuid.uuid4().hex)
        root.mkdir()
        contents = {'pcre2.orig.tar.gz': b'original source', 'pcre2.debian.tar.xz': b'distribution patches'}
        rows = lambda: ''.join(f' {hashlib.sha256(value).hexdigest()} {len(value)} {name}\n'
                              for name, value in contents.items())
        contents['pcre2.dsc'] = ('Source: pcre2\nVersion: 10.42-4ubuntu2.1\nChecksums-Sha256:\n'
                                 + rows() + 'Files:\n').encode()
        index = 'Package: pcre2\nVersion: 10.42-4ubuntu2.1\nChecksums-Sha256:\n' + rows() + 'Directory: pool/main/p/pcre2\n'
        cache = root / 'cache'

        uris = ''.join(f"'http://archive.ubuntu.com/ubuntu/pool/main/p/pcre2/{name}' {name} {len(value)} MD5Sum:unused\n"
                       for name, value in contents.items())

        def download(record, directory):
            name = record['url'].rsplit('/', 1)[1]
            self.assertTrue(record['url'].startswith('https://archive.ubuntu.com/ubuntu/'))
            self.assertEqual(record['sha256'], hashlib.sha256(contents[name]).hexdigest())
            path = directory / (record['sha256'][:16] + '-' + name)
            path.write_bytes(contents[name])
            return path

        with patch.object(sources, 'output', side_effect=AssertionError('Unexpected per-package APT query')) as indexes, \
                patch.object(sources, 'fetch_source', side_effect=download) as acquire:
            first = root / 'first'; first.mkdir()
            sources.collect_debian_source('pcre2', '10.42-4ubuntu2.1', first, cache,
                (index + '\nPackage: unrelated\nVersion: 1\n', uris + "'http://archive.ubuntu.com/other.tar.gz' other.tar.gz 1 MD5Sum:unused\n"))
            second = root / 'second'; second.mkdir()
            sources.collect_debian_source('pcre2', '10.42-4ubuntu2.1', second, cache)
            self.assertEqual({path.name: path.read_bytes() for path in second.iterdir()}, contents)
            self.assertEqual(acquire.call_count, 3)
            self.assertEqual(indexes.call_count, 0)
            (cache / 'pcre2.orig.tar.gz').write_bytes(b'changed source')
            with self.assertRaisesRegex(RuntimeError, 'cached Debian source'):
                sources.collect_debian_source('pcre2', '10.42-4ubuntu2.1', second, cache)
            (cache / 'pcre2.orig.tar.gz').write_bytes(contents['pcre2.orig.tar.gz'])
            (cache / 'pcre2.debian.tar.xz').unlink()
            with self.assertRaisesRegex(RuntimeError, 'cached Debian source'):
                sources.collect_debian_source('pcre2', '10.42-4ubuntu2.1', second, cache)
            with self.assertRaisesRegex(RuntimeError, 'source identity'):
                sources.collect_debian_source('pcre2', 'different', second, cache)
            self.assertEqual(acquire.call_count, 3)
        patch_bytes = contents['pcre2.debian.tar.xz']
        patch_row = f' {hashlib.sha256(patch_bytes).hexdigest()} {len(patch_bytes)} pcre2.debian.tar.xz\n'
        with patch.object(sources, 'fetch_source', side_effect=download):
            with self.assertRaisesRegex(RuntimeError, 'descriptor closure differs'):
                sources.collect_debian_source('pcre2', '10.42-4ubuntu2.1', second, root / 'incomplete-index',
                    (index.replace(patch_row, ''), uris))
        self.assertFalse((root / 'incomplete-index/source-binding.json').exists())

    def test_debian_source_mirror_list_uris_resolve_to_the_first_https_mirror(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('apt-mirror-' + uuid.uuid4().hex)
        root.mkdir()
        listing = root / 'apt-mirrors.txt'
        listing.write_text('http://azure.archive.ubuntu.com/ubuntu/\tpriority:1\n'
                           'http://archive.ubuntu.com/ubuntu/\tpriority:2\n', encoding='utf-8')
        value = b'original source'
        name = 'example_1.0.orig.tar.gz'
        row = {'sha256': hashlib.sha256(value).hexdigest(), 'bytes': len(value)}
        descriptor = ('Source: example\nVersion: 1.0\nChecksums-Sha256:\n '
                      + row['sha256'] + ' ' + str(len(value)) + ' ' + name + '\n').encode()
        contents = {name: value, 'example_1.0.dsc': descriptor}
        index = 'Package: example\nVersion: 1.0\nChecksums-Sha256:\n' + ''.join(
            f' {hashlib.sha256(data).hexdigest()} {len(data)} {member}\n' for member, data in contents.items())
        uris = ''.join(f"'mirror+file:{listing.as_posix()}/pool/main/e/example/{member}' {member} {len(data)} MD5Sum:unused\n"
                       for member, data in contents.items())
        seen = []

        def download(record, directory):
            seen.append(record['url'])
            member = record['url'].rsplit('/', 1)[1]
            path = directory / (record['sha256'][:16] + '-' + member)
            path.write_bytes(contents[member])
            return path

        destination = root / 'staged'; destination.mkdir()
        with patch.object(sources, 'APT_MIRROR_LIST', listing), \
                patch.object(sources, 'fetch_source', side_effect=download):
            sources.collect_debian_source('example', '1.0', destination, root / 'cache', (index, uris))
        self.assertEqual(sorted(seen), sorted('https://azure.archive.ubuntu.com/ubuntu/pool/main/e/example/' + member
                                              for member in contents))
        self.assertEqual(sources.resolve_apt_mirror('https://archive.ubuntu.com/x'), 'https://archive.ubuntu.com/x')

    def test_archived_debian_sources_preserve_descriptor_identity_and_patches(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('archived-debian-' + uuid.uuid4().hex)
        root.mkdir()
        original = root / 'original-input'; original.write_bytes(b'original source archive')
        patch_file = root / 'patch-input'; patch_file.write_bytes(b'Ubuntu source patch')
        descriptor = root / 'descriptor-input'
        base = 'https://snapshot.ubuntu.com/ubuntu/20261101T000000Z/pool/main/p/pcre2/'
        files = [{'id': 'original', 'url': base + 'pcre2.orig.tar.gz', 'sha256': sources.sha(original),
                  'bytes': original.stat().st_size},
                 {'id': 'patch', 'url': base + 'pcre2.diff.gz', 'sha256': sources.sha(patch_file),
                  'bytes': patch_file.stat().st_size}]
        text = ('Source: pcre2\nVersion: 10.42-4ubuntu2.1\nChecksums-Sha256:\n'
                + ''.join(f" {row['sha256']} {row['bytes']} {row['url'].rsplit('/', 1)[1]}\n" for row in files)
                + 'Files:\n')
        descriptor.write_text(text)
        pin = {'source_package': 'pcre2', 'version': '10.42-4ubuntu2.1',
               'descriptor': {'id': 'dsc', 'url': base + 'pcre2.dsc', 'sha256': sources.sha(descriptor)},
               'files': files}
        output_dir = root / 'retained'; output_dir.mkdir()
        with patch.object(sources, 'fetch_source', side_effect=lambda row, cache, identity:
                          {'dsc': descriptor, 'original': original, 'patch': patch_file}[row['id']]) as fetch:
            sources.collect_archived_debian_source(pin, output_dir, root / 'cache')
            # Every pinned file names its source so CI can fall back to Launchpad's librarian.
            self.assertEqual({call.args[2] for call in fetch.call_args_list}, {('pcre2', '10.42-4ubuntu2.1')})
            self.assertEqual((output_dir / 'pcre2.diff.gz').read_bytes(), patch_file.read_bytes())
            self.assertEqual((output_dir / 'pcre2.dsc').read_text(), text)
            missing_patch = dict(pin, files=files[:1])
            with self.assertRaisesRegex(RuntimeError, 'source closure differs'):
                sources.collect_archived_debian_source(missing_patch, output_dir, root / 'cache')
            descriptor.write_text(text.replace('Version: 10.42-4ubuntu2.1', 'Version: different'))
            with self.assertRaisesRegex(RuntimeError, 'descriptor identity differs'):
                sources.collect_archived_debian_source(pin, output_dir, root / 'cache')

    def test_mpv_cocoa_restore_retains_objects_and_rejects_other_changes(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        src, prefix, work = Path('/owned/mpv-source'), Path('/owned/prefix'), Path('/owned/build')
        options = ['-Dlibmpv=true', '-Dcplayer=false']
        old = dict(source=str(src), prefix=str(prefix), options=options + ['-Dswift-build=disabled'], compiler='', pkgconfig='')
        with patch.object(Path, 'exists', return_value=True), \
                patch.object(Path, 'read_text', return_value=json.dumps(old)), \
                patch.object(Path, 'write_text'), patch.object(build.platform, 'system', return_value='Darwin'), \
                patch.object(build, 'run') as run:
            build.meson(work, 'mpv', src, prefix, options, {})
            self.assertEqual(run.call_args_list[0].args,
                ('meson', 'configure', work / 'build-mpv', '-Dswift-build=auto'))
            self.assertEqual([call.args[0] for call in run.call_args_list], ['meson', 'ninja', 'ninja'])
            run.reset_mock()
            with self.assertRaisesRegex(RuntimeError, 'configuration differs'):
                build.meson(work, 'mpv', src, prefix, options, {'CC': 'different'})
            run.assert_not_called()

    def test_windows_packaging_producer_cannot_replace_application_sources(self):
        path = HERE.parent / 'windows-player/release_source.py'
        spec = importlib.util.spec_from_file_location('release_source', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.validate_producer_delta(['tools/windows-player/fork-installer.nsi',
            'tools/windows-player/package-release.py', 'doc/redesign/PLAN.md',
            'tools/desktop-player/prepare-native-review.py',
            'tools/desktop-player/reuse-native-review.py'])
        for changed in ('src/player/aout.c', 'modules/gui/qt/player/FloatingPlayer.qml',
                        'contrib/src/libarchive/rules.mak', 'tools/windows-player/build-player.sh',
                        'doc/redesign/resources/s7/icon.svg'):
            with self.assertRaisesRegex(RuntimeError, 'Packaging producer changes application/build inputs'):
                module.validate_producer_delta([changed])

    def test_windows_installer_rejects_unknown_nsis_variables(self):
        path = HERE.parent / 'windows-player/package-windows-installer.py'
        spec = importlib.util.spec_from_file_location('windows_installer', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.verify_compiler_log('Total size: 84913552 bytes\n')
        with self.assertRaisesRegex(RuntimeError, 'NSIS contains an unknown variable'):
            module.verify_compiler_log('4 warnings:\n  6000: unknown variable/constant "x" detected, ignoring\n')

    def test_windows_configure_reads_current_codec_versions(self):
        path = HERE.parent / 'windows-player/configure-player.py'
        tree = ast.parse(path.read_text())
        start = next(index for index, node in enumerate(tree.body)
            if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                and target.id == 'codec_modules' for target in node.targets))
        import re
        scope = {'re': re, 'args': SimpleNamespace(source=HERE.parents[1])}
        exec(compile(ast.Module(body=tree.body[start:start + 2], type_ignores=[]),
                     str(path), 'exec'), scope)
        self.assertEqual(scope['codec_modules']['AOM'], ('aom', '3.15.3', 'libaom.a'))
        self.assertEqual(scope['codec_modules']['ARCHIVE'], ('libarchive', '3.8.11', 'libarchive.a'))

    def test_windows_release_codec_versions_follow_the_delivered_revision(self):
        path = HERE.parent / 'windows-player/package-release.py'
        tree = ast.parse(path.read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == 'verify_codec_sources')
        import re
        scope = {'re': re, 'subprocess': subprocess}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), scope)
        libraries, overrides, archives = [], [], []
        variables = {'iconv': 'LIBICONV_VERSION', 'ffmpeg': 'FFMPEG_MAJVERSION', 'librist': 'LIBRIST_VERSION',
                     'libplacebo': 'PLACEBO_VERSION'}
        for component in ('iconv', 'mpg123', 'zvbi', 'mad', 'aom', 'libarchive', 'ebml', 'matroska',
                          'nfs', 'dav1d', 'gme', 'fribidi', 'freetype2', 'ffmpeg', 'librist', 'mysofa',
                          'glslang', 'libplacebo'):
            folder = HERE.parents[1] / 'contrib/src' / component
            variable = variables.get(component, component.upper() + '_VERSION')
            version = re.search(r'^' + variable + r' := v?([0-9.]+)$',
                                (folder / 'rules.mak').read_text(), re.M).group(1)
            filename, checksum = next((line.split()[1], line.split()[0])
                for line in (folder / 'SHA512SUMS').read_text().splitlines()
                if ('-' + version + '.tar.' in line or '-v' + version + '.tar.' in line))
            library = 'archive' if component == 'libarchive' else component
            libraries.append(dict(library=library, version=version, archive=filename,
                                  sha512=checksum, archive_sha256='a' * 64))
            overrides.append(dict(library=library, version=version, archive=filename,
                                  upstream_sha512=checksum, sha256='a' * 64))
            archives.append(dict(archive=filename, sha256='a' * 64,
                notices=[dict(archive_path='libaom-' + version + '/PATENTS', file='patent')]))
        inventory = dict(vlc_dependency_overrides=overrides, archives=archives)
        def committed_source(argv, **kwargs):
            self.assertEqual(argv[:4], ['git', '-C', str(HERE.parents[1]), 'show'])
            self.assertTrue(argv[4].startswith('delivered:'))
            return (HERE.parents[1] / argv[4].split(':', 1)[1]).read_text()
        with patch.object(subprocess, 'check_output', side_effect=committed_source):
            self.assertEqual(scope['verify_codec_sources'](HERE.parents[1], 'delivered',
                libraries, inventory)['file'], 'patent')
            libraries[-1]['version'] = '0.0.0'
            with self.assertRaises(AssertionError):
                scope['verify_codec_sources'](HERE.parents[1], 'delivered', libraries, inventory)

    def test_normal_reuse_checks_bytes_outside_the_diagnostic_guard(self):
        spec = importlib.util.spec_from_file_location('native_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reuse)
        original = '#ifndef HEADER\n#define HEADER\n#ifdef VLC_PLAYER_DIAGNOSTICS\nint test;\n#endif\n#endif\n'
        changed = original.replace('int test;', '#ifdef __APPLE__\nint observed;\n#endif')
        self.assertEqual(reuse.normal_diagnostic_header(original), reuse.normal_diagnostic_header(changed))
        self.assertNotEqual(reuse.normal_diagnostic_header(original),
            reuse.normal_diagnostic_header(changed.replace('#define HEADER', '#define OTHER')))
        with self.assertRaisesRegex(RuntimeError, 'production alternate'):
            reuse.normal_diagnostic_header(original.replace('int test;', '#else\nint production;'))
        production = 'class Output {\npublic:\nvoid render();\n};\n'
        observed = production.replace('void render();', 'void render();\n#ifdef VLC_PLAYER_DIAGNOSTICS\nint connection() const;\n#endif')
        self.assertEqual(reuse.normal_diagnostic_header(production), reuse.normal_diagnostic_header(observed))
        self.assertNotEqual(reuse.normal_diagnostic_header(production),
                            reuse.normal_diagnostic_header(observed.replace('void render();', 'void changed();')))
        with self.assertRaisesRegex(RuntimeError, 'Unclosed'):
            reuse.normal_diagnostic_header(observed.replace('#endif\n', ''))

    def test_traced_mac_launch_cannot_pass_a_target_fault_with_debugger_exit_zero(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        with patch.object(verifier.subprocess, 'run', return_value=SimpleNamespace(returncode=0)), \
                patch.object(Path, 'open', MagicMock()), patch.object(Path, 'write_text') as save, \
                patch.object(verifier, 'digest', return_value='0' * 64), patch('builtins.print'):
            fault = 'stop reason = EXC_BAD_ACCESS (code=1)\nProcess 42 exited with status = 0 (0x00000000)\n'
            with patch.object(Path, 'read_text', return_value=fault):
                with self.assertRaisesRegex(RuntimeError, 'Original traced Mac launch failed'):
                    verifier.trace_launch(['vlc'], {}, Path('case'), Path('app'))
            self.assertTrue(json.loads(save.call_args.args[0])['target_faulted'])
            normal = 'EOF reached\nProcess 42 exited with status = 0 (0x00000000)\n'
            with patch.object(Path, 'read_text', return_value=normal):
                self.assertEqual(verifier.trace_launch(['vlc'], {}, Path('case'), Path('app')), normal)
            self.assertFalse(json.loads(save.call_args.args[0])['target_faulted'])

    def test_mac_observation_streams_logs_samples_exact_pid_and_preserves_failure(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        for code in (0, 7):
            case = Path(sys.argv_scratch) / ('mac-observation-' + uuid.uuid4().hex)
            case.mkdir()
            child = MagicMock(pid=710)
            child.stdout = io.StringIO('MPV started\nMPV natural EOF reached\n')
            child.poll.return_value = None
            child.wait.return_value = code
            event = MagicMock()
            event.wait.return_value = False
            signals = SimpleNamespace(SIGINT=2, SIGTERM=15, SIG_BLOCK=0, SIG_SETMASK=1,
                SIG_IGN=None, pthread_sigmask=MagicMock(return_value=[]), signal=MagicMock())

            def sample(argv, **kwargs):
                self.assertEqual(argv[:4], ['/usr/bin/sample', '710', '1', '1'])
                Path(argv[-1]).write_text('Thread 0: observed native stack\n')
                return SimpleNamespace(returncode=0, stdout='sample complete')

            threading = SimpleNamespace(Event=lambda: event, Thread=verifier.threading.Thread)
            with patch.object(verifier, 'signal', signals), patch.object(verifier, 'threading', threading), \
                    patch.object(verifier.subprocess, 'Popen', return_value=child) as launch, \
                    patch.object(verifier.subprocess, 'run', side_effect=sample) as observe, patch('builtins.print'):
                if code:
                    with self.assertRaises(subprocess.CalledProcessError) as failure:
                        verifier.observe_launch(['vlc', '--play-and-exit'], {}, case)
                    self.assertEqual(failure.exception.returncode, code)
                else:
                    self.assertIn('MPV natural EOF reached', verifier.observe_launch(['vlc', '--play-and-exit'], {}, case))
                self.assertEqual(observe.call_count, 1)
                self.assertNotIn('timeout', launch.call_args.kwargs)
                child.wait.assert_called_once_with()
                child.kill.assert_not_called(); child.terminate.assert_not_called()
            self.assertEqual((case / 'stderr.log').read_text(), 'MPV started\nMPV natural EOF reached\n')

    def test_mac_core_observer_keeps_the_original_untraced_fault(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        case = Path(sys.argv_scratch) / ('mac-core-observation-' + uuid.uuid4().hex)
        case.mkdir()
        child = MagicMock(pid=711)
        child.stdout = io.StringIO('EOF reached\n')
        child.wait.return_value = -4
        event = MagicMock(); event.wait.return_value = True
        signals = SimpleNamespace(SIGINT=2, SIGTERM=15, SIG_BLOCK=0, SIG_SETMASK=1,
            SIG_IGN=None, pthread_sigmask=MagicMock(return_value=[]), signal=MagicMock())
        threads = SimpleNamespace(Event=lambda: event, Thread=verifier.threading.Thread)
        with patch.object(verifier, 'signal', signals), \
                patch.object(verifier, 'threading', threads), \
                patch.object(verifier.subprocess, 'Popen', return_value=child) as launch, \
                patch.object(verifier, 'core_observation', return_value={'pattern':'/cores/core.%P','original_settings':{}}) as prepare, \
                patch.object(verifier, 'configure_core_observation') as configure, \
                patch.object(verifier, 'capture_native_core') as capture, patch('builtins.print'):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                verifier.observe_launch(['vlc', '--play-and-exit'],
                    {'GH_TOKEN':'test-secret', 'LANG':'en_US.UTF-8'}, case, capture_core=True)
            self.assertEqual(failure.exception.returncode, -4)
            prepare.assert_called_once_with(case)
            capture.assert_called_once_with(711, ['vlc', '--play-and-exit'], case,
                                            {'pattern':'/cores/core.%P','original_settings':{}})
            self.assertEqual(configure.call_args_list[-1].kwargs, {'restore':True})
            self.assertEqual(launch.call_args.args[0], ['vlc', '--play-and-exit'])
            self.assertEqual(launch.call_args.kwargs['env'], {'LANG':'en_US.UTF-8'})
            child.wait.assert_called_once_with()

    def test_mac_core_setup_and_restoration_use_exact_readback(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        observed = {'pattern':'/owned/job/core.%P', 'modified':[],
                    'original_settings':{'kern.corefile':'/cores/core.%P', 'kern.coredump':'0'}}
        with patch.object(verifier, 'run') as change, \
                patch.object(verifier.subprocess, 'check_output',
                    side_effect=['/owned/job/core.%P\n','1\n','0\n','/cores/core.%P\n']) as read:
            verifier.configure_core_observation(observed)
            verifier.configure_core_observation(observed, restore=True)
        self.assertEqual([c.args[-1] for c in change.call_args_list], [
            'kern.corefile=/owned/job/core.%P','kern.coredump=1','kern.coredump=0','kern.corefile=/cores/core.%P'])
        self.assertEqual(read.call_count, 4)
        with patch.object(verifier, 'run'), \
                patch.object(verifier.subprocess, 'check_output', return_value='different\n'):
            with self.assertRaisesRegex(RuntimeError, 'readback differs'):
                verifier.configure_core_observation(observed, restore=True)

    def test_mac_normal_fault_capture_preserves_file_backed_launch_and_failure(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        case = Path(sys.argv_scratch) / ('mac-original-launch-' + uuid.uuid4().hex)
        case.mkdir()
        child = MagicMock(pid=712)
        child.__enter__.return_value = child
        child.wait.return_value = -4
        observation = {'original_settings':{}, 'child_soft_limit':4096, 'hard_limit':4096}
        with patch.object(verifier, 'core_observation', return_value=observation), \
                patch.object(verifier, 'configure_core_observation') as configure, \
                patch.object(verifier, 'capture_native_core') as capture, \
                patch.object(verifier.subprocess, 'Popen', return_value=child) as launch, patch('builtins.print'):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                verifier.normal_launch(['vlc','--play-and-exit'],
                    {'GH_TOKEN':'test-secret','LANG':'en_US.UTF-8'}, case, capture_core=True)
        self.assertEqual(failure.exception.returncode, -4)
        self.assertEqual(launch.call_count, 1)
        options = launch.call_args.kwargs
        self.assertEqual(options['env'], {'LANG':'en_US.UTF-8'})
        self.assertEqual(Path(options['stdout'].name), case / 'stdout.log')
        self.assertEqual(Path(options['stderr'].name), case / 'stderr.log')
        self.assertTrue({'timeout','start_new_session','cwd'}.isdisjoint(options))
        capture.assert_called_once_with(712, ['vlc','--play-and-exit'], case, observation)
        self.assertEqual(configure.call_args_list[-1].kwargs, {'restore':True})
        self.assertTrue(json.loads((case / 'core-settings-restored.json').read_text())['restored'])

    def test_normal_mac_formats_require_each_engines_own_eof(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        for wrong_mpv_marker in (False, True):
            root = Path(sys.argv_scratch) / ('mac-normal-' + uuid.uuid4().hex)
            work = root / 'work'
            packages = work / 'packages' / ('a' * 40)
            packages.mkdir(parents=True)
            (work / 'package-output.json').write_text(json.dumps({
                'source_commit': 'a' * 40, 'directory': str(packages.resolve())}))
            for suffix in ('.zip', '.dmg'):
                (packages / ('Modern-VLC-Fork-1.1.12-macos-arm64' + suffix)).write_bytes(b'normal asset')
            scratch = root / 'acceptance'
            launches = []

            def run(*argv, **kwargs):
                if argv[0] == 'hdiutil' and argv[1] == 'attach':
                    return SimpleNamespace(stdout=verifier.plistlib.dumps({'system-entities': [{
                        'mount-point': str(scratch / 'dmg-mounted'), 'dev-entry': '/dev/owned-test'}]}))
                if Path(argv[0]).name == 'vlc':
                    engine = next(value.split('=', 1)[1] for value in argv
                                  if str(value).startswith('--qt-playback-engine='))
                    launches.append(engine)
                    marker = ('MPV natural EOF reached' if engine == 'mpv' and not wrong_mpv_marker
                              else 'EOF reached')
                    kwargs['stderr'].write((marker + '\n').encode())
                return SimpleNamespace(stdout=b'')

            with patch.object(verifier.platform, 'system', return_value='Darwin'), \
                    patch.object(verifier, 'run', side_effect=run), \
                    patch.object(verifier, 'app_identity', return_value={'vlc': 'identical normal bytes'}), \
                    patch.object(sys, 'argv', ['verify-macos-packages.py', '--work', str(work), '--scratch', str(scratch)]):
                if wrong_mpv_marker:
                    with self.assertRaisesRegex(RuntimeError, 'natural media EOF: mpv'):
                        verifier.main()
                    self.assertEqual(launches, ['vlc', 'mpv'])
                else:
                    verifier.main()
                    self.assertEqual(launches, ['vlc', 'mpv', 'vlc', 'mpv'])
                    receipt = json.loads((scratch / 'verification.json').read_text())
                    self.assertEqual([(row['format'], row['engine']) for row in receipt],
                                     [('.zip', 'vlc'), ('.zip', 'mpv'), ('.dmg', 'vlc'), ('.dmg', 'mpv')])
                    self.assertTrue(all(row['qualification'] == 'normal untraced package playback' for row in receipt))

    def test_mac_shutdown_census_stops_at_first_fault_without_replay(self):
        spec = importlib.util.spec_from_file_location('mac_packages', HERE / 'verify-macos-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        root = Path(sys.argv_scratch) / ('mac-census-' + uuid.uuid4().hex)
        work = root / 'work'; packages = work / 'packages' / ('a' * 40)
        packages.mkdir(parents=True)
        (work / 'package-output.json').write_text(json.dumps({
            'source_commit':'a' * 40,'directory':str(packages.resolve())}))
        for suffix in ('.zip','.dmg'):
            (packages / ('normal' + suffix)).write_bytes(b'normal asset')
        homes = []
        def observed(argv, env, case, **kwargs):
            homes.append(env['HOME'])
            (case / 'stderr.log').write_text('EOF reached\n')
            if len(homes) == 2:
                raise subprocess.CalledProcessError(-4, list(map(str, argv)))
            return 'EOF reached\n'
        scratch = root / 'acceptance'
        with patch.object(verifier.platform, 'system', return_value='Darwin'), \
                patch.object(verifier, 'run'), patch.object(verifier, 'observe_launch', side_effect=observed), \
                patch.object(verifier, 'diagnose_crash') as replay, \
                patch.object(verifier, 'app_identity', return_value={'vlc':'original bytes'}), \
                patch.object(sys, 'argv', ['verify-macos-packages.py','--work',str(work),'--scratch',str(scratch),
                    '--observe-launch','vlc','--observe-count','12','--capture-core']), patch('builtins.print'):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                verifier.main()
            self.assertEqual(failure.exception.returncode, -4)
            replay.assert_not_called()
        self.assertEqual(len(set(homes)), 2)
        self.assertEqual(len(json.loads((scratch / 'verification.json').read_text())), 1)
        self.assertEqual(json.loads((scratch / 'zip-runtime/vlc-2/failure.json').read_text())['normal_returncode'], -4)

    def test_native_windows_upstream_pipeline_does_not_touch_absent_copy_mounts(self):
        spec = importlib.util.spec_from_file_location('windows_pipeline',
            HERE.parent / 'windows-player/compilation-pipeline.py')
        pipeline = importlib.util.module_from_spec(spec)
        # Only the command-selection contract runs here; resource accounting
        # belongs to the real Linux supervisor and has no Windows module.
        with patch.dict(sys.modules, {'resource': SimpleNamespace()}):
            spec.loader.exec_module(pipeline)
        steps = [(name, ['command', name]) for name in ('upstream-medialibrary',
            'runtime', 'release-compiler-cache', 'upstream-codec-cache',
            'upstream-codecs', 'upstream-codec-cache-release', 'configure-player', 'player')]
        with patch.dict(os.environ, {'VLC_PLAYER_COMPILE_CACHE': '1'}):
            self.assertEqual(pipeline.select_compiler_cache_steps(steps), steps)
        with patch.dict(os.environ, {'VLC_PLAYER_COMPILE_CACHE': '0',
                'VLC_PLAYER_COMPILE_CACHE_REASON': 'Verified native ext4 cohort'}):
            self.assertEqual([name for name, _ in pipeline.select_compiler_cache_steps(steps)],
                ['upstream-medialibrary', 'runtime', 'upstream-codecs', 'configure-player', 'player'])
            os.environ['VLC_PLAYER_COMPILE_CACHE_REASON'] = ''
            with self.assertRaisesRegex(RuntimeError, 'explicit reason'):
                pipeline.select_compiler_cache_steps(steps)

    def test_native_windows_full_pipeline_runs_after_copy_cache_steps_are_removed(self):
        spec = importlib.util.spec_from_file_location('windows_pipeline',
            HERE.parent / 'windows-player/compilation-pipeline.py')
        pipeline = importlib.util.module_from_spec(spec)
        accounting = SimpleNamespace(RUSAGE_CHILDREN=0,
            getrusage=lambda _: SimpleNamespace(ru_utime=0, ru_stime=0))
        with patch.dict(sys.modules, {'resource': accounting}):
            spec.loader.exec_module(pipeline)
        def process(*args, **kwargs):
            child = MagicMock()
            child.stdout = io.StringIO('')
            child.wait.return_value = 0
            return child
        arguments = ['pipeline', '--source', str(HERE.parents[1]),
            '--state', '/owned/state.json', '--runtime', '/owned/runtime',
            '--dependency-notices', '/owned/new-notices',
            '--release-symbols', '/owned/symbols', '--mode', 'normal-mpv-full',
            '--from-step', 'upstream-medialibrary']
        with patch.dict(os.environ, {'VLC_PLAYER_COMPILE_CACHE': '0',
                'VLC_PLAYER_COMPILE_CACHE_REASON': 'Verified native ext4 cohort'}), \
                patch.object(sys, 'argv', arguments), \
                patch.object(Path, 'read_text', autospec=True, side_effect=lambda path, *a, **k:
                    'MEDIALIBRARY_VERSION := 0.15.0\n' if path.name == 'rules.mak'
                    else '0::/llm-coordinator/owned\n'), \
                patch.object(Path, 'exists', return_value=False), \
                patch.object(Path, 'is_file', return_value=True), \
                patch.object(Path, 'read_bytes', return_value=b'bound recipe'), \
                patch.object(Path, 'mkdir'), patch.object(Path, 'replace'), \
                patch.object(Path, 'write_text') as save, \
                patch.object(Path, 'open', MagicMock()), \
                patch.object(pipeline.subprocess, 'check_output', return_value='a' * 40), \
                patch.object(pipeline.subprocess, 'Popen', side_effect=process) as launch, \
                patch.object(pipeline.subprocess, 'call') as prepare_cache, \
                patch('builtins.print'):
            self.assertEqual(pipeline.main(), 0)
        prepare_cache.assert_not_called()
        commands = [call.args[0] for call in launch.call_args_list]
        self.assertFalse(any('cache-toolchain.py' in str(command) for command in commands))
        self.assertIn('build-upstream-codecs.py', str(commands))
        self.assertIn('build-player.sh', str(commands))
        for command in commands:
            if any(name in str(command) for name in
                    ('prepare-upstream-runtime.py', 'prepare-upstream-codec-notices.py')):
                self.assertEqual(command[command.index('--notices') + 1], str(Path('/owned/new-notices')))
        attempt = json.loads(save.call_args.args[0])
        self.assertEqual(attempt['dependency_notices'], str(Path('/owned/new-notices')))
        self.assertEqual(attempt['runtime'], str(Path('/owned/runtime')))
        self.assertEqual(json.loads(save.call_args.args[0])['status'], 'complete')

    def test_linux_raw_dependency_discovery_uses_only_its_owned_prefix(self):
        prefix = Path('owned-prefix/lib').resolve()
        placebo = '/owned-prefix/lib/libplacebo.so.387'

        def ldd(args, **kwargs):
            if args == ['readelf', '--dynamic', 'libmpv.so.2']:
                return '0x1 (NEEDED) Shared library: [libplacebo.so.387]\n'
            self.assertEqual(args, ['ldd', 'libmpv.so.2'])
            if kwargs.get('env', {}).get('LD_LIBRARY_PATH') == str(prefix):
                return 'libplacebo.so.387 => ' + placebo + ' (0x1234)\n'
            return 'libplacebo.so.387 => not found\n'

        with patch.object(package, 'MAC', False), \
                patch.dict(os.environ, {'LD_LIBRARY_PATH': 'unrelated-sdk'}), \
                patch.object(package.subprocess, 'check_output', side_effect=ldd):
            self.assertEqual(package.dependencies('libmpv.so.2', search_paths=[prefix]), [placebo])
            # A later portable audit must not borrow the build prefix and hide
            # a missing shipped library. Missing dependencies remain failures.
            with self.assertRaisesRegex(RuntimeError, 'libplacebo.so.387 => not found'):
                package.dependencies('libmpv.so.2')
            self.assertEqual(os.environ['LD_LIBRARY_PATH'], 'unrelated-sdk')

    def test_linux_audit_keeps_direct_app_edges_and_os_driver_children_distinct(self):
        def lookup(argv, **kwargs):
            if argv[0] == 'readelf':
                return '0x1 (NEEDED) Shared library: [libGL.so.1]\n'
            return ('libGL.so.1 => /lib/libGL.so.1 (0x1)\n'
                    'libexpat.so.1 => /lib/libexpat.so.1 (0x2)\n')
        with patch.object(package, 'MAC', False), \
                patch.object(package.subprocess, 'check_output', side_effect=lookup):
            self.assertEqual(package.dependencies('app.so'), ['/lib/libGL.so.1'])
        # The same library is still a required application edge when its own
        # ELF declares it; the final ownership audit must then inspect it.
        with patch.object(package, 'MAC', False), patch.object(package, 'output', side_effect=[
                '0x1 (NEEDED) Shared library: [libexpat.so.1]',
                'libexpat.so.1 => /lib/libexpat.so.1 (0x2)']):
            self.assertEqual(package.dependencies('fontconfig.so'), ['/lib/libexpat.so.1'])

    def test_linux_declared_interpreter_resolves_without_soname_arrow(self):
        with patch.object(package, 'MAC', False), patch.object(package, 'output', side_effect=[
                '0x1 (NEEDED) Shared library: [ld-linux-x86-64.so.2]',
                ' /lib64/ld-linux-x86-64.so.2 (0x1234)']):
            self.assertEqual(package.dependencies('libvlccore.so'),
                             ['/lib64/ld-linux-x86-64.so.2'])
        with patch.object(package, 'MAC', False), patch.object(package, 'output', side_effect=[
                '0x1 (NEEDED) Shared library: [missing.so]',
                ' /lib64/ld-linux-x86-64.so.2 (0x1234)']):
            with self.assertRaisesRegex(RuntimeError, 'omitted declared entries'):
                package.dependencies('libvlccore.so')

    def test_native_picture_rejects_decoded_video_outside_its_cocoa_parent(self):
        spec = importlib.util.spec_from_file_location('native_verify', HERE / 'verify-native-player.py')
        verify = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verify)
        display = {'class': 'VLCSampleBufferDisplayView',
                   'frame': 'NSRect: {{0, 461}, {600, 337}}'}
        result = {'core': {'engine': 'vlc'}, 'cocoa_graphics': {
            'bounds': 'NSRect: {{0, 0}, {600, 420}}', 'children': [display]}}
        with self.assertRaises(AssertionError):
            verify.inspect_cocoa_video_placement(result)
        display['frame'] = 'NSRect: {{0, 41}, {600, 337}}'
        verify.inspect_cocoa_video_placement(result)
        result['cocoa_graphics']['bounds'] = 'NSRect: {{0, 0}, {348, 196}}'
        display['frame'] = 'NSRect: {{0, 196}, {348, 196}}'
        with self.assertRaises(AssertionError):
            verify.inspect_cocoa_video_placement(result)
        display['frame'] = 'NSRect: {{0, 0}, {348, 196}}'
        verify.inspect_cocoa_video_placement(result)

    def test_hosted_cache_retirement_requires_complete_replacement_and_preserves_inputs(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        root = Path(sys.argv_scratch) / ('cache-retention-' + uuid.uuid4().hex)
        work = root / '.desktop-build'
        generation, previous, unrelated = 'b' * 40, 'a' * 40, 'c' * 40
        current = work / 'packages' / generation
        current.mkdir(parents=True)
        asset = current / 'normal.zip'; asset.write_bytes(b'new normal package')
        status = {'source_commit': generation,
                  'assets': [{'name': asset.name, 'sha256': build.sha(asset)}]}
        (current / 'PACKAGE-STATUS.json').write_text(json.dumps(status))
        (work / 'package-output.json').write_text(json.dumps({
            'source_commit': generation, 'directory': str(current)}))
        inputs = root / 'tools/desktop-player/native-inputs.json'
        inputs.parent.mkdir(parents=True)
        inputs.write_text(json.dumps({'macos_contrib_commit': 'd' * 40}))
        original = work / 'corresponding-contrib' / ('d' * 40)
        retired = [work / 'packages' / previous, work / 'plugin-deployment' / previous,
                   original / 'source', original / 'selection']
        retained = [work / 'packages' / unrelated, work / 'plugin-deployment' / generation,
                    work / 'deps', work / 'vlc-build', original / 'tarballs']
        for path in retired + retained:
            path.mkdir(parents=True)
            (path / 'retained.bin').write_bytes(b'owned fixture')
        with patch.object(build, 'ROOT', root), patch.object(build.platform, 'system', return_value='Darwin'), \
                patch.dict(os.environ, {'GITHUB_ACTIONS': 'true', 'GITHUB_WORKSPACE': str(root)}), \
                patch.object(build.subprocess, 'run', side_effect=lambda args, **kwargs:
                             SimpleNamespace(returncode=1 if args[-2] == unrelated else 0)), \
                patch.object(build.shutil, 'rmtree') as remove:
            asset.write_bytes(b'changed')
            with self.assertRaisesRegex(RuntimeError, 'Replacement package changed'):
                build.retire_prior_package_generations(work)
            remove.assert_not_called()
            asset.write_bytes(b'new normal package')
            build.retire_prior_package_generations(work)
        self.assertEqual({call.args[0] for call in remove.call_args_list}, set(retired))
        receipt = json.loads((work / 'generation-retention.json').read_text())
        self.assertEqual(receipt['state'], 'complete')
        self.assertEqual(len(receipt['retired']), len(retired))
        self.assertTrue(all((path / 'retained.bin').is_file() for path in retained))

    def test_native_handover_reveals_clipped_control_by_real_scroll_and_rejects_no_progress(self):
        spec = importlib.util.spec_from_file_location('native_verify', HERE / 'verify-native-player.py')
        verify = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verify)
        client = MagicMock()
        client.target.side_effect = lambda state, identifier=None, name=None: 1 if identifier else 2
        scroll = {'value': 0, 'advance': True}

        def snapshot():
            return {'tree': [dict(node=1, id='mediaSettingsBody', y=83, height=281,
                                  contentY=scroll['value']),
                             dict(node=2, id='', name='VLC', y=465-scroll['value'], height=24)]}

        def wheel(operation, **fields):
            self.assertEqual((operation, fields),
                             ('scroll', {'target': 'mediaSettingsBody', 'delta': -120}))
            if scroll['advance']:
                scroll['value'] = min(205, scroll['value'] + 100)

        client.snapshot.side_effect = snapshot
        client.action.side_effect = wheel
        client.await_property.side_effect = lambda *args: snapshot()
        verify.reveal_setting(client, 'VLC')
        self.assertEqual(client.action.call_count, 2)
        client.await_property.assert_called_with('mediaSettingsBody', 'moving', False)
        client.action.reset_mock()
        verify.reveal_setting(client, 'VLC')
        client.action.assert_not_called()
        scroll.update(value=0, advance=False)
        with self.assertRaisesRegex(RuntimeError, 'wheel did not advance'):
            verify.reveal_setting(client, 'VLC')

    def test_source_staging_reuses_verified_downloads_and_rejects_modified_cache(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('source-cache-' + uuid.uuid4().hex)
        root.mkdir()
        original = root / 'original.tar.xz'
        original.write_bytes(b'exact original archive')
        record = {'id': 'original', 'url': 'https://example.org/source.tar.xz',
                  'sha256': sources.sha(original)}
        with patch.object(sources.urllib.request, 'urlretrieve',
                          side_effect=lambda url, target: shutil.copy2(original, target)) as retrieve:
            first = sources.stage_source(dict(record), root / 'generation-one', root / 'cache')
            second = sources.stage_source(dict(record), root / 'generation-two', root / 'cache')
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(retrieve.call_count, 1)
            cached = next((root / 'cache').glob('*.tar.xz'))
            cached.write_bytes(b'changed cache')
            with self.assertRaisesRegex(RuntimeError, 'Retained source checksum differs'):
                sources.stage_source(dict(record), root / 'generation-three', root / 'cache')
            self.assertEqual(retrieve.call_count, 1)

    def test_contrib_vendor_fetch_does_not_inherit_application_cargo_workspace(self):
        cargo = shutil.which('cargo')
        if not cargo:
            self.skipTest('Real Cargo metadata probe requires the installed Cargo executable')
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('cargo-isolation-' + uuid.uuid4().hex)
        application = root / 'application'
        work = application / '.desktop-build'
        work.mkdir(parents=True)
        (application / 'Cargo.toml').write_text('[workspace]\nmembers=[]\n')
        inputs = application / 'tools/desktop-player/native-inputs.json'
        inputs.parent.mkdir(parents=True)
        inputs.write_text(json.dumps({'macos_contrib_commit': 'a' * 40}))
        package_text = '[package]\nname="fetch-probe"\nversion="0.1.0"\nedition="2021"\n'

        def metadata(folder):
            folder.mkdir(parents=True)
            manifest = folder / 'Cargo.toml'
            manifest.write_text(package_text)
            (folder / 'src').mkdir()
            (folder / 'src/lib.rs').write_text('')
            return subprocess.run([cargo, 'metadata', '--offline', '--no-deps', '--format-version=1',
                                   '--manifest-path', str(manifest)], capture_output=True, text=True)

        failed = metadata(work / 'vendor-rav1e-build')
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("believes it's in a workspace", failed.stderr)
        observed = []

        def run(*args, **kwargs):
            if args[0] == 'git':
                archive = Path(next(value.split('=', 1)[1] for value in args if str(value).startswith('--output=')))
                with tarfile.open(archive, 'w:gz') as bundle:
                    item = tarfile.TarInfo('contrib/bootstrap'); item.size = 0
                    bundle.addfile(item, io.BytesIO())
            elif args[0] == 'sh':
                (kwargs['cwd'] / 'Makefile').write_text('')
            elif args[-1] == 'list':
                kwargs['stdout'].write('rav1e\n')
            elif args[-1] == 'fetch':
                observed.append(kwargs['cwd'])
                passed = metadata(kwargs['cwd'] / 'vendor-rav1e-build')
                self.assertEqual(passed.returncode, 0, passed.stderr)
                cached = Path(next(value.split('=', 1)[1] for value in args if str(value).startswith('TARBALLS=')))
                (cached / 'fetched-source.tar.xz').write_bytes(b'original source')

        destination = root / 'assembly'; destination.mkdir()
        with patch.object(sources, 'ROOT', application), patch.object(sources, 'run', side_effect=run), \
                patch.dict(os.environ, {'RUNNER_TEMP': str(root / 'runner-temp')}):
            result = sources.collect_contrib(work, destination)
        self.assertEqual(len(observed), 1)
        self.assertFalse(observed[0].is_relative_to(application))
        self.assertTrue((destination / 'contrib/fetched-source.tar.xz').is_file())
        self.assertEqual(result['upstream_commit'], 'a' * 40)

    def test_framework_source_coalesces_meta_formula_aliases_but_rejects_distinct_sources(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        framework = Path('QtVirtualKeyboardQml.framework')
        installed = [{'keg': '/opt/homebrew/Cellar/qt/6.12.0'},
                     {'keg': '/opt/homebrew/Cellar/qtvirtualkeyboard/6.12.0_1'}]
        candidates = [Path(row['keg']) / 'lib' / framework / 'Versions/A' / framework.stem
                      for row in installed]
        aliases = dict.fromkeys(candidates, candidates[1])
        with patch.object(Path, 'is_file', lambda path: path in aliases), \
                patch.object(Path, 'resolve', lambda path, strict=False: aliases[path]):
            self.assertEqual(sources.framework_source(framework, installed), candidates[1])
            aliases[candidates[0]] = candidates[0]
            with self.assertRaisesRegex(RuntimeError, 'no unique installed source'):
                sources.framework_source(framework, installed)
            aliases.clear()
            with self.assertRaisesRegex(RuntimeError, 'no unique installed source'):
                sources.framework_source(framework, installed)

    def test_installed_source_graph_uses_original_resources_and_rejects_unpinned_git(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        def row(identifier, url, digest):
            return {'SPDXID': identifier, 'downloadLocation': url,
                    'checksums': [{'algorithm': 'SHA256', 'checksumValue': digest}]}
        sbom = {'packages': [row('SPDXRef-Archive-example-src', 'https://example.org/source.tar.xz', 'a' * 64),
            row('SPDXRef-Patch-example-0', 'https://example.org/fix.patch', 'b' * 64),
            row('SPDXRef-Package-SPDXRef-dependency', 'https://example.org/bottle.tar.gz', 'c' * 64)]}
        result = sources.brew_sources(sbom, 'example', '')
        self.assertEqual([item['sha256'] for item in result], ['a' * 64, 'b' * 64])
        encoded = {'packages': [row('SPDXRef-Archive-example.40.2-src',
            'https://example.org/source.tar.xz', 'e' * 64)]}
        self.assertEqual(sources.brew_sources(encoded, 'example@2', '')[0]['sha256'], 'e' * 64)
        git = {'packages': [row('SPDXRef-Archive-x264-src', 'https://example.org/x264.git', '')]}
        with self.assertRaisesRegex(RuntimeError, 'exact installed Git revision'):
            sources.brew_sources(git, 'x264', 'url "https://example.org/x264.git"')
        result = sources.brew_sources(git, 'x264',
            'url "https://example.org/x264.git", revision: "' + 'd' * 40 + '"')
        self.assertEqual(result[0]['git_revision'], 'd' * 40)
        self.assertNotIn('sha256', result[0])

    def test_legacy_brew_sources_bind_original_recipe_version_and_patches(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        target = Path('/retained/libb2/0.98.1')
        keg = Path('/usr/local/Cellar/libb2/0.98.1')
        metadata = {'formula': 'libb2', 'version': '0.98.1', 'packages': [
            {'SPDXID': 'SPDXRef-Archive-libb2-src', 'downloadLocation': 'https://example.org/source.tar.gz',
             'checksums': [{'algorithm': 'SHA256', 'checksumValue': 'a' * 64}]},
            {'SPDXID': 'SPDXRef-Patch-libb2-0', 'downloadLocation': 'https://example.org/fix.patch',
             'checksums': [{'algorithm': 'SHA256', 'checksumValue': 'b' * 64}]}]}
        def read(path, *args, **kwargs):
            if path.name == 'INSTALL_RECEIPT.json':
                return json.dumps({'source': {'spec': 'stable'}})
            return 'Original hash-bound installed Ruby recipe'
        with patch.object(Path, 'is_file', return_value=False), patch.object(Path, 'read_text', read), \
                patch.object(sources, 'sha', return_value='original-recipe-digest'), \
                patch.object(Path, 'write_text') as write, patch.object(sources, 'output', return_value=json.dumps(metadata)) as query:
            self.assertEqual([row['sha256'] for row in sources.installed_brew_sources(target, 'libb2', '0.98.1', keg)],
                             ['a' * 64, 'b' * 64])
            self.assertEqual(query.call_args.args, ('brew', 'ruby', HERE / 'read-installed-brew-sources.rb',
                                                   keg / '.brew/libb2.rb', '0.98.1'))
            write.assert_called_once()
            metadata['version'] = 'newer'
            query.return_value = json.dumps(metadata)
            with self.assertRaisesRegex(RuntimeError, 'identity differs'):
                sources.installed_brew_sources(target, 'libb2', '0.98.1', keg)
        with patch.object(Path, 'is_file', return_value=False), patch.object(Path, 'read_text', read), \
                patch.object(sources, 'sha', side_effect=['modified', 'original']), patch.object(sources, 'output') as query:
            with self.assertRaisesRegex(RuntimeError, 'Original installed recipe changed'):
                sources.installed_brew_sources(target, 'libb2', '0.98.1', keg)
            query.assert_not_called()
        with patch.object(Path, 'is_file', return_value=True), \
                patch.object(Path, 'read_text', return_value='{}'), patch.object(sources, 'output') as query:
            with self.assertRaises(KeyError):
                sources.installed_brew_sources(target, 'libb2', '0.98.1', keg)
            query.assert_not_called()  # A broken present SBOM must never be ignored.

    def test_dpkg_owner_resolves_only_actual_merged_usr_aliases(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        canonical = Path('/usr/lib/x86_64-linux-gnu/liblzo2.so.2.0.0')
        registered = Path('/lib/x86_64-linux-gnu/liblzo2.so.2.0.0')
        def resolve(path, strict=False):
            return Path('/usr/lib') if path == Path('/lib') else canonical if path == registered else path
        def query(argv, **kwargs):
            if argv[-1] == str(registered):
                return SimpleNamespace(returncode=0, stdout='liblzo2-2:amd64: ' + str(registered) + '\n', stderr='')
            return SimpleNamespace(returncode=1, stdout='', stderr='dpkg-query: no path found matching pattern ' + argv[-1])
        with patch.object(Path, 'resolve', resolve), \
                patch.object(Path, 'is_symlink', lambda path: path == Path('/lib')), \
                patch.object(sources.subprocess, 'run', side_effect=query) as run:
            binding = sources.dpkg_owner(canonical)
            self.assertEqual(binding['package'], 'liblzo2-2:amd64')
            self.assertEqual(binding['registered_paths'], [str(registered)])
            self.assertEqual({call.args[0][-1] for call in run.call_args_list}, {str(canonical), str(registered)})
        with patch.object(Path, 'resolve', resolve), \
                patch.object(Path, 'is_symlink', lambda path: path == Path('/lib')), \
                patch.object(sources.subprocess, 'run', return_value=SimpleNamespace(returncode=0,
                    stdout='liblzo2-2:amd64: ' + str(canonical) + '\n', stderr='')) as canonical_query:
            self.assertEqual(sources.dpkg_owner(registered)['registered_paths'], [str(canonical)])
            canonical_query.assert_called_once()
            self.assertEqual(canonical_query.call_args.args[0][-1], str(canonical))
            # Do not inspect the historical alias after the physical file is
            # bound, and never accept a multiple-owner row as a package name.
            canonical_query.return_value.stdout = 'liba:amd64, libb:amd64: ' + str(canonical) + '\n'
            with self.assertRaisesRegex(RuntimeError, 'Ambiguous installed dpkg owner'):
                sources.dpkg_owner(registered)
        with patch.object(Path, 'resolve', resolve), patch.object(Path, 'is_symlink', return_value=False), \
                patch.object(sources.subprocess, 'run', side_effect=query):
            with self.assertRaisesRegex(RuntimeError, 'No unique installed dpkg owner'):
                sources.dpkg_owner(canonical)
        with patch.object(Path, 'resolve', resolve), patch.object(Path, 'is_symlink', return_value=False), \
                patch.object(sources.subprocess, 'run', return_value=SimpleNamespace(returncode=2, stdout='', stderr='database inaccessible')):
            with self.assertRaisesRegex(RuntimeError, 'query failed: database inaccessible'):
                sources.dpkg_owner(canonical)

    def test_source_notice_extraction_is_safe_and_resumable(self):
        spec = importlib.util.spec_from_file_location('native_sources', HERE / 'collect-native-sources.py')
        sources = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sources)
        root = Path(sys.argv_scratch) / ('notices-' + uuid.uuid4().hex)
        root.mkdir()
        archive = root / 'source.tar.gz'
        with tarfile.open(archive, 'w:gz') as bundle:
            for name, data in [('project/COPYING', b'license'), ('project/PATENTS', b'patent grant'),
                               ('project/src/code.c', b'not a notice')]:
                item = tarfile.TarInfo(name); item.size = len(data)
                bundle.addfile(item, io.BytesIO(data))
        target = root / 'notices'
        first = sources.retain_archive_notices(archive, target)
        self.assertEqual(first, sources.retain_archive_notices(archive, target))
        self.assertEqual([row['file'] for row in first], ['project/COPYING', 'project/PATENTS'])
        (target / 'project/COPYING').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'Retained notice changed'):
            sources.retain_archive_notices(archive, target)
        with tarfile.open(root / 'unsafe.tar', 'w') as bundle:
            item = tarfile.TarInfo('../COPYING'); item.size = 1
            bundle.addfile(item, io.BytesIO(b'x'))
        with self.assertRaisesRegex(RuntimeError, 'Unsafe archive notice path'):
            sources.retain_archive_notices(root / 'unsafe.tar', root / 'unsafe')

    def test_cancelled_command_waits_for_native_descendants_and_closes_kqueue(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        # kqueue exposes close(), not a context-manager protocol. Its exit
        # event must be consumed before the build may return to cache retention.
        queue = SimpleNamespace(control=MagicMock(side_effect=[[], [SimpleNamespace(ident=22)]]),
                                close=MagicMock())
        process = SimpleNamespace(pid=11, wait=MagicMock())
        with patch.object(build.os, 'killpg', create=True) as kill, \
                patch.object(build.signal, 'SIGKILL', 9, create=True), \
                patch.object(build, 'output', return_value='22 11 R\n'), \
                patch.object(build.platform, 'system', return_value='Darwin'), \
                patch.object(build.select, 'kqueue', return_value=queue, create=True), \
                patch.object(build.select, 'kevent', create=True), \
                patch.multiple(build.select, KQ_FILTER_PROC=-5, KQ_EV_ADD=1,
                               KQ_EV_ONESHOT=16, KQ_NOTE_EXIT=0x80000000, create=True), \
                patch('builtins.print'):
            build.stop_command(process)
        kill.assert_called_once_with(11, 9)
        process.wait.assert_called_once()
        self.assertEqual(queue.control.call_count, 2)
        queue.close.assert_called_once()

    def test_linux_installable_payload_has_real_desktop_entry_points(self):
        root = Path(sys.argv_scratch) / ('linux-system-' + uuid.uuid4().hex)
        app = root / 'portable'
        app.mkdir(parents=True)
        (app / 'modern-vlc').write_text('#!/bin/sh\n')
        desktop = '[Desktop Entry]\nExec=modern-vlc %U\nIcon=modern-vlc\n'
        (app / 'modern-vlc.desktop').write_text(desktop)
        (app / 'modern-vlc.png').write_bytes(b'icon fixture')
        target = root / 'system'
        package.stage_linux_system_payload(app, target)
        self.assertEqual((target / 'usr/bin/modern-vlc').read_text(),
                         '#!/bin/sh\nexec /opt/modern-vlc/modern-vlc "$@"\n')
        if os.name == 'posix':
            self.assertTrue((target / 'usr/bin/modern-vlc').stat().st_mode & stat.S_IEXEC)
        self.assertEqual((target / 'usr/share/applications/modern-vlc.desktop').read_text(), desktop)
        self.assertEqual((target / 'usr/share/icons/hicolor/256x256/apps/modern-vlc.png').read_bytes(),
                         (app / 'modern-vlc.png').read_bytes())
        self.assertEqual((target / 'opt/modern-vlc/modern-vlc').read_bytes(),
                         (app / 'modern-vlc').read_bytes())

    def test_linux_installer_preserves_internal_library_links(self):
        root = Path(sys.argv_scratch) / ('linux-links-' + uuid.uuid4().hex)
        app = root / 'portable'
        (app / 'lib').mkdir(parents=True)
        for name in ('modern-vlc', 'modern-vlc.desktop', 'modern-vlc.png'):
            (app / name).write_bytes(b'entry point fixture')
        (app / 'lib/libvlc.so.12').write_bytes(b'library fixture')
        try:
            (app / 'lib/libvlc.so').symlink_to('libvlc.so.12')
        except OSError as error:
            if os.name == 'nt' and error.winerror == 1314:
                self.skipTest('Windows does not grant this process symbolic-link creation')
            raise
        target = root / 'system'
        package.stage_linux_system_payload(app, target)
        installed = target / 'opt/modern-vlc/lib/libvlc.so'
        self.assertTrue(installed.is_symlink())
        self.assertEqual(os.readlink(installed), 'libvlc.so.12')
        self.assertEqual(installed.read_bytes(), b'library fixture')

    def test_aom_release_policy_accepts_upstream_flags_and_rejects_overrides(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        cache = ('CMAKE_BUILD_TYPE:STRING=Release\n'
            'CMAKE_C_FLAGS:STRING=-O3 -g0 -DNDEBUG -I/sdk/include\n'
            'CMAKE_CXX_FLAGS:STRING=-O3 -g0 -DNDEBUG -stdlib=libc++\n'
            'CMAKE_C_FLAGS_RELEASE:STRING=-O3 -g0 -DNDEBUG -std=c11 -Wall\n'
            'CMAKE_CXX_FLAGS_RELEASE:STRING=-O3 -g0 -DNDEBUG -Wall -Wextra\n')
        with patch('builtins.print'):
            self.assertEqual(build.verify_aom_release_flags(cache)['CMAKE_BUILD_TYPE'], 'Release')
            for original, changed in [('=Release', '=RelWithDebInfo'),
                    ('-std=c11 -Wall', '-std=c11 -Wall -O0'),
                    ('-std=c11 -Wall', '-std=c11 -Wall -g'),
                    ('-Wall -Wextra', '-Wall -Wextra -g2'),
                    ('-Wall -Wextra', '-Wall -Wextra -UNDEBUG')]:
                with self.assertRaisesRegex(RuntimeError, 'required release compiler flags'):
                    build.verify_aom_release_flags(cache.replace(original, changed))

    def test_review_recovery_preserves_archived_signatures_instead_of_signing_cache(self):
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reuse)
        directory = Path('D:/owned-native-generation')
        scratch = Path('E:/Temp/owned-native-recovery')
        archive = directory / 'normal.zip'
        with patch.object(Path, 'glob', return_value=[archive, directory / 'normal-symbols.zip',
                directory / 'normal-corresponding-source-01.zip']), \
                patch.object(Path, 'mkdir'), patch.object(reuse.subprocess, 'run') as run:
            self.assertEqual(reuse.recover_signed_app(directory, scratch), scratch / 'Modern VLC.app')
        self.assertEqual(run.call_args_list[0].args[0], ['ditto', '-x', '-k', archive, scratch])
        self.assertEqual(run.call_args_list[1].args[0],
                         ['codesign', '--verify', '--deep', '--strict', scratch / 'Modern VLC.app'])

    def test_linux_review_recovery_preserves_payload_and_rejects_escape(self):
        import io
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reuse)
        root = Path(sys.argv_scratch) / ('linux-review-recovery-' + uuid.uuid4().hex)
        for escaped in (False, True):
            directory = root / ('escaped' if escaped else 'normal')
            directory.mkdir(parents=True)
            name = 'Modern-VLC-Fork-1.1.12-linux-x86_64'
            archive = directory / (name + '.tar.xz')
            with tarfile.open(archive, 'w:xz') as output:
                entry = tarfile.TarInfo(name + ('/../outside' if escaped else '/modern-vlc'))
                blob = b'verified normal player'
                entry.size, entry.mode, entry.mtime = len(blob), 0o755, 1793232000
                output.addfile(entry, io.BytesIO(blob))
            scratch = directory / 'recovered'
            if escaped:
                with self.assertRaisesRegex(RuntimeError, 'escaped'):
                    reuse.recover_linux_app(directory, scratch)
                self.assertFalse(any(scratch.iterdir()))
            else:
                application = reuse.recover_linux_app(directory, scratch)
                self.assertEqual((application / 'modern-vlc').read_bytes(), blob)
                self.assertEqual(int((application / 'modern-vlc').stat().st_mtime), entry.mtime)

    def test_review_reuse_rejects_all_production_and_configuration_changes(self):
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reuse)
        self.assertTrue(reuse.test_only(['tools/desktop-player/verify-native-player.py',
                                        'tools/desktop-player/native-jit-unwinder.py',
                                        'modules/gui/qt/maininterface/player_diagnostics.hpp',
                                        'tools/desktop-player/verify-linux-packages.py',
                                        'tools/desktop-player/run-linux-review.py',
                                        'tools/windows-player/build-upstream-codecs.py',
                                        'tools/windows-player/compilation-pipeline.py',
                                        'tools/windows-player/release_source.py',
                                        'doc/redesign/PLAN.md']))
        for path in ['modules/gui/qt/player/qml/PlayerView.qml', 'configure.ac',
                     'tools/desktop-player/build-native.py', 'tools/desktop-player/package-native.py']:
            self.assertFalse(reuse.test_only([path]), path)
        workflow = (HERE.parents[1] / '.github/workflows/desktop-packages.yml').read_text()
        evidence_lines = ('            ${{ runner.temp }}/native-package-checks/*-runtime/*json\n',
                          '            ${{ runner.temp }}/native-package-checks/*-runtime/crashes/**\n',
                          '            ${{ runner.temp }}/native-package-checks/*-runtime/*/*.log\n',
                          '            ${{ runner.temp }}/native-package-checks/*-runtime/*/*.json\n',
                          '            ${{ runner.temp }}/native-package-checks/*-runtime/*/crashes/**\n',
                          '            ${{ runner.temp }}/native-package-checks/installer-exit.json\n',
                          '            ${{ runner.temp }}/native-package-checks/*/*-stdout.log\n',
                          '            ${{ runner.temp }}/native-package-checks/*/*-stderr.log\n')
        previous = workflow
        for line in evidence_lines:
            previous = previous.replace(line, '')
        self.assertEqual(reuse.workflow_build_contract(previous), reuse.workflow_build_contract(workflow))
        self.assertNotEqual(reuse.workflow_build_contract(workflow.replace("PYTHONDONTWRITEBYTECODE: '1'",
            "PYTHONDONTWRITEBYTECODE: '0'")), reuse.workflow_build_contract(workflow))
        setup = (HERE / 'install-ci-dependencies.sh').read_text()
        self.assertEqual(reuse.mac_dependency_setup(setup),
                         reuse.mac_dependency_setup(setup.replace('qml6-module-qtqml-models ', '')))
        self.assertNotEqual(reuse.mac_dependency_setup(setup),
                            reuse.mac_dependency_setup(setup.replace('brew install', 'brew upgrade')))
        self.assertNotEqual(reuse.mac_dependency_setup(setup),
                            reuse.mac_dependency_setup(setup + 'touch changed-sdk\n'))

    def test_linux_review_uses_recovered_payload_without_expanded_cache_copy(self):
        spec = importlib.util.spec_from_file_location('prepare_review', HERE / 'prepare-native-review.py')
        review = importlib.util.module_from_spec(spec); spec.loader.exec_module(review)
        root = Path(sys.argv_scratch) / ('review-recovered-' + uuid.uuid4().hex)
        work = root / '.desktop-build'; qt = work / 'vlc-build/modules/gui/qt'
        paths = [qt / 'libqt_plugin.la', qt / review.REVIEW_MOC, qt / '.libs/libqt_plugin.so']
        for source in (*review.REVIEW_SOURCES, review.REVIEW_MOC):
            relative = Path(source); stem = 'libqt_plugin_la-' + relative.stem
            paths.extend(qt / relative.parent / name for name in
                         (stem + '.lo', '.libs/' + stem + '.o', '.deps/' + stem + '.Plo'))
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b'normal object')
        generation = 'a' * 40
        packages = work / 'packages' / generation; packages.mkdir(parents=True)
        # There is deliberately no expanded application in the compiler cache.
        normal = root / 'recovered/Modern-VLC-Fork-1.1.12-linux-x86_64'
        normal.mkdir(parents=True)
        (work / 'package-output.json').write_text(json.dumps({
            'source_commit': generation, 'directory': str(packages.resolve())}))
        (work / 'review-reuse.json').write_text(json.dumps({
            'normal_source_commit': generation, 'normal_application': str(normal)}))
        with patch.object(sys, 'argv', ['prepare-native-review.py', '--work', str(work),
                                        '--review-root', str(root / 'review')]), \
             patch.object(review.platform, 'system', return_value='Linux'), \
             patch.object(review.shutil, 'copytree', side_effect=RuntimeError('observed exact payload selection')) as copy:
            with self.assertRaisesRegex(RuntimeError, 'observed exact payload selection'):
                review.main()
        self.assertEqual(copy.call_args.args, (normal, root / 'review' / normal.name))
        self.assertTrue(copy.call_args.kwargs['symlinks'])

    def test_review_build_binding_ignores_retention_but_rejects_compiler_inputs(self):
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec); spec.loader.exec_module(reuse)
        workflow = (HERE.parents[1] / '.github/workflows/desktop-packages.yml').read_text()
        base = reuse.workflow_build_contract(workflow)
        self.assertEqual(base, reuse.workflow_build_contract(workflow.replace(
            'run: python3 tools/desktop-player/compact-native-cache.py',
            'run: python3 tools/desktop-player/other-retention.py')))
        self.assertEqual(base, reuse.workflow_build_contract(workflow.replace(
            '    permissions:\n      contents: read\n      actions: write\n', '')))
        for changed in (workflow.replace('run: python3 tools/desktop-player/build-native.py',
                                         'run: python3 tools/desktop-player/build-native.py --changed'),
                        workflow.replace('\njobs:\n', '\nenv:\n  CXXFLAGS: -O0\njobs:\n'),
                        workflow.replace('run: bash tools/desktop-player/install-ci-dependencies.sh',
                                         'run: bash tools/desktop-player/different-sdk.sh')):
            self.assertNotEqual(base, reuse.workflow_build_contract(changed))

    def test_required_review_reuse_rejects_absent_runtime(self):
        spec = importlib.util.spec_from_file_location('review_reuse', HERE / 'reuse-native-review.py')
        reuse = importlib.util.module_from_spec(spec); spec.loader.exec_module(reuse)
        work = Path(sys.argv_scratch) / ('missing-runtime-' + uuid.uuid4().hex)
        work.mkdir()
        with patch.object(reuse, 'reusable', return_value=None), \
             patch.object(sys, 'argv', ['reuse-native-review.py', '--work', str(work), '--require-reuse']):
            with self.assertRaisesRegex(RuntimeError, 'no rebuild allowed'):
                reuse.main()
        self.assertFalse((work / 'review-reuse.json').exists())

    def test_linux_fault_capture_preserves_failure_and_excludes_credentials(self):
        spec = importlib.util.spec_from_file_location('linux_packages', HERE / 'verify-linux-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        case = Path(sys.argv_scratch) / ('fault-record-' + uuid.uuid4().hex)
        case.mkdir(parents=True)
        private = case / 'private'; private.mkdir()
        (private / 'core.123').write_bytes(b'synthetic core for observer test')
        child = MagicMock(pid=123); child.wait.return_value = -11
        argv = ['/owned/player/modern-vlc', '--qt-playback-engine=mpv']
        with patch.dict(os.environ, {'VLC_NATIVE_CI_CORE_DIRECTORY': str(private)}), \
             patch.object(verifier.subprocess, 'Popen', return_value=child) as launch, \
             patch.object(verifier.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as debugger:
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                verifier.normal_playback(argv, {'GH_TOKEN': 'synthetic-secret', 'HOME': '/owned/home'},
                    Path('/owned/player'), case, 'mpv', case / 'stdout.log', case / 'stderr.log')
        self.assertEqual(failure.exception.returncode, -11)
        self.assertNotIn('GH_TOKEN', launch.call_args.kwargs['env'])
        fault = json.loads((case / 'mpv-fault.json').read_text())
        self.assertTrue(fault['private_core_exists'])
        self.assertFalse(fault['raw_core_uploaded'])
        self.assertEqual(fault['exit_code'], -11)
        commands = debugger.call_args.args[0]
        for observation in ('info threads', 'info registers', 'x/12i $pc',
                            'x/24gx $sp', 'info proc mappings', 'thread apply all bt'):
            self.assertIn(observation, commands)

    def test_linux_fault_capture_keeps_original_failure_when_debugger_cannot_start(self):
        spec = importlib.util.spec_from_file_location('linux_packages', HERE / 'verify-linux-packages.py')
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        case = Path(sys.argv_scratch) / ('fault-observer-' + uuid.uuid4().hex)
        case.mkdir(parents=True)
        private = case / 'private'; private.mkdir()
        (private / 'core.123').write_bytes(b'synthetic core for observer test')
        child = MagicMock(pid=123); child.wait.return_value = -11
        def missing_debugger(*args, **kwargs):
            # The original fault must already be durable before diagnostics run.
            fault = json.loads((case / 'mpv-fault.json').read_text())
            self.assertEqual(fault['exit_code'], -11)
            raise FileNotFoundError(2, 'No such file or directory', 'gdb')
        with patch.dict(os.environ, {'VLC_NATIVE_CI_CORE_DIRECTORY': str(private)}), \
             patch.object(verifier.subprocess, 'Popen', return_value=child), \
             patch.object(verifier.subprocess, 'run', side_effect=missing_debugger):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                verifier.normal_playback(['/owned/player/modern-vlc'], {}, Path('/owned/player'),
                    case, 'mpv', case / 'stdout.log', case / 'stderr.log')
        self.assertEqual(failure.exception.returncode, -11)
        fault = json.loads((case / 'mpv-fault.json').read_text())
        self.assertEqual(fault['engine'], 'mpv')
        self.assertEqual(fault['debugger_error']['errno'], 2)
        self.assertFalse(fault['raw_core_uploaded'])

    def test_native_observation_reports_terminal_loader_failure(self):
        spec = importlib.util.spec_from_file_location('native_client', HERE / 'native-player-client.py')
        client = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(client)
        inspect = client.NativePlayerClient.inspect_observation
        healthy = {'qml_errors': [], 'tree': [
            {'type': 'QQuickLoader', 'id': 'viewLoader', 'status': 'Loading'}]}
        self.assertEqual(inspect(healthy), healthy)
        failed = {'qml_errors': [], 'tree': [
            {'type': 'QQuickLoader', 'id': 'viewLoader', 'status': 'Error',
             'source': 'qrc:/VLC/Player/PlayerView.qml'}]}
        with self.assertRaisesRegex(RuntimeError, 'viewLoader.*PlayerView.qml'):
            inspect(failed)
        with self.assertRaisesRegex(RuntimeError, 'Cannot assign object'):
            inspect({'qml_errors': ['Cannot assign object to QQmlComponent'], 'tree': []})

    def test_native_slider_click_uses_handle_center_at_all_window_sizes(self):
        spec = importlib.util.spec_from_file_location('native_client', HERE / 'native-player-client.py')
        client = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(client)
        # The former 1%-of-widget click lands before the handle center on a
        # compact seekbar, mapping to zero rather than six seconds of 600.
        for width, padding, handle in [(80, 2, 8), (170, 2, 8), (340, 4, 16)]:
            for mirrored in (False, True):
                geometry = dict(width=width, left_padding=padding, right_padding=padding,
                                available_width=width - padding * 2, handle_width=handle,
                                mirrored=mirrored)
                for position in (0, 0.01, 0.1, 0.4, 1):
                    fraction = client.NativePlayerClient.slider_fraction(
                        {'slider_geometry': geometry}, position)
                    x = fraction * width
                    offset = width - x - padding if mirrored else x - padding
                    observed = (offset - handle / 2) / (width - padding * 2 - handle)
                    self.assertAlmostEqual(observed, position)
                    self.assertGreaterEqual(fraction, 0)
                    self.assertLessEqual(fraction, 1)

    def test_installed_homebrew_metadata_preserves_the_exact_recipe_and_sdk(self):
        spec = importlib.util.spec_from_file_location('toolchain', HERE / 'bind-ci-toolchain.py')
        toolchain = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(toolchain)
        root = Path(sys.argv_scratch) / ('brew-metadata-' + uuid.uuid4().hex)
        cellar = root / 'Cellar'
        keg = cellar / 'qtbase/6.12.0_2'
        (keg / '.brew').mkdir(parents=True)
        originals = {'.brew/qtbase.rb': b'Exact installed recipe\n',
                     'INSTALL_RECEIPT.json': b'{"version":"6.12.0_2"}\n',
                     'sbom.spdx.json': b'{"SPDXID":"SPDXRef-DOCUMENT"}\n'}
        for relative, content in originals.items():
            (keg / relative).write_bytes(content)
            (keg / relative).chmod(stat.S_IREAD)
        destination = root / 'metadata'
        raw = {'formulae': [{'name': 'qtbase', 'installed': [{'version': '6.12.0_2'}]}]}
        with patch.object(toolchain.subprocess, 'check_output', return_value=str(cellar)):
            toolchain.retain_brew_metadata(raw, destination)
        rows = json.loads((destination / 'installed-metadata.json').read_text())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['metadata_sha256'],
            {relative: package.sha(keg / relative) for relative in originals})
        for relative, content in originals.items():
            self.assertEqual((destination / 'installed-metadata/qtbase/6.12.0_2' /
                              Path(relative).name).read_bytes(), content)
            self.assertEqual((keg / relative).read_bytes(), content)
            self.assertFalse((keg / relative).stat().st_mode & stat.S_IWUSR)

    def test_macos_gui_plugin_keeps_source_runpath_without_mutating_sdk(self):
        root = Path(sys.argv_scratch) / ('qt-plugins-' + uuid.uuid4().hex)
        installed = root / 'sdk/plugins'
        app = root / 'Modern VLC.app'
        (app / 'Contents/Resources').mkdir(parents=True)
        for category, names in [('platforms', ['libqcocoa.dylib', 'libqminimal.dylib']),
                                ('imageformats', ['libqpdf.dylib'])]:
            (installed / category).mkdir(parents=True)
            for name in names:
                (installed / category / name).write_bytes(b'\xcf\xfa\xed\xfe' + name.encode())
                (installed / category / name).chmod(stat.S_IREAD)
        with patch.object(package, 'output', return_value=str(installed)), \
                patch.object(package, 'mac_runpath_bindings',
                    side_effect=lambda path: [('@loader_path/../../lib', str(path.parent / '../../lib'))]), \
                patch.object(package, 'run') as command:
            plugins = package.stage_mac_qt_plugins(root / 'sdk', app)
        self.assertEqual({path.name for path in plugins}, {'libqcocoa.dylib', 'libqpdf.dylib'})
        self.assertTrue(all(path.stat().st_mode & stat.S_IWUSR for path in plugins))
        self.assertEqual(command.call_count, 2)
        self.assertFalse((installed / 'imageformats/libqpdf.dylib').stat().st_mode & stat.S_IWUSR)
        rows = json.loads((app / 'Contents/Resources/QT-PLUGINS.json').read_text())
        self.assertEqual({row['source_sha256'] for row in rows},
            {package.sha(installed / path.relative_to(app / 'Contents/PlugIns')) for path in plugins})

    def test_packaged_macos_dependency_rejects_runner_sdk_resolution(self):
        app = Path('E:/Temp/owned-app')
        framework = 'QtCore.framework/Versions/A/QtCore'
        origin = app / 'Contents/PlugIns/libtest.dylib'
        executable = app / 'Contents/MacOS/vlc'
        bundled = app / 'Contents/Frameworks'
        host = Path('D:/native-sdk/lib')
        exists = {bundled / framework, host / framework}
        with patch.object(Path, 'is_file', lambda path: path in exists), \
                patch.object(package, 'mac_runpaths', return_value=[str(host), str(bundled)]):
            with self.assertRaisesRegex(RuntimeError, 'outside the app'):
                package.resolve_packaged_mac_dependency('@rpath/' + framework, origin, executable, app)
        with patch.object(Path, 'is_file', lambda path: path in exists), \
                patch.object(package, 'mac_runpaths', return_value=[str(bundled), str(host)]):
            self.assertEqual(package.resolve_packaged_mac_dependency('@rpath/' + framework,
                origin, executable, app), (bundled / framework).resolve())

    def test_qml_deployment_uses_requested_module_graph_not_neighbor_modules(self):
        root = Path(sys.argv_scratch) / ('qml-graph-' + uuid.uuid4().hex)
        installed = root / 'installed/QtQuick'
        (installed / 'Controls/Basic').mkdir(parents=True)
        (installed / 'Scene3D').mkdir()
        (installed / 'assets').mkdir()
        for relative in ('qmldir', 'Controls/qmldir', 'Controls/Basic/qmldir',
                         'Scene3D/qmldir', 'assets/required.png'):
            (installed / relative).write_text(relative)
        graph = [{'type': 'module', 'name': name, 'path': str(path)} for name, path in
                 [('QtQuick', installed), ('QtQuick.Controls', installed / 'Controls'),
                  ('QtQuick.Controls.Basic', installed / 'Controls/Basic')]]
        destination = root / 'staged'
        rows = package.stage_qml_modules(graph, destination)
        self.assertTrue((destination / 'QtQuick/assets/required.png').is_file())
        self.assertTrue((destination / 'QtQuick/Controls/Basic/qmldir').is_file())
        self.assertFalse((destination / 'QtQuick/Scene3D').exists())
        self.assertEqual({row['name'] for row in rows}, {row['name'] for row in graph})
        self.assertTrue((installed / 'Scene3D/qmldir').is_file())
        sources = {item['source']: item['sha256'] for row in rows for item in row['source_files']}
        expected = [installed / relative for relative in
                    ('qmldir', 'assets/required.png', 'Controls/qmldir', 'Controls/Basic/qmldir')]
        self.assertEqual(sources, {str(path.resolve(strict=True)): package.sha(path) for path in expected})
        # Source ownership follows copied files, never a merged module directory
        # or an unrequested sibling. Native and pure-QML inputs are both bound.
        self.assertNotIn(str(installed.resolve()), sources)

    def test_python_sources_parse(self):
        for path in HERE.glob('*.py'):
            with self.subTest(path=path.name):
                ast.parse(path.read_text(), filename=str(path))

    def test_staged_qml_rebases_source_runpath_without_mutating_sdk(self):
        root = Path(sys.argv_scratch) / ('qml-runpath-' + uuid.uuid4().hex)
        installed = root / 'sdk/qml/QtQuick'; installed.mkdir(parents=True)
        plugin = installed / 'libquickplugin.dylib'
        plugin.write_bytes(b'\xcf\xfa\xed\xfe' + b'source plugin')
        plugin.chmod(stat.S_IREAD)
        destination = root / 'staged'
        commands = []

        def record(*args):
            commands.append(args)
            self.assertTrue(args[-1].stat().st_mode & stat.S_IWUSR)

        with patch.object(package, 'MAC', True), patch.object(package, 'output',
                return_value='Load command 1\n cmd LC_RPATH\n cmdsize 64\n path @loader_path/../../lib (offset 12)'), \
                patch.object(package, 'run', side_effect=record):
            rows = package.stage_qml_modules([{'type': 'module', 'name': 'QtQuick', 'path': str(installed)}], destination)
        self.assertEqual(commands, [('install_name_tool', '-rpath', '@loader_path/../../lib',
            str(installed / '../../lib'), destination / 'QtQuick/libquickplugin.dylib')])
        self.assertEqual(plugin.read_bytes(), b'\xcf\xfa\xed\xfe' + b'source plugin')
        self.assertFalse(plugin.stat().st_mode & stat.S_IWUSR)
        self.assertEqual(rows[0]['source_files'], [{'source': str(plugin.resolve()),
                                                  'sha256': package.sha(plugin)}])

    def test_native_ncurses_link_uses_consumer_sdk_and_preserves_libraries(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build_module)
        work = MagicMock()
        original = '-L/pinned/lib -lncursesw -isysroot /producer/MacOSX26.2.sdk -lm'
        placebo = '-L/pinned/lib -lplacebo -lSPIRV -lMachineIndependent'
        with patch.object(build_module.platform, 'system', return_value='Darwin'), \
                patch.object(build_module.subprocess, 'check_output', side_effect=[original, placebo]), \
                patch.object(build_module, 'output', return_value='/selected SDK/MacOSX.sdk'),                 patch.object(build_module, 'qt_metatypes_flags', return_value=[]):
            flags = build_module.native_make_flags(work, {}, Path('/unused'))
        self.assertEqual(flags[0], 'PLAYER_MPV_CPPFLAGS=-DVLC_MPV_RUNTIME_IDENTITY')
        self.assertEqual(build_module.shlex.split(flags[1].removeprefix('NCURSES_LIBS=')),
            ['-L/pinned/lib', '-lncursesw', '-isysroot', '/selected SDK/MacOSX.sdk', '-lm'])
        record = json.loads((work / 'native-link-bindings.json').write_text.call_args.args[0])
        self.assertEqual(record['ncurses_pkgconfig_libs'], original)
        self.assertEqual(build_module.shlex.split(flags[2].removeprefix('LIBPLACEBO_LIBS=')),
            ['-L/pinned/lib', '-lplacebo', '-lSPIRV', '-lMachineIndependent', '-lc++'])

    def test_qt_metatypes_fall_back_to_the_pre_6_5_library_directory(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build_module)
        work = Path(sys.argv_scratch) / ('qt-metatypes-' + uuid.uuid4().hex)
        archdata, libraries, build = work / 'archdata', work / 'lib', work / 'build'
        for path in (archdata / 'metatypes', libraries / 'metatypes', build):
            path.mkdir(parents=True)
        (build / 'Makefile').write_text('QMAKE6 = /usr/bin/qmake6\nQT_ARCHDATA_DIRECTORY = ' + str(archdata) + '\n')
        (libraries / 'metatypes/qt6core_none_metatypes.json').write_text('[]')
        with patch.object(build_module.subprocess, 'check_output', return_value=str(libraries) + '\n') as query:
            self.assertEqual(build_module.qt_metatypes_flags(build, {}),
                             ['QT_METATYPES_DIR=' + str(libraries / 'metatypes')])
        self.assertEqual(query.call_args.args[0], ['/usr/bin/qmake6', '-query', 'QT_INSTALL_LIBS'])
        (archdata / 'metatypes/qt6core_metatypes.json').write_text('[]')
        self.assertEqual(build_module.qt_metatypes_flags(build, {}), [])
        (archdata / 'metatypes/qt6core_metatypes.json').unlink()
        (libraries / 'metatypes/qt6core_none_metatypes.json').unlink()
        with patch.object(build_module.subprocess, 'check_output', return_value=str(libraries) + '\n'):
            with self.assertRaises(RuntimeError):
                build_module.qt_metatypes_flags(build, {})

    def test_bootstrap_cache_restores_generated_bytes_and_exact_mtime(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        build_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build_module)
        work = Path(sys.argv_scratch) / ('bootstrap-cache-' + uuid.uuid4().hex)
        original = work / 'original'; restored = work / 'restored'
        original.mkdir(parents=True); restored.mkdir()
        for root in (original, restored):
            for directory in ('autotools', 'm4', 'po'):
                (root / directory).mkdir()
        generated = original / 'configure'
        generated.write_bytes(b'generated configure')
        os.utime(generated, ns=(1670000000123456700, 1670000000123456700))
        expected_time = generated.stat().st_mtime_ns
        protected = restored / 'Makefile.am'; protected.write_bytes(b'current tracked source')
        (original / 'Makefile.am').write_bytes(protected.read_bytes())
        tracked = {'Makefile.am'}
        with patch.object(build_module, 'ROOT', original):
            build_module.retain_bootstrap_sources(work, tracked)
        with patch.object(build_module, 'ROOT', restored), \
                patch.object(build_module, 'output', return_value='Makefile.am'), \
                patch.object(build_module, 'run') as invoked:
            build_module.prepare_bootstrap_sources(work, work / 'build', {},
                {'Makefile.am': {'sha256': build_module.sha(protected)}})
            invoked.assert_not_called()
        self.assertEqual((restored / 'configure').read_bytes(), generated.read_bytes())
        self.assertEqual((restored / 'configure').stat().st_mtime_ns, expected_time)
        self.assertEqual(protected.read_bytes(), b'current tracked source')

    def test_changed_upstream_bootstrap_inputs_regenerate_without_discarding_objects(self):
        spec = importlib.util.spec_from_file_location('native_build', HERE / 'build-native.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        work = Path(sys.argv_scratch) / ('upstream-bootstrap-' + uuid.uuid4().hex)
        source = work / 'source'; source.mkdir(parents=True)
        for name in ('autotools', 'm4', 'po'):
            (source / name).mkdir()
        make_input = source / 'Makefile.am'
        make_input.write_bytes(b'old upstream make input')
        (source / 'configure').write_bytes(b'old generated configure')
        build = work / 'build'; build.mkdir()
        (build / 'config.status').write_bytes(b'existing configured cohort')
        (build / 'retained.o').write_bytes(b'existing compiler object')
        with patch.object(builder, 'ROOT', source):
            builder.retain_bootstrap_sources(work, {'Makefile.am'})
            make_input.write_bytes(b'new upstream make input')
            with patch.object(builder, 'output', return_value='Makefile.am'), \
                    patch.object(builder, 'run', side_effect=lambda *a, **kw:
                        (source / 'configure').write_bytes(b'new generated configure')) as invoked:
                builder.prepare_bootstrap_sources(work, build, {},
                    # An interrupted pre-bootstrap dependency build has already
                    # advanced source-times.json. The archive's own input
                    # binding must still reject its old generated configure.
                    {'Makefile.am': {'sha256': builder.sha(make_input)}})
                invoked.assert_called_once()
        self.assertEqual((source / 'configure').read_bytes(), b'new generated configure')
        self.assertEqual((build / 'retained.o').read_bytes(), b'existing compiler object')

    def test_os_driver_and_c_runtime_stay_external(self):
        with patch.object(package, 'MAC', False):
            for path in ('/lib/libc.so.6', '/lib/libm.so.6', '/lib/libGLX_mesa.so.0', '/lib/libEGL.so.1'):
                self.assertTrue(package.external(path), path)
            self.assertFalse(package.external('/lib/libOpenGL.so.0'))
            self.assertTrue(package.external('/lib/libGLdispatch.so.0'))
            for path in ('/lib/libavcodec.so.60', '/lib/libass.so.9', '/lib/libcairo.so.2'):
                self.assertFalse(package.external(path), path)
        with patch.object(package, 'MAC', True):
            self.assertTrue(package.external('/System/Library/Frameworks/Cocoa.framework/Cocoa'))
            self.assertFalse(package.external('/opt/homebrew/lib/libavcodec.62.dylib'))

    def test_macos_loader_uses_declared_runpaths(self):
        origin = Path('/opt/homebrew/Cellar/brotli/1.2.1/lib/libbrotlidec.dylib')
        expected = origin.parent / 'libbrotlicommon.1.dylib'
        with patch.object(Path, 'is_file', lambda path: path == expected):
            self.assertEqual(package.resolve_mac_dependency('@rpath/libbrotlicommon.1.dylib',
                origin, [str(origin.parent)]), expected)
            with self.assertRaisesRegex(RuntimeError, 'Unresolved LC_RPATH'):
                package.resolve_mac_dependency('@rpath/libbrotlicommon.1.dylib', origin, ['/unrelated'])

    def test_macos_minimum_uses_deployment_target_not_sdk(self):
        self.assertEqual(package.mac_minimum_system('''Load command 4
      cmd LC_BUILD_VERSION
  cmdsize 32
 platform 1
    minos 15.0
      sdk 26.0
'''), (15, 0))
        self.assertEqual(package.mac_minimum_system('''Load command 6
      cmd LC_VERSION_MIN_MACOSX
  cmdsize 16
  version 13.3
      sdk 15.0
'''), (13, 3))

    def test_ci_selection_does_not_add_unrequested_architectures(self):
        scratch = Path(sys.argv_scratch)
        for target, count in [('macos-arm64', 1), ('all', 3)]:
            result = scratch / ('ci-matrix-' + uuid.uuid4().hex + '.txt')
            env = dict(os.environ, TARGET=target, GITHUB_OUTPUT=str(result))
            subprocess.run([sys.executable, HERE / 'select-ci-targets.py'], env=env, check=True)
            rows = json.loads(result.read_text().split('=', 1)[1])
            self.assertEqual(len(rows), count)
            if target != 'all':
                self.assertEqual(rows, [{'target': 'macos-arm64', 'runner': 'macos-latest'}])

    def test_resume_partial_closure_with_read_only_homebrew_library(self):
        work = Path(sys.argv_scratch) / ('readonly-closure-' + uuid.uuid4().hex)
        source = work / 'source/libass.9.dylib'
        target = work / 'runtime/libass.9.dylib'
        source.parent.mkdir(parents=True)
        target.parent.mkdir(parents=True)
        source.write_bytes(b'current library')
        target.write_bytes(b'partial earlier staging')
        target.chmod(stat.S_IREAD)
        with patch.object(package, 'MAC', True), patch.object(package, 'dependencies', return_value=[]), \
                patch.object(package, 'mac_runpaths', return_value=[]), patch.object(package, 'run'):
            rows = package.copy_closure([source], target.parent)
        self.assertEqual(target.read_bytes(), source.read_bytes())
        self.assertEqual(rows[0]['sha256'], package.sha(source))

    def test_modified_runtime_is_rejected_before_header_write(self):
        # No native executable is run. Model a retained runtime whose bytes no
        # longer match its receipt; this must fail instead of accepting a
        # mutable manifest as trust or silently generating new trusted hashes.
        scratch = Path(sys.argv_scratch)
        work = scratch / ('runtime-rejection-' + uuid.uuid4().hex)
        prefix = work / 'deps/lib'; prefix.mkdir(parents=True)
        runtime = package.mpv_runtime_directory(work); runtime.mkdir()
        library = prefix / 'libmpv.so.2'; library.write_bytes(b'original native output')
        (runtime / library.name).write_bytes(b'altered')
        (runtime / 'runtime.json').write_text(json.dumps([{
            'name': library.name, 'source_sha256': package.sha(library), 'sha256': '0' * 64}]))
        with patch.object(package, 'MAC', False):
            with self.assertRaisesRegex(RuntimeError, 'payload was changed'):
                package.stage_mpv(work, work / 'deps')
        self.assertFalse((work / 'vlc-build/modules/gui/qt/mpv_runtime_identity.hpp').exists())
        # The owning task retires this attributed fixture through transactional
        # cleanup after the test process exits; no recursive ad-hoc deletion.


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--test', action='append', default=[], help='Run only these named focused diagnostics')
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    sys.argv_scratch = str(args.scratch)
    unittest.main(argv=[sys.argv[0], *args.test])
