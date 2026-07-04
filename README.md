# Deadlock-Aware CPU Scheduler Simulator

Operating Systems course project simulating a round-robin CPU scheduler with
process aging, I/O bursts, and resource requests — with and without deadlock
avoidance — to compare scheduling behavior under contention.

- Reads a process list from `input.txt`: each line defines a process (id,
  arrival time, priority, and a program made of `CPU{...}` bursts, resource
  requests `R[...]`, releases `F[...]`, and `IO{...}` blocks).
- Simulates the ready/run/wait/IO/terminate process lifecycle with aging
  (priority boost while waiting) and a fixed time quantum.
- Produces Gantt charts and input timelines comparing runs with and without
  deadlock handling (see `screenshots/`).

## Structure

```
src/                 AhmadKhdairCode.py — the scheduler simulator
input.txt            Sample process/resource input
screenshots/         Gantt charts and timelines (with/without deadlock handling)
```

## Running

```bash
python3 src/AhmadKhdairCode.py input.txt
```

---
Author: Ahmad Khdair
