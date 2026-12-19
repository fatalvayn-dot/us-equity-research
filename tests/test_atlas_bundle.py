from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.atlas_bundle import isolate, publish, NAMES


class BundleTests(TestCase):
    def test_query_and_offline_never_replace_daily(self):
        with TemporaryDirectory() as d:
            out = Path(d)
            old = out/"state.json"
            old.write_text('[{"id":"test"}]')
            with self.assertRaises(ValueError):
                isolate(out,None,False)
            self.assertEqual(isolate(out,None,True),old)
            with self.assertRaises(ValueError):
                isolate(out,out/"different",True)

    def test_rollback_after_one_file_installed(self):
        with TemporaryDirectory() as d:
            out = Path(d)
            for name in NAMES:
                (out/name).write_text("old")
            replace = Path.replace
            def fail_once(path,dest):
                if path.name == "atlas.json" and path.parent != out:
                    raise OSError("storage")
                return replace(path,dest)
            with patch.object(Path,"replace",fail_once), self.assertRaises(OSError):
                publish(out, {}, [], "new", {}, False)
            self.assertTrue(all((out/n).read_text()=="old" for n in NAMES))
