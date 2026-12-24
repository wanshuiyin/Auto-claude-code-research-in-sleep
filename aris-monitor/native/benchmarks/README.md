# Measuring ARIS Monitor on macOS

These measurements compare the [upstream Python monitor](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/tree/444b81d177284fd763db28c91db8f297952b0915/aris-monitor) with the Swift implementation in this directory. The shared workload uses Claude Code sessions because that upstream revision only supports Claude Code. All sessions are synthetic.

The machine was an Apple M2 Pro running macOS 27.0.1, Python 3.14.8, Tk 9.1 and Swift 6.4. These are short local observations. Hardware, memory pressure, transcript shape and desktop activity can affect the numbers.

## Time per scan

Run the following from `aris-monitor/native` with the original `../scanner.py` present. The driver uses Python's standard library, compiles a temporary Swift executable with optimizations, and gives both scanners the same temporary home.

```bash
python3 -B benchmarks/compare.py
```

Each case runs 10 warm-up pairs followed by 200 measured pairs, alternating which scanner goes first. We time the scanner call inside each process. This excludes startup, fixture preparation, interprocess communication, window rendering and the two-second polling interval. Each measured pair must return five sessions, four working and one waiting for approval.

One session has an explicit waiting flag. In the first case the other four have fresh busy flags. In the remaining cases they rely on the transcript tail to detect background work. Each log contains 45 assistant records with 6,000 characters of padding per record, then a queue operation. Touching a file changes the timestamp while keeping the expected status fixed.

| Four working sessions | Python median | Swift median | Python p95 | Swift p95 |
| --- | ---: | ---: | ---: | ---: |
| Busy flags in registry | 215.3 µs | 129.3 µs | 316.1 µs | 192.9 µs |
| Unchanged logs | 2,138.2 µs | 146.3 µs | 2,415.5 µs | 249.5 µs |
| One log touched before every pair | 2,105.6 µs | 207.5 µs | 2,427.8 µs | 340.8 µs |
| All four logs touched before every pair | 2,141.5 µs | 433.6 µs | 2,482.8 µs | 630.2 µs |

Each column reports the median of that statistic across [three runs](measurements.csv). Swift caches unchanged registry entries and transcript state and reads backwards through the bounded tail when a file changes. The last record in this fixture provides useful evidence immediately. Logs with many unrelated trailing records can require more work.

## Visible panel

The table shows the main process for each visible panel. The shared fixture was the unchanged-log case from [compare.py](compare.py). Each window first showed a single pending approval. After 3.2 seconds we added four running sessions, let the panel settle for 4.5 seconds, and sampled `/bin/ps -p PID -o time=,rss=` every three seconds for about 45 seconds. We removed those sessions after the last sample. Window heights confirmed the transition from one row to five and back to one. We ran the apps separately and reversed their order for the second pair.

| Pair and order | Python CPU | Swift CPU | Python median RSS | Swift median RSS |
| --- | ---: | ---: | ---: | ---: |
| 1 · Swift first | 1.260% | 0.155% | 99.41 MiB | 32.47 MiB |
| 2 · Python first | 1.481% | 0.088% | 109.05 MiB | 44.05 MiB |
| Mean of the two runs | 1.371% | 0.122% | 104.23 MiB | 38.26 MiB |

[Panel samples](panel.csv) contain elapsed seconds, cumulative process CPU seconds and RSS in MiB. CPU is the change in process CPU time divided by elapsed wall time as a percentage of one core. The mean RSS figure averages the two per-run medians. The Swift process used about **91% less CPU time per second** and **63% less median RSS** on this workload. RSS can include shared pages. CPU time is quantized to hundredths of a second, so small differences are noisy.

The Python panel was launched using `python3 -B aris-monitor/widget.py` and the Swift panel via the release binary built by `build.sh`. Both used a temporary fixture home, the default two-second refresh, and their usual layout. The Swift fixture disables widget snapshot writes. These numbers exclude startup, WindowServer and widget extension processes. They describe a quiet desktop workload with unchanged data over two short runs. They do not measure battery life, startup time or total system memory.

## Codex and background monitoring

These are additional Swift measurements. The fixture had 5,000 threads and 50,000 turns in two SQLite stores, six Claude registry entries and two active Codex projects sharing a directory.

- After each of 200 committed status changes, the next scan returned the expected status. Median scan time was 1.958 ms and p95 was 2.333 ms.
- A separate writer committed 1,000 changes while the scanner ran 739 times. There were no invalid states or busy checkpoints. Both stores passed SQLite `quick_check`.
- Advancing a simulated clock by two seconds per scan covered 24 hours in 43,200 scans. The process held six file descriptors at both endpoints. The loop took 7.17 seconds of wall time. This measures simulated aging and resource cleanup.
- Running the built app with `--background` and the same static data for 75.20 seconds including startup used 0.213% of one CPU core on average and a median of 51.70 MiB RSS, sampled at five-second intervals. Both active projects were present at the beginning and end.

The [scanner tests](../ScannerTests.swift) cover live WAL writes, checkpointed databases, expiry, approval signals, project reassignment and widget privacy. The additional load and timing checks above were run locally. CI has no performance threshold.
