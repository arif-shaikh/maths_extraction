import csv
import os
import cv2
import numpy as np
from pdf2image import convert_from_path, pdfinfo_from_path
import math
import pytesseract

BASE_FOLDER = './data'

def extract_info_from_page(each_page, input_DPI, input_CELL_PT):
    MAX_RETRIES = 3

    page_img = np.array(each_page)

    scale = input_DPI / 72.0
    x = int(input_CELL_PT["x"] * scale)
    y = int(input_CELL_PT["y"] * scale)
    w = int(input_CELL_PT["width"] * scale)
    h = int(input_CELL_PT["height"] * scale)

    crop = page_img[y:y+h, x:x+w]

    best_text = ""
    best_conf = 0

    for attempt in range(MAX_RETRIES):

        # -------------------------------
        # Preprocessing variations
        # -------------------------------
        # Grayscale
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

        # Adaptive threshold
        th = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            31, 15
        )

        _, th = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
        processed = cv2.bitwise_not(th)

        # cv2.imshow("Processed", processed)
        # cv2.waitKey(0)
        # cv2.destroyAllWindows()
        # exit(0)
        
        # -------------------------------
        # OCR with confidence
        # -------------------------------
        os.environ["TESSDATA_PREFIX"] = os.path.abspath("lang_data")
        tessdata_dir = os.path.abspath("lang_data")
        custom_config = r'--oem 1 --psm 6 -c preserve_interword_spaces=1 -c tessedit_char_whitelist=0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-=*/()[]{}<>.,:;^%√π∞∑∫≈≠≤≥±'
        data = pytesseract.image_to_data(
            processed,
            lang='eng',
            config=custom_config,
            output_type=pytesseract.Output.DICT
        )
        print(data["text"])

        # replace canvas size calculation
        page_width = max(data['left'][i] + data['width'][i] for i in range(len(data['text']))) // 10
        page_height = max(data['top'][i] + data['height'][i] for i in range(len(data['text']))) // 20

        canvas = [[" "]*page_width for _ in range(page_height)]

        # replace placement logic
        for i in range(len(data['text'])):
            if int(data['conf'][i]) > 0 and data['text'][i].strip():
                x = data['left'][i] // 10
                y = data['top'][i] // 20
                word = data['text'][i]
                for j, ch in enumerate(word):
                    if 0 <= y < page_height and 0 <= x + j < page_width:
                        canvas[y][x + j] = ch

    return canvas, best_conf

# -------------------------------
# MAIN
# -------------------------------
if __name__ == "__main__":

    INPUT_FOLDER = BASE_FOLDER   # <-- pass your folder here
    DPI = 300
    CELL_ON_FIRST_PAGE = {"page":1,"x":40,"y":40,"width":2480,"height":3508}
    CELL_PT = CELL_ON_FIRST_PAGE
    start_page = 1
    
    # iterate all PDFs
    for file in os.listdir(INPUT_FOLDER):
        if not file.lower().endswith(".pdf"):
            continue

        pdf_path = os.path.join(INPUT_FOLDER, file)
        txt_path = os.path.join(INPUT_FOLDER, file + ".txt")

        print(f"\nProcessing file =================> {file}")
        with open(txt_path, "w", newline="", encoding="utf-8") as f_output:
            total_pages = pdfinfo_from_path(pdf_path)["Pages"]

            # iterate all pages of the pdf
            for page_num in range(start_page, total_pages+1):
                pages = convert_from_path(
                    pdf_path,
                    dpi=DPI,
                    first_page=page_num,
                    last_page=page_num
                )

                each_page = pages[0]
                canvas, confidence = extract_info_from_page(each_page, DPI, CELL_PT)
                for row in canvas:
                    f_output.write("".join(row).rstrip() + "\n")
                
                print("\n✅ CSV saved to:", txt_path)