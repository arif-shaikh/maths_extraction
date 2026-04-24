from pdf2image import convert_from_path
from pix2text import LatexOCR

# images = convert_from_path("input2.pdf", dpi=300)

# ocr = LatexOCR()

# for i, img in enumerate(images):
#     img.save(f"page_{i}.png")
#     print(ocr(f"page_{i}.png"))

from PIL import Image
from pix2text import LatexOCR

ocr = LatexOCR()

img = Image.open("page_0.png")

# Example: crop region (you must tune this)
crop = img.crop((100, 200, 800, 600))


import re

def clean_latex(latex):
    # Fix spaced letters like "E x a m p l e"
    latex = re.sub(r'\\mathrm\{([A-Za-z]\s+)+[A-Za-z]\}', '', latex)

    # Remove bold words (like Example 18)
    latex = re.sub(r'\\mathbf\{.*?\}', '', latex)

    # Remove aligned wrapper
    latex = latex.replace('\\begin{aligned}', '')
    latex = latex.replace('\\end{aligned}', '')

    return latex.strip()

result = ocr(crop)
cleaned = clean_latex(result['text'])

print(cleaned)