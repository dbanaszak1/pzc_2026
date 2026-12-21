"""Wartość przedziału [start, stop); zadanie deterministyczne, addytywne modulo MOD."""
import argparse
import hashlib
import json
import time

MOD = 999999937


def value(start, stop, seed, iterations):
    total = 0
    for number in range(start, stop):
        digest = hashlib.pbkdf2_hmac('sha256', str(number).encode(), seed.encode(), iterations)
        total = (total + int.from_bytes(digest[:8], 'big')) % MOD
    return total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('start', type=int)
    p.add_argument('stop', type=int)
    p.add_argument('--seed', required=True)
    p.add_argument('--iterations', type=int, default=200000)
    a = p.parse_args()
    if not 0 <= a.start < a.stop or not 1 <= a.iterations <= 2000000:
        p.error('Wymagane: 0 <= start < stop oraz iterations: 1–2000000')
    begin = time.perf_counter()
    result = value(a.start, a.stop, a.seed, a.iterations)
    print(json.dumps({'start': a.start, 'stop': a.stop, 'seed': a.seed,
                     'iterations': a.iterations, 'value': result,
                     'seconds': time.perf_counter() - begin}))

if __name__ == '__main__':
    main()
