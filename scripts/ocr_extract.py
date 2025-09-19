#!/usr/bin/env python3
"""
OCR Extractor - Reads text from screenshots/latest.png
Saves result to current_error.txt
"""

import os
from PIL import Image
import pytesseract

def ocr_from_image(image_path="screenshots/latest.png"):
    """Extract text from image"""
    try:
        if not os.path.exists(image_path):
            print(f"❌ Image not found: {image_path}")
            return ""

        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        cleaned = " ".join(text.strip().split())
        
        # Save for AI to read
        with open("current_error.txt", "w") as f:
            f.write(cleaned)
            
        print(f"🖼️ OCR Result: {cleaned}")
        return cleaned
    except Exception as e:
        print(f"❌ OCR Error: {e}")
        return ""

if __name__ == "__main__":
    ocr_from_image()