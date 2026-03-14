from database import db

def get_trust_multiplier(email: str):
    try:
        user = db.users.find_one({"email": email})
        if not user:
            return 0.5

        multiplier = 1.0
        reasons = []

        # Check if verified
        if user.get("is_verified", False):
            multiplier += 0.3
            reasons.append("✅ Verified account +30%")

        # Check karma score
        karma = user.get("karma_score", 0)
        if karma >= 100:
            multiplier += 0.3
            reasons.append(f"✅ High karma ({karma}) +30%")
        elif karma >= 50:
            multiplier += 0.2
            reasons.append(f"✅ Good karma ({karma}) +20%")
        elif karma >= 10:
            multiplier += 0.1
            reasons.append(f"✅ Some karma ({karma}) +10%")
        else:
            multiplier -= 0.1
            reasons.append(f"⚠️ Low karma ({karma}) -10%")

        # Check if admin
        if user.get("is_admin", False):
            multiplier += 0.2
            reasons.append("✅ Admin account +20%")

        # Normalize multiplier
        multiplier = max(0.3, min(2.0, multiplier))

        return {
            "multiplier": round(multiplier, 2),
            "reasons": reasons,
            "trust_level": "HIGH" if multiplier >= 1.5 else "MEDIUM" if multiplier >= 1.0 else "LOW"
        }

    except Exception as e:
        print("Trust score error:", e)
        return {"multiplier": 0.5, "reasons": [], "trust_level": "LOW"}

def calculate_final_score(ai_score: float, email: str, liveness_score: float):
    try:
        trust = get_trust_multiplier(email)
        multiplier = trust["multiplier"] if isinstance(trust, dict) else trust

        # Liveness factor (0.5 to 1.0)
        liveness_factor = max(0.5, liveness_score / 100)

        # Final score formula
        final_score = ai_score * multiplier * liveness_factor
        final_score = round(min(100, final_score), 2)

        if final_score >= 90:
            alert_level = "ALERT_FAMILY_AND_POLICE"
            match_level = "HIGH"
        elif final_score >= 70:
            alert_level = "ALERT_FAMILY_ONLY"
            match_level = "MEDIUM"
        elif final_score >= 50:
            alert_level = "STORE_ONLY"
            match_level = "LOW"
        else:
            alert_level = "IGNORE"
            match_level = "VERY_LOW"

        return {
            "final_score": final_score,
            "ai_score": ai_score,
            "trust_multiplier": multiplier,
            "liveness_factor": round(liveness_factor, 2),
            "match_level": match_level,
            "alert_level": alert_level,
            "trust_info": trust
        }

    except Exception as e:
        return {"error": str(e)}