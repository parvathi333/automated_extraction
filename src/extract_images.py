import fitz
import os

def render_pdf_pages(pdf_path, output_folder, dpi=200):
    os.makedirs(output_folder, exist_ok=True)
    doc = fitz.open(pdf_path)
    
    page_count = 0
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # render page as image at 200 DPI
        mat = fitz.Matrix(dpi/72, dpi/72)
        pix = page.get_pixmap(matrix=mat)
        
        image_path = f"{output_folder}/page_{page_num+1}.png"
        pix.save(image_path)
        page_count += 1
        print(f"  saved: {image_path}")
    
    print(f"→ {page_count} pages rendered from {pdf_path}\n")
    return page_count

pdf_folder = "data/pdfs"
output_base = "data/rendered"

total = 0
for filename in os.listdir(pdf_folder):
    if filename.endswith(".pdf"):
        pdf_path = os.path.join(pdf_folder, filename)
        output_folder = os.path.join(output_base, filename.replace(".pdf", ""))
        print(f"Processing {filename}...")
        count = render_pdf_pages(pdf_path, output_folder)
        total += count

print(f"Total pages rendered: {total}")
