#!/usr/bin/env python3
"""Run and summarize the paced Linux CLAP matrix for issue #62."""
import argparse
import collections
from contextlib import ExitStack, contextmanager
import itertools
import json
import os
from pathlib import Path
import platform
import random
import selectors
import statistics
import subprocess
import sys
import tempfile


def emit(record):
    print(json.dumps(record), flush=True)


def uptime():
    return subprocess.check_output(["uptime"], text=True).strip()


@contextmanager
def worker(binary, cpus):
    with tempfile.TemporaryDirectory(prefix="ca72-cpu-") as isolated:
        env = dict(os.environ, XDG_DATA_HOME=isolated, XDG_CONFIG_HOME=isolated,
                   XDG_RUNTIME_DIR=isolated, CA72_SEATS_DIR=isolated)
        command = [
            "taskset", "-c", ",".join(map(str, sorted(cpus))),
            str(Path(binary).resolve()), "--ignored", "--exact", "--nocapture",
            "cpu_matrix::cpu_matrix_case",
        ]
        with subprocess.Popen(command, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT) as process, selectors.DefaultSelector() as ready:
            ready.register(process.stdout, selectors.EVENT_READ)
            pending = b""

            def measure(settings):
                nonlocal pending
                process.stdin.write((" ".join(map(str, settings)) + "\n").encode())
                process.stdin.flush()
                messages = []
                while ready.select(timeout=120):
                    data = os.read(process.stdout.fileno(), 65536)
                    if not data:
                        raise RuntimeError(b"\n".join(messages + [pending]).decode(errors="replace"))
                    pending += data
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        if line.startswith(b"cpu_matrix: "):
                            return dict(item.split("=") for item in line.decode().split()[1:])
                        messages.append(line)
                raise TimeoutError("CLAP test took more than 120 seconds without output")

            try:
                yield measure
            finally:
                process.stdin.close()
                try:
                    if process.wait(timeout=10) and not pending:
                        print(f"{binary}: CLAP test exited with {process.returncode}", file=sys.stderr)
                except subprocess.TimeoutExpired:
                    process.kill()


def run(args):
    binaries = dict(spec.split("=", 1) for spec in args.binary)
    for commit in binaries:
        if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
            raise SystemExit(f"expected full git commit, got {commit!r}")
    if len(binaries) != len(args.binary):
        raise SystemExit("duplicate commit")
    native = os.sched_getaffinity(0)
    four = set(map(int, args.four_cpus.split(",")))
    if len(four) != 4 or not four <= native:
        raise SystemExit("--four-cpus must name four distinct CPUs in the current affinity")
    siblings = {
        Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text().strip()
        for cpu in four
    }
    if len(siblings) != 4:
        raise SystemExit("--four-cpus must use four physical cores")
    if args.repeats < 5:
        raise SystemExit("the matrix requires at least five repetitions")

    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    emit(dict(type="host", cpu=cpu, host=platform.node(), kernel=platform.release(),
              uptime=uptime(), native=sorted(native), four=sorted(four), commits=list(binaries)))
    cases = list(itertools.product(("native", "four"), (44100, 48000, 96000), (64, 256, 1024),
                                   (0, 1, 2), (0, 1, 4, 8), (1, 4)))
    randomizer = random.Random(62)
    with ExitStack() as processes:
        measure = {
            (affinity, commit): processes.enter_context(worker(binary, cpus))
            for affinity, cpus in (("native", native), ("four", four))
            for commit, binary in binaries.items()
        }
        for repeat in range(1, args.repeats + 1):
            emit(dict(type="repeat", repeat=repeat, uptime=uptime()))
            randomizer.shuffle(cases)
            for case in cases:
                affinity, *settings = case
                commits = list(binaries)
                randomizer.shuffle(commits)
                for commit in commits:
                    load = os.getloadavg()
                    try:
                        metrics = measure[affinity, commit](settings)
                    except (OSError, RuntimeError) as error:
                        raise SystemExit(f"{commit} {case} repeat {repeat}\n{error}") from error
                    emit(dict(type="case", case=case, repeat=repeat, commit=commit, load=load,
                              **{key: float(value) for key, value in metrics.items()}))
    emit(dict(type="end", uptime=uptime()))


def spread(values, precision):
    return (f"{statistics.median(values):.{precision}f} "
            f"[{min(values):.{precision}f}–{max(values):.{precision}f}]")


def table(args):
    rows = collections.defaultdict(dict)
    with open(args.input, encoding="utf-8") as source:
        records = [json.loads(line) for line in source]
    commits = records[0]["commits"]
    for row in records:
        if row["type"] == "case":
            key = (tuple(row["case"]), row["commit"])
            if row["repeat"] in rows[key]:
                raise SystemExit(f"duplicate repetition of {key}")
            rows[key][row["repeat"]] = row
    cases = sorted({case for case, _ in rows})
    if records[-1]["type"] != "end" or len(cases) != 432:
        raise SystemExit("incomplete matrix")
    print("| CPUs | Hz | Frames | Quality | Mode | Instances | "
          + " | ".join(f"`{commit[:8]}`" for commit in commits) + " |")
    print("| --- | ---: | ---: | --- | --- | ---: | " + " | ".join("---" for _ in commits) + " |")
    for affinity, rate, block, quality, voices, instances in cases:
        case = (affinity, rate, block, quality, voices, instances)
        columns = []
        for commit in commits:
            runs = list(rows[case, commit].values())
            if len(runs) < 5:
                raise SystemExit(f"missing repetitions of {case} {commit}")
            metrics = [spread([100 * r[key] for r in runs], 1) for key in ("mean", "p99", "cpu")]
            metrics.append(spread([r["late"] for r in runs], 1) + f' / {int(runs[0]["blocks"])}')
            columns.append(" / ".join(metrics))
        label = "Mono" if voices == 0 else f"Poly {voices}"
        quality_label = ("LO", "HI", "ULTRA")[quality]
        print(f"| {affinity} | {rate} | {block} | {quality_label} | {label} | {instances} | "
              + " | ".join(columns) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    run_args = commands.add_parser("run")
    run_args.add_argument("--four-cpus", required=True, help="comma-separated logical CPU IDs")
    run_args.add_argument("--repeats", type=int, default=5)
    run_args.add_argument("binary", metavar="COMMIT=CLAP_HOST_TEST", nargs="+")
    run_args.set_defaults(action=run)
    table_args = commands.add_parser("table")
    table_args.add_argument("input", help="JSONL from the run command")
    table_args.set_defaults(action=table)
    args = parser.parse_args()
    args.action(args)


if __name__ == "__main__":
    main()
