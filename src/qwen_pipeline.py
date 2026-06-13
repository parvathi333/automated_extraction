import warnings
warnings.filterwarnings("ignore")

import fitz
import ollama
import base64
import csv
import os
import re

def clean_output(text):
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    text = re.sub(r'```latex|```', '', text)
    return text.strip()

def image_to_base64(pix):
    return base64.b64encode(pix.tobytes("png")).decode()

def ask_qwen_text(text):
    response = ollama.chat(
        model='qwen3.5:9b',
        messages=[{
            'role': 'user',
            'content': f'Convert this mathematical expression to LaTeX. Return only the LaTeX code, no explanation, no markdown backticks:\n{text}'
        }],
        options={"temperature": 0},
        think=False
    )
    return clean_output(response['message']['content'])

def ask_qwen_image(pix):
    response = ollama.chat(
        model='qwen3.5:9b',
        messages=[{
            'role': 'user',
            'content': 'Convert this equation image to LaTeX. Return only the LaTeX code, no explanation, no markdown backticks.',
            'images': [image_to_base64(pix)]
        }],
        options={"temperature": 0},
        think=False
    )
    return clean_output(response['message']['content'])

def has_real_symbol(text):
    symbols = ["=", "∫", "∑", "∂", "≤", "≥", "∈", "∏", "±", "√", "∇", "×", "→", "−"]
    return any(c in text for c in symbols)

def is_junk(text):
    t = text.strip()
    if re.match(r'^[→←↔·\.\s\-]+$', t):
        return True
    if re.match(r'^[=<>≤≥]\s*\w{0,5},?\.?$', t):
        return True
    if len(t) < 8 and re.match(r'^[\(\)\[\]]+', t):
        return True
    return False

def is_math_line(line_text):
    if not has_real_symbol(line_text):
        return False
    if is_junk(line_text):
        return False
    if len(line_text.strip()) < 4:
        return False
    if re.match(r'^[a-zA-Z\s]{6,}$', line_text.strip()):
        return False
    return True

def merge_display_blocks(page, page_width):
    blocks = page.get_text("dict")["blocks"]
    display_equations = []

    for block in blocks:
        if block["type"] != 0:
            continue

        block_x0 = block["bbox"][0]
        is_centered = block_x0 > page_width * 0.15

        if not is_centered:
            continue

        lines = block.get("lines", [])
        if not lines:
            continue

        # collect all text and font sizes in block
        block_texts = []
        for line in lines:
            line_text = " ".join(
                span["text"] for span in line.get("spans", [])
            ).strip()
            avg_size = sum(
                span["size"] for span in line.get("spans", [])
            ) / max(len(line.get("spans", [])), 1)
            block_texts.append((line_text, avg_size, line["bbox"]))

        # check if block is math-heavy (more than half lines have math)
        math_line_count = sum(1 for t, s, b in block_texts if is_math_line(t))
        total_lines = len(block_texts)

        if total_lines == 0:
            continue

        math_ratio = math_line_count / total_lines

        if math_ratio >= 0.4 or (total_lines == 1 and math_line_count == 1):
            # merge all lines into one equation
            merged_text = " ".join(t for t, s, b in block_texts if t.strip())
            merged_text = merged_text.strip()

            if is_math_line(merged_text) and len(merged_text) > 5:
                block_bbox = block["bbox"]
                display_equations.append((merged_text, block_bbox))

    return display_equations

def extract_inline_equations(line):
    inline_eqs = []
    spans = line.get("spans", [])
    current_eq = []
    current_bbox = None

    math_chars = ["=", "∫", "∑", "∂", "∇", "√", "≤", "≥", "→", "∈", "⊂", "×", "∏", "−", "±"]

    for span in spans:
        text = span["text"].strip()
        if not text:
            continue

        has_symbol = any(c in text for c in math_chars)
        has_pattern = bool(re.search(r'[a-zA-Z0-9][_^][a-zA-Z0-9]', text))
        is_math = has_symbol or has_pattern

        if is_math:
            current_eq.append(text)
            if current_bbox is None:
                current_bbox = list(span["bbox"])
            else:
                current_bbox[2] = span["bbox"][2]
                current_bbox[3] = max(current_bbox[3], span["bbox"][3])
        else:
            if current_eq:
                eq_text = " ".join(current_eq).strip()
                if len(eq_text) > 5 and has_real_symbol(eq_text) and not is_junk(eq_text):
                    inline_eqs.append((eq_text, current_bbox))
                current_eq = []
                current_bbox = None

    if current_eq:
        eq_text = " ".join(current_eq).strip()
        if len(eq_text) > 5 and has_real_symbol(eq_text) and not is_junk(eq_text):
            inline_eqs.append((eq_text, current_bbox))

    return inline_eqs

