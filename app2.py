"""
PDF → aligned plain-text extractor
===================================
Fixes vs. previous version
---------------------------
* Words are placed ATOMICALLY — no per-character distribution that
  causes intra-word gaps / merged words.
* x_scale is AUTO-CALIBRATED from the PDF's own character metrics so
  one canvas column ≈ one average character width.
* A minimum inter-word gap (MIN_GAP columns) is enforced so words
  never bleed into each other.
* Page dimensions (not word extents) size the canvas.
"""

import unicodedata
import fitz  # PyMuPDF


# ── Symbol normalisation ─────────────────────────────────────────────────────

def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    replacements = {
        "\u2022": "*",  "÷": "/",   "\u2212": "-",
        "\u2013": "-",  "\u2014": "-", "\u00d7": "*",
        "\u00b7": "*",  "\u2219": "*", "\u02dc": "~",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return "".join(
        ch if not (0xE000 <= ord(ch) <= 0xF8FF) else " "
        for ch in text
    )


# ── Scale auto-calibration ───────────────────────────────────────────────────

def calibrate_x_scale(words, fallback: float = 6.0) -> float:
    """
    Estimate how many PDF points correspond to one average character
    by sampling every word's (width / char_count).
    Returns the median — robust against outliers (single-char words, etc.)
    """
    samples = []
    for w in words:
        x0, x1, text = w[0], w[2], w[4]
        n = len(text.strip())
        if n >= 2:
            samples.append((x1 - x0) / n)
    if not samples:
        return fallback
    samples.sort()
    median = samples[len(samples) // 2]
    return max(3.0, min(median, 12.0))


# ── Canvas builder ───────────────────────────────────────────────────────────

MIN_GAP = 1   # guaranteed empty columns between adjacent words on same row

def build_canvas(words, page_width, page_height, x_scale, y_scale):
    cols = int(page_width  / x_scale) + 4
    rows = int(page_height / y_scale) + 4
    canvas = [[" "] * cols for _ in range(rows)]

    row_right = {}   # rightmost used column per canvas row

    sorted_words = sorted(words, key=lambda w: (round(w[1] / y_scale), w[0]))

    for w in sorted_words:
        x0, y0, _x1, _y1, raw_text = w[0], w[1], w[2], w[3], w[4]
        text = normalize_text(raw_text)
        if not text.strip():
            continue

        row = int(round(y0 / y_scale))
        col = int(round(x0 / x_scale))
        n   = len(text)

        # Enforce minimum gap after previous word on this row
        prev_end = row_right.get(row, -MIN_GAP - 1)
        col = max(col, prev_end + MIN_GAP + 1)

        # Clamp to canvas bounds
        row = max(0, min(row, rows - 1))
        col = max(0, min(col, cols - n - 1))

        # Write the word atomically
        for i, ch in enumerate(text):
            c = col + i
            if c < cols:
                canvas[row][c] = ch

        row_right[row] = col + n - 1

    return canvas


# ── Main extraction ──────────────────────────────────────────────────────────

def extract_pdf_to_text(
    pdf_path,
    output_path,
    y_scale=12.0,
    x_scale=None,   # None = auto-calibrate per page
):
    doc = fitz.open(pdf_path)

    with open(output_path, "w", encoding="utf-8") as f:
        for page_num, page in enumerate(doc, 1):
            pw = page.rect.width
            ph = page.rect.height
            words = page.get_text("words")

            if not words:
                continue

            xs = x_scale if x_scale is not None else calibrate_x_scale(words)
            canvas = build_canvas(words, pw, ph, xs, y_scale)

            f.write(f"--- Page {page_num} (x_scale={xs:.2f}, y_scale={y_scale}) ---\n")
            for row in canvas:
                line = "".join(row).rstrip()
                if line.strip():
                    f.write(line + "\n")
            f.write("\n")

    print(f"Written -> {output_path}")


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    extract_pdf_to_text(
        pdf_path    = "./data/input.pdf",
        output_path = "output.txt",
        y_scale     = 12.0,   # increase if lines overlap, decrease if too spread
        x_scale     = None,   # None = auto-calibrate; or set e.g. 5.5 manually
    )