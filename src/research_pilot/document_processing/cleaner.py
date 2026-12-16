import re

def clean_page_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")
    text = re.sub(r"[^\S\n]+", " ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()

def structure_pages(pages):
    return [dict(page, text=clean_page_text(page["raw_text"]))
            for page in pages]
