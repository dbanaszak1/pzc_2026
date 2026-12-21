"""Gotowy eksperyment ze stanem. Dane wyłącznie syntetyczne i tymczasowe."""
import json
import os
from pathlib import Path
import uuid

from flask import Flask, jsonify, request

app = Flask(__name__)
boot_id = uuid.uuid4().hex[:12]
memory = {}
data_dir = Path(os.environ.get('DATA_DIR', '/tmp/pzc-state'))
data_dir.mkdir(parents=True, exist_ok=True)


def identity():
    return {'instance': os.environ.get('DYNO', os.environ.get('HOSTNAME', 'local')),
            'pid': os.getpid(), 'boot': boot_id}


@app.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/')
def index():
    return jsonify(service='PZC: stan i repliki', label=os.environ.get('APP_LABEL', 'v1'), **identity())


@app.route('/state/<key>', methods=['GET', 'POST'])
def state(key):
    if not key.isalnum() or len(key) > 40:
        return jsonify(error='key: 1–40 liter lub cyfr'), 400
    mode = request.args.get('mode', 'memory')
    if mode not in ('memory', 'file'):
        return jsonify(error='mode: memory albo file'), 400
    file = data_dir / (key + '.json')
    if request.method == 'POST':
        value = request.get_json(silent=True)
        if not isinstance(value, dict) or not isinstance(value.get('value'), str):
            return jsonify(error='oczekiwano JSON z polem value typu string'), 400
        if len(value['value']) > 512:
            return jsonify(error='maksymalnie 512 znaków'), 400
        if mode == 'memory':
            memory[key] = value['value']
        else:
            # Jeden zapisujący klient podczas ćwiczenia; to nie baza danych.
            file.write_text(json.dumps(value['value']), encoding='utf-8')
    if mode == 'memory':
        value = memory.get(key)
    else:
        value = json.loads(file.read_text(encoding='utf-8')) if file.exists() else None
    return jsonify(key=key, mode=mode, value=value, **identity())
