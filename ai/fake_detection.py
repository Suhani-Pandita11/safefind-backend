from PIL import Image
import os

def detect_fake_image(image_path: str):
    try:
        img = Image.open(image_path)

        suspicious_reasons = []
        is_fake = False

        # Check 1: EXIF data
        exif_data = img._getexif()
        if exif_data is None:
            suspicious_reasons.append("No EXIF data found - possibly AI generated or screenshot")

        # Check 2: Image size check
        width, height = img.size
        if width > 4000 or height > 4000:
            suspicious_reasons.append("Unusually large image size")

        # Check 3: Check image mode
        if img.mode not in ['RGB', 'JPEG']:
            suspicious_reasons.append(f"Unusual image mode: {img.mode}")

        # Check 4: File size vs dimensions ratio
        file_size = os.path.getsize(image_path)
        pixels = width * height
        ratio = file_size / pixels if pixels > 0 else 0

        if ratio < 0.1:
            suspicious_reasons.append("Very low file size ratio - possibly compressed/manipulated")

        # Check 5: Aspect ratio check
        aspect_ratio = width / height if height > 0 else 0
        if aspect_ratio > 5 or aspect_ratio < 0.2:
            suspicious_reasons.append("Unusual aspect ratio")

        # Decide if fake
        if len(suspicious_reasons) >= 2:
            is_fake = True

        return {
            "is_fake": is_fake,
            "confidence": "HIGH" if len(suspicious_reasons) >= 3 else "MEDIUM" if len(suspicious_reasons) >= 2 else "LOW",
            "suspicious_reasons": suspicious_reasons,
            "total_flags": len(suspicious_reasons)
        }

    except Exception as e:
        return {
            "is_fake": False,
            "confidence": "LOW",
            "suspicious_reasons": [f"Could not analyze: {str(e)}"],
            "total_flags": 0
        }