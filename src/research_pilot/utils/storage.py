from pathlib import Path
import tempfile, json, os

def atomic_jsonl(path, records):
    path = Path(path)
    with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            delete=False) as f:
        temp = Path(f.name)
        try:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
