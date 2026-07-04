# Ahmad Khdair - 1230500 Section: 2

import sys
import heapq
from collections import deque

qTime = 80
maxAge = 10

stateNew = "NEW"
stateReady = "READY"
stateRun = "RUN"
stateWait = "WAIT"
stateIo = "IO"
stateTerm = "TERM"


class Process:
    def __init__(self, pid, at, pr, program):
        self.pid = pid
        self.arrivalTime = at
        self.basePriority = pr
        self.priority = self.basePriority

        self.program = program

        self.state = stateNew
        self.quantumLeft = qTime
        self.age = 0

        self.readyEnterTime = -1
        self.totalReadyWait = 0

        self.burstIndex = 0
        self.opIndex = 0
        self.opLeft = 0

        self.finishTime = -1
        self.allocated = {}

    def __repr__(self):
        return f"P{self.pid}"


class Simulator:
    def __init__(self, fileName):
        self.time = 0
        self.finished = []

        self.ready = [deque() for _ in range(21)]
        self.wait = []
        self.io = []
        self.counter = 0

        self.totalRes = {}
        self.avail = {}
        self.pending = {}

        self.gantt = []
        self.deadEvents = []

        self.running = None

        self.processes = []
        self.loadInput(fileName)
        self.arrivals = sorted(self.processes, key=lambda p: (p.arrivalTime, p.pid))

    def addAvail(self, rid, amt):
        self.avail[rid] = self.avail.get(rid, 0) + amt
        if rid in self.totalRes:
            self.avail[rid] = min(self.avail[rid], self.totalRes[rid])



    def loadInput(self, fileName):
        with open(fileName, "r", encoding="utf-8") as f:
            raw = f.read()

        for ch in "[]{}(),":
            raw = raw.replace(ch, " ")

        for w in ("CPU", "IO", "R", "F"):
            raw = raw.replace(w, f" {w} ")

        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if not lines:
            sys.exit("File Error")

        first = lines[0].split()
        if len(first) % 2 != 0:
            sys.exit("File Error")

        for i in range(0, len(first), 2):
            rid = int(first[i])
            amt = int(first[i + 1])
            self.totalRes[rid] = amt
            self.avail[rid] = amt

        for line in lines[1:]:
            parts = line.split()
            pid = int(parts[0])
            at = int(parts[1])
            pr = int(parts[2])
            tokens = parts[3:]

            program = [{"type": "CPU", "ops": []}]
            k = 0
            while k < len(tokens):
                tok = tokens[k]

                if tok == "CPU":
                    k += 1
                    continue

                if tok == "IO":
                    ioLen = int(tokens[k + 1])
                    program.append({"type": "IO", "len": ioLen})
                    program.append({"type": "CPU", "ops": []})
                    k += 2
                    continue

                if tok == "R":
                    rid = int(tokens[k + 1])
                    amt = int(tokens[k + 2])
                    program[-1]["ops"].append({"type": "REQ", "rid": rid, "amt": amt})
                    k += 3
                    continue

                if tok == "F":
                    rid = int(tokens[k + 1])
                    amt = int(tokens[k + 2])
                    program[-1]["ops"].append({"type": "REL", "rid": rid, "amt": amt})
                    k += 3
                    continue

                program[-1]["ops"].append({"type": "EXE", "len": int(tok)})
                k += 1

            self.processes.append(Process(pid, at, pr, program))


    def hasReady(self):
        return any(len(q) > 0 for q in self.ready)

    def minReadyPr(self):
        for pr, q in enumerate(self.ready):
            if q:
                return pr
        return None

    def pushReady(self, p):
        pr = p.priority

        if self.running is not None and self.running.priority == pr and not self.ready[pr]:
            self.running.quantumLeft = qTime

        p.state = stateReady
        p.readyEnterTime = self.time
        p.age = 0
        p.quantumLeft = qTime
        self.ready[pr].append(p)

    def popReady(self):
        pr = self.minReadyPr()
        if pr is None:
            return None

        p = self.ready[pr].popleft()
        if p.readyEnterTime != -1:
            p.totalReadyWait += (self.time - p.readyEnterTime)
            p.readyEnterTime = -1

        p.state = stateRun
        p.age = 0
        return p


    def tryWake(self):
        for p in list(self.wait):
            if p.burstIndex >= len(p.program):
                continue
            burst = p.program[p.burstIndex]
            if burst["type"] != "CPU":
                continue
            ops = burst["ops"]
            if p.opIndex >= len(ops):
                continue
            op = ops[p.opIndex]
            if op["type"] != "REQ":
                continue

            rid, amt = op["rid"], op["amt"]
            if self.avail.get(rid, 0) >= amt:
                self.avail[rid] -= amt
                p.allocated[rid] = p.allocated.get(rid, 0) + amt

                self.wait.remove(p)
                self.pending.pop(p.pid, None)

                p.opIndex += 1
                self.pushReady(p)


    def findDeadlock(self):
        if not self.wait:
            return []

        work = dict(self.avail)

        alive = []
        for p in self.processes:
            if p.state == stateTerm:
                continue
            if p.state == stateWait or p.allocated:
                alive.append(p)

        finish = {p.pid: False for p in alive}

        changed = True
        while changed:
            changed = False
            for p in alive:
                if finish[p.pid]:
                    continue

                need = self.pending.get(p.pid)
                ok = True
                if need is not None:
                    rid, amt = need
                    if amt > work.get(rid, 0):
                        ok = False

                if ok:
                    for r, a in p.allocated.items():
                        work[r] = work.get(r, 0) + a
                    finish[p.pid] = True
                    changed = True

        dead = []
        for p in alive:
            if (not finish[p.pid]) and p.allocated:
                dead.append(p.pid)
        return dead

    def killVictim(self, deadPids):
        victims = [p for p in self.processes if p.state != stateTerm and p.pid in deadPids]
        if not victims:
            return False

        victim = max(victims, key=lambda p: (p.priority, sum(p.allocated.values()), p.pid))

        self.deadEvents.append({"t": self.time, "killed": victim.pid})


        for r, a in victim.allocated.items():
            self.addAvail(r, a)

        victim.allocated.clear()

        if victim in self.wait:
            self.wait.remove(victim)
        self.pending.pop(victim.pid, None)

        victim.state = stateTerm
        victim.finishTime = self.time

        if victim.readyEnterTime != -1:
            victim.totalReadyWait += (self.time - victim.readyEnterTime)
            victim.readyEnterTime = -1

        self.finished.append(victim)
        self.tryWake()
        return True

    def handleDeadlock(self):
        if not self.wait or self.running is not None or self.hasReady() or self.io:
            return False

        dead = self.findDeadlock()
        if dead and self.killVictim(dead):
            if self.running is None and self.hasReady():
                self.running = self.popReady()
            return True
        return False


    def finishProc(self, p):
        p.state = stateTerm
        p.finishTime = self.time


        for r, a in p.allocated.items():
            self.addAvail(r, a)

        p.allocated.clear()

        self.pending.pop(p.pid, None)
        self.tryWake()
        self.finished.append(p)

    def runInstant(self):
        while self.running is not None:
            p = self.running

            if p.burstIndex >= len(p.program):
                self.finishProc(p)
                self.running = None
                return False

            burst = p.program[p.burstIndex]

            if burst["type"] == "IO":
                p.state = stateIo
                retTime = self.time + burst["len"]
                self.counter += 1
                heapq.heappush(self.io, (retTime, self.counter, p))
                self.running = None
                return False

            ops = burst["ops"]

            if p.opIndex >= len(ops):
                p.burstIndex += 1
                p.opIndex = 0
                p.opLeft = 0
                continue

            op = ops[p.opIndex]


            if op["type"] == "REL":
                rid, amt = op["rid"], op["amt"]

                held = p.allocated.get(rid, 0)
                real = min(amt, held)

                if real > 0:
                    self.addAvail(rid, real)

                    newHeld = held - real
                    if newHeld == 0:
                        p.allocated.pop(rid, None)
                    else:
                        p.allocated[rid] = newHeld

                p.opIndex += 1
                self.tryWake()
                continue

            if op["type"] == "REQ":
                rid, amt = op["rid"], op["amt"]
                if self.avail.get(rid, 0) >= amt:
                    self.avail[rid] -= amt
                    p.allocated[rid] = p.allocated.get(rid, 0) + amt
                    p.opIndex += 1
                    continue

                p.state = stateWait
                self.pending[p.pid] = (rid, amt)
                self.wait.append(p)
                self.running = None
                return False

            if op["type"] == "EXE":
                if p.opLeft == 0:
                    p.opLeft = op["len"]
                return True

            p.opIndex += 1

        return False


    def doAging(self):
        for pr in range(21):
            q = self.ready[pr]
            for _ in range(len(q)):
                p = q.popleft()
                p.age += 1

                if p.age >= maxAge and p.priority > 0:
                    new_pr = p.priority - 1
                    p.priority = new_pr
                    p.age = 0


                    if (self.running is not None
                            and self.running.priority == new_pr
                            and not self.ready[new_pr]):
                        self.running.quantumLeft = qTime

                    self.ready[new_pr].append(p)
                else:
                    q.append(p)


    def tick(self):
        while True:
            if self.running is not None:
                p = self.running

                m = self.minReadyPr()
                if m is not None and m < p.priority:
                    self.pushReady(p)
                    self.running = None
                    continue


                if p.quantumLeft <= 0:
                    if self.ready[p.priority]:
                        self.pushReady(p)
                        self.running = None
                        continue
                    p.quantumLeft = qTime

            if self.running is not None:
                ok = self.runInstant()
                if self.running is None or not ok:
                    continue

            if self.running is None:
                self.running = self.popReady()

            if self.running is None:
                self.handleDeadlock()
                if self.running is None:
                    return "IDLE"
                continue

            ok = self.runInstant()
            if self.running is None or not ok:
                continue

            p = self.running
            p.opLeft -= 1
            p.quantumLeft -= 1
            if p.opLeft == 0:
                p.opIndex += 1

            return f"P{p.pid}"

    def run(self):
        self.running = None
        while len(self.finished) < len(self.processes):

            while self.arrivals and self.arrivals[0].arrivalTime <= self.time:
                self.pushReady(self.arrivals.pop(0))


            while self.io and self.io[0][0] <= self.time:
                _, _, p = heapq.heappop(self.io)
                p.priority = p.basePriority
                p.age = 0
                p.burstIndex += 1
                p.opIndex = 0
                p.opLeft = 0

                if p.burstIndex >= len(p.program):
                    self.finishProc(p)
                else:
                    self.pushReady(p)

            who = self.tick()

            if len(self.finished) == len(self.processes) and who == "IDLE":
                break


            if not self.gantt or self.gantt[-1][0] != who:
                self.gantt.append([who, self.time, self.time + 1])
            else:
                self.gantt[-1][2] = self.time + 1

            self.doAging()
            self.time += 1

        self.printReport()


    def printReport(self):

        n = len(self.finished)
        sum_ta = 0
        sum_wt = 0
        for p in self.finished:
            sum_ta += (p.finishTime - p.arrivalTime)
            sum_wt += p.totalReadyWait

        avg_ta = (sum_ta / n) if n else 0.0
        avg_wt = (sum_wt / n) if n else 0.0

        print(f"Avg WT: {avg_wt:.2f}")
        print(f"Avg TA: {avg_ta:.2f}")


        print("\n--- Deadlocks ---")
        if not self.deadEvents:
            print("No deadlocks detected")
        else:
            for d in self.deadEvents:
                print(f"Time: {d['t']} | Killed: P{d['killed']}")


        print("\n--- Gantt ---")
        for who, s, e in self.gantt:
            print(f"{s} --[{who}]--> {e}")

sim = Simulator("input.txt")
sim.run()