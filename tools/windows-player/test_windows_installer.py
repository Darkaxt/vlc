"""Protect installer payload integrity and the nonrecursive uninstall contract."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid

spec = importlib.util.spec_from_file_location('installer', Path(__file__).with_name('package-windows-installer.py'))
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
sys.path.insert(0, str(Path(__file__).parent))
import runtime_scripts as scripts


class InstallerContract(unittest.TestCase):
    def root(self):
        base = os.environ.get('VLC_INSTALLER_TEST_ROOT') or os.environ.get('RUNNER_TEMP')
        if not base:
            self.skipTest('Set an exact task-owned VLC_INSTALLER_TEST_ROOT or use native CI RUNNER_TEMP')
        root = Path(base) / ('installer-fixture-' + uuid.uuid4().hex)
        root.mkdir(parents=True)
        return root

    def payload(self, root):
        (root / 'portable').mkdir()
        info = dict(product='Modern VLC Fork', source_commit='a' * 40, version='1.1.12')
        (root / 'BUILDINFO.json').write_text(json.dumps(info))
        raw = (root / 'BUILDINFO.json').read_bytes()
        manifest = dict(info, files=[dict(path='BUILDINFO.json', bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())])
        (root / 'FILE-MANIFEST.json').write_text(json.dumps(manifest))

    def test_untouched_payload_and_profile_are_required(self):
        root = self.root()
        self.payload(root)
        self.assertEqual(installer.verify_payload(root, 'a' * 40, '1.1.12'), {'BUILDINFO.json', 'FILE-MANIFEST.json'})
        (root / 'portable/settings.ini').write_text('private=true')
        with self.assertRaises(AssertionError):
            installer.verify_payload(root, 'a' * 40, '1.1.12')

    def test_unlisted_file_and_mutated_payload_are_rejected(self):
        root = self.root()
        self.payload(root)
        (root / 'unexpected.log').write_text('private')
        with self.assertRaises(AssertionError):
            installer.verify_payload(root, 'a' * 40, '1.1.12')
        root = self.root()
        self.payload(root)
        with (root / 'BUILDINFO.json').open('a') as stream:
            stream.write(' ')
        with self.assertRaises(AssertionError):
            installer.verify_payload(root, 'a' * 40, '1.1.12')

    def test_removal_preserves_unlisted_data_and_escapes_nsis_tokens(self):
        script = installer.removal_script({'vlc.exe', 'plugins/one.dll', 'locale/el/vlc.mo', 'icons/$name.ico'})
        self.assertNotIn('RMDir /r', script)
        self.assertNotIn('portable', script)
        self.assertNotIn('Delete "$INSTDIR\\*', script)
        self.assertIn('Delete "$INSTDIR\\icons\\$$name.ico"', script)
        self.assertLess(script.index('RMDir "$INSTDIR\\locale\\el"'), script.index('RMDir "$INSTDIR\\locale"'))
        with self.assertRaises(AssertionError):
            installer.nsis_string('name\nDelete *')


class RetiredScripts(unittest.TestCase):
    def setUp(self):
        self.makefile = (Path(__file__).resolve().parents[2] / 'share/Makefile.am').read_text(encoding='utf-8')

    def test_source_declares_the_shipped_scripts_without_retired_ones(self):
        names = scripts.expected_scripts(self.makefile)
        self.assertTrue({'extensions/VLSub.luac', 'http/custom.lua', 'http/js/common.js', 'playlist/pinkbike.luac'} <= names)
        self.assertFalse(names & {name.removeprefix('lua/') for name in scripts.RETIRED})

    def test_every_retired_file_is_compared_before_removal(self):
        with tempfile.TemporaryDirectory() as folder:
            copies = []
            for index, name in enumerate(scripts.RETIRED):
                copies.append((name, Path(folder) / str(index)))
                copies[-1][1].write_bytes(b'x' * (index + 3))
            script = installer.retirement_script(copies)
        self.assertNotIn('Delete', script)
        for index, name in enumerate(scripts.RETIRED):
            self.assertIn('StrCpy $1 "$INSTDIR\\' + name.replace('/', '\\') + '"\n  StrCpy $6 %d\n  Call RetireShippedFile\n' % (index + 3), script)
        self.assertEqual(script.count('  StrCmp $7 "failed" retire_restore\n'), len(scripts.RETIRED))


@unittest.skipUnless(os.name == 'nt' and os.environ.get('VLC_MAKENSIS') and os.environ.get('VLC_INSTALLER_TEST_ROOT'),
                     'Set VLC_MAKENSIS and VLC_INSTALLER_TEST_ROOT to run the retirement code in Windows')
class NativeRetirement(unittest.TestCase):
    """Run the template's own function and the generated macro in a tiny installer."""
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['VLC_INSTALLER_TEST_ROOT']) / ('retire-' + uuid.uuid4().hex)
        cls.root.mkdir(parents=True)
        cls.addClassCleanup(shutil.rmtree, cls.root)
        cls.shipped = {'lua/playlist/a.luac': bytes(range(256)) * 9, 'lua/playlist/b.luac': b'\x1bLua\0' * 300}
        copies = []
        for index, (name, data) in enumerate(cls.shipped.items()):
            copies.append((name, cls.root / ('shipped-%d' % index)))
            copies[-1][1].write_bytes(data)
        template = Path(__file__).with_name('fork-installer.nsi').read_text(encoding='utf-8')
        function = template[template.index('Function RetireShippedFile'):]
        function = function[:function.index('FunctionEnd')] + 'FunctionEnd\n'
        cls.program = cls.root / 'retire.exe'
        source = cls.root / 'retire.nsi'
        source.write_text('Unicode true\nRequestExecutionLevel user\nSilentInstall silent\nName "Retirement check"\n'
            'OutFile "' + str(cls.program) + '"\nInstallDir "' + str(cls.root / 'unused') + '"\n'
            + installer.retirement_script(copies) + function +
            'Section\n  !insertmacro RetireEarlierFiles\n  FileOpen $0 "$INSTDIR\\payload-written" w\n  FileClose $0\n'
            '  Goto done\n  install_failed:\n  SetErrorLevel 1\n  Abort\n  done:\nSectionEnd\n', encoding='utf-8')
        subprocess.run([os.environ['VLC_MAKENSIS'], '/V2', str(source)], check=True, stdout=subprocess.DEVNULL)

    def upgrade(self, contents, during=None):
        """Install over the given files; return whether it succeeded and what is left."""
        target = self.root / uuid.uuid4().hex
        for name, data in contents.items():
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            (target / name).write_bytes(data)
        target.mkdir(exist_ok=True)
        command = '"%s" /S /D=%s' % (self.program, target)
        if during:
            with during(target):
                code = subprocess.run(command).returncode
        else:
            code = subprocess.run(command).returncode
        written = target / 'payload-written'
        self.assertEqual(written.exists(), code == 0)
        written.unlink(missing_ok=True)
        return code == 0, {path.relative_to(target).as_posix(): path.read_bytes()
                           for path in target.rglob('*') if path.is_file()}

    def test_untouched_files_are_removed_and_absent_ones_ignored(self):
        self.assertEqual(self.upgrade(self.shipped), (True, {}))
        self.assertEqual(self.upgrade({}), (True, {}))

    def test_changed_files_stay(self):
        first, second = self.shipped
        for changed in (self.shipped[second] + b'!', self.shipped[second][:-1], b'', self.shipped[second][:-1] + b'!'):
            self.assertEqual(self.upgrade({**self.shipped, second: changed}), (True, {second: changed}))

    def test_a_file_in_use_stops_the_upgrade_and_restores_the_others(self):
        import _winapi
        import contextlib

        @contextlib.contextmanager
        def open_file(path, share):
            handle = _winapi.CreateFile(str(path), _winapi.GENERIC_READ, share, 0, _winapi.OPEN_EXISTING, 0, 0)
            try:
                yield
            finally:
                _winapi.CloseHandle(handle)
        for name in self.shipped:
            for share in (0, 1):  # not readable at all, and readable but not deletable
                with self.subTest(name=name, share=share):
                    self.assertEqual(self.upgrade(self.shipped, lambda target: open_file(target / name, share)),
                                     (False, self.shipped))

    def test_an_unreadable_byte_never_counts_as_the_end(self):
        import contextlib
        import msvcrt
        second = list(self.shipped)[1]
        size = len(self.shipped[second])

        @contextlib.contextmanager
        def lock_byte(path, offset):
            # Read-only: NSIS cannot even open a file that someone has open for writing.
            with path.open('rb') as stream:
                stream.seek(offset)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                try:
                    yield
                finally:
                    stream.seek(offset)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        changed = {**self.shipped, second: self.shipped[second] + b'!'}
        self.assertEqual(self.upgrade(changed, lambda target: lock_byte(target / second, size)),
                         (True, {second: changed[second]}))
        self.assertEqual(self.upgrade(self.shipped, lambda target: lock_byte(target / second, size - 1)),
                         (False, self.shipped))


if __name__ == '__main__':
    unittest.main()
