"""Structural metrics, not semantic retrieval scores."""
import statistics

def evaluate(doc, chunks, budget=220):
    pages = {p['page_number']:p['text'] for p in doc['pages']}
    masks = {k:bytearray(len(v)) for k,v in pages.items() if v.strip()}
    for c in chunks:
        if c.page_number not in masks or not 0 <= c.start < c.end <= len(pages[c.page_number]):
            raise ValueError("Chunk has invalid page or bounds")
        if pages[c.page_number][c.start:c.end] != c.text:
            raise ValueError("Chunk text does not match source slice")
        masks[c.page_number][c.start:c.end] = b'\x01' * len(c.text)
    covered = sum(sum(m) for m in masks.values())
    total = sum(map(len,masks.values()))
    lengths = [len(c.text) for c in chunks]
    tokens = [c.token_count for c in chunks if c.token_count is not None]
    return {'chunks':len(chunks), 'coverage':covered/total if total else 1,
            'redundancy':sum(lengths)/covered if covered else 0,
            'mean_chars':statistics.mean(lengths) if lengths else 0,
            'max_chars':max(lengths,default=0),
            'max_tokens':max(tokens) if tokens else None,
            'over_budget':sum(t>budget for t in tokens) if tokens else None}
