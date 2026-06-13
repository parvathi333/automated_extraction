import fitz
import os

def extract_equations_from_pdf(pdf_path, output_folder):
    os.makedirs(output_folder, exist_ok=True)
    doc = fitz.open(pdf_path)
    
    equation_count = 0
    dpi = 200
    scale = dpi / 72

    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            # look for lines that are likely standalone equations
            if block["type"] != 0:  # 0 = text block
                continue
            for line in block.get("lines", []):
                line_text = " ".join(
                    span["text"] for span in line.get("spans", [])
                ).strip()
                
                # heuristic: short lines with math symbols = likely equation
                math_symbols = ["∫", "∑", "∂", "∇", "=", "\\", "^", "_", "lim", "frac"]
                has_math = any(sym in line_text for sym in math_symbols)
                is_short = len(line_text) < 120
                is_not_prose = line_text.count(" ") < 10

                if has_math and is_short and is_not_prose:
                    # get bounding box and render that region
                    bbox = line["bbox"]
                    # add padding
                    pad = 8
                    rect = fitz.Rect(
                        bbox[0] - pad,
                        bbox[1] - pad,
                        bbox[2] + pad,
                        bbox[3] + pad
                    )
                    mat = fitz.Matrix(scale, scale)
                    clip = fitz.Rect(
                        rect.x0 * scale,
                        rect.y0 * scale,
                        rect.x1 * scale,
                        rect.y1 * scale
                    )
                    pix = page.get_pixmap(matrix=mat, clip=rect)
                    
                    out_path = f"{output_folder}/page{page_num+1}_eq{equation_count+1}.png"
                    pix.save(out_path)
                    equation_count += 1

    print(f"→ {equation_count} equations detected from {pdf_path}")
    return equation_count

pdf_folder = "data/pdfs"
output_base = "data/equations"

total = 0
for filename in os.listdir(pdf_folder):
    if filename.endswith(".pdf"):
        pdf_path = os.path.join(pdf_folder, filename)
        output_folder = os.path.join(output_base, filename.replace(".pdf", ""))
        print(f"Processing {filename}...")
        count = extract_equations_from_pdf(pdf_path, output_folder)
        total += count

print(f"\nTotal equations detected: {total}")
