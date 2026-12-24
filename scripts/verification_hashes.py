"""Run-local, ordered SHA-256 reads for strict verification guard points.

Large guards use a small fixed process pool. Each request still opens and reads
every path; this module never caches a file's contents, digest, size, or mtime.
"""

import base64
import hashlib
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys


_PROCESS_LIMIT = 7
_PROCESS_THRESHOLD = 128


def _read_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _worker_main():
    """Serve JSON-line batches over stdin/stdout until the parent closes stdin."""
    source = sys.stdin.buffer
    sink = sys.stdout.buffer
    while line := source.readline():
        try:
            paths = json.loads(line)
            if not isinstance(paths, list) or not all(isinstance(item, str) for item in paths):
                raise ValueError('hash request must be a JSON array of paths')
            results = []
            for name in paths:
                try:
                    results.append({'digest': _read_digest(name)})
                except Exception as error:
                    results.append({
                        'exception': base64.b64encode(pickle.dumps(error, protocol=4)).decode('ascii'),
                        'type': type(error).__name__,
                        'text': str(error),
                    })
            response = {'results': results}
        except Exception as error:
            # Request/protocol errors are not file errors and are surfaced by
            # the parent as a worker failure.
            response = {'protocol_error': f'{type(error).__name__}: {error}'}
        sink.write(json.dumps(response, ensure_ascii=True, separators=(',', ':')).encode('utf-8') + b'\n')
        sink.flush()


class HashPool:
    """Context-managed ordered file hashing with at most seven child workers.

    ``hashes`` yields one digest per input path in the input order. A read
    exception is reconstructed and raised exactly when its path is reached.
    Small batches are read directly in the parent and do not start children.
    """

    def __init__(self):
        self._workers = []
        self._closed = False

    def __enter__(self):
        if self._closed:
            raise RuntimeError('HashPool is closed')
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
        return False

    def _start(self):
        if self._workers:
            return
        if self._closed:
            raise RuntimeError('HashPool is closed')
        try:
            for _ in range(_PROCESS_LIMIT):
                process = subprocess.Popen(
                    [sys.executable, '-B', str(Path(__file__).resolve()), '--hash-worker'],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    bufsize=-1)
                self._workers.append(process)
        except BaseException:
            self.close()
            raise

    def hashes(self, paths):
        """Yield fresh SHA-256 digests, preserving path and failure order."""
        names = tuple(os.fspath(path) for path in paths)
        if self._closed:
            raise RuntimeError('HashPool is closed')
        if len(names) < _PROCESS_THRESHOLD:
            for name in names:
                yield _read_digest(name)
            return

        self._start()
        width, extra = divmod(len(names), len(self._workers))
        chunks = []
        offset = 0
        for index in range(len(self._workers)):
            size = width + (index < extra)
            chunks.append(names[offset:offset + size])
            offset += size

        complete = False
        remaining = len(names)
        try:
            # Submit every coarse chunk before waiting for any response.
            for process, chunk in zip(self._workers, chunks):
                request = json.dumps(chunk, ensure_ascii=True, separators=(',', ':')).encode('utf-8') + b'\n'
                process.stdin.write(request)
                process.stdin.flush()

            for process, chunk in zip(self._workers, chunks):
                line = process.stdout.readline()
                if not line:
                    raise RuntimeError('Hash worker exited without a response')
                response = json.loads(line)
                if 'protocol_error' in response:
                    raise RuntimeError('Hash worker protocol failure: ' + response['protocol_error'])
                records = response.get('results')
                if not isinstance(records, list) or len(records) != len(chunk):
                    raise RuntimeError('Hash worker returned an invalid result batch')
                for record in records:
                    if 'exception' in record:
                        error = pickle.loads(base64.b64decode(record['exception']))
                        if not isinstance(error, BaseException):
                            raise RuntimeError('Hash worker returned a non-exception error')
                        raise error
                    digest = record.get('digest')
                    if not isinstance(digest, str) or len(digest) != 64:
                        raise RuntimeError('Hash worker returned an invalid digest')
                    remaining -= 1
                    # zip() may stop as soon as its other iterable ends without
                    # asking this generator for one more item. Mark the pool
                    # reusable before yielding the final digest.
                    if remaining == 0:
                        complete = True
                    yield digest
        finally:
            # If the consumer stops at an earlier mismatch/read error, workers
            # may still have buffered responses. Tear down the whole pool so
            # every child is drained and joined before the refusal escapes.
            if not complete:
                self.close()

    def close(self):
        if self._closed:
            return
        self._closed = True
        workers, self._workers = self._workers, []
        for process in workers:
            if process.stdin and not process.stdin.closed:
                try:
                    process.stdin.close()
                except OSError:
                    pass
        for process in workers:
            if process.stdout and not process.stdout.closed:
                try:
                    process.stdout.read()
                except OSError:
                    pass
        for process in workers:
            try:
                process.wait()
            finally:
                if process.stdin and not process.stdin.closed:
                    process.stdin.close()
                if process.stdout and not process.stdout.closed:
                    process.stdout.close()


if __name__ == '__main__' and sys.argv[1:] == ['--hash-worker']:
    _worker_main()
