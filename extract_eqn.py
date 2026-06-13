import ollama
import os

image_path = '/Users/HP/validation_dataset/formula_001.png'

if not os.path.exists(image_path):
    print(f"❌ Error: Cannot find image at: {image_path}")
    exit()

# ✅ Read as bytes
with open(image_path, 'rb') as f:
    image_data = f.read()

prompt = (
    "You are a LaTeX extractor. Look at this image and transcribe every "
    "mathematical expression you see into LaTeX. "
    "Wrap block equations in $$ ... $$. "
    "If you see multiple equations, list each one on its own line. "
    "Output the LaTeX only, with no explanation."
)

print("Sending image to qwen3.5:9b...")

try:
    response = ollama.chat(
    model='qwen3.5:9b',
    messages=[{
        'role': 'user',
        'content': prompt,
        'images': [image_data]
    }],
    options={
        "temperature": 0,       # deterministic output
    },
    think=False                 # ✅ disables thinking mode
)

    msg = response['message']
    content = (msg.get('content') or '').strip()
    thinking = (msg.get('thinking') or '').strip()

    if content:
        print("\n--- Extracted LaTeX Code ---")
        print(content)
    elif thinking:
        print("⚠️ Model only produced thinking output, no final answer.")
        print(thinking)
    else:
        print("⚠️ Empty response — check Ollama logs.")

except ollama.ResponseError as e:
    print(f"❌ Ollama Error: {e.error} (Status Code: {e.status_code})")