def classify_and_extract(pdf_path, output_csv):
    doc = fitz.open(pdf_path)
    results = []
    dpi = 200
    scale = dpi / 72

    print(f"\nProcessing {pdf_path}...")
    seen = set()

    for page_num in range(len(doc)):
        page = doc[page_num]
        page_width = page.rect.width

        # --- DISPLAY equations (merged multi-line blocks) ---
        display_eqs = merge_display_blocks(page, page_width)
        for eq_text, bbox in display_eqs:
            if eq_text in seen:
                continue
            seen.add(eq_text)
            print(f"  [DISPLAY] page {page_num+1}: {eq_text[:80]}")
            try:
                latex = ask_qwen_text(eq_text)
                results.append([
                    os.path.basename(pdf_path),
                    page_num + 1,
                    "text-based (display)",
                    eq_text,
                    latex
                ])
            except Exception as e:
                results.append([
                    os.path.basename(pdf_path),
                    page_num + 1,
                    "text-based (display)",
                    eq_text,
                    f"ERROR: {e}"
                ])

        # --- INLINE equations ---
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block["type"] != 0:
                continue

            block_x0 = block["bbox"][0]
            is_prose_block = block_x0 <= page_width * 0.15

            for line in block.get("lines", []):
                line_text = " ".join(
                    span["text"] for span in line.get("spans", [])
                ).strip()

                if not line_text:
                    continue

                word_count = line_text.count(" ")
                if word_count < 3:
                    continue

                if not has_real_symbol(line_text):
                    continue

                inline_eqs = extract_inline_equations(line)
                for eq_text, eq_bbox in inline_eqs:
                    if eq_text in seen:
                        continue
                    if re.match(r'^[a-zA-Z\s]{6,}$', eq_text.strip()):
                        continue
                    seen.add(eq_text)
                    print(f"  [INLINE]  page {page_num+1}: {eq_text[:80]}")
                    try:
                        latex = ask_qwen_text(eq_text)
                        results.append([
                            os.path.basename(pdf_path),
                            page_num + 1,
                            "text-based (inline)",
                            eq_text,
                            latex
                        ])
                    except Exception as e:
                        results.append([
                            os.path.basename(pdf_path),
                            page_num + 1,
                            "text-based (inline)",
                            eq_text,
                            f"ERROR: {e}"
                        ])

        # --- IMAGE-BASED equations ---
        images = page.get_images(full=True)
        for img_index, img in enumerate(images):
            xref = img[0]
            base_image = doc.extract_image(xref)
            width = base_image["width"]
            height = base_image["height"]

            if width < 50 or height < 20:
                continue

            print(f"  [IMAGE]   page {page_num+1}: image {img_index+1} ({width}x{height})")
            rect = page.get_image_rects(xref)
            if rect:
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat, clip=rect[0])
                try:
                    latex = ask_qwen_image(pix)
                    results.append([
                        os.path.basename(pdf_path),
                        page_num + 1,
                        "image-based",
                        f"image_{img_index+1}",
                        latex
                    ])
                except Exception as e:
                    results.append([
                        os.path.basename(pdf_path),
                        page_num + 1,
                        "image-based",
                        f"image_{img_index+1}",
                        f"ERROR: {e}"
                    ])

    os.makedirs("outputs", exist_ok=True)
    with open(output_csv, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pdf", "page", "type", "original_text", "predicted_latex"])
        writer.writerows(results)

    display_count = sum(1 for r in results if r[2] == "text-based (display)")
    inline_count = sum(1 for r in results if r[2] == "text-based (inline)")
    image_count = sum(1 for r in results if r[2] == "image-based")
    error_count = sum(1 for r in results if "ERROR" in str(r[4]))

    print(f"\n--- Done ---")
    print(f"Display equations : {display_count}")
    print(f"Inline equations  : {inline_count}")
    print(f"Image-based       : {image_count}")
    print(f"Errors            : {error_count}")
    print(f"Total             : {len(results)}")
    print(f"Saved to          : {output_csv}")

classify_and_extract("data/pdfs/paper1.pdf", "outputs/qwen_results.csv")
