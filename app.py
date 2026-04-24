import unicodedata
import re
import fitz


doc = fitz.open("./data/input.pdf")

def normalize_hidden_symbols(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)

    replacements = {
        "": "*",
        "÷": "÷",
        "−": "-",
        "–": "-",
        "—": "-",
        "×": "*",
        "·": "*",
        "∙": "*",
        "˜": "~",
    }

    for k, v in replacements.items():
        text = text.replace(k, v)

    # replace private-use chars with space BUT keep layout
    text = "".join(
        ch if not (0xE000 <= ord(ch) <= 0xF8FF) else " "
        for ch in text
    )
    return text  # no stripping, no space collapsing

with open("output.txt", "w", encoding="utf-8") as f:
    for page in doc:
        words = page.get_text("words")
        words.sort(key=lambda w: (w[1], w[0]))

        width = int(max(w[2] for w in words) // 5)
        height = int(max(w[3] for w in words) // 10)

        canvas = [[" "]*width for _ in range(height)]

        for w in words:
            x = int(w[0] // 5)
            y = int(w[1] // 10)
            text = w[4]

            for i, ch in enumerate(text):
                if 0 <= y < height and 0 <= x+i < width:
                    canvas[y][x+i] = ch

        for row in canvas:
            line = "".join(row).rstrip()
            if line.strip():  # skip empty lines
                line =  normalize_hidden_symbols(line)
                f.write(line + "\n")