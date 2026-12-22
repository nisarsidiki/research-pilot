"""Lazy tokenizer factory. Importing the package performs no model downloads."""
from functools import lru_cache

@lru_cache(maxsize=4)
def load_tokenizer(model, revision="main"):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(model, revision=revision)

def make_token_counter(model, revision="main"):
    tokenizer = load_tokenizer(model, revision)

    def count_tokens(text):
        return len(tokenizer.encode(text, add_special_tokens=True,
                                    truncation=False))

    # Keep the lab's identity convention for matching previous experiments.
    # Pin revision to a verified immutable commit before building a durable index.
    return count_tokens, model + "@" + revision
