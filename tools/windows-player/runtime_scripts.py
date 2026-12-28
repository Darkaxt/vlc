"""Install the Lua scripts of one source revision, and name those it no longer ships."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil

# Scripts that releases up to 1.1.20 shipped although upstream had removed them.
# Those releases all carried these exact files. An upgrade deletes only them; a
# file the user changed or wrote under the same name stays.
RETIRED = {
    'lua/playlist/mpora.luac': 'a75965d01b5d9b05cae35326401adccfeca2c1c0deffe70d7ea91349dd7b9c83',
    'lua/playlist/zapiks.luac': 'b492fd1775ed908cf5d9ff7380f946703b6cf0eebb393be2b83469e736de26af',
}


def expected_scripts(makefile):
    """Return the installed names below lua/ that share/Makefile.am declares."""
    def variable(name, operator):
        body = re.search(r'^' + name + r' ' + re.escape(operator) + r' \\\n((?:.*\\\n)*.*)$', makefile, re.M).group(1)
        return [word for word in body.replace('\\\n', ' ').split() if word != '$(NULL)']
    names = [name.removesuffix('.lua') + '.luac' for name in variable('LUA_MODULES', '=')]
    # The second list with this operator holds the web interface.
    for name in variable('nobase_dist_pkgdata_DATA', '+='):
        names += variable('LUA_MODULES_PKGDATA', '=') if name == '$(LUA_MODULES_PKGDATA)' else [name]
    assert names and all(name.startswith('lua/') for name in names), names
    assert len(names) == len(set(names))
    return {name.removeprefix('lua/') for name in names}


def install(source, staged, runtime):
    expected = expected_scripts((source / 'share/Makefile.am').read_text(encoding='utf-8'))
    actual = {path.relative_to(staged).as_posix() for path in staged.rglob('*') if path.is_file()}
    assert actual == expected, {'missing': sorted(expected - actual), 'unexpected': sorted(actual - expected)}
    retired = {name.removeprefix('lua/') for name in RETIRED}
    assert not actual & retired, sorted(actual & retired)
    target = runtime / 'lua'
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(staged, target)
    return sorted(actual)


def retired_copies(root):
    """Bind the retired files to their exact shipped bytes, for the installer."""
    copies = []
    for name, expected in sorted(RETIRED.items()):
        path = root / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, path
        copies.append((name, path))
    return copies


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--staged', type=Path, required=True)
    parser.add_argument('--runtime', type=Path, required=True)
    options = parser.parse_args()
    print('Installed scripts: ' + str(len(install(options.source, options.staged, options.runtime))))
