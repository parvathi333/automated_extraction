import warnings
warnings.filterwarnings("ignore")

from pix2tex.cli import LatexOCR
from PIL import Image
import os
import csv

model = LatexOCR()

image_folder = "data/images"
output_file = "outputs/results.csv"

os.makedirs("outputs", exist_ok=True)

with open(output_file, "w", newline="") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["image_name", "predicted_latex", "verdict"])
    
    for filename in sorted(os.listdir(image_folder)):
        if filename.endswith((".png", ".jpg", ".jpeg")):
            img_path = os.path.join(image_folder, filename)
            img = Image.open(img_path)
            try:
                latex = model(img)
                writer.writerow([filename, latex, ""])
                print(f"✓ {filename} saved")
            except Exception as e:
                writer.writerow([filename, f"ERROR: {e}", "failed"])
                print(f"✗ {filename} failed")

print(f"\nResults saved to {output_file}")