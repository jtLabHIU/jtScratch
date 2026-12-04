# jtScratch
etrobo environment addon for jtScratch and jtS3H.

## Install repositories

Run `jtScratch install [<absolute path to jtScratchRepos>]`. If the path is
omitted, repositories are stored in `$ETROBO_USERPROFILE/jtScratchRepos`. The
addon exposes that directory at `repos` through a symbolic link, so the
filesystem containing the addon must support symbolic links (for example,
NTFS).

The installer clones `scratch-editor` and then `scratch-desktop` when
their directories do not already exist. Installation of `s3h` and its
dependencies is deferred, even when an existing checkout is present; activation
does not require it. Existing Git repositories are reused
without cloning, and `npm install` is run in each case. On Windows this uses
Windows npm after installing Windows Node.js; the repository location must be
on a Windows drive, not the WSL filesystem. Windows npm runs lifecycle scripts
sequentially (`--foreground-scripts`) to avoid races in native package caches;
this may increase installation time. The installer reads
the Node.js version from `scratch-editor/.nvmrc`, installs and activates it
with nvm, and installs nvm itself if needed. It uses `sudo apt` to install
Git, curl, and the build tools required by native npm dependencies
(`build-essential` and `python3`). For scratch-desktop Windows Electron builds,
the installer enables the i386 architecture and installs `wine64`, `wine32:i386`,
`mono-devel`, and `libnss3`. The Wine runtimes are needed to run Windows
installer tooling during cross-builds. In WSL, it also installs nvm-windows
through winget and activates the Node.js version from `.nvmrc` for Windows-side
debugging. Logs are written separately to `logs/install_scratch-editor.log`,
`logs/install_scratch-desktop.log`, and `logs/windows-node.log`.

`jtScratch install --no-clone` prepares available tools and existing
repositories without cloning missing ones. If repositories or `.nvmrc` are
missing, it asks you to run `jtScratch install` with the repository location.
When the Node.js version cannot be determined, Node.js and npm dependencies
are not installed. An existing `repos` link is used when no location is
specified; an incomplete setup does not create a new link.

Opening `jtScratch.code-workspace` includes the jtScratch, scratch-editor,
scratch-desktop, and s3h folders, starts an integrated terminal, and runs
`jtScratch activate`. This activates the Node.js version specified by
`scratch-editor/.nvmrc` with nvm on WSL and nvm-windows. If the Windows
version is not installed, it runs `jtScratch install --no-clone` to prepare it.
Activation through `addonman open jtScratch shell` or `terminal` also uses
`--no-clone`; directly running `jtScratch activate` allows cloning. It then
leaves an interactive shell open in the jtScratch addon directory. VS Code may
ask permission to run the automatic workspace task the first time.
Once dependencies are installed, select the workspace TypeScript version when
VS Code prompts you, or use `TypeScript: Select TypeScript Version` and choose
`Use Workspace Version`. This keeps editor diagnostics aligned with the
scratch-editor installation.
If repositories or `.nvmrc` are missing, managed activation still opens the
addon shell and sets its activation marker, but the required Node.js version
cannot be activated until its version file is available.
The lowercase command `jtscratch` is also available as an alias for
`jtScratch`.

On Windows, activation also checks the Node.js version last used to prepare
and build the current editor and Desktop repositories. If the record is
missing or the required version changes, activation runs `install --no-clone`
when necessary, then runs Windows `npm rebuild --foreground-scripts` for both
repositories and `jtScratch build`. The record is saved only after all steps
succeed; a failure stops activation and the next attempt retries. Incomplete
managed installations still open the shell without building.

This automatic update can access the network, require administrator
privileges, change the Windows-wide Node.js selection, and overwrite build
outputs and logs. It does not delete `node_modules`, but `npm install` and
`npm rebuild` can overwrite manual changes inside it. Avoid relying on such
changes. The update does not fetch or merge repository changes, and does not
rebuild jtS3H. Source changes without a Node.js version change do not trigger
this update; run `jtScratch build` when a new distribution is needed.

Run `jtScratch build` from an activated Windows shell or terminal to
build the local scratch-editor workspaces and GUI, link the GUI into
scratch-desktop, and create an unsigned production Windows NSIS x64 package.
The installer and unpacked application are written to `scratch-desktop/dist`.
The build runs on Windows with Windows Node.js; it does not use Wine. Logs are
saved to `logs/build_scratch-editor.log` and `logs/build_scratch-desktop.log`
and replaced on each build. This overwrites editor and Desktop build outputs,
changes Windows npm's global GUI link and Desktop's
`node_modules`, and may download build assets. The link remains in place for
`jtScratch start` and subsequent Desktop builds; reinstalling dependencies can
replace it. Existing links to a different checkout are rejected. `jtScratch
build-linked` is a compatibility alias for `jtScratch build`.

Run `jtScratch start` from an activated Windows shell or terminal to
build and link the local editor GUI when necessary, then start the
`scratch-desktop` development server and Electron application. The build is
skipped only when the editor's tracked and non-ignored untracked files, npm
installation marker, Windows build environment, GUI output and Desktop GUI
link are unchanged since a successful build. A status message is displayed
while these checks run; they may take some time. If the npm installation marker
is missing, the editor is always rebuilt. Manual edits inside `node_modules`
or Git-ignored editor files are not tracked: run `jtScratch start --rebuild`
after such changes. Desktop still compiles on each development-server start.
If Desktop build outputs are missing, assets are fetched before startup.
Startup does not create an installer. A rebuild and link have the same side
effects described above; a failed build or fetch prevents startup. The Electron application runs in a native Windows process with
Windows Node.js. Desktop build and start refresh their Windows PATH from the
registry, including the nvm-windows directories, before locating npm.
Once Scratch has started, pressing Ctrl+C stops the development server and
returns to the terminal. The Scratch window may also close; if it remains open,
close it manually. Save your project before pressing Ctrl+C, as Scratch may
close without prompting. Electron's process output is forwarded to the terminal.
Existing `desktop` arguments remain supported as aliases. `build devserv` and
`start devserv` are reserved for future Ubuntu support and currently report an
error. Existing Linux-installed `node_modules` must be preserved or removed
before preparing Windows dependencies; the installer rejects a `.bin`
directory without Windows `.cmd` files, but cannot detect every mixed tree.
It does not delete dependencies.

## Migration assets

`bash migration/migrate.sh` copies the files in `migration/` into
`repos/scratch-editor`, creating directories and overwriting matching files
in that checkout. It resolves paths relative to `migration/` regardless of the
current directory and requires the scratch-editor repository to exist first.

## Memory requirements

The build and start processes can be slow on machines with limited memory. As
a reference, processing on an 8 GB machine can take five times as long as on a
32 GB machine. During a build, VS Code may mistake a temporarily unresponsive
WSL environment for a hang, which can cause the build to fail. If a build
fails this way, run it from an etrobo shell started in shell mode, or from the
addon terminal opened with `addonman open jtScratch terminal`, instead of
using the VS Code integrated terminal.
