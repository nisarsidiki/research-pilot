"""Five page-local window strategies; no tokenizer downloads here."""
import re

def validate_window(size, overlap):
    if not isinstance(size, int) or not isinstance(overlap, int):
        raise ValueError('size and overlap must be integers')
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError('Require size > 0 and 0 <= overlap < size')

def windows(text, size=800, overlap=0):
    validate_window(size, overlap)
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        yield start, end
        if end == len(text):
            break
        start = end - overlap

def boundary_windows(text, size=800, overlap=150,
                     separators=(r'[.!?]\s+',)):
    validate_window(size, overlap)
    boundaries = [[m.end() for m in re.finditer(pattern, text)]
                  for pattern in separators]
    start = 0
    while start < len(text):
        limit = min(start + size, len(text))
        end = limit
        if limit < len(text):
            minimum = start + max(overlap + 1, size // 2)
            for group in boundaries:
                candidates = [b for b in group if minimum <= b <= limit]
                if candidates:
                    end = candidates[-1]
                    break
        yield start, end
        if end == len(text):
            break
        start = end - overlap

def hierarchical(text, size=800, overlap=150):
    return boundary_windows(text, size, overlap,
                            (r'\n\s*\n', r'[.!?]\s+', r'\s+'))

def token_windows(text, size=800, overlap=150, budget=220,
                  counter=None):
    if counter is None:
        raise ValueError("Token strategy requires a token counter")
    validate_window(size, overlap)
    if budget <= 0:
        raise ValueError('budget must be positive')
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        while end > start and counter(text[start:end]) > budget:
            end = start + (end - start) // 2
        if end == start:
            raise ValueError('Token budget cannot fit one character')
        yield start, end
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
