"""Retrieve pinned source archives; callers verify their original checksums."""
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request


def retrieve(url, destination, source=None):
    # A failed job's cache can bring back its partial transfer, and gh refuses
    # to write over an existing file. The destination is never an accepted
    # archive: callers rename it only after their own check.
    Path(destination).unlink(missing_ok=True)
    parsed = urllib.parse.urlsplit(url)
    asset = re.fullmatch(r'/([^/]+)/([^/]+)/releases/download/([^/]+)/([^/]+)', parsed.path)
    if (os.environ.get('GITHUB_ACTIONS') == 'true' and parsed.scheme == 'https'
            and parsed.netloc == 'github.com' and not parsed.query and asset):
        if not os.environ.get('GH_TOKEN'):
            raise RuntimeError('Native CI source retrieval requires its existing read-only GitHub token')
        owner, repo, tag, name = map(urllib.parse.unquote, asset.groups())
        # GitHub's release client resolves the asset through the supported API.
        # Preserve the exact tag/name and caller's checksum, with no retry or
        # fallback to a different archive after an uncertain transfer.
        subprocess.run(['gh', 'release', 'download', tag, '--repo', owner + '/' + repo,
                        '--pattern', name, '--output', str(Path(destination))], check=True)
    elif (os.environ.get('GITHUB_ACTIONS') == 'true' and parsed.scheme == 'https'
            and (parsed.netloc == 'archive.ubuntu.com' and parsed.path.startswith('/ubuntu/pool/')
                 or parsed.netloc == 'snapshot.ubuntu.com' and re.match(r'/ubuntu/\d{8}T\d{6}Z/pool/', parsed.path))):
        # Hosted runners intermittently receive 403s and truncated bodies from
        # the global archive. Their own apt mirror serves the identical pool;
        # the caller's original checksum still decides acceptance.
        # Canonical's snapshot service intermittently answers 5xx; it has no
        # mirror, so the same snapshot URL is requested once more.
        # When the caller names the Debian source package and version, Launchpad's
        # librarian (which stores every primary-archive source file) is the last
        # transport for the same exact filename.
        if parsed.netloc == 'archive.ubuntu.com':
            mirrors = [urllib.parse.urlunsplit(parsed._replace(netloc='azure.archive.ubuntu.com'))]
        else:
            mirrors = [url]
        if source:
            package, version = source
            mirrors.append('https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/'
                           + '/'.join(urllib.parse.quote(part, safe='+~')
                                      for part in (package, version, urllib.parse.unquote(PurePosixPath(parsed.path).name))))
        try:
            urllib.request.urlretrieve(url, destination)
        except OSError as error:
            failure = error
            # Canonical's services answer 5xx during outages lasting minutes; when
            # every transport failed that way, the whole list is tried again after
            # a bounded wait. Other failures are final.
            for delay in (0, 60, 180):
                if delay:
                    if not (isinstance(failure, urllib.error.HTTPError) and failure.code >= 500):
                        break
                    print('SOURCE RETRY in %ds: %s' % (delay, failure), flush=True)
                    time.sleep(delay)
                for mirror in (mirrors if not delay else [url, *mirrors]):
                    print('SOURCE MIRROR ' + url + ' -> ' + mirror + ': ' + str(failure), flush=True)
                    try:
                        urllib.request.urlretrieve(mirror, destination)
                        return
                    except OSError as next_failure:
                        failure = next_failure
            raise failure
    elif (os.environ.get('GITHUB_ACTIONS') == 'true' and parsed.scheme == 'https' and not parsed.query
            and parsed.netloc in ('ftpmirror.gnu.org', 'musl.libc.org')):
        # GNU's redirector sends each request to a random volunteer mirror, some
        # of which serve certificates that do not verify or stale trees. The GNU
        # primary server and the kernel.org mirror carry the same exact path.
        # musl.libc.org (and its www.musl-libc.org alias, the same server) can be
        # unreachable from hosted runners for hours. Debian and Ubuntu keep the
        # unmodified release tarball as musl_<version>.orig.tar.gz. The caller's
        # original checksum still decides acceptance.
        failure = None
        if parsed.netloc == 'musl.libc.org':
            release = re.fullmatch(r'/releases/musl-([0-9.]+)\.tar\.gz', parsed.path)
            orig = 'musl_%s.orig.tar.gz' % release.group(1) if release else None
            candidates = (url,) + ((
                'https://deb.debian.org/debian/pool/main/m/musl/' + orig,
                'http://azure.archive.ubuntu.com/ubuntu/pool/universe/m/musl/' + orig) if orig else ())
        else:
            candidates = (url, 'https://ftp.gnu.org/gnu' + parsed.path,
                          'https://mirrors.kernel.org/gnu' + parsed.path)
        for candidate in candidates:
            if failure is not None:
                print('SOURCE MIRROR ' + url + ' -> ' + candidate + ': ' + str(failure), flush=True)
            try:
                urllib.request.urlretrieve(candidate, destination)
                return
            except OSError as error:
                failure = error
        raise failure
    elif os.environ.get('GITHUB_ACTIONS') == 'true' and parsed.scheme == 'https':
        # Upstream hosts (SourceForge redirectors in particular) intermittently
        # time out from hosted runners. A connection failure or 5xx requests the
        # same URL again after a bounded wait; any other answer is final, and the
        # caller's original checksum still decides acceptance.
        for delay in (60, 180, None):
            try:
                urllib.request.urlretrieve(url, destination)
                return
            except OSError as error:
                transient = (error.code >= 500 if isinstance(error, urllib.error.HTTPError)
                             else isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError)))
                if delay is None or not transient:
                    raise
                print('SOURCE RETRY in %ds: %s %s' % (delay, url, error), flush=True)
                time.sleep(delay)
    else:
        urllib.request.urlretrieve(url, destination)
