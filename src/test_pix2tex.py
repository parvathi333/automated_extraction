import warnings
warnings.filterwarnings("ignore")

from pix2tex.cli import LatexOCR
from PIL import Image
import os

model = LatexOCR()

image_folder = "data/images"
results = {}

for filename in sorted(os.listdir(image_folder)):
    if filename.endswith((".png", ".jpg", ".jpeg")):
        img_path = os.path.join(image_folder, filename)
        img = Image.open(img_path)
        try:
            latex = model(img)
            results[filename] = latex
            print(f"✓ {filename}")
            print(f"  → {latex}")
            print()
        except Exception as e:
            print(f"✗ {filename} — failed: {e}")
            print()

print(f"Done. Processed {len(results)} images.")