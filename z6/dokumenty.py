"""Wgraj dane testowe lub porównaj dokumenty z manifestem referencyjnym."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request


def request(base, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(base.rstrip('/') + path, data=data,
        method='GET' if payload is None else 'PUT',
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.read(), response.headers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['wgraj', 'sprawdz', 'zapamietaj'])
    parser.add_argument('url')
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    if args.action == 'zapamietaj':
        if args.manifest.exists():
            raise ValueError('Manifest już istnieje; wybierz nową nazwę')
        raw, _ = request(args.url, '/documents')
        expected = json.loads(raw)['documents']
        for doc_id, entry in expected.items():
            content, headers = request(args.url, '/documents/' + doc_id)
            if hashlib.sha256(content).hexdigest() != entry['sha256'] or len(content) != entry['size']:
                raise ValueError('Niespójny dokument: ' + doc_id)
            if int(headers['X-Document-Version']) != entry['version']:
                raise ValueError('Niespójna wersja: ' + doc_id)
        args.manifest.write_text(json.dumps(expected, indent=2) + '\n')
        print('OK: zapisano manifest', args.manifest)
        return
    expected = json.loads(args.manifest.read_text())
    if args.action == 'wgraj':
        for doc_id, entry in expected.items():
            content = (args.manifest.parent / entry['file']).read_text(encoding='utf-8')
            if hashlib.sha256(content.encode()).hexdigest() != entry['sha256']:
                raise ValueError('Niezgodne dane wejściowe: ' + doc_id)
            request(args.url, '/documents/' + doc_id,
                    {'version': entry['version'], 'content': content})
    else:
        raw, _ = request(args.url, '/documents')
        actual = json.loads(raw)['documents']
        if set(actual) != set(expected):
            raise ValueError(f'Inne ID: oczekiwano {sorted(expected)}, otrzymano {sorted(actual)}')
        for doc_id, entry in expected.items():
            raw, headers = request(args.url, '/documents/' + doc_id)
            if hashlib.sha256(raw).hexdigest() != entry['sha256']:
                raise ValueError('Inna treść: ' + doc_id)
            if actual[doc_id]['sha256'] != entry['sha256']:
                raise ValueError('Inna suma w metadanych: ' + doc_id)
            if actual[doc_id]['version'] != entry['version'] or int(headers['X-Document-Version']) != entry['version']:
                raise ValueError('Inna wersja: ' + doc_id)
            if actual[doc_id]['size'] != len(raw) or entry['size'] != len(raw):
                raise ValueError('Inny rozmiar: ' + doc_id)
            print('OK:', doc_id, 'wersja', entry['version'])
    print('OK:', args.action, args.manifest)

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
        print('BŁĄD:', exc, file=sys.stderr)
        sys.exit(1)
