from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ADDON_DIR = Path(__file__).resolve().parents[1]


class MigrationAssetsTests(unittest.TestCase):
    def test_copies_assets_via_repos_link_from_another_directory(self):
        with tempfile.TemporaryDirectory(prefix="migration test ") as temporary:
            root = Path(temporary)
            migration = root / "addon/records/migration"
            shutil.copytree(ADDON_DIR / "records/migration", migration)
            target = root / "repository target"
            editor = target / "scratch-editor"
            editor.mkdir(parents=True)
            (root / "addon/repos").symlink_to(target, target_is_directory=True)
            result = subprocess.run(
                ["bash", str(migration / "migrate.sh")],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            gui = editor / "packages/scratch-gui/src/lib/libraries/extensions"
            for name in ("jtmesh-small.png", "jtmesh.png", "jttello-small.png",
                         "jttello.png", "jtv2microbit-illustration.svg",
                         "jtv2microbit-small.svg", "jtv2microbit.png"):
                destination = gui / name.split("-")[0].split(".")[0] / name
                self.assertEqual(destination.read_bytes(), (migration / name).read_bytes())
            vm = editor / "packages/scratch-vm/src"
            for name in ("jthttp", "jtmesh", "jttello", "jtv2microbit"):
                self.assertEqual(
                    (vm / f"extensions/scratch3_{name}/index.js").read_bytes(),
                    (migration / f"scratch3_{name}-index.js").read_bytes(),
                )
            self.assertEqual((vm / "io/helper.js").read_bytes(), (migration / "io-helper.js").read_bytes())

    def test_missing_editor_does_not_create_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            migration = root / "addon/records/migration"
            migration.mkdir(parents=True)
            shutil.copyfile(ADDON_DIR / "records/migration/migrate.sh", migration / "migrate.sh")
            result = subprocess.run(
                ["bash", str(migration / "migrate.sh")],
                cwd=root, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("scratch-editor repository not found", result.stderr)
            self.assertFalse((root / "addon/repos").exists())
