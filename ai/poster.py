import qrcode
from PIL import Image, ImageDraw, ImageFont
import os

def generate_poster(person_data: dict, photo_path: str):
    try:
        # Create poster canvas (A4 size)
        poster_width, poster_height = 800, 1100
        poster = Image.new('RGB', (poster_width, poster_height), color='white')
        draw = ImageDraw.Draw(poster)

        # Red header background
        draw.rectangle([0, 0, poster_width, 120], fill='#CC0000')

        # Header text
        draw.text((poster_width//2, 40), "MISSING PERSON", 
                  fill='white', anchor='mm')
        draw.text((poster_width//2, 85), "SafeFind - Help Us Find Them", 
                  fill='white', anchor='mm')

        # Add person's photo
        if os.path.exists(photo_path):
            person_photo = Image.open(photo_path)
            person_photo = person_photo.resize((300, 300))
            poster.paste(person_photo, (250, 140))

        # Person details
        y_position = 470
        details = [
            f"Name: {person_data['name']}",
            f"Age: {person_data['age']}",
            f"Gender: {person_data['gender']}",
            f"Last Seen: {person_data['last_seen_location']}",
            f"Date: {person_data['last_seen_date']}",
            f"Description: {person_data['description']}",
        ]

        for detail in details:
            draw.text((50, y_position), detail, fill='black')
            y_position += 50

        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=8, border=4)
        qr.add_data(person_data['shareable_link'])
        qr.make(fit=True)
        qr_image = qr.make_image(fill_color="black", back_color="white")
        qr_image = qr_image.resize((200, 200))

        # Add QR code to poster
        poster.paste(qr_image, (300, 820))

        # QR label
        draw.text((poster_width//2, 800), "Scan QR to share this case", 
                  fill='black', anchor='mm')

        # Footer
        draw.rectangle([0, 1050, poster_width, 1100], fill='#CC0000')
        draw.text((poster_width//2, 1075), 
                  "If you have information, please report on SafeFind app", 
                  fill='white', anchor='mm')

        # Save poster
        os.makedirs("posters", exist_ok=True)
        poster_path = f"posters/{person_data['person_id']}_poster.png"
        poster.save(poster_path)

        return poster_path

    except Exception as e:
        print("Poster generation error:", e)
        return None