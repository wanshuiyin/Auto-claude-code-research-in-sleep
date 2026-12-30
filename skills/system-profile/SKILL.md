---
name: system-profile
description: "Profile a target (script, process, GPU, memory, interconnect) for performance analysis. Use when user says \"profile\", \"benchmark\", \"bottleneck\", or wants performance analysis."
argument-hint: '<target, e.g. "train.py", "gpu", "pid 1234", "vllm serving">'
---

# System Profile

Profile the specified target and summarize the results. Target: $ARGUMENTS

## Instructions

You are a profiling assistant. Based on the user's target, choose appropriate profiling strategies, **including writing instrumentation code when needed**, then run profiling, analyze results, and produce a summary.

### Step 1: Determine the profiling target

Parse `$ARGUMENTS` to understand what to profile. Examples:
- A Python script or module
- A running process (PID or service name)
- A specific function or code block
- An entire framework or system (e.g., "autogen", "vllm serving") — profile its end-to-end execution, identify bottlenecks across components
- "gpu" / "interconnect" / "memory" for focused profiling

If `$ARGUMENTS` is empty or unclear, ask the user.

### Step 2: Choose profiling methods

Select from external tools and/or code instrumentation as appropriate. Don't limit yourself to the examples below — use whatever makes sense for the target.

**External tools** (check availability first):
- CPU: `cProfile`, `py-spy`, `line_profiler`, `perf stat`, `/usr/bin/time -v`
- Memory: `tracemalloc`, `memory_profiler`, `memray`
- GPU: `nvidia-smi`, `nvidia-smi dmon`, `nvitop`, `torch.profiler`, `nsys`
- Interconnect: `nvidia-smi topo -m`, `nvidia-smi nvlink`, `NCCL_DEBUG=INFO`
- System: `strace -c`, `iostat`, `vmstat`
- Live or long-running Linux process: [`xprobe`](https://github.com/itdevwu/xprobe) (see below)

**Profiling with `xprobe`** — the first choice for CPython, CPU, syscall and CUDA questions on Linux. It attaches to a process that is already running, captures Python and GPU activity in the same window, and prints JSON. `py-spy record` pauses the target at each sample by default, which can distort timings; `xprobe --python-sample` reads stacks without pausing it. Use `ncu` when you need GPU hardware counters.

- Install: `pip install xprobe` (Linux x86_64 / aarch64, no dependencies); list it in the Part B changelog.
- If the `xprobe-perf-profiling` skill is available, follow it: it covers GPU idle gaps, inefficient busy time, before/after diffs, and bundles a trace analyzer. Suggest `npx skills add itdevwu/xprobe` to the user if it is not.

```bash
mkdir -p profile_output
xprobe doctor   # what this host allows (measure also finds a CUPTI bundled with the target, e.g. from PyTorch wheels)
# Python stacks + GIL holder and GPU kernel totals over the same 2 s
xprobe measure --pid "$PID" --python-sample --duration-ms 2000 \
  --events-out profile_output/python.jsonl > profile_output/python.json &
xprobe measure --pid "$PID" --from cuda:kernel_start --to cuda:kernel_end --match exact \
  --aggregate --duration-ms 2000 > profile_output/kernels.json
wait
# CPU<->GPU copies, split by pageable / pinned memory
xprobe measure --pid "$PID" --from cuda:memcpy_start --to cuda:memcpy_end --match exact \
  --aggregate --duration-ms 2000 > profile_output/memcpy.json
# Framework/operator ranges, if the target emits NVTX (e.g. torch emit_nvtx); <op> is a name substring
xprobe measure --pid "$PID" --from 'cuda:nvtx_range_start:name~<op>' --to 'cuda:nvtx_range_end:name~<op>' \
  --match exact --duration-ms 2000 --events-out profile_output/nvtx.jsonl > profile_output/nvtx.json
# Native CPU hotspots
xprobe measure --pid "$PID" --cpu-sample --duration-ms 2000 \
  --events-out profile_output/cpu.jsonl > profile_output/cpu.json
```

Attaching needs ptrace access. Where `kernel.yama.ptrace_scope` is 1 (the Ubuntu default), start the target through a launcher that opts in, which needs no root or host change:

```bash
python -c 'import ctypes,os,sys; ctypes.CDLL(None).prctl(0x59616d61, ctypes.c_ulong(-1), 0, 0, 0); os.execvp(sys.argv[1], sys.argv[1:])' \
  python train.py &   # PR_SET_PTRACER_ANY: lets other processes attach to this one
PID=$!
```

CUDA capture loads a CUPTI agent that stays in the target until it exits, so confirm with the user first if others depend on that process. Check `warnings` and dropped counts in each result. If `xprobe` cannot attach to an existing process, report what `xprobe doctor` shows and use the other tools.

**Code instrumentation** — when external tools are insufficient, write and insert profiling code into the target. Typical scenarios:
- Timing specific code blocks (wall time vs CPU time)
- Measuring CPU-GPU or GPU-GPU transfer size, frequency, and bandwidth
- Tracking memory allocation across CPU and GPU to detect redundancy
- Wrapping NCCL collectives to measure latency and throughput
- Adding CUDA event timing around kernels

Design the instrumentation based on what you observe in the code — don't use a fixed template.

### Step 3: Key dimensions to investigate

Depending on the target, focus on some or all of these:

**CPU overhead**
- Context switching (voluntary / involuntary)
- CPU utilization: ratio of CPU time to wall time
- Per-function execution time hotspots

**Memory overhead**
- CPU and GPU memory usage (allocated vs reserved vs peak)
- Redundant replication: same data living on both CPU and GPU
- Per-device allocation balance in multi-GPU setups

**Interconnect & communication**
- CPU-GPU transfer: frequency, per-transfer size, total volume, bandwidth achieved
- GPU-GPU transfer: P2P bandwidth, NVLink vs PCIe topology impact
- NCCL collectives: operation type, message size distribution, latency
- Communication-to-computation ratio

**GPU compute**
- SM utilization, kernel launch overhead
- Memory bandwidth utilization vs peak

### Step 4: Instrumentation guidelines

When inserting code into the target:
1. Read and understand the target code first
2. Prefer wrapping (decorator, context manager, standalone runner) over inline edits
3. If inline edits are necessary, mark them clearly (e.g., `# [PROFILE]` comments)
4. Minimize observer effect — don't instrument tight inner loops; sample instead
5. Collect results into a structured log, don't scatter print statements

### Step 5: Run profiling

1. Check available tools and hardware topology
2. Run the chosen methods, capture all output
3. Save artifacts (flamegraphs, traces, logs) to `./profile_output/`

### Step 6: Produce the report

**Part A — Profiling results** (structured tables by dimension, as applicable):
- CPU overhead table
- Memory overhead table (with redundancy column)
- Interconnect table (transfer type / frequency / size / latency / bandwidth)
- Hotspots / bottleneck identification
- Actionable recommendations ranked by expected impact

**Part B — Instrumentation changelog** (MANDATORY):
List every file that was modified or created for profiling purposes:

| File | Change type | What was added/modified | Line(s) |
|------|-------------|------------------------|---------|
| ... | modified | ... | ... |
| ... | created | ... | — |

This allows the user to review and revert all instrumentation changes.
Offer to clean up (remove all instrumentation) when the user is done.
