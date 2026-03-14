from PIL import Image
import os

def check_liveness(image_path: str):
    try:
        img = Image.open(image_path)
        score = 100
        flags = []
        is_live = True

        # Check 1 — EXIF data (camera photos have it)
        exif_data = None
        try:
            exif_data = img._getexif()
        except:
            pass

        if exif_data:
            score += 20
            flags.append("✅ EXIF data found - likely camera photo")

            # Check for GPS data in EXIF
            if 34853 in exif_data:
                score += 10
                flags.append("✅ GPS data found - camera photo confirmed")
        else:
            score -= 20
            flags.append("⚠️ No EXIF data - possibly screenshot or downloaded")

        # Check 2 — Image size (camera photos are usually larger)
        width, height = img.size
        if width >= 1000 and height >= 1000:
            score += 10
            flags.append("✅ Good resolution - likely original photo")
        else:
            score -= 10
            flags.append("⚠️ Low resolution - possibly screenshot")

        # Check 3 — File size vs dimensions
        file_size = os.path.getsize(image_path)
        pixels = width * height
        ratio = file_size / pixels if pixels > 0 else 0

        if ratio >= 0.5:
            score += 10
            flags.append("✅ Good file size ratio - natural photo")
        else:
            score -= 15
            flags.append("⚠️ Low file size ratio - possibly compressed")

        # Check 4 — Aspect ratio (normal photos are 4:3 or 16:9)
        aspect = width / height if height > 0 else 0
        if 0.5 <= aspect <= 2.0:
            score += 10
            flags.append("✅ Normal aspect ratio")
        else:
            score -= 10
            flags.append("⚠️ Unusual aspect ratio")

        # Normalize score
        score = max(0, min(100, score))

        if score < 50:
            is_live = False

        return {
            "is_live": is_live,
            "liveness_score": score,
            "flags": flags,
            "recommendation": "ACCEPT" if is_live else "REVIEW"
        }

    except Exception as e:
        return {
            "is_live": True,
            "liveness_score": 50,
            "flags": [f"Could not analyze: {str(e)}"],
            "recommendation": "REVIEW"
        }