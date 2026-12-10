"""Paczka startowa zadania 2.4: potwierdzenia zleceń. Celowo niekompletna architektura."""
import os
import sqlite3
import time
import uuid

from flask import Flask, jsonify, request

app = Flask(__name__)
DB = '/tmp/receipts.db'
with sqlite3.connect(DB) as c:
    c.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, reference TEXT, created REAL)')
boot_id = uuid.uuid4().hex[:12]


def identity():
    return {'instance': os.environ.get('DYNO', os.environ.get('HOSTNAME', 'local')),
            'pid': os.getpid(), 'boot': boot_id}


@app.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/')
def health():
    return jsonify(service='potwierdzenia', **identity())


@app.post('/receipts')
def create():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('reference'), str):
        return jsonify(error='reference jest wymagane'), 400
    if not 1 <= len(data['reference']) <= 80:
        return jsonify(error='reference: 1–80 znaków'), 400
    receipt_id = uuid.uuid4().hex
    with sqlite3.connect(DB) as c:
        c.execute('INSERT INTO receipts VALUES (?, ?, ?)', (receipt_id, data['reference'], time.time()))
    return jsonify(id=receipt_id, **identity()), 201


@app.get('/receipts/<receipt_id>')
def read(receipt_id):
    with sqlite3.connect(DB) as c:
        row = c.execute('SELECT reference, created FROM receipts WHERE id = ?', (receipt_id,)).fetchone()
    if row is None:
        return jsonify(error='nie znaleziono', **identity()), 404
    return jsonify(id=receipt_id, reference=row[0], created=row[1], **identity())
