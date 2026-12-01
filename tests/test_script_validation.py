import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest


ADDON_DIR = Path(__file__).resolve().parents[1]


class ScriptValidationTests(unittest.TestCase):
    def test_addonman_marks_activation_source(self):
        manager = ADDON_DIR.parent / "scripts/addonman"
        if not manager.is_file():
            self.skipTest("addonman is not available")
        with tempfile.TemporaryDirectory(prefix="jtScratch tests ") as temporary:
            root = Path(temporary)
            scripts = root / "jtScratch/scripts"
            scripts.mkdir(parents=True)
            launcher = scripts / "jtScratch"
            launcher.write_text(
                '#!/usr/bin/env bash\n'
                'printf "%s %s" "$ETROBO_ADDON_ACTIVATION_SOURCE" "$*" > "$CALLS"\n'
            )
            launcher.chmod(0o755)
            commands = root / "commands"
            commands.mkdir()
            for name, body in (
                ("x-terminal-emulator", 'exec bash -c "$4"'),
                ("powershell.exe", 'printf "Ubuntu\\n"'),
                ("wt.exe", 'exec bash -c "$9"'),
            ):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), CALLS=str(root / "calls"),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )
            for os_name in ("linux", "win"):
                environment["ETROBO_OS"] = os_name
                for mode in ("shell", "terminal"):
                    with self.subTest(os=os_name, mode=mode):
                        (root / "calls").unlink(missing_ok=True)
                        result = subprocess.run(
                            ["bash", str(manager), "open", "jtScratch", mode],
                            env=environment, capture_output=True, text=True,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual((root / "calls").read_text(), "addonman activate")

    def test_no_clone_installs_tools_and_reports_incomplete_setup_once(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            addon.mkdir()
            commands = root / "commands"
            commands.mkdir()
            calls = root / "calls"
            for name, body in (
                ("sudo", 'echo "sudo $*" >> "$CALLS"'),
                ("dpkg", "echo i386"),
                ("npm", 'echo "npm $*" >> "$CALLS"'),
            ):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text(
                'nvm() { echo "nvm $*" >> "$CALLS"; }\n'
            )
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root),
                ETROBO_USERPROFILE=str(root),
                NVM_DIR=str(nvm),
                ETROBO_OS="linux",
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
                CALLS=str(calls),
                no_clone="inherited",
                incomplete="inherited",
                node_ready="inherited",
            )
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 10)
            self.assertEqual(result.stderr.splitlines().count("  jtScratch install"), 1)
            self.assertIn("ACTION REQUIRED", result.stderr)
            self.assertIn("append its absolute path to the command", result.stderr)
            self.assertFalse((addon / "repos").is_symlink())
            self.assertFalse((root / "jtScratchRepos").exists())

            target = root / "existing repos 'quoted'"
            (addon / "repos").symlink_to(os.path.relpath(target, addon), target_is_directory=True)
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 10)
            command = next(line for line in result.stderr.splitlines() if line.startswith("  jtScratch install "))
            self.assertEqual(shlex.split(command), ["jtScratch", "install", str(target)])
            self.assertFalse(target.exists())

            target.mkdir()
            editor = target / "scratch-editor"
            subprocess.run(["git", "init", "-q", str(editor)], check=True)
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 10)
            self.assertEqual(result.stderr.count("  jtScratch install "), 1)
            command = next(line for line in result.stderr.splitlines() if line.startswith("  jtScratch install "))
            self.assertEqual(shlex.split(command), ["jtScratch", "install", str(target)])
            self.assertIn("existing repository link target", result.stderr)
            self.assertIn(".nvmrc", result.stderr)
            self.assertNotIn("nvm install", calls.read_text())
            self.assertNotIn("npm ", calls.read_text())
            self.assertIn("wine64", calls.read_text())
            self.assertFalse((target / "scratch-desktop").exists())
            self.assertFalse((target / "s3h").exists())
            self.assertEqual((addon / "repos").resolve(), target)

            before = calls.read_text()
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone", str(root / "other")],
                env=environment, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("already points to a different directory", result.stderr)
            self.assertEqual(calls.read_text(), before)

            (editor / ".nvmrc").write_text("20\n")
            for name in ("scratch-desktop", "s3h"):
                subprocess.run(["git", "init", "-q", str(target / name)], check=True)
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("nvm install 20", calls.read_text())
            self.assertEqual(calls.read_text().count("npm install"), 3)
            self.assertIn("Installing packages required", (addon / "logs/install_scratch-desktop.log").read_text())
            (addon / "repos").unlink()
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone", str(target)],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((addon / "repos").resolve(), target)

    def test_addonman_starts_shell_when_repositories_are_missing(self):
        manager = ADDON_DIR.parent / "scripts/addonman"
        if not manager.is_file():
            self.skipTest("addonman is not available")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            scripts = addon / "scripts"
            scripts.mkdir(parents=True)
            for name in ("jtScratch", "activate", "install"):
                wrapper = scripts / name
                script = shlex.quote(str(ADDON_DIR / "scripts" / name))
                wrapper.write_text(f'#!/bin/sh\nexec /bin/bash {script} "$@"\n')
                wrapper.chmod(0o755)
            commands = root / "commands"
            commands.mkdir()
            for name, body in (
                ("sudo", 'if [ -n "$FAIL_SUDO" ]; then exit 1; fi'),
                ("dpkg", "echo i386"),
                ("git", "exit 0"),
                ("bash", 'printf "%s\\n%s\\n%s\\n" "$PWD" "$ETROBO_ADDON_JTSCRATCH_ACTIVATION" "$*" > "$SHELL_CAPTURE"'),
            ):
                command = commands / name
                command.write_text(f"#!/bin/sh\n{body}\n")
                command.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
            capture = root / "shell-capture"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_USERPROFILE=str(root),
                ETROBO_OS="linux", NVM_DIR=str(nvm), SHELL_CAPTURE=str(capture),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}", FAIL_SUDO="",
            )
            result = subprocess.run(
                ["/bin/bash", str(manager), "open", "jtScratch", "shell"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(capture.read_text().splitlines(), [str(addon), "activated", "-i"])
            self.assertEqual(result.stderr.splitlines().count("  jtScratch install"), 1)
            self.assertIn("ACTION REQUIRED", result.stderr)
            self.assertIn("append its absolute path to the command", result.stderr)
            self.assertIn("without activating a Node.js version", result.stderr)
            self.assertFalse((addon / "repos").exists())

            capture.unlink()
            environment["FAIL_SUDO"] = "fail"
            result = subprocess.run(
                ["/bin/bash", str(manager), "open", "jtScratch", "shell"],
                env=environment, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not update the APT package lists", result.stderr)
            self.assertFalse(capture.exists())

    def test_partial_activation_uses_available_node_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            editor = addon / "repos/scratch-editor"
            editor.mkdir(parents=True)
            (editor / ".nvmrc").write_text("20\n")
            scripts = addon / "scripts"
            scripts.mkdir()
            installer = scripts / "install"
            installer.write_text('#!/bin/sh\necho "Repository setup is incomplete." >&2\nexit 10\n')
            installer.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text('nvm() { export NODE_SWITCHED="yes"; }\n')
            commands = root / "commands"
            commands.mkdir()
            shell = commands / "bash"
            shell.write_text(
                '#!/bin/sh\nprintf "%s\\n%s\\n%s\\n" "$PWD" '
                '"$ETROBO_ADDON_JTSCRATCH_ACTIVATION" "$NODE_SWITCHED" > "$SHELL_CAPTURE"\n'
            )
            shell.chmod(0o755)
            capture = root / "shell-capture"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_OS="linux", NVM_DIR=str(nvm),
                ETROBO_ADDON_ACTIVATION_SOURCE="addonman", SHELL_CAPTURE=str(capture),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )
            result = subprocess.run(
                ["/bin/bash", str(ADDON_DIR / "scripts/activate")],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(capture.read_text().splitlines(), [str(addon), "activated", "yes"])
            self.assertIn("Repository setup is incomplete.", result.stderr)

    def test_activation_passes_no_clone_only_for_managed_launches(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            scripts = root / "jtScratch/scripts"
            scripts.mkdir(parents=True)
            installer = scripts / "install"
            installer.write_text('#!/usr/bin/env bash\nprintf "%s" "$*" > "$CALLS"\nexit 1\n')
            installer.chmod(0o755)
            calls = root / "calls"
            environment = os.environ.copy()
            environment.update(ETROBO_ADDON=str(root), CALLS=str(calls))
            for source, expected in (("addonman", "--no-clone"), ("workspace", "--no-clone"), ("", "")):
                environment["ETROBO_ADDON_ACTIVATION_SOURCE"] = source
                result = subprocess.run(
                    ["bash", str(ADDON_DIR / "scripts/activate")],
                    env=environment, capture_output=True, text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(calls.read_text(), expected)

    def test_normal_install_clones_missing_repositories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "jtScratch").mkdir()
            commands = root / "commands"
            commands.mkdir()
            git = shutil.which("git")
            for name, body in (
                ("sudo", "exit 0"),
                ("dpkg", "echo i386"),
                ("npm", "exit 0"),
                ("git", (
                    'if [ "$1" == "clone" ]; then\n'
                    '  echo "$2" >> "$CALLS"\n'
                    '  mkdir -p "$3/.git"\n'
                    '  if [ "${3##*/}" == "scratch-editor" ]; then echo 20 > "$3/.nvmrc"; fi\n'
                    '  exit 0\n'
                    'fi\n'
                    f'exec "{git}" "$@"'
                )),
            ):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), NVM_DIR=str(nvm), ETROBO_OS="linux",
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
                CALLS=str(root / "calls"),
                no_clone="inherited", incomplete="inherited", node_ready="inherited",
            )
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), str(root / "repos")],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (root / "calls").read_text().splitlines(),
                [
                    "https://github.com/jtLabHIU/scratch-editor.git",
                    "https://github.com/jtLabHIU/scratch-desktop.git",
                    "https://github.com/jtLabHIU/s3h.git",
                ],
            )

            existing = root / "existing-repos"
            for name in ("scratch-editor", "s3h"):
                subprocess.run([git, "init", "-q", str(existing / name)], check=True)
            (existing / "scratch-editor/.nvmrc").write_text("20\n")
            link = root / "jtScratch/repos"
            link.unlink()
            link.symlink_to(existing, target_is_directory=True)
            (root / "calls").write_text("")
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), str(existing)],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (root / "calls").read_text().splitlines(),
                ["https://github.com/jtLabHIU/scratch-desktop.git"],
            )
            self.assertTrue((existing / "scratch-desktop/.git").is_dir())
            self.assertNotIn("ACTION REQUIRED", result.stderr)

    def test_windows_activation_passes_no_clone_to_installer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            for name in ("scratch-editor", "scratch-desktop", "s3h"):
                subprocess.run(["git", "init", "-q", str(addon / "repos" / name)], check=True)
            (addon / "repos/scratch-editor/.nvmrc").write_text("20\n")
            scripts = addon / "scripts"
            scripts.mkdir()
            (scripts / "setup-windows-node.ps1").write_text("")
            installer = scripts / "install"
            installer.write_text('#!/usr/bin/env bash\nprintf "%s" "$*" > "$CALLS"\nexit 1\n')
            installer.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
            commands = root / "commands"
            commands.mkdir()
            for name, body in (("wslpath", "echo mock-path"), ("powershell.exe", "exit 1")):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_OS="win",
                ETROBO_ADDON_ACTIVATION_SOURCE="addonman",
                NVM_DIR=str(nvm), CALLS=str(root / "calls"),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/activate")],
                env=environment, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / "calls").read_text(), "--no-clone")

    def test_build_logs_are_separate_and_editor_includes_failures(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            editor = addon / "repos/scratch-editor"
            commands = root / "commands"
            for directory in (editor, commands):
                directory.mkdir(parents=True, exist_ok=True)
            (addon / "repos/scratch-desktop").mkdir()
            (editor / "package.json").write_text("{}")
            npm = commands / "npm"
            npm.write_text(
                '#!/usr/bin/env bash\n'
                'echo "npm stdout: $*"\n'
                'echo "npm stderr: $*" >&2\n'
                'if [ "$FAIL_NPM" == "$*" ]; then exit 7; fi\n'
            )
            npm.chmod(0o755)
            powershell = commands / "powershell.exe"
            powershell.write_text(
                '#!/usr/bin/env bash\n'
                'printf "%s\\n" "$@" > "$CALLS"\n'
                'echo "mock desktop build" >> "$ETROBO_ADDON/jtScratch/logs/build_scratch-desktop.log"\n'
                'exit "$POWERSHELL_STATUS"\n'
            )
            powershell.chmod(0o755)
            wslpath = commands / "wslpath"
            wslpath.write_text(
                '#!/usr/bin/env bash\n'
                'if [ "$2" == "$ETROBO_ADDON/jtScratch" ]; then\n'
                '    printf "%s\\n" "$WINDOWS_ADDON"\n'
                'else\n'
                '    printf "%s\\n" "$WINDOWS_DESKTOP"\n'
                'fi\n'
            )
            wslpath.chmod(0o755)
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root),
                ETROBO_OS="win",
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
                FAIL_NPM="", POWERSHELL_STATUS="0", CALLS=str(root / "calls"),
                WINDOWS_ADDON=r"\\wsl.localhost\Ubuntu\addon with spaces",
                WINDOWS_DESKTOP=r"C:\repos with spaces\scratch-desktop",
            )
            script = str(ADDON_DIR / "scripts/build")
            help_result = subprocess.run(
                ["bash", script, "--help"], env=environment, capture_output=True, text=True
            )
            self.assertEqual(help_result.returncode, 0)
            self.assertFalse((addon / "logs").exists())
            editor_result = subprocess.run(
                ["bash", script], env=environment, capture_output=True, text=True
            )
            self.assertEqual(editor_result.returncode, 0, editor_result.stderr)
            editor_log = addon / "logs/build_scratch-editor.log"
            self.assertIn("npm stdout: run build", editor_log.read_text())
            self.assertIn("npm stderr: run build", editor_log.read_text())
            self.assertIn("npm stderr: run build", editor_result.stdout)

            desktop_result = subprocess.run(
                ["bash", script, "desktop"],
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertEqual(desktop_result.returncode, 0, desktop_result.stderr)
            self.assertEqual(
                (root / "calls").read_text().splitlines(),
                [
                    "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    environment["WINDOWS_ADDON"] + r"\scripts\build.ps1",
                    "-AddonDir", environment["WINDOWS_ADDON"],
                    "-DesktopDir", environment["WINDOWS_DESKTOP"],
                ],
            )
            desktop_log = addon / "logs/build_scratch-desktop.log"
            self.assertIn("mock desktop build", desktop_log.read_text())
            self.assertIn("npm stdout: run build", editor_log.read_text())

            environment["FAIL_NPM"] = "run build"
            failed_result = subprocess.run(
                ["bash", script], env=environment, capture_output=True, text=True
            )
            self.assertNotEqual(failed_result.returncode, 0)
            self.assertIn(str(editor_log), failed_result.stderr)
            self.assertIn("npm stderr: run build", editor_log.read_text())
            self.assertNotIn("completed successfully", editor_log.read_text())
            self.assertIn("mock desktop build", desktop_log.read_text())

            environment["POWERSHELL_STATUS"] = "7"
            desktop_result = subprocess.run(
                ["bash", script, "desktop"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(desktop_result.returncode, 7)
            self.assertEqual(desktop_log.read_text().count("mock desktop build"), 1)

    def test_build_stops_if_log_cannot_be_created(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            log_path = root / "jtScratch/logs/build_scratch-editor.log"
            log_path.mkdir(parents=True)
            environment = os.environ.copy()
            environment["ETROBO_ADDON"] = str(root)
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/build")],
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"Could not write log file: {log_path}", result.stderr)

    def test_start_builds_missing_outputs_before_launch(self):
        outputs = (
            "task-herder/dist/task-herder.js",
            "task-herder/dist/task-herder.umd.cjs",
            "task-herder/dist/index.d.ts",
            "scratch-storage/dist/node/scratch-storage.js",
            "scratch-storage/dist/web/scratch-storage.js",
            "scratch-storage/dist/types/index.d.ts",
            "scratch-svg-renderer/dist/node/scratch-svg-renderer.js",
            "scratch-paint/dist/web/scratch-paint.js",
            "scratch-render/dist/node/scratch-render.js",
            "scratch-vm/dist/node/scratch-vm.js",
            "scratch-gui/dist/scratch-gui.js",
            "scratch-gui/dist/scratch-gui-standalone.js",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            editor = addon / "repos/scratch-editor"
            editor.mkdir(parents=True)
            (editor / "package.json").write_text("{}")
            scripts = addon / "scripts"
            scripts.mkdir()
            build = scripts / "build"
            build.write_text(
                '#!/usr/bin/env bash\n'
                'echo build >> "$CALLS"\n'
                'if [ "$BUILD_RESULT" = fail ]; then exit 1; fi\n'
                'if [ "$BUILD_RESULT" = incomplete ]; then exit 0; fi\n'
                'while IFS= read -r output; do\n'
                '    mkdir -p "$(dirname "$output")"\n'
                '    touch "$output"\n'
                'done < "$OUTPUTS"\n'
            )
            build.chmod(0o755)
            commands = root / "commands"
            commands.mkdir()
            npm = commands / "npm"
            npm.write_text('#!/usr/bin/env bash\nprintf "npm %s %s\\n" "$*" "$PWD" >> "$CALLS"\n')
            npm.chmod(0o755)
            output_paths = [editor / "packages" / output for output in outputs]
            output_list = root / "outputs"
            output_list.write_text("\n".join(map(str, output_paths)) + "\n")
            calls = root / "calls"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
                CALLS=str(calls),
                OUTPUTS=str(output_list),
                BUILD_RESULT="",
            )
            command = ["bash", str(ADDON_DIR / "scripts/start")]

            result = subprocess.run(command, env=environment, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text().splitlines(), ["build", f"npm start {editor}"])

            calls.write_text("")
            result = subprocess.run(command, env=environment, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text().splitlines(), [f"npm start {editor}"])

            output_paths[5].unlink()
            calls.write_text("")
            result = subprocess.run(command, env=environment, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text().splitlines(), ["build", f"npm start {editor}"])

            output_paths[5].unlink()
            for build_result in ("fail", "incomplete"):
                with self.subTest(build_result=build_result):
                    calls.write_text("")
                    environment["BUILD_RESULT"] = build_result
                    result = subprocess.run(command, env=environment, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(calls.read_text().splitlines(), ["build"])
                    self.assertIn("scratch-editor build", result.stderr)

    def test_unknown_subcommand_reports_error_on_stderr(self):
        environment = os.environ.copy()
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        result = subprocess.run(
            ["bash", str(ADDON_DIR / "scripts/jtScratch"), "not-a-subcommand"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not-a-subcommand", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_lowercase_launcher_alias_forwards_arguments(self):
        environment = os.environ.copy()
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        environment["PATH"] = f"{ADDON_DIR / 'scripts'}:{environment['PATH']}"
        result = subprocess.run(
            ["jtscratch", "--help"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("usage: jtScratch <command>", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_existing_repository_must_be_valid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repos = root / "repos"
            logs = root / "logs"
            repository = repos / "s3h"
            repository.mkdir(parents=True)
            logs.mkdir()
            (repository / ".git").mkdir()

            environment = os.environ.copy()
            environment.update(
                INSTALL_SCRIPT=str(ADDON_DIR / "scripts/install"),
                jt_scratch_repos=str(repos),
                logs_dir=str(logs),
                node_ready="ready",
            )
            command = (
                'set -o pipefail; bash() { echo "mock npm install"; }; '
                'source <(sed -n \'/^install_repository() {$/,/^}$/p\' "$INSTALL_SCRIPT"); '
                'install_repository s3h example'
            )
            result = subprocess.run(
                ["bash", "-c", command], env=environment, capture_output=True, text=True
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("not a valid Git repository", result.stderr)
            self.assertNotIn("mock npm install", result.stdout)

            (repository / ".git").rmdir()
            subprocess.run(["git", "init", "-q", str(repository)], check=True)
            result = subprocess.run(
                ["bash", "-c", command], env=environment, capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Using existing repository", result.stdout)
            self.assertIn("mock npm install", result.stdout)

    def test_activation_rejects_missing_nvm_after_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            editor = addon / "repos/scratch-editor"
            editor.mkdir(parents=True)
            (editor / ".nvmrc").write_text("20\n")
            scripts = addon / "scripts"
            scripts.mkdir()
            installer = scripts / "install"
            installer.write_text("#!/usr/bin/env bash\nexit 0\n")
            installer.chmod(0o755)
            environment = os.environ.copy()
            environment.update(ETROBO_ADDON=str(root), NVM_DIR=str(root / "missing-nvm"))
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/activate")],
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("nvm is not installed", result.stderr)
            self.assertIn("after installation", result.stderr)

    def test_install_rejects_nvm_load_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            commands = root / "commands"
            commands.mkdir()
            for name, body in (("sudo", "exit 0"), ("dpkg", "echo i386")):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("return 2\n")
            (root / "jtScratch").mkdir()
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root),
                NVM_DIR=str(nvm),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), str(root / "repos")],
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not load nvm", result.stderr)
            self.assertFalse((root / "repos").exists())

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_node_script_has_script_parameters(self):
        script = subprocess.check_output(
            ["wslpath", "-w", str(ADDON_DIR / "scripts/setup-windows-node.ps1")],
            text=True,
        ).strip()
        environment = os.environ.copy()
        environment["JTSCRATCH_TEST_SCRIPT"] = script
        environment["WSLENV"] = ":".join(
            filter(None, [environment.get("WSLENV"), "JTSCRATCH_TEST_SCRIPT"])
        )
        command = (
            "$tokens = $null; $errors = $null; "
            "$ast = [System.Management.Automation.Language.Parser]::ParseFile("
            "$env:JTSCRATCH_TEST_SCRIPT, [ref]$tokens, [ref]$errors); "
            "if ($errors.Count -ne 0 -or $null -eq $ast.ParamBlock) { exit 1 }; "
            "$names = @($ast.ParamBlock.Parameters | ForEach-Object { $_.Name.VariablePath.UserPath }); "
            "if ('NodeVersion' -notin $names -or 'SwitchOnly' -notin $names) { exit 1 }"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_start_desktop_requires_etrobo_os(self):
        environment = os.environ.copy()
        environment.pop("ETROBO_OS", None)
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        result = subprocess.run(
            ["bash", str(ADDON_DIR / "scripts/start"), "desktop"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("etrobo environment not detected", result.stderr)

    def test_start_desktop_rejects_non_windows_os(self):
        environment = os.environ.copy()
        environment["ETROBO_OS"] = "linux"
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        result = subprocess.run(
            ["bash", str(ADDON_DIR / "scripts/start"), "desktop"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("only available on Windows", result.stderr)

    def test_build_desktop_requires_etrobo_os(self):
        environment = os.environ.copy()
        environment.pop("ETROBO_OS", None)
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        result = subprocess.run(
            ["bash", str(ADDON_DIR / "scripts/build"), "desktop"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("etrobo environment not detected", result.stderr)

    def test_build_desktop_rejects_non_windows_os(self):
        environment = os.environ.copy()
        environment["ETROBO_OS"] = "linux"
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        result = subprocess.run(
            ["bash", str(ADDON_DIR / "scripts/build"), "desktop"],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("only available on Windows", result.stderr)

    def test_desktop_commands_convert_paths_and_report_conversion_failures(self):
        with tempfile.TemporaryDirectory(prefix="jtScratch paths ") as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            desktop = root / "repository target" / "scratch-desktop"
            addon.mkdir()
            desktop.mkdir(parents=True)
            (addon / "repos").symlink_to(desktop.parent, target_is_directory=True)
            commands = root / "commands"
            commands.mkdir()
            for name, body in (
                ("wslpath", (
                    'if [ "$2" == "$FAIL_PATH" ]; then exit 1; fi\n'
                    'if [ "$2" == "$ETROBO_ADDON/jtScratch" ]; then\n'
                    '    printf "%s\\n" "$WINDOWS_ADDON"\n'
                    'else\n'
                    '    printf "%s\\n" "$WINDOWS_DESKTOP"\n'
                    'fi'
                )),
                ("powershell.exe", 'printf "%s\\n" "$@" > "$CALLS"\nexit 7'),
            ):
                command = commands / name
                command.write_text(f"#!/usr/bin/env bash\n{body}\n")
                command.chmod(0o755)
            calls = root / "calls"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_OS="win",
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
                WINDOWS_ADDON=r"\\wsl.localhost\Ubuntu\addon with spaces",
                WINDOWS_DESKTOP=r"C:\repository target\scratch-desktop",
                CALLS=str(calls), FAIL_PATH="",
            )
            for name in ("start", "build"):
                with self.subTest(command=name):
                    command = ["bash", str(ADDON_DIR / "scripts" / name), "desktop"]
                    result = subprocess.run(command, env=environment, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 7)
                    self.assertEqual(calls.read_text().splitlines(), [
                        "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        environment["WINDOWS_ADDON"] + rf"\scripts\{name}.ps1",
                        "-AddonDir", environment["WINDOWS_ADDON"],
                        "-DesktopDir", environment["WINDOWS_DESKTOP"],
                    ])
                    calls.unlink()
                    for path in (addon, addon / "repos/scratch-desktop"):
                        environment["FAIL_PATH"] = str(path)
                        result = subprocess.run(command, env=environment, capture_output=True, text=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("Could not convert", result.stderr)
                        self.assertFalse(calls.exists())
                    environment["FAIL_PATH"] = ""

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_desktop_commands_resolve_wsl_repository_link_on_windows(self):
        with tempfile.TemporaryDirectory(prefix="jtScratch paths ") as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            (addon / "scripts").mkdir(parents=True)
            desktop = root / "repository target" / "scratch-desktop"
            desktop.mkdir(parents=True)
            (addon / "repos").symlink_to(desktop.parent, target_is_directory=True)
            for name in ("start", "build"):
                shutil.copyfile(
                    ADDON_DIR / "scripts" / f"{name}.ps1",
                    addon / "scripts" / f"{name}.ps1",
                )
            environment = os.environ.copy()
            environment.update(ETROBO_ADDON=str(root), ETROBO_OS="win")
            for name in ("start", "build"):
                with self.subTest(command=name):
                    result = subprocess.run(
                        ["bash", str(ADDON_DIR / "scripts" / name), "desktop"],
                        env=environment, capture_output=True, text=True, errors="replace",
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("scratch-desktop package.json not found:", result.stderr)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_desktop_start_passes_paths_to_automatic_build(self):
        with tempfile.TemporaryDirectory(prefix="jtScratch paths ") as temporary:
            root = Path(temporary)
            addon = root / "addon with spaces"
            desktop = root / "desktop with spaces"
            (addon / "scripts").mkdir(parents=True)
            desktop.mkdir()
            (desktop / "package.json").write_text("{}")
            shutil.copyfile(ADDON_DIR / "scripts/start.ps1", addon / "scripts/start.ps1")
            shutil.copyfile(
                ADDON_DIR / "scripts/windows-environment.ps1", addon / "scripts/windows-environment.ps1",
            )
            (addon / "scripts/build.ps1").write_text(
                "param([string]$AddonDir, [string]$DesktopDir)\n"
                "@($AddonDir, $DesktopDir) | Set-Content -LiteralPath $env:JTS_TEST_CAPTURE -Encoding UTF8\n"
                "exit 7\n"
            )
            def windows_path(path):
                return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()

            environment = os.environ.copy()
            environment.update(
                JTS_TEST_ADDON=windows_path(addon),
                JTS_TEST_DESKTOP=windows_path(desktop),
                JTS_TEST_CAPTURE=windows_path(root / "capture"),
            )
            environment["WSLENV"] = ":".join(filter(None, [
                environment.get("WSLENV"), "JTS_TEST_ADDON", "JTS_TEST_DESKTOP", "JTS_TEST_CAPTURE",
            ]))
            command = (
                "function Get-Command { param($Name, $CommandType) "
                "if ($Name -eq 'npm.cmd') { return @{ Source = 'mock npm.cmd' } } }; "
                "& (Join-Path $env:JTS_TEST_ADDON 'scripts/start.ps1') "
                "-AddonDir $env:JTS_TEST_ADDON -DesktopDir $env:JTS_TEST_DESKTOP"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                env=environment, capture_output=True, text=True, errors="replace",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("scratch-desktop build failed", result.stderr)
            self.assertEqual(
                (root / "capture").read_text(encoding="utf-8-sig").splitlines(),
                [environment["JTS_TEST_ADDON"], environment["JTS_TEST_DESKTOP"]],
            )

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_windows_environment_refresh_preserves_path_and_adds_registered_nvm(self):
        helper = subprocess.check_output(
            ["wslpath", "-w", str(ADDON_DIR / "scripts/windows-environment.ps1")], text=True,
        ).strip()
        environment = os.environ.copy()
        environment["JTS_TEST_HELPER"] = helper
        environment["WSLENV"] = ":".join(filter(None, [environment.get("WSLENV"), "JTS_TEST_HELPER"]))
        command = (
            "$env:Path = 'C:\\jtScratch-test-missing'; "
            "$env:NVM_HOME = ''; $env:NVM_SYMLINK = ''; "
            ". $env:JTS_TEST_HELPER; Update-EnvironmentFromRegistry; "
            "if (($env:Path -split ';') -notcontains 'C:\\jtScratch-test-missing') { exit 1 }; "
            "foreach ($scope in @('Machine', 'User')) { "
            "$path = [Environment]::GetEnvironmentVariable('Path', $scope); "
            "foreach ($entry in ($path -split ';')) { "
            "if ($entry -and ($env:Path -split ';') -notcontains $entry) { exit 1 } } }; "
            "foreach ($name in @('NVM_HOME', 'NVM_SYMLINK')) { "
            "$expected = [Environment]::GetEnvironmentVariable($name, 'User'); "
            "if (-not $expected) { $expected = [Environment]::GetEnvironmentVariable($name, 'Machine') }; "
            "if ($expected -and ([Environment]::GetEnvironmentVariable($name, 'Process') -ne $expected "
            "-or ($env:Path -split ';') -notcontains $expected)) { exit 1 } }; "
            "if ($env:NVM_SYMLINK -and "
            "(Test-Path -LiteralPath (Join-Path $env:NVM_SYMLINK 'npm.cmd') -PathType Leaf) "
            "-and -not (Get-Command 'npm.cmd' -CommandType Application -ErrorAction SilentlyContinue)) "
            "{ exit 1 }"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            env=environment, capture_output=True, text=True, errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_desktop_scripts_invoke_discovered_npm_cmd(self):
        windows_temp = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command",
             "[Console]::OutputEncoding = [Text.Encoding]::UTF8; [Console]::Write($env:TEMP)"],
            text=True,
        )
        temporary_parent = subprocess.check_output(["wslpath", "-u", windows_temp], text=True).strip()
        with tempfile.TemporaryDirectory(prefix="jtScratch npm ", dir=temporary_parent) as temporary:
            root = Path(temporary)
            addon = root / "addon"
            desktop = root / "desktop"
            (addon / "scripts").mkdir(parents=True)
            for directory in (desktop / "main", desktop / "src"):
                directory.mkdir(parents=True)
            (desktop / "package.json").write_text("{}")
            npm = root / "npm.cmd"
            npm.write_bytes(b"@echo off\r\necho mock npm %*\r\nexit /b 7\r\n")
            for name in ("start.ps1", "build.ps1", "windows-environment.ps1"):
                shutil.copyfile(ADDON_DIR / "scripts" / name, addon / "scripts" / name)

            def windows_path(path):
                return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()

            environment = os.environ.copy()
            environment.update(
                JTS_TEST_ADDON=windows_path(addon), JTS_TEST_DESKTOP=windows_path(desktop),
                JTS_TEST_NPM=windows_path(npm),
            )
            environment["WSLENV"] = ":".join(filter(None, [
                environment.get("WSLENV"), "JTS_TEST_ADDON", "JTS_TEST_DESKTOP", "JTS_TEST_NPM",
            ]))
            for name, expected in (("start", "start"), ("build", "run clean")):
                with self.subTest(command=name):
                    command = (
                        "function Get-Command { param($Name, $CommandType) "
                        "if ($Name -eq 'npm.cmd' -and $CommandType -eq 'Application') "
                        "{ return @{ Source = $env:JTS_TEST_NPM } } }; "
                        f"& (Join-Path $env:JTS_TEST_ADDON 'scripts/{name}.ps1') "
                        "-AddonDir $env:JTS_TEST_ADDON -DesktopDir $env:JTS_TEST_DESKTOP"
                    )
                    result = subprocess.run(
                        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                        env=environment, capture_output=True, text=True, errors="replace",
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"mock npm {expected}", result.stdout, result.stderr)
                    self.assertIn("exit code 7", result.stderr)

                    command = (
                        "function Get-Command { param($Name, $CommandType) }; "
                        f"& (Join-Path $env:JTS_TEST_ADDON 'scripts/{name}.ps1') "
                        "-AddonDir $env:JTS_TEST_ADDON -DesktopDir $env:JTS_TEST_DESKTOP"
                    )
                    result = subprocess.run(
                        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                        env=environment, capture_output=True, text=True, errors="replace",
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("npm is not available", result.stderr)
                    self.assertNotIn("mock npm", result.stdout)

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_powershell_start_script_syntax_valid(self):
        self.assert_powershell_script_syntax_valid("start.ps1")

    @unittest.skipUnless(
        shutil.which("powershell.exe") and shutil.which("wslpath"),
        "Windows PowerShell and wslpath are required",
    )
    def test_powershell_build_script_syntax_valid(self):
        self.assert_powershell_script_syntax_valid("build.ps1")

    def assert_powershell_script_syntax_valid(self, name):
        script = subprocess.check_output(
            ["wslpath", "-w", str(ADDON_DIR / "scripts" / name)], text=True,
        ).strip()
        environment = os.environ.copy()
        environment["JTSCRATCH_TEST_SCRIPT"] = script
        environment["WSLENV"] = ":".join(
            filter(None, [environment.get("WSLENV"), "JTSCRATCH_TEST_SCRIPT"])
        )
        command = (
            "$tokens = $null; $errors = $null; "
            "[void][System.Management.Automation.Language.Parser]::ParseFile("
            "$env:JTSCRATCH_TEST_SCRIPT, [ref]$tokens, [ref]$errors); "
            "if ($errors.Count -gt 0) { $errors | ForEach-Object { "
            "[Console]::Error.WriteLine($_.ToString()) }; exit 1 }"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            env=environment,
            capture_output=True,
            text=True,
            errors="replace",
        )
        self.assertEqual(result.returncode, 0, f"PowerShell syntax error: {result.stderr}")


if __name__ == "__main__":
    unittest.main()
