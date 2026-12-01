import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WindowsCommandsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="jtScratch test ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.addon = self.root / "jtScratch"
        self.scripts = self.addon / "scripts"
        self.scripts.mkdir(parents=True)
        for name in ("build", "start", "windows-npm.sh", "windows-npm.ps1", "setup-windows-node.ps1"):
            shutil.copy2(ROOT / "scripts" / name, self.scripts / name)
        self.desktop = self.root / "repository target" / "scratch-desktop"
        self.desktop.mkdir(parents=True)
        (self.addon / "repos").symlink_to(self.desktop.parent, target_is_directory=True)
        (self.desktop / "package.json").write_text("{}")
        binary = self.desktop / "node_modules/.bin"
        binary.mkdir(parents=True)
        for name in ("rimraf.cmd", "electron-builder.cmd"):
            (binary / name).touch()
        self.commands = self.root / "commands"
        self.commands.mkdir()
        self.mock("wslpath", (
            'echo "$2" >> "$PATHS"\n'
            'if [ "$2" = "$FAIL_PATH" ]; then exit 1; fi\n'
            'if [ "$2" = "$HELPER" ]; then echo "Z:\\\\addon\\\\windows-npm.ps1";\n'
            'elif [ "$2" = "$SETUP_HELPER" ]; then echo "Z:\\\\addon\\\\setup-windows-node.ps1";\n'
            'else printf "%s\\n" "$WINDOWS_REPO"; fi'
        ))
        self.mock("powershell.exe", (
            'printf "%s\\n" "$*" >> "$CALLS"\n'
            'echo "mock stdout: $*"\n'
            'echo "mock stderr: $*" >&2\n'
            'for argument in "$@"; do last="$argument"; done\n'
            'if [ "$FAIL_ACTION" = "$last" ]; then exit 7; fi'
        ))
        self.environment = os.environ.copy()
        self.environment.update(
            ETROBO_ADDON=str(self.root), ETROBO_OS="win",
            PATH=f"{self.commands}{os.pathsep}{self.environment['PATH']}",
            HELPER=str(self.scripts / "windows-npm.ps1"),
            SETUP_HELPER=str(self.scripts / "setup-windows-node.ps1"),
            WINDOWS_REPO=r"C:\repository target\scratch-desktop",
            CALLS=str(self.root / "calls"), PATHS=str(self.root / "paths"),
            FAIL_ACTION="", FAIL_PATH="",
        )

    def mock(self, name, body):
        path = self.commands / name
        path.write_text(f"#!/usr/bin/env bash\n{body}\n")
        path.chmod(0o755)

    def run_command(self, name, *args):
        return subprocess.run(
            ["bash", str(self.scripts / name), *args],
            env=self.environment, capture_output=True, text=True,
        )

    def test_build_uses_windows_actions_and_logs_failures(self):
        result = self.run_command("build")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual([line.split()[-1] for line in calls], ["clean", "fetch", "compile", "package"])
        self.assertTrue(all(self.environment["WINDOWS_REPO"] in line for line in calls))
        self.assertIn(str(self.desktop), (self.root / "paths").read_text().splitlines())
        log = self.addon / "logs/build_scratch-desktop.log"
        self.assertIn("mock stderr:", log.read_text())
        self.environment["FAIL_ACTION"] = "fetch"
        (self.root / "calls").unlink()
        result = self.run_command("build", "desktop")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fetch failed", result.stderr)
        self.assertEqual([line.split()[-1] for line in (self.root / "calls").read_text().splitlines()], ["clean", "fetch"])
        self.assertNotIn("completed successfully", log.read_text())
        log.unlink()
        log.mkdir()
        (self.root / "calls").unlink()
        result = self.run_command("build")
        self.assertIn("Could not write build log", result.stderr)
        self.assertFalse((self.root / "calls").exists())

    def test_start_builds_missing_outputs_and_checks_result(self):
        build = self.scripts / "build"
        build.write_text(
            '#!/usr/bin/env bash\n'
            'echo build >> "$CALLS"\n'
            'if [ "$BUILD_RESULT" = fail ]; then exit 1; fi\n'
            'if [ "$BUILD_RESULT" = incomplete ]; then exit 0; fi\n'
            'mkdir -p "$ETROBO_ADDON/jtScratch/repos/scratch-desktop/dist/main" '
            '"$ETROBO_ADDON/jtScratch/repos/scratch-desktop/dist/renderer"\n'
            'touch "$ETROBO_ADDON/jtScratch/repos/scratch-desktop/dist/main/main.js" '
            '"$ETROBO_ADDON/jtScratch/repos/scratch-desktop/dist/renderer/index.html"\n'
        )
        build.chmod(0o755)
        self.environment["BUILD_RESULT"] = ""
        result = self.run_command("start")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual(calls[0], "build")
        self.assertTrue(calls[1].endswith("-Action start"))
        (self.root / "calls").unlink()
        result = self.run_command("start", "desktop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len((self.root / "calls").read_text().splitlines()), 1)
        self.environment["FAIL_ACTION"] = "start"
        result = self.run_command("start")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scratch-desktop start failed", result.stderr)
        self.environment["FAIL_ACTION"] = ""
        (self.desktop / "dist/renderer/index.html").unlink()
        for outcome in ("fail", "incomplete"):
            self.environment["BUILD_RESULT"] = outcome
            (self.root / "calls").unlink()
            result = self.run_command("start")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((self.root / "calls").read_text().splitlines(), ["build"])

    def test_invalid_targets_missing_dependencies_and_path_failures(self):
        for name in ("build", "start"):
            for args in (("devserv",), ("unknown",), ("desktop", "extra")):
                result = self.run_command(name, *args)
                self.assertNotEqual(result.returncode, 0)
            (self.desktop / "node_modules/.bin/rimraf.cmd").unlink()
            result = self.run_command(name)
            self.assertIn("Windows scratch-desktop dependencies are missing", result.stderr)
            (self.desktop / "node_modules/.bin/rimraf.cmd").touch()
        self.environment["FAIL_PATH"] = str(self.desktop)
        result = self.run_command("build")
        self.assertIn("Could not convert", result.stdout)
        self.assertFalse((self.root / "calls").exists())
        self.environment["FAIL_PATH"] = ""
        self.environment["WINDOWS_REPO"] = r"\\wsl.localhost\Ubuntu\repository"
        result = self.run_command("build")
        self.assertIn("requires a repository on a Windows drive", result.stdout)
        self.assertFalse((self.root / "calls").exists())

    def test_install_uses_windows_npm_for_existing_repositories(self):
        for name in ("scratch-editor", "scratch-desktop", "s3h"):
            repository = self.desktop.parent / name
            if name == "scratch-desktop":
                shutil.rmtree(repository / "node_modules")
            subprocess.run(["git", "init", "-q", str(repository)], check=True)
        s3h_bin = self.desktop.parent / "s3h/node_modules/.bin"
        s3h_bin.mkdir(parents=True)
        (s3h_bin / "rimraf").touch()
        (self.desktop.parent / "scratch-editor/.nvmrc").write_text("20\n")
        nvm = self.root / "nvm"
        nvm.mkdir()
        (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
        self.mock("sudo", "exit 0")
        self.mock("dpkg", "echo i386")
        self.mock("npm", 'echo linux-npm >> "$CALLS"\nexit 1')
        self.environment["NVM_DIR"] = str(nvm)
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/install"), "--no-clone"],
            env=self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual(len(calls), 3)
        self.assertIn("setup-windows-node.ps1", calls[0])
        self.assertTrue(all(line.endswith("-Action install") for line in calls[1:]))
        self.assertNotIn("linux-npm", "\n".join(calls))
        linux_bin = self.desktop / "node_modules/.bin"
        linux_bin.mkdir(parents=True)
        (linux_bin / "rimraf").touch()
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/install"), "--no-clone"],
            env=self.environment, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("may be for Linux", result.stderr)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_helper_runs_npm_cmd_and_preserves_failure(self):
        windows_temp = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command",
             "[Console]::OutputEncoding = [Text.Encoding]::UTF8; [Console]::Write($env:TEMP)"],
            text=True,
        )
        temporary_parent = subprocess.check_output(["wslpath", "-u", windows_temp], text=True).strip()
        with tempfile.TemporaryDirectory(prefix="jtScratch npm ", dir=temporary_parent) as temporary:
            root = Path(temporary)
            for name in ("windows-npm.ps1", "windows-environment.ps1"):
                shutil.copyfile(ROOT / "scripts" / name, root / name)
            (root / "npm.cmd").write_bytes(b"@echo off\r\necho mock npm %*\r\nexit /b 7\r\n")
            windows_root = subprocess.check_output(["wslpath", "-w", str(root)], text=True).strip()
            environment = os.environ.copy()
            environment["JTS_TEST_ROOT"] = windows_root
            environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_ROOT"]))
            for action, expected in (("start", "start"), ("install", "install --foreground-scripts"), ("clean", "run clean")):
                with self.subTest(action=action):
                    command = (
                        "function Get-Command { param($Name, $CommandType) "
                        "if ($Name -eq 'npm.cmd') { return @{ Source = (Join-Path $env:JTS_TEST_ROOT 'npm.cmd') } } }; "
                        "& (Join-Path $env:JTS_TEST_ROOT 'windows-npm.ps1') "
                        f"-Directory $env:JTS_TEST_ROOT -Action {action}; exit $LASTEXITCODE"
                    )
                    result = subprocess.run(
                        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                        env=environment, capture_output=True, text=True, errors="replace",
                    )
                    self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
                    self.assertIn(f"mock npm {expected}", result.stdout)


if __name__ == "__main__":
    unittest.main()
