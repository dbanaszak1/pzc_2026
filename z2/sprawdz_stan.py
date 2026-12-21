"""Zapisz losową wartość przed operacją; zweryfikuj ją po operacji."""
import argparse
import json
from pathlib import Path
import secrets
import sys
import urllib.error
import urllib.request


def fetch(base, path, value=None):
    data = None if value is None else json.dumps({'value': value}).encode()
    req = urllib.request.Request(base.rstrip('/') + path, data=data,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['zapisz', 'sprawdz'])
    parser.add_argument('url')
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--label', help='Oczekiwane APP_LABEL')
    args = parser.parse_args()
    identity = fetch(args.url, '/')
    if args.label is not None and identity.get('label') != args.label:
        raise ValueError('Nieprawidłowe APP_LABEL')
    if args.action == 'zapisz':
        if args.receipt.exists():
            raise ValueError('Plik potwierdzenia już istnieje; wybierz nową nazwę')
        receipt = {'key': 'test' + secrets.token_hex(6), 'value': secrets.token_hex(24),
                   'instance': identity['instance'], 'boot': identity['boot']}
        path = '/state/' + receipt['key'] + '?mode=file'
        fetch(args.url, path, receipt['value'])
        if fetch(args.url, path).get('value') != receipt['value']:
            raise ValueError('Błędny odczyt po zapisie')
        args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    else:
        receipt = json.loads(args.receipt.read_text())
        path = '/state/' + receipt['key'] + '?mode=file'
        if fetch(args.url, path).get('value') != receipt['value']:
            raise ValueError('Utracona lub zmieniona wartość')
        new_key = 'test' + secrets.token_hex(6)
        new_value = secrets.token_hex(24)
        fetch(args.url, '/state/' + new_key + '?mode=file', new_value)
        if fetch(args.url, '/state/' + new_key + '?mode=file').get('value') != new_value:
            raise ValueError('Nowy zapis nie działa')
        print('Zmiana procesu:', receipt['boot'], '->', identity['boot'])
        print('Instancja:', receipt['instance'], '->', identity['instance'])
    print('OK:', args.action, args.receipt)

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
        print('BŁĄD:', exc, file=sys.stderr)
        sys.exit(1)
