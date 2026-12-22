"""Stable source and configuration hashing."""
import hashlib
import json

def digest(value):
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()

def source_id(doc):
    return digest({'paper': doc['paper'], 'pdf': doc['pdf_sha256'],
                   'pages': [(p['page_number'], p['text'])
                             for p in doc['pages']]})
