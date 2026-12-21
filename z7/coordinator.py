import argparse
import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

MOD = 999999937


def chunk_id(seed, iterations, start, stop):
    return hashlib.sha256(f'{seed}|{iterations}|{start}|{stop}'.encode()).hexdigest()[:16]


class State:
    def __init__(self, directory, job=None, size=None):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / 'state.json'
        self.lock = threading.Lock()
        if self.file.exists():
            self.dane = json.loads(self.file.read_text())
            if job and (job['seed'], job['iterations'], job['start'], job['stop']) != tuple(
                    self.dane['job'][k] for k in ('seed', 'iterations', 'start', 'stop')):
                sys.exit('state belongs to a different job')
        else:
            chunks = {}
            for start in range(job['start'], job['stop'], size):
                stop = min(start + size, job['stop'])
                cid = chunk_id(job['seed'], job['iterations'], start, stop)
                chunks[cid] = {'id': cid, 'start': start, 'stop': stop, 'seed': job['seed'],
                               'iterations': job['iterations'], 'state': 'pending',
                               'value': None, 'worker': None}
            self.dane = {'job': job, 'chunk_size': size, 'chunks': chunks}
            self.save()

    def save(self):
        tmp = self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.dane, indent=1))
        os.replace(tmp, self.file)

    def log(self, **wpis):
        wpis = {'t': round(time.time(), 3), **wpis}
        with open(self.dir / 'log.jsonl', 'a') as f:
            f.write(json.dumps(wpis) + '\n')
        print(json.dumps(wpis), flush=True)

    def accept(self, result, worker):
        with self.lock:
            cid = chunk_id(result['seed'], result['iterations'], result['start'], result['stop'])
            c = self.dane['chunks'].get(cid)
            if c is None:
                self.log(event='rejected', chunk=cid, worker=worker, reason='unknown chunk')
                return False
            if c['state'] == 'done':
                self.log(event='duplicate', chunk=cid, worker=worker, decision='ignored')
                return False
            c.update(state='done', value=result['value'], worker=worker)
            self.save()
            self.log(event='done', chunk=cid, worker=worker, start=c['start'],
                     stop=c['stop'], seconds=round(result.get('seconds', 0), 3))
            return True

    def set_state(self, cid, state, worker=None):
        with self.lock:
            self.dane['chunks'][cid].update(state=state, worker=worker)
            self.save()

    def remaining(self):
        return [c for c in self.dane['chunks'].values() if c['state'] != 'done']


def worker_loop(state, w, tasks, stop_event):
    failures = 0
    while not stop_event.is_set():
        try:
            c = tasks.get(timeout=0.2)
        except queue.Empty:
            continue
        state.set_state(c['id'], 'assigned', w['name'])
        state.log(event='assigned', chunk=c['id'], worker=w['name'], start=c['start'], stop=c['stop'])
        cmd = w['cmd'] + [str(c['start']), str(c['stop']), '--seed', c['seed'],
                          '--iterations', str(c['iterations'])]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=w.get('timeout', 600))
            if p.returncode != 0:
                raise RuntimeError(p.stderr.strip()[-200:] or f'exit code {p.returncode}')
            state.accept(json.loads(p.stdout), w['name'])
            failures = 0
        except Exception as e:
            state.set_state(c['id'], 'pending')
            state.log(event='error', chunk=c['id'], worker=w['name'], error=str(e))
            state.log(event='retry', chunk=c['id'])
            tasks.put(c)
            failures += 1
            if failures >= 3:
                state.log(event='worker_disabled', worker=w['name'])
                return
            time.sleep(1)


def run(a):
    job = json.loads(Path(a.job).read_text())
    state = State(a.state, job, a.chunk_size)
    workers = json.loads(Path(a.workers).read_text())
    for c in state.remaining():
        if c['state'] == 'assigned':
            state.set_state(c['id'], 'pending')
            state.log(event='retry', chunk=c['id'], reason='coordinator restart')
    tasks = queue.Queue()
    for c in sorted(state.remaining(), key=lambda c: c['start']):
        tasks.put(c)
    state.log(event='start', pending=tasks.qsize(), workers=[w['name'] for w in workers])
    begin = time.perf_counter()
    stop_event = threading.Event()
    threads = [threading.Thread(target=worker_loop, args=(state, w, tasks, stop_event), daemon=True)
             for w in workers]
    for t in threads:
        t.start()
    while state.remaining():
        if not any(t.is_alive() for t in threads):
            sys.exit('no workers available')
        time.sleep(0.1)
    stop_event.set()
    chunks = sorted(state.dane['chunks'].values(), key=lambda c: c['start'])
    total = 0
    for c in chunks:
        total = (total + c['value']) % MOD
    result = {'seed': job['seed'], 'iterations': job['iterations'],
             'chunks': [{'start': c['start'], 'stop': c['stop'], 'value': c['value']} for c in chunks],
             'total': total}
    Path(a.result).write_text(json.dumps(result, indent=1))
    elements = {}
    for c in chunks:
        elements[c['worker']] = elements.get(c['worker'], 0) + c['stop'] - c['start']
    state.log(event='finished', seconds=round(time.perf_counter() - begin, 3), total=total, elements=elements)


def accept_file(a):
    state = State(a.state)
    state.accept(json.loads(Path(a.file).read_text()), a.worker)


def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest='cmd', required=True)
    r = s.add_parser('run')
    r.add_argument('--job', required=True)
    r.add_argument('--chunk-size', type=int, required=True)
    r.add_argument('--workers', required=True)
    r.add_argument('--state', required=True)
    r.add_argument('--result', default='wynik.json')
    r.set_defaults(f=run)
    d = s.add_parser('accept')
    d.add_argument('--state', required=True)
    d.add_argument('--file', required=True)
    d.add_argument('--worker', default='manual')
    d.set_defaults(f=accept_file)
    a = p.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
