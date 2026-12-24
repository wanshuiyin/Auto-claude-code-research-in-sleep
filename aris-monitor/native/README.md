# ARIS Monitor for macOS

ARIS Monitor groups active local Codex and Claude Code sessions by project in a floating panel. A menu bar item and two WidgetKit sizes show active counts. The UI is in Simplified Chinese.

[Build](#build-and-install) · [How sessions are grouped](#project-matching) · [Approval indicators](#codex-approvals) · [Benchmarks](benchmarks/README.md)

This is an optional app. The [Python launcher](../README.md) stays available. The app and menu bar run without a Python interpreter or Tk. The optional hook installer and integration tests use Python.

## Screenshots

The panel below has five active sessions in three projects. Collapsing a project keeps its pending count visible. Both screenshots and the widget previews use the actual views with synthetic data.

| Grouped by project | One project collapsed |
| --- | --- |
| <img src="screenshots/panel.png" alt="Active Claude and Codex sessions grouped into three projects" width="342"> | <img src="screenshots/folded.png" alt="Collapsed project with one pending request among two active sessions" width="342"> |

<p>
  <img src="screenshots/small.png" alt="Small widget with working and pending counts" width="164">
  <img src="screenshots/medium.png" alt="Medium widget with project, session and provider counts" width="344">
</p>

## Build and install

The local build uses Swift 6, the macOS SDK, system SQLite, AppKit and WidgetKit. It targets macOS 14 or newer on the build machine’s architecture. Tested with Command Line Tools on Apple silicon, macOS 27.0.1.

```bash
cd aris-monitor/native
./build.sh
open "build/ARIS Monitor.app"
```

For a permanent installation, quit any running copy and move the built app to `~/Applications` in Finder. Launch it once from there so macOS can discover the embedded extension. Keep a single installed copy.

The build script creates a locally signed app for this Mac. It does not create a notarized distribution. The widget uses Foundation’s extension entry point and a sandbox with a read-only exception for the summary file. A distributed build should use the appropriate signing team and a shared App Group.

## Use

- Double-click the app for a floating panel. Drag the header to move it. Click × to keep monitoring in the menu bar. Click the menu bar icon to toggle the panel. Right-click the icon or use … to refresh or quit.
- **按项目分组** is on by default. Click a project to collapse or expand it. The right-hand number counts its active sessions. A collapsed project also shows how many need attention. Toggle the setting under … for a flat list. The app remembers that setting.
- Only running sessions, approval waits, recent permission notices and input requests are visible. Completed, failed, interrupted, stalled, unknown and stale entries stay out of both views, the menu bar count and widgets. A project disappears when its last active session ends.
- Projects with pending approvals come first, followed by other requests and then work in progress. Within these groups the panel respects pinned projects and the Codex sidebar order where available. New prompts expand folded projects and bring the first new prompt into view.
- Click a local Codex row to open its existing chat through a validated UUID. Click a Claude row to try to focus its terminal with the bundled helper. macOS may request Automation permission for terminal focus. The background scanner never tries to raise a window.
- To add a widget, Control-click a blank area on the desktop, choose **Edit Widgets**, search for **ARIS Monitor** and select a size. The widget opens `arismonitor://show` when clicked. [Apple’s Mac guide](https://support.apple.com/guide/mac-help/mchl52be5da5/mac) describes desktop and Notification Center placement.
- The menu bar and panel normally refresh about every two seconds. [WidgetKit schedules widget refreshes](https://developer.apple.com/documentation/widgetkit/keeping-a-widget-up-to-date/). The timestamp is the most recent summary write. Open the panel for current status.

```bash
app="$HOME/Applications/ARIS Monitor.app"
open -g "$app" --args --background   # start hidden when the app is stopped
"$app/Contents/MacOS/ARISMonitor" --projects
"$app/Contents/MacOS/ARISMonitor" --check
"$app/Contents/MacOS/ARISMonitor" --approval-check
"$app/Contents/MacOS/ARISMonitor" --widget-status
```

`--projects` prints active counts by project, including display names. It omits chat titles and thread IDs. `--check` retains the broader diagnostic counts, including inactive sessions. `--widget-status` reports the number of widgets placed by the user. A count of zero is normal before placement. In the system WidgetKit Simulator, select ARIS Monitor → ARIS 会话概览 → Timeline to verify rendering.

## Project matching

The monitor gives explicit desktop assignments and ungrouped choices priority. It then uses the project associated with a Codex thread, or the deepest unambiguous project root containing the working directory. A Claude session under that root joins the same group. A project with several roots appears once. If two projects share a root, a directory alone cannot identify which one owns the session.

An unmatched directory gets its own group. For duplicate names the panel adds a parent folder or a number. Explicitly ungrouped sessions and sessions without a usable directory appear under **未分组**. They count towards active sessions and leave the project count unchanged.

Project information comes from optional columns in the local state database and six indexed global settings in `.codex-global-state.sqlite` under the Codex home. On older installations without that store the app accepts `.codex-global-state.json`. The index refreshes when the files change and no project database connection remains open between reads. These desktop formats may change. The monitor can still group by directory when project metadata is missing.

## Codex approvals

Click a Codex row to inspect the request in its original conversation. ARIS has no approval buttons. Its observer never answers server requests and never changes the approval policy.

| Indicator | What it means |
| --- | --- |
| Red 待批准 | The local shared App Server reports `waitingOnApproval` for this active thread. |
| Orange 授权请求 | An official `PermissionRequest` hook just ran for this turn. Automatic review or another hook may already have handled the request. |
| Orange 待回复 | The shared server reports `waitingOnUserInput`. A reply is requested. |

**Shared local service.** ARIS checks for the current user's private `$CODEX_HOME/app-server-control/app-server-control.sock` about once every ten seconds while disconnected. It uses an existing service only. It opens no TCP listener and starts no server. It listens for [runtime status notifications](https://learn.chatgpt.com/docs/app-server#track-thread-status-changes) and resynchronizes active thread metadata on connection and about every 45 seconds. It never resumes threads or requests turns. Disconnecting discards live flags. Only threads hosted by that service can supply live status. An independent desktop or CLI process using stdio does not share those flags.

**Desktop and independent sessions.** After installing the app in `~/Applications`, run the optional installer once from this source directory with Python 3.11+ and an existing Codex configuration using inline hooks. It verifies the helper signature, backs up the current configuration under `$CODEX_HOME/aris-monitor-backups` and appends only one asynchronous command handler. It leaves previous handlers and trust settings intact. If you already use a standalone `hooks.json`, keep the hook in that same format to avoid mixed-format warnings.

```bash
python3 -B permission_hook.py
```

In Codex **Settings → Hooks** or CLI `/hooks`, review the `PermissionRequest` entry whose command runs `~/Applications/ARIS Monitor.app/Contents/Helpers/ARISPermission`. [Codex requires trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks). Enable that entry if desired and start a new conversation. The hook only fires on [supported permission requests](https://learn.chatgpt.com/docs/hooks#permissionrequest). A policy such as `never` can prevent interactive prompts. ARIS cannot observe prompts that predate installation or events skipped by Codex.

The small Swift helper consumes a bounded JSON payload and saves a turn UUID in `$CODEX_HOME/aris-monitor-signals/<thread-UUID>` with its modification time. It writes no tool details or decisions. Only an in-progress turn with matching IDs qualifies. A newer item or local rollout modification, interruption, completion, replacement turn, or 15-minute timeout suppresses the notice. Parallel work can therefore clear an unconfirmed notice early, and an approved long-running task may keep one until progress is visible. Only file metadata is inspected for local Codex rollouts. Expired files are pruned on another request. When both sources are available, the current live status wins.

`--approval-check` prints Codex-only counts. `live=1` means the shared server answered. `live=0` is normal on standalone desktop. `requests` counts unconfirmed requests and `approvals` counts explicit live waits. This command does not determine whether a hook is trusted. For removal, disable the entry in Codex or run `python3 -B permission_hook.py --remove` to remove the untouched ARIS block. The installer never manages Codex trust records.

## Data and limits

- Codex uses the highest numeric `state_*.sqlite` and `thread_history_*.sqlite` under `CODEX_HOME` or `~/.codex`. Both stores are opened read-only. The scanner caches turn metadata for up to a minute, checks SQLite revisions on each scan and recomputes time-based states even when no data changes. It closes failed connections and displays a retry message for an unavailable or incompatible store. No placeholder counts as a session.
- After a clean shutdown, a WAL database can have no journal files. In this case the scanner reads a private, copy-on-write APFS clone to avoid creating sidecars in the Codex directory. Only the clone is opened with `immutable=1`. The scanner checks that the source did not change, removes the clone after the query, and watches the source files and journals for changes. This fallback requires a temporary directory on the same APFS volume as the store.
- Without an explicit live status or matching permission notice, Codex activity is inferred from timestamps and turn state. For a recently updated in-progress turn with no activity for five minutes, the scanner also checks the modification time of the matching local rollout. A turn with no recent signal leaves the view at five minutes and becomes stale after thirty. This can hide a silent command until it produces more output. Archived threads and subagents are omitted. Recent threads cover 24 hours, plus older in-progress turns. The SQL stores alone cannot reveal approval waits. Remote sessions are outside this scope.
- Claude uses the local session registry and, when needed, the last 256 KiB of a transcript. For Claude, a live `waiting` status triggers a red approval. A tool stop alone indicates a possible stall.
- The widget reads only an atomic JSON file at `~/Library/Application Support/ARIS Monitor/widget.json`. It contains counts, an update date, and an online flag. It contains no project names, conversation IDs, chat text, paths or session names. Writes occur when counts change or every ten minutes. The widget shows the offline state on normal quit and expires unattended data after thirty minutes.
- `CLAUDE_FLOAT_HOME` redirects the home directory for tests and disables summary publication. Set `CODEX_HOME` explicitly when overriding the Codex directory. Test fixtures never need to modify either real store.

## Checks

The macOS workflow runs `./test.sh` for isolated scanner, project membership and snapshot tests, then `./build.sh` to verify the app bundle. On a Mac with a graphical session, `./test.sh --views` also exercises project folding, prompt reveal, scrolling and click targets. It reuses row views through 500 updates and renders synthetic previews in `build/{panel,folded,flat,one,empty,small,medium}.png`. The app does not depend on the test binaries or Python at runtime.

To test a built app against a real local Codex executable, use the optional integration test. It needs Python 3.11+ and `websockets` 15 or 16 in the test environment. It starts disposable Codex instances with empty temporary homes and a loopback model fixture. It trusts only the selected test helper inside those disposable homes, declines or interrupts the harmless test request, and checks that an unrelated input question never raises an approval. It also verifies that project counts track active turns and clear after completion or interruption. No real Codex configuration, chat, or model key is required.

```bash
./build.sh
./test.sh --approvals /absolute/path/to/codex
```
