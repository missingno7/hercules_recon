"""A reader that holds a file open for a moment must not make its replacement fail (it does on Windows)."""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import promote


class AtomicBytes(unittest.TestCase):
    def test_waits_for_a_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'ledger.json'
            path.write_bytes(b'old')
            reader = open(path, 'rb')
            timer = threading.Timer(.3, reader.close)
            timer.start()
            try:
                promote.atomic_bytes(path, b'new')
            finally:
                timer.join()
            self.assertEqual(path.read_bytes(), b'new')
            self.assertEqual(os.listdir(folder), ['ledger.json'])

    def test_a_lasting_refusal_is_raised(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'ledger.json'
            path.write_bytes(b'old')
            with mock.patch('promote.os.replace', side_effect=PermissionError), mock.patch('promote.time.sleep') as sleep:
                with self.assertRaises(PermissionError):
                    promote.atomic_bytes(path, b'new')
            self.assertEqual(path.read_bytes(), b'old')
            self.assertGreater(sleep.call_count, 3)


if __name__ == '__main__':
    unittest.main()
