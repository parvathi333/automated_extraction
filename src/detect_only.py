import fitz
import re
import os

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

def detect_equations(pdf_path):
    doc = fitz.open(pdf_path)

    display_count = 0
    inline_count = 0
    image_count = 0

    display_list = []
    inline_list = []
    image_list = []

    seen = set()

    for page_num in range(len(doc)):
        page = doc[page_num]
        page_width = page.rect.width
        blocks = page.get_text("dict")["blocks"]

        for block in blocks:
            if block["type"] != 0:
                continue

            block_x0 = block["bbox"][0]
            is_centered = block_x0 > page_width * 0.15
            lines = block.get("lines", [])

            # collect line texts
            block_texts = []
            for line in lines:
                line_text = " ".join(
                    span["text"] for span in line.get("spans", [])
                ).strip()
                block_texts.append(line_text)

            # check math ratio
            math_line_count = sum(1 for t in block_texts if is_math_line(t))
            total_lines = len(block_texts)
            math_ratio = math_line_count / total_lines if total_lines > 0 else 0

            # DISPLAY: centered block with high math ratio
            if is_centered and (math_ratio >= 0.4 or (total_lines == 1 and math_line_count == 1)):
                merged = " ".join(t for t in block_texts if t.strip())
                if is_math_line(merged) and merged not in seen:
                    seen.add(merged)
                    display_count += 1
                    display_list.append((page_num + 1, merged[:80]))
                continue

            # INLINE: prose blocks with math symbols in lines
            for line in lines:
                line_text = " ".join(
                    span["text"] for span in line.get("spans", [])
                ).strip()

                if not line_text or line_text in seen:
                    continue
                if line_text.count(" ") < 3:
                    continue
                if not has_real_symbol(line_text):
                    continue
                if is_junk(line_text):
                    continue
                if re.match(r'^[a-zA-Z\s]{6,}$', line_text.strip()):
                    continue

                seen.add(line_text)
                inline_count += 1
                inline_list.append((page_num + 1, line_text[:80]))

        # IMAGE-BASED
        images = page.get_images(full=True)
        for img_index, img in enumerate(images):
            xref = img[0]
            base_image = doc.extract_image(xref)
            width = base_image["width"]
            height = base_image["height"]
            if width < 50 or height < 20:
                continue
            image_count += 1
            image_list.append((page_num + 1, f"image_{img_index+1} ({width}x{height})"))

    # print results
    print(f"\n{'='*50}")
    print(f"PDF: {os.path.basename(pdf_path)}")
    print(f"{'='*50}")

    print(f"\n[DISPLAY equations: {display_count}]")
    for page, text in display_list:
        print(f"  page {page}: {text}")

    print(f"\n[INLINE equations: {inline_count}]")
    for page, text in inline_list:
        print(f"  page {page}: {text}")

    print(f"\n[IMAGE-based equations: {image_count}]")
    for page, text in image_list:
        print(f"  page {page}: {text}")

    print(f"\n{'='*50}")
    print(f"SUMMARY")
    print(f"  Display  : {display_count}")
    print(f"  Inline   : {inline_count}")
    print(f"  Image    : {image_count}")
    print(f"  TOTAL    : {display_count + inline_count + image_count}")
    print(f"{'='*50}")

detect_equations("/Users/HP/Desktop/nitc_internship/data/dataset_ppt_2.pdf")
