import math
from database import db

def calculate_distance(lat1, lon1, lat2, lon2):
    # Haversine formula to calculate distance between two GPS points
    R = 6371  # Earth's radius in kilometers

    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))

    return R * c

def find_nearby_users(sighting_lat: float, sighting_lng: float, radius_km: float = 10):
    try:
        # Get all users with location
        users = list(db.users.find(
            {"location": {"$exists": True}},
            {"_id": 0, "email": 1, "name": 1, "location": 1}
        ))

        nearby_users = []
        for user in users:
            user_lat = user["location"].get("lat")
            user_lng = user["location"].get("lng")

            if user_lat and user_lng:
                distance = calculate_distance(
                    sighting_lat, sighting_lng,
                    user_lat, user_lng
                )

                if distance <= radius_km:
                    nearby_users.append({
                        "email": user["email"],
                        "name": user["name"],
                        "distance_km": round(distance, 2)
                    })

        return nearby_users

    except Exception as e:
        print("Location error:", e)
        return []

def find_nearest_police(sighting_lat: float, sighting_lng: float):
    try:
        # Get all police stations
        stations = list(db.police_stations.find(
            {},
            {"_id": 0}
        ))

        if not stations:
            return None

        nearest = None
        min_distance = float('inf')

        for station in stations:
            lat = station.get("lat")
            lng = station.get("lng")

            if lat and lng:
                distance = calculate_distance(
                    sighting_lat, sighting_lng,
                    lat, lng
                )

                if distance < min_distance:
                    min_distance = distance
                    nearest = station
                    nearest["distance_km"] = round(distance, 2)

        return nearest

    except Exception as e:
        print("Police location error:", e)
        return None