import os
from pathlib import Path
import select
import signal
import shutil
import subprocess
import tempfile
import time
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
        for name in ("build", "build-linked", "build-editor.sh", "start", "windows-npm.sh", "windows-npm.ps1", "windows-environment.ps1", "windows-stop.ps1",
                     "setup-windows-node.ps1"):
            shutil.copy2(ROOT / "scripts" / name, self.scripts / name)
        (self.scripts / "build-editor.sh").write_text(
            '#!/usr/bin/env bash\n'
            'echo editor-build >> "$CALLS"\n'
            'if [ "$EDITOR_BUILD_RESULT" = fail ]; then exit 1; fi\n'
        )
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
            'elif [ "$2" = "$STOP_HELPER" ]; then echo "Z:\\\\addon\\\\windows-stop.ps1";\n'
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
            STOP_HELPER=str(self.scripts / "windows-stop.ps1"),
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
        self.assertEqual([line.split()[-1] for line in calls], ["editor-build", "clean", "fetch", "compile", "package"])
        self.assertTrue(all(self.environment["WINDOWS_REPO"] in line for line in calls[1:]))
        self.assertIn(str(self.desktop), (self.root / "paths").read_text().splitlines())
        log = self.addon / "logs/build_scratch-desktop.log"
        self.assertIn("mock stderr:", log.read_text())
        self.environment["FAIL_ACTION"] = "fetch"
        (self.root / "calls").unlink()
        result = self.run_command("build", "desktop")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fetch failed", result.stderr)
        self.assertEqual([line.split()[-1] for line in (self.root / "calls").read_text().splitlines()], ["editor-build", "clean", "fetch"])
        self.assertNotIn("completed successfully", log.read_text())
        log.unlink()
        log.mkdir()
        (self.root / "calls").unlink()
        result = self.run_command("build")
        self.assertIn("Could not write build log", result.stderr)
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build"])
        (self.root / "calls").unlink()
        self.environment["EDITOR_BUILD_RESULT"] = "fail"
        result = self.run_command("build")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scratch-editor build failed", result.stderr)
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build"])

    def test_editor_builds_workspaces_before_linking(self):
        shutil.copy2(ROOT / "scripts/build-editor.sh", self.scripts / "build-editor.sh")
        editor = self.desktop.parent / "scratch-editor"
        editor.mkdir()
        (editor / "package.json").write_text("{}")
        (editor / ".gitignore").write_text("node_modules/\ndist/\n")
        subprocess.run(["git", "init", "-q", str(editor)], check=True)
        (editor / "node_modules/.bin").mkdir(parents=True)
        (editor / "node_modules/.bin/webpack.cmd").touch()
        (editor / "node_modules/.package-lock.json").write_text("{}")
        packages = ("task-herder", "scratch-storage", "scratch-svg-renderer", "scratch-paint",
                    "scratch-render", "scratch-vm", "scratch-gui")
        for package in packages:
            target = editor / "packages" / package
            target.mkdir(parents=True)
            link = editor / "node_modules/@scratch" / package
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(target, target_is_directory=True)
        (editor / "packages/scratch-gui/package.json").write_text("{}")
        self.environment.update(EDITOR=str(editor), DESKTOP=str(self.desktop))
        self.mock("powershell.exe", (
            'if [[ "$*" == *"-Action build-info" ]]; then printf "%064d\\r\\n" "${MOCK_BUILD_INFO:-0}"; exit 0; fi\n'
            'printf "%s\\n" "$*" >> "$CALLS"\n'
            'if [[ "$*" == *"-Action $FAIL_ACTION" ]] && [ -n "$FAIL_ACTION" ]; then exit 7; fi\n'
            'if [[ "$*" == *"-Action gui-dist" ]]; then '
            'mkdir -p "$EDITOR/packages/scratch-gui/dist"; '
            'touch "$EDITOR/packages/scratch-gui/dist/scratch-gui.js"; '
            'if [ -n "$MUTATE_INPUT" ]; then echo changed >> "$EDITOR/new-source.js"; fi; fi\n'
            'if [[ "$*" == *"-Action gui-link" ]] && [ -z "$MOCK_BAD_LINK" ]; then '
            'mkdir -p "$DESKTOP/node_modules/@scratch"; '
            'if [ ! -e "$DESKTOP/node_modules/@scratch/scratch-gui" ]; then '
            'ln -s "$EDITOR/packages/scratch-gui" "$DESKTOP/node_modules/@scratch/scratch-gui"; fi; fi'
        ))
        result = self.run_command("build-editor.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual(
            [call.split()[-1] for call in calls],
            ["workspace-build"] * 6 + ["gui-clean", "gui-dist", "gui-register", "gui-link"],
        )
        self.assertEqual(
            [call.split("-Workspace ")[1].split()[0] for call in calls[:6]],
            [f"@scratch/{name}" for name in packages[:6]],
        )
        self.assertEqual((self.desktop / "node_modules/@scratch/scratch-gui").resolve(),
                         (editor / "packages/scratch-gui").resolve())

        (self.root / "calls").unlink()
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("skipping the editor build", result.stdout)
        self.assertFalse((self.root / "calls").exists())

        (editor / "new-source.js").write_text("new source")
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        subprocess.run(["git", "-C", str(editor), "add", "new-source.js"], check=True)
        (self.root / "calls").unlink()
        (editor / "new-source.js").write_text("modified tracked source")
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "new-source.js").unlink()
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "packages/scratch-gui/dist/scratch-gui.js").write_text("modified output")
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "packages/scratch-gui/dist/scratch-gui.js").unlink()
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "node_modules/.package-lock.json").write_text('{"installed":true}')
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "packages/scratch-gui/dist/extra.js").write_text("extra output")
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        (editor / "packages/scratch-gui/dist/extra.js").unlink()
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        self.environment["MOCK_BUILD_INFO"] = "1"
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("-Action workspace-build", (self.root / "calls").read_text())

        (self.root / "calls").unlink()
        self.environment["MUTATE_INPUT"] = "yes"
        result = self.run_command("build-editor.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inputs changed during the build", result.stderr)
        self.assertFalse((self.addon / "logs/build_scratch-editor.state").exists())
        self.environment["MUTATE_INPUT"] = ""

        (self.root / "calls").unlink()
        self.environment["FAIL_ACTION"] = "gui-dist"
        result = self.run_command("build-editor.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("gui-dist failed", result.stderr)
        self.assertNotIn("gui-register", (self.root / "calls").read_text())
        self.assertNotIn("desktop-build", (self.root / "calls").read_text())
        self.assertFalse((self.addon / "logs/build_scratch-editor.state").exists())

        (self.desktop / "node_modules/@scratch/scratch-gui").unlink()
        (self.root / "calls").unlink()
        self.environment.update(FAIL_ACTION="", MOCK_BAD_LINK="yes")
        result = self.run_command("build-editor.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Desktop does not resolve to the built scratch-editor GUI", result.stderr)
        self.assertNotIn("desktop-build", (self.root / "calls").read_text())

        self.environment["MOCK_BAD_LINK"] = ""
        (editor / "node_modules/.package-lock.json").unlink()
        result = self.run_command("build-editor.sh", "--if-needed")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("installation marker is missing", result.stdout)
        self.assertFalse((self.addon / "logs/build_scratch-editor.state").exists())

    def test_start_passes_rebuild_option_to_editor(self):
        helper = self.scripts / "build-editor.sh"
        helper.write_text('#!/usr/bin/env bash\nprintf "editor:%s\\n" "$*" >> "$CALLS"\n')
        for path in ("dist/main/main.js", "dist/renderer/index.html"):
            output = self.desktop / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.touch()
        result = self.run_command("start")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "calls").read_text().splitlines()[0], "editor:--if-needed")
        (self.root / "calls").unlink()
        result = self.run_command("start", "desktop", "--rebuild")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "calls").read_text().splitlines()[0], "editor:")

    def test_start_reports_progress_before_editor_check_finishes(self):
        helper = self.scripts / "build-editor.sh"
        helper.write_text(
            '#!/usr/bin/env bash\n'
            'touch "$ENTERED"\n'
            'while [ ! -e "$RELEASE" ]; do sleep 0.05; done\n'
        )
        self.environment.update(ENTERED=str(self.root / "entered"), RELEASE=str(self.root / "release"))
        process = subprocess.Popen(
            ["bash", str(self.scripts / "start")],
            env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            for _ in range(100):
                if (self.root / "entered").exists():
                    break
                time.sleep(0.05)
            else:
                self.fail("editor check did not start")
            ready, _, _ = select.select([process.stdout], [], [], 2)
            self.assertTrue(ready, "no progress message while the editor check was running")
            self.assertIn("checking the editor build", process.stdout.readline())
            self.assertIsNone(process.poll())
        finally:
            (self.root / "release").touch()
            process.communicate(timeout=10)

    def test_build_linked_rejects_missing_workspace_and_invalid_arguments(self):
        self.assertEqual(self.run_command("build-linked", "--help").returncode, 0)
        self.assertNotEqual(self.run_command("build-linked", "extra").returncode, 0)
        shutil.copy2(ROOT / "scripts/build-editor.sh", self.scripts / "build-editor.sh")
        result = self.run_command("build-linked")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scratch-editor repository not found", result.stderr)
        self.assertFalse((self.root / "calls").exists())

    def test_start_builds_editor_and_fetches_missing_assets(self):
        result = self.run_command("start")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual(calls[0], "editor-build")
        self.assertTrue(calls[1].endswith("-Action fetch"))
        self.assertTrue(calls[2].endswith("-Action start"))
        for path in ("dist/main/main.js", "dist/renderer/index.html"):
            output = self.desktop / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.touch()
        (self.root / "calls").unlink()
        result = self.run_command("start", "desktop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len((self.root / "calls").read_text().splitlines()), 2)
        self.environment["FAIL_ACTION"] = "start"
        result = self.run_command("start")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scratch-desktop start failed", result.stderr)
        self.environment["FAIL_ACTION"] = ""
        (self.desktop / "dist/renderer/index.html").unlink()
        self.environment["FAIL_ACTION"] = "fetch"
        (self.root / "calls").unlink()
        result = self.run_command("start")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("asset fetch failed", result.stderr)
        self.assertNotIn("-Action start", (self.root / "calls").read_text())
        self.environment["EDITOR_BUILD_RESULT"] = "fail"
        (self.root / "calls").unlink()
        result = self.run_command("start")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scratch-editor build failed", result.stderr)
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build"])

    def test_ctrl_c_stops_windows_start_and_returns_130(self):
        for path in ("dist/main/main.js", "dist/renderer/index.html"):
            output = self.desktop / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.touch()
        self.mock("powershell.exe", (
            'if [[ "$*" == *windows-stop.ps1* ]]; then echo stop >> "$CALLS"; exit 0; fi\n'
            'echo started >> "$CALLS"\n'
            'for ((i = 0; i < 50; i++)); do sleep 0.1; done'
        ))
        process = subprocess.Popen(
            ["bash", str(self.scripts / "start")],
            env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            for _ in range(100):
                if (self.root / "calls").exists() and "started" in (self.root / "calls").read_text():
                    break
                time.sleep(0.05)
            else:
                self.fail("mock Windows npm did not start")
            os.kill(process.pid, signal.SIGINT)
            stdout, stderr = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 130, stdout + stderr)
            self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build", "started", "stop"])
            self.assertNotIn("scratch-desktop start failed", stderr)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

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
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build"])
        (self.root / "calls").unlink()
        self.environment["FAIL_PATH"] = ""
        self.environment["WINDOWS_REPO"] = r"\\wsl.localhost\Ubuntu\repository"
        result = self.run_command("build")
        self.assertIn("requires a repository on a Windows drive", result.stdout)
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["editor-build"])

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
            (root / "npm.cmd").write_bytes(
                b"@echo off\r\necho mock npm %*\r\necho NODE_ENV=%NODE_ENV%\r\nexit /b 7\r\n"
            )
            windows_root = subprocess.check_output(["wslpath", "-w", str(root)], text=True).strip()
            environment = os.environ.copy()
            environment["JTS_TEST_ROOT"] = windows_root
            environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_ROOT"]))
            for action, expected, node_env in (
                ("start", "start", "development"),
                ("compile", "run compile", "production"),
                ("install", "install --foreground-scripts", None),
                ("clean", "run clean", None),
            ):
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
                    if node_env:
                        self.assertIn(f"NODE_ENV={node_env}", result.stdout)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_build_info_hashes_environment_without_disclosing_it(self):
        windows_temp = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", "[Console]::Write($env:TEMP)"], text=True,
        )
        temporary_parent = subprocess.check_output(["wslpath", "-u", windows_temp], text=True).strip()
        with tempfile.TemporaryDirectory(prefix="jtScratch info ", dir=temporary_parent) as temporary:
            root = Path(temporary)
            for name in ("windows-npm.ps1", "windows-environment.ps1"):
                shutil.copyfile(ROOT / "scripts" / name, root / name)
            (root / "version.cmd").write_bytes(b"@echo off\r\necho mock-version\r\n")
            environment = os.environ.copy()
            environment["JTS_TEST_ROOT"] = subprocess.check_output(
                ["wslpath", "-w", str(root)], text=True,
            ).strip()
            environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_ROOT"]))
            outputs = []
            for value in ("one", "one", "two"):
                command = (
                    f"$env:JTS_TEST_VALUE = '{value}'; "
                    "function Get-Command { param($Name, $CommandType) "
                    "return @{ Source = (Join-Path $env:JTS_TEST_ROOT 'version.cmd') } }; "
                    "& (Join-Path $env:JTS_TEST_ROOT 'windows-npm.ps1') "
                    "-Directory $env:JTS_TEST_ROOT -Action build-info; exit $LASTEXITCODE"
                )
                result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                    env=environment, capture_output=True, text=True, errors="replace",
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertRegex(result.stdout.strip(), r"^[0-9a-f]{64}$")
                outputs.append(result.stdout.strip())
            self.assertEqual(outputs[0], outputs[1])
            self.assertNotEqual(outputs[0], outputs[2])

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_gui_register_rejects_an_existing_global_package(self):
        windows_temp = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", "[Console]::Write($env:TEMP)"], text=True,
        )
        temporary_parent = subprocess.check_output(["wslpath", "-u", windows_temp], text=True).strip()
        with tempfile.TemporaryDirectory(prefix="jtScratch link ", dir=temporary_parent) as temporary:
            root = Path(temporary)
            for name in ("windows-npm.ps1", "windows-environment.ps1"):
                shutil.copyfile(ROOT / "scripts" / name, root / name)
            (root / "packages/scratch-gui").mkdir(parents=True)
            (root / "global/@scratch/scratch-gui").mkdir(parents=True)
            (root / "npm.cmd").write_bytes(
                b'@echo off\r\nif "%1"=="root" (echo %JTS_TEST_ROOT%\\global& exit /b 0)\r\n'
                b'echo unexpected link\r\nexit /b 0\r\n'
            )
            environment = os.environ.copy()
            environment["JTS_TEST_ROOT"] = subprocess.check_output(
                ["wslpath", "-w", str(root)], text=True,
            ).strip()
            environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_ROOT"]))
            command = (
                "function Get-Command { param($Name, $CommandType) "
                "if ($Name -eq 'npm.cmd') { return @{ Source = (Join-Path $env:JTS_TEST_ROOT 'npm.cmd') } } }; "
                "& (Join-Path $env:JTS_TEST_ROOT 'windows-npm.ps1') "
                "-Directory $env:JTS_TEST_ROOT -Action gui-register; exit $LASTEXITCODE"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                env=environment, capture_output=True, text=True, errors="replace",
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("already exists and does not point to", result.stderr)
            self.assertNotIn("unexpected link", result.stdout)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_stop_preserves_electron_and_unrelated_processes(self):
        helper = subprocess.check_output(
            ["wslpath", "-w", str(ROOT / "scripts/windows-stop.ps1")], text=True,
        ).strip()
        environment = os.environ.copy()
        environment["JTS_TEST_STOP"] = helper
        environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_STOP"]))
        command = (
            "$token = 'jtScratch-start-test123'; $date = Get-Date; "
            "$global:JTS_ITEMS = @("
            "[pscustomobject]@{ProcessId=100; ParentProcessId=1; Name='node.exe'; "
            "CommandLine=\"node scripts/start.js --jtScratch-start=$token\"; CreationDate=$date},"
            "[pscustomobject]@{ProcessId=101; ParentProcessId=100; Name='cmd.exe'; "
            "CommandLine='electron'; CreationDate=$date},"
            "[pscustomobject]@{ProcessId=102; ParentProcessId=101; Name='electron.exe'; "
            "CommandLine='electron'; CreationDate=$date},"
            "[pscustomobject]@{ProcessId=103; ParentProcessId=102; Name='node.exe'; "
            "CommandLine='renderer'; CreationDate=$date},"
            "[pscustomobject]@{ProcessId=104; ParentProcessId=1; Name='node.exe'; "
            "CommandLine='unrelated'; CreationDate=$date},"
            "[pscustomobject]@{ProcessId=105; ParentProcessId=1; Name='node.exe'; "
            "CommandLine=\"npm start --jtScratch-start=$token\"; CreationDate=$date}); "
            "$global:JTS_STOPPED = [System.Collections.Generic.List[int]]::new(); "
            "function Get-CimInstance { param($ClassName, $Filter); "
            "if ($Filter) { $id = [int]($Filter -replace 'ProcessId = ', ''); "
            "return $global:JTS_ITEMS | Where-Object { $_.ProcessId -eq $id } }; return $global:JTS_ITEMS }; "
            "Remove-Item Alias:kill; "
            "function kill { [CmdletBinding()] param([int]$Id); $global:JTS_STOPPED.Add($Id) }; "
            "& $env:JTS_TEST_STOP -StartToken $token; "
            "$actual = ($global:JTS_STOPPED | Sort-Object) -join ','; "
            "if ($actual -ne '100,101,105') { Write-Error \"Unexpected stopped processes: $actual\"; exit 1 }"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            env=environment, capture_output=True, text=True, errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        missing = (
            "function Get-CimInstance { return @() }; "
            "& $env:JTS_TEST_STOP -StartToken jtScratch-start-test123"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", missing],
            env=environment, capture_output=True, text=True, errors="replace",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No Windows start process found", result.stderr)


if __name__ == "__main__":
    unittest.main()
