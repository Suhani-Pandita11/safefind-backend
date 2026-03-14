import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FAST2SMS_API_KEY")

def send_sms(phone_number: str, message: str):
    try:
        url = "https://www.fast2sms.com/dev/bulkV2"
        
        payload = {
            "route": "q",
            "message": message,
            "language": "english",
            "flash": 0,
            "numbers": phone_number
        }
        
        headers = {
            "authorization": API_KEY,
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=payload, headers=headers)
        result = response.json()
        print("SMS Result:", result)
        return result

    except Exception as e:
        print("SMS Error:", e)
        return {"error": str(e)}

def alert_family(family_phone: str, person_name: str, location: str):
    message = f"SAFEFIND ALERT: {person_name} may have been spotted at {location}! Login to SafeFind app for details."
    return send_sms(family_phone, message)

def alert_police(police_phone: str, person_name: str, location: str):
    message = f"SAFEFIND ALERT: Missing person {person_name} possibly spotted at {location}. Please investigate immediately!"
    return send_sms(police_phone, message)