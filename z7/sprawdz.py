"""Sprawdź pokrycie przedziału, brak duplikatów i każdą wartość porcji."""
import argparse
import json
from pathlib import Path
import sys
from oblicz import MOD, value


def verify(job, result):
    if result['seed'] != job['seed'] or result['iterations'] != job['iterations']:
        raise ValueError('Inne parametry pracy')
    cursor, total = job['start'], 0
    chunks = sorted(result['chunks'], key=lambda x: x['start'])
    if not chunks:
        raise ValueError('Brak porcji')
    for chunk in chunks:
        start, stop, number = chunk['start'], chunk['stop'], chunk['value']
        if any(type(x) is not int for x in (start, stop, number)):
            raise ValueError('Granice i wynik muszą być liczbami całkowitymi')
        if start != cursor or not start < stop <= job['stop']:
            raise ValueError('Luka, powtórzenie lub nakładanie przedziałów')
        expected = value(start, stop, job['seed'], job['iterations'])
        if number != expected:
            raise ValueError(f'Niepoprawna wartość [{start}, {stop})')
        total = (total + number) % MOD
        cursor = stop
    if cursor != job['stop'] or type(result['total']) is not int or result['total'] != total:
        raise ValueError('Niepełny przedział lub błędna suma')
    return total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('job', type=Path)
    p.add_argument('result', type=Path)
    a = p.parse_args()
    print('OK:', verify(json.loads(a.job.read_text()), json.loads(a.result.read_text())))

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('BŁĄD:', exc, file=sys.stderr)
        sys.exit(1)
