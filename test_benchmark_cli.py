import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BenchmarkCLITests(unittest.TestCase):
    def test_partial_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"responses.json"
            p.write_text(json.dumps({"availability":'{"severity":"critical","category":"availability"}'}))
            result=json.loads(subprocess.check_output([sys.executable,"benchmark_cli.py",str(p)],text=True))
            self.assertEqual(result["correct"],1)
            self.assertEqual(len(result["missing"]),3)
            self.assertEqual(result["source"],"synthetic_offline_evaluation")
