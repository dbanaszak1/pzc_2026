"""Mały magazyn dokumentów: katalog plików albo wspólny prefiks S3.

W próbach używamy jednego zapisującego klienta. Zapis dokumentu i indeksu
stanowi dwie operacje magazynu; spójną kopię wykonujemy po wstrzymaniu zapisów.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import threading

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, Response, jsonify, request

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 65536
mode = os.environ.get('STORAGE', 'file')
data_dir = Path(os.environ.get('DATA_DIR', '/tmp/pzc-documents'))
instance = os.environ.get('HOSTNAME', 'local')
lock = threading.Lock()
client = None
if mode not in ('file', 's3'):
    raise ValueError('STORAGE: file lub s3')
if mode == 'file':
    (data_dir / 'files').mkdir(parents=True, exist_ok=True)


def s3():
    global client
    if client is None:
        names = ['S3_ENDPOINT_URL', 'S3_REGION', 'S3_BUCKET', 'S3_PREFIX',
                 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']
        if not all(os.environ.get(k) for k in names):
            raise ValueError('Brak konfiguracji S3')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}', os.environ['S3_PREFIX']):
            raise ValueError('Nieprawidłowy S3_PREFIX')
        client = boto3.client('s3', endpoint_url=os.environ['S3_ENDPOINT_URL'],
            region_name=os.environ['S3_REGION'],
            config=Config(signature_version='s3v4', s3={'addressing_style': 'path'},
                connect_timeout=3, read_timeout=5, retries={'total_max_attempts': 1},
                request_checksum_calculation='when_required',
                response_checksum_validation='when_required'))
    return client


def read(name):
    if mode == 'file':
        return (data_dir / name).read_bytes()
    try:
        result = s3().get_object(Bucket=os.environ['S3_BUCKET'],
                                Key=os.environ['S3_PREFIX'] + '/' + name)
    except ClientError as exc:
        if exc.response['Error']['Code'] == 'NoSuchKey':
            raise FileNotFoundError(name) from exc
        raise
    with result['Body'] as body:
        return body.read()


def write(name, data):
    if mode == 'file':
        destination = data_dir / name
        temporary = destination.with_suffix('.tmp')
        temporary.write_bytes(data)
        temporary.replace(destination)
    else:
        s3().put_object(Bucket=os.environ['S3_BUCKET'],
                       Key=os.environ['S3_PREFIX'] + '/' + name, Body=data)


def index():
    try:
        return json.loads(read('metadata.json'))
    except FileNotFoundError:
        return {}


@app.errorhandler(OSError)
@app.errorhandler(ValueError)
@app.errorhandler(BotoCoreError)
@app.errorhandler(ClientError)
def unavailable(exc):
    app.logger.warning('Magazyn niedostępny: %s', type(exc).__name__)
    return jsonify(error='storage_unavailable', instance=instance), 503


@app.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/')
@app.get('/health')
def health():
    return jsonify(status='running', storage=mode, instance=instance)


@app.get('/documents')
def documents():
    with lock:
        return jsonify(documents=index(), instance=instance)


@app.route('/documents/<doc_id>', methods=['GET', 'PUT'])
def document(doc_id):
    if not re.fullmatch(r'[A-Za-z0-9]{1,40}', doc_id):
        return jsonify(error='id: 1–40 liter ASCII lub cyfr'), 400
    with lock:
        metadata = index()
        if request.method == 'PUT':
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or not isinstance(payload.get('content'), str):
                return jsonify(error='oczekiwano content: tekst, version: liczba'), 400
            version = payload.get('version')
            if type(version) is not int or version < 1:
                return jsonify(error='version musi być dodatnią liczbą całkowitą'), 400
            content = payload['content'].encode('utf-8')
            write('files/' + doc_id + '.txt', content)
            metadata[doc_id] = {'version': version, 'size': len(content),
                               'sha256': hashlib.sha256(content).hexdigest()}
            write('metadata.json', json.dumps(metadata, sort_keys=True).encode())
            return jsonify(id=doc_id, **metadata[doc_id]), 200
        if doc_id not in metadata:
            return jsonify(error='not_found'), 404
        content = read('files/' + doc_id + '.txt')
        return Response(content, mimetype='text/plain',
                        headers={'X-Document-Version': str(metadata[doc_id]['version'])})
