import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest


ADDON_DIR = Path(__file__).resolve().parents[1]


class ScriptValidationTests(unittest.TestCase):
    def test_linux_powershell_installation(self):
        source = (ADDON_DIR / "scripts/install").read_text()
        function = source.split("install_linux_powershell() {", 1)[1].split("\n}\n", 1)[0]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            commands = root / "commands"
            commands.mkdir()
            for name in ("mktemp", "rm"):
                (commands / name).symlink_to(shutil.which(name))
            mocks = {
                "apt-cache": '[ "$AVAILABLE" = yes ]',
                "dpkg-query": '[ "$REGISTERED" = yes ] && printf installed',
                "curl": 'echo "curl $*" >> "$CALLS"; [ "$FAIL_DOWNLOAD" != yes ]',
                "sudo": (
                    'echo "sudo $*" >> "$CALLS"\n'
                    'if [ "$FAIL_SUDO" = "$1 $2" ]; then exit 1; fi\n'
                    'if [ "$1 $2" = "apt install" ] && [ "$NO_PWSH" != yes ]; then\n'
                    '  printf "#!/bin/bash\\nexit 0\\n" > "$MOCK_BIN/pwsh"\n'
                    '  /bin/chmod +x "$MOCK_BIN/pwsh"\n'
                    'fi\n'
                ),
            }
            for name, body in mocks.items():
                command = commands / name
                command.write_text(f"#!/bin/bash\n{body}\n")
                command.chmod(0o755)
            environment = os.environ.copy()
            environment.update(PATH=str(commands), MOCK_BIN=str(commands), CALLS=str(root / "calls"))
            script = "install_linux_powershell() {" + function + "\n}\ninstall_linux_powershell ubuntu 26.04"

            def run(**settings):
                (root / "calls").unlink(missing_ok=True)
                (commands / "pwsh").unlink(missing_ok=True)
                return subprocess.run(
                    ["/bin/bash", "-c", script], env={**environment, **settings},
                    capture_output=True, text=True,
                )

            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            calls = (root / "calls").read_text()
            self.assertIn("https://packages.microsoft.com/config/ubuntu/26.04/packages-microsoft-prod.deb", calls)
            self.assertIn("sudo dpkg -i ", calls)
            self.assertIn("sudo apt update", calls)
            self.assertIn("sudo apt install -y powershell", calls)

            result = run(AVAILABLE="yes")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / "calls").read_text().splitlines(), ["sudo apt install -y powershell"])

            result = run(REGISTERED="yes")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("already exists but PowerShell is unavailable", result.stderr)
            self.assertFalse((root / "calls").exists())

            result = run(FAIL_DOWNLOAD="yes")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not download", result.stderr)
            self.assertNotIn("sudo dpkg", (root / "calls").read_text())

            result = run(FAIL_SUDO="dpkg -i")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not register", result.stderr)
            self.assertNotIn("sudo apt install", (root / "calls").read_text())

            result = run(AVAILABLE="yes", NO_PWSH="yes")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("failed to start after installation", result.stderr)

            (root / "calls").unlink(missing_ok=True)
            (commands / "pwsh").write_text("#!/bin/bash\nexit 0\n")
            (commands / "pwsh").chmod(0o755)
            result = subprocess.run(
                ["/bin/bash", "-c", script], env=environment,
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((root / "calls").exists())

            (commands / "pwsh").write_text("#!/bin/bash\nexit 1\n")
            result = subprocess.run(
                ["/bin/bash", "-c", script], env=environment,
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Existing Linux PowerShell failed to start", result.stderr)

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
            (addon / "scripts").mkdir()
            commands = root / "commands"
            commands.mkdir()
            calls = root / "calls"
            for name, body in (
                ("sudo", 'echo "sudo $*" >> "$CALLS"'),
                ("dpkg", "echo i386"),
                ("npm", 'echo "npm $* in $PWD" >> "$CALLS"; '
                 'if [ "${PWD##*/}" == "s3h" ] && [ -n "$FAIL_S3H" ]; then exit 1; fi'),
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
            self.assertNotIn("wine", calls.read_text())
            self.assertNotIn("mono-devel", calls.read_text())
            self.assertNotIn("dpkg --add-architecture", calls.read_text())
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
            subprocess.run(["git", "init", "-q", str(target / "scratch-desktop")], check=True)
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 10, result.stderr)
            self.assertIn("nvm install 20", calls.read_text())
            self.assertEqual(calls.read_text().count("npm install"), 2)
            self.assertIn("Skipping missing repository", (addon / "logs/install_s3h.log").read_text())
            (target / "s3h").mkdir()
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone"],
                env=environment, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("not a Git repository", result.stderr)
            for name in ("s3h", "pxt-jtscratch"):
                subprocess.run(["git", "init", "-q", str(target / name)], check=True)
            (target / "s3h/scripts").mkdir()
            (target / "s3h/scripts/install-external-apps.sh").write_text('echo "external apps" >> "$CALLS"\n')
            desktop_log = (addon / "logs/install_scratch-desktop.log").read_text()
            self.assertTrue(desktop_log.startswith("Installing scratch-desktop ..."), desktop_log)
            self.assertEqual(desktop_log.count("Installing scratch-desktop ..."), 1)
            (addon / "repos").unlink()
            before_npm = calls.read_text().count("npm install")
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone", str(target)],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((addon / "repos").resolve(), target)
            self.assertEqual(calls.read_text().count("npm install"), before_npm + 3)
            self.assertIn(f"npm install --omit=optional in {target / 's3h'}", calls.read_text())
            self.assertIn(f"npm install in {target / 'scratch-editor'}", calls.read_text())
            self.assertNotIn("external apps", calls.read_text())
            environment["FAIL_S3H"] = "yes"
            result = subprocess.run(
                ["bash", str(ADDON_DIR / "scripts/install"), "--no-clone", str(target)],
                env=environment, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not install s3h dependencies", result.stderr)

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
            (root / "jtScratch/scripts").mkdir()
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
                    "https://github.com/jtLabHIU/pxt-jtscratch.git",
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
                ["https://github.com/jtLabHIU/scratch-desktop.git",
                 "https://github.com/jtLabHIU/pxt-jtscratch.git"],
            )
            self.assertTrue((existing / "scratch-desktop/.git").is_dir())
            self.assertTrue((root / "repos/s3h/.git").is_dir())
            self.assertIn("Using existing repository", (root / "jtScratch/logs/install_s3h.log").read_text())
            self.assertNotIn("ACTION REQUIRED", result.stderr)

    def test_windows_activation_passes_no_clone_to_installer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            for name in ("scratch-editor", "scratch-desktop", "s3h", "pxt-jtscratch"):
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

    def test_windows_activation_prepares_and_builds_on_node_version_change(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            for name in ("scratch-editor", "scratch-desktop", "s3h", "pxt-jtscratch"):
                subprocess.run(["git", "init", "-q", str(addon / "repos" / name)], check=True)
            nvmrc = addon / "repos/scratch-editor/.nvmrc"
            nvmrc.write_text("24.22.2\n")
            scripts = addon / "scripts"
            scripts.mkdir()
            (scripts / "setup-windows-node.ps1").write_text("")
            (scripts / "windows-npm.sh").write_text(
                'windows_npm() { echo "$2 ${1##*/}" >> "$CALLS"; return "${REBUILD_STATUS:-0}"; }\n'
            )
            for name, body in (
                ("install", 'echo "install $*" >> "$CALLS"; exit "${INSTALL_STATUS:-0}"'),
                ("build", (
                    'echo "build $*" >> "$CALLS"; '
                    'if [ -n "$SLOW_BUILD" ]; then sleep 1; fi; '
                    'if [ -n "$CHANGE_VERSION" ]; then echo "$CHANGE_VERSION" > "$NVMRC"; fi; '
                    'exit "${BUILD_STATUS:-0}"'
                )),
            ):
                script = scripts / name
                script.write_text(f"#!/bin/sh\n{body}\n")
                script.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
            commands = root / "commands"
            commands.mkdir()
            (commands / "git").symlink_to(shutil.which("git", path=os.defpath))
            for name, body in (
                ("wslpath", "echo mock-path"),
                ("powershell.exe", 'exit "${WINDOWS_SWITCH_STATUS:-0}"'),
                ("bash", 'echo "shell $ETROBO_ADDON_JTSCRATCH_ACTIVATION" >> "$CALLS"'),
            ):
                command = commands / name
                command.write_text(f"#!/bin/sh\n{body}\n")
                command.chmod(0o755)
            calls = root / "calls"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_OS="win",
                ETROBO_ADDON_ACTIVATION_SOURCE="workspace",
                NVM_DIR=str(nvm), CALLS=str(calls), NVMRC=str(nvmrc),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )

            def activate():
                return subprocess.run(
                    ["/bin/bash", str(ADDON_DIR / "scripts/activate")],
                    env=environment, capture_output=True, text=True,
                )

            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["install --no-clone", "rebuild-dependencies scratch-editor",
                 "rebuild-dependencies scratch-desktop", "build desktop --refresh", "shell activated"],
            )

            calls.write_text("")
            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text().splitlines(), ["shell activated"])

            # The installer's own activation after a switch rebuilds without installing again.
            calls.write_text("")
            (addon / "logs/node-update.state").unlink()
            environment["ETROBO_ADDON_JTSCRATCH_INSTALLED"] = "installed"
            result = activate()
            environment.pop("ETROBO_ADDON_JTSCRATCH_INSTALLED")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["rebuild-dependencies scratch-editor", "rebuild-dependencies scratch-desktop",
                 "build desktop --refresh", "shell activated"],
            )

            calls.write_text("")
            nvmrc.write_text("24.23.0\n")
            environment["INSTALL_STATUS"] = "10"
            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Skipping the Windows Desktop update", result.stderr)
            self.assertEqual(calls.read_text().splitlines(), ["install --no-clone", "shell activated"])
            self.assertFalse((addon / "logs/node-update.state").exists())

            calls.write_text("")
            environment["INSTALL_STATUS"] = "0"
            environment["REBUILD_STATUS"] = "1"
            result = activate()
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(calls.read_text().splitlines(), ["install --no-clone", "rebuild-dependencies scratch-editor"])

            calls.write_text("")
            environment["REBUILD_STATUS"] = "0"
            environment["BUILD_STATUS"] = "1"
            result = activate()
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["install --no-clone", "rebuild-dependencies scratch-editor",
                 "rebuild-dependencies scratch-desktop", "build desktop --refresh"],
            )

            calls.write_text("")
            environment["BUILD_STATUS"] = "0"
            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["install --no-clone", "rebuild-dependencies scratch-editor",
                 "rebuild-dependencies scratch-desktop", "build desktop --refresh", "shell activated"],
            )

            calls.write_text("")
            nvmrc.write_text("24.24.0\n")
            environment["CHANGE_VERSION"] = "24.25.0"
            result = activate()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("changed during the update", result.stderr)
            self.assertNotIn("shell activated", calls.read_text())
            self.assertFalse((addon / "logs/node-update.state").exists())

            calls.write_text("")
            environment.pop("CHANGE_VERSION")
            environment["SLOW_BUILD"] = "yes"
            command = ["/bin/bash", str(ADDON_DIR / "scripts/activate")]
            first = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            second = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for process in (first, second):
                stdout, stderr = process.communicate(timeout=20)
                self.assertEqual(process.returncode, 0, stdout + stderr)
            recorded = calls.read_text().splitlines()
            self.assertEqual(recorded.count("install --no-clone"), 1)
            self.assertEqual(recorded.count("build desktop --refresh"), 1)
            self.assertEqual(recorded.count("shell activated"), 2)

            calls.write_text("")
            environment.pop("SLOW_BUILD")
            environment["WINDOWS_SWITCH_STATUS"] = "1"
            environment["INSTALL_STATUS"] = "10"
            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text().splitlines(), ["install --no-clone", "shell activated"])

            calls.write_text("")
            environment["WINDOWS_SWITCH_STATUS"] = "0"
            environment["INSTALL_STATUS"] = "0"
            result = activate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["install --no-clone", "rebuild-dependencies scratch-editor",
                 "rebuild-dependencies scratch-desktop", "build desktop --refresh", "shell activated"],
            )

    def test_activation_requires_all_repositories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            for name in ("scratch-editor", "scratch-desktop", "s3h", "pxt-jtscratch"):
                subprocess.run(["git", "init", "-q", str(addon / "repos" / name)], check=True)
            (addon / "repos/scratch-editor/.nvmrc").write_text("20\n")
            scripts = addon / "scripts"
            scripts.mkdir()
            installer = scripts / "install"
            installer.write_text('#!/bin/sh\necho "install $*" >> "$CALLS"\nexit 10\n')
            installer.chmod(0o755)
            nvm = root / "nvm"
            nvm.mkdir()
            (nvm / "nvm.sh").write_text("nvm() { return 0; }\n")
            commands = root / "commands"
            commands.mkdir()
            shell = commands / "bash"
            shell.write_text('#!/bin/sh\nprintf "%s" "$ETROBO_ADDON_JTSCRATCH_ACTIVATION" > "$CAPTURE"\n')
            shell.chmod(0o755)
            (commands / "git").symlink_to(shutil.which("git", path=os.defpath))
            calls = root / "calls"
            capture = root / "capture"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root), ETROBO_OS="linux",
                NVM_DIR=str(nvm), CAPTURE=str(capture), CALLS=str(calls),
                PATH=f"{commands}{os.pathsep}{environment['PATH']}",
            )

            def activate(source):
                calls.write_text("")
                capture.unlink(missing_ok=True)
                run_environment = environment.copy()
                if source:
                    run_environment["ETROBO_ADDON_ACTIVATION_SOURCE"] = source
                return subprocess.run(
                    ["/bin/bash", str(ADDON_DIR / "scripts/activate")],
                    env=run_environment, capture_output=True, text=True,
                )

            # All repositories are present: no installation is needed.
            result = activate("workspace")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(capture.read_text(), "activated")
            self.assertEqual(calls.read_text(), "")

            # Missing s3h or pxt-jtscratch triggers the installer like the other repositories.
            for name in ("pxt-jtscratch", "s3h"):
                with self.subTest(missing=name):
                    (addon / "repos" / name).rename(root / name)
                    result = activate("workspace")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(calls.read_text().splitlines(), ["install --no-clone"])
                    self.assertEqual(capture.read_text(), "activated")
                    (root / name).rename(addon / "repos" / name)

            # Direct activation installs without --no-clone so that missing repositories can be cloned.
            shutil.rmtree(addon / "repos/s3h")
            installer.write_text('#!/bin/sh\necho "install $*" >> "$CALLS"\nexit 1\n')
            result = activate("")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(calls.read_text().splitlines(), ["install "])
            self.assertIn("jtScratch install failed", result.stderr)
            self.assertFalse(capture.exists())

    def test_repos_pull_and_push_fast_forward_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon = root / "jtScratch"
            environment = os.environ.copy()
            environment.update(
                ETROBO_ADDON=str(root),
                GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.invalid",
                GIT_COMMITTER_NAME="test", GIT_COMMITTER_EMAIL="test@example.invalid",
                GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
            )

            def git(*arguments, cwd=None):
                return subprocess.run(
                    ["git", *arguments], cwd=cwd, env=environment,
                    check=True, capture_output=True, text=True,
                ).stdout.strip()

            def commit(directory, name):
                (directory / name).write_text(name)
                git("add", name, cwd=directory)
                git("commit", "-q", "-m", name, cwd=directory)

            # Each repository is cloned from a bare remote; the seed clone acts as another machine.
            for name, clone in (
                ("jtScratch", addon),
                ("scratch-editor", addon / "repos/scratch-editor"),
                ("scratch-desktop", addon / "repos/scratch-desktop"),
                ("s3h", addon / "repos/s3h"),
                ("pxt-jtscratch", addon / "repos/pxt-jtscratch"),
            ):
                remote = root / "remotes" / f"{name}.git"
                git("init", "-q", "--bare", "-b", "main", str(remote))
                seed = root / "seed" / name
                git("clone", "-q", str(remote), str(seed))
                git("checkout", "-q", "-b", "main", cwd=seed)
                if name == "jtScratch":
                    (seed / ".gitignore").write_text("/repos\n/logs\n")
                    git("add", ".gitignore", cwd=seed)
                commit(seed, "initial")
                git("push", "-q", "origin", "main", cwd=seed)
                git("clone", "-q", str(remote), str(clone))
            (addon / "scripts").mkdir()
            shutil.copyfile(ADDON_DIR / "scripts/operation-locks.sh", addon / "scripts/operation-locks.sh")

            def repos(*arguments):
                return subprocess.run(
                    ["/bin/bash", str(ADDON_DIR / "scripts/repos"), *arguments],
                    env=environment, capture_output=True, text=True,
                )

            editor = addon / "repos/scratch-editor"
            other = root / "seed/scratch-editor"

            # Usage, version, and argument errors.
            result = repos("--help")
            self.assertEqual(result.returncode, 0)
            self.assertIn("usage: jtScratch repos pull|push", result.stdout)
            self.assertEqual(repos("--version").returncode, 0)
            for arguments in ((), ("fetch",), ("pull", "unknown")):
                with self.subTest(arguments=arguments):
                    result = repos(*arguments)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Error:", result.stderr)

            # Pull fast-forwards the selected repository only.
            commit(other, "remote-change")
            git("push", "-q", "origin", "main", cwd=other)
            result = repos("pull", "desktop")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((editor / "remote-change").exists())
            commit(root / "seed/jtScratch", "addon-change")
            git("push", "-q", "origin", "main", cwd=root / "seed/jtScratch")
            result = repos("pull")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((editor / "remote-change").exists())
            self.assertTrue((addon / "addon-change").exists())
            self.assertIn("jtScratch repos pull completed.", result.stdout)
            self.assertEqual(
                [line for line in result.stdout.splitlines() if line.startswith("== ")],
                ["== pull scratch-editor", "== pull scratch-desktop", "== pull s3h",
                 "== pull pxt-jtscratch", "== pull jtScratch"],
            )

            # The MakeCode extension can be pulled and pushed on its own.
            commit(root / "seed/pxt-jtscratch", "extension-change")
            git("push", "-q", "origin", "main", cwd=root / "seed/pxt-jtscratch")
            result = repos("pull", "pxt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((addon / "repos/pxt-jtscratch/extension-change").exists())
            commit(addon / "repos/pxt-jtscratch", "extension-local")
            result = repos("push", "pxt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                git("rev-parse", "main", cwd=root / "remotes/pxt-jtscratch.git"),
                git("rev-parse", "HEAD", cwd=addon / "repos/pxt-jtscratch"),
            )

            # The addon itself can be pushed on its own.
            commit(addon, "addon-local")
            result = repos("push", "jtScratch")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                git("rev-parse", "main", cwd=root / "remotes/jtScratch.git"),
                git("rev-parse", "HEAD", cwd=addon),
            )

            # Push sends local commits when the upstream can fast-forward.
            commit(editor, "local-change")
            result = repos("push", "editor")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                git("rev-parse", "main", cwd=root / "remotes/scratch-editor.git"),
                git("rev-parse", "HEAD", cwd=editor),
            )

            # A behind or diverged branch is neither pushed nor merged.
            git("pull", "-q", "--ff-only", cwd=other)
            commit(other, "remote-only")
            git("push", "-q", "origin", "main", cwd=other)
            commit(editor, "local-only")
            local_head = git("rev-parse", "HEAD", cwd=editor)
            remote_head = git("rev-parse", "main", cwd=root / "remotes/scratch-editor.git")
            result = repos("push", "editor")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Run 'jtScratch repos pull' first", result.stderr)
            self.assertEqual(git("rev-parse", "main", cwd=root / "remotes/scratch-editor.git"), remote_head)
            result = repos("pull", "editor")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(git("rev-parse", "HEAD", cwd=editor), local_head)
            self.assertIn("failed for: scratch-editor", result.stderr)

            # Other repositories continue after a failure, and the result still fails.
            git("reset", "-q", "--hard", "HEAD~1", cwd=editor)
            git("checkout", "-q", "--detach", cwd=addon / "repos/s3h")
            result = repos("pull")
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue((editor / "remote-only").exists())
            self.assertIn("detached HEAD", result.stderr)
            self.assertIn("failed for: s3h", result.stderr)
            git("checkout", "-q", "main", cwd=addon / "repos/s3h")

            # A running build or start of the same target blocks pull without waiting.
            holder = subprocess.Popen(
                ["flock", str(addon / "logs/operation-editor.lock"), "sleep", "30"],
                env=environment,
            )
            try:
                for _ in range(50):
                    if subprocess.run(
                        ["flock", "-n", str(addon / "logs/operation-editor.lock"), "true"],
                    ).returncode != 0:
                        break
                    subprocess.run(["sleep", "0.1"])
                result = repos("pull", "editor")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("already being built or run", result.stderr)
                self.assertEqual(repos("pull", "s3h").returncode, 0)
            finally:
                holder.kill()
                holder.wait()

    def test_unknown_subcommand_reports_error_on_stderr(self):
        environment = os.environ.copy()
        environment["ETROBO_ADDON"] = str(ADDON_DIR.parent)
        for subcommand in ("not-a-subcommand", "build-linked"):
            with self.subTest(subcommand=subcommand):
                result = subprocess.run(
                    ["bash", str(ADDON_DIR / "scripts/jtScratch"), subcommand],
                    env=environment,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(subcommand, result.stderr)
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
            repository = repos / "scratch-desktop"
            repository.mkdir(parents=True)
            logs.mkdir()
            (repository / ".git").mkdir()

            environment = os.environ.copy()
            environment.update(
                INSTALL_SCRIPT=str(ADDON_DIR / "scripts/install"),
                jt_scratch_repos=str(repos),
                logs_dir=str(logs),
                node_ready="ready",
                ETROBO_OS="linux",
            )
            command = (
                'set -o pipefail; bash() { echo "mock npm install"; }; '
                'source <(sed -n \'/^install_repository() {$/,/^}$/p\' "$INSTALL_SCRIPT"); '
                'install_repository scratch-desktop example'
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
            environment.update(ETROBO_ADDON=str(root), ETROBO_OS="linux", NVM_DIR=str(root / "missing-nvm"))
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
                ETROBO_OS="linux",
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
