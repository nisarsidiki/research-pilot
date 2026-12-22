"""Validated JSONL round trips using the lab fingerprint convention."""
from pathlib import Path
from dataclasses import asdict
import json
import tempfile
import os
from .models import Chunk

def persist_chunks(chunks, directory):
    if not chunks:
        raise ValueError('No chunks to persist')
    first = chunks[0]
    if any((c.source_id,c.config_id) != (first.source_id,first.config_id)
           for c in chunks):
        raise ValueError('Mixed source or configuration')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{first.source_id}_{first.config_id}.jsonl'
    expected = [asdict(c) for c in chunks]
    if path.exists():
        try:
            if [asdict(c) for c in read_chunks(path)] == expected:
                return path, 'verified existing'
        except (ValueError, TypeError, OSError):
            pass
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                dir=directory, delete=False) as f:
            temp = Path(f.name)
            for row in expected:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return path, 'written'

def read_chunks(path):
    with Path(path).open(encoding='utf-8') as f:
        return [Chunk(**json.loads(line)) for line in f if line.strip()]
