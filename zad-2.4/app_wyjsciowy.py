"""Paczka startowa zadania 2.4: potwierdzenia zleceń. Celowo niekompletna architektura."""
import os
import time
import uuid

from flask import Flask, jsonify, request

app = Flask(__name__)
receipts = {}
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
    receipts[receipt_id] = {'reference': data['reference'], 'created': time.time()}
    return jsonify(id=receipt_id, **identity()), 201


@app.get('/receipts/<receipt_id>')
def read(receipt_id):
    receipt = receipts.get(receipt_id)
    if receipt is None:
        return jsonify(error='nie znaleziono', **identity()), 404
    return jsonify(id=receipt_id, **receipt, **identity())
