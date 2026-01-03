"""
VARIX Google Maps Integration
Handles: Places search, Distance Matrix, Directions, Geolocation
"""

import requests
import webbrowser
from typing import Optional, Dict, List
from config import GOOGLE_MAPS_API_KEY

class MapsHelper:
    """
    Google Maps API integration for location intelligence
    """
    
    def __init__(self):
        self.api_key = GOOGLE_MAPS_API_KEY
        self.last_searched_place = None
        self.user_location = None  # Will be set via geolocation or user input
    
    def get_user_location(self) -> Optional[Dict[str, float]]:
        """
        Get user's current location
        Returns: {"lat": float, "lng": float} or None
        """
        # Try to get from browser geolocation (would be passed from frontend)
        # For now, return None - will need to be set manually or via API
        return self.user_location
    
    def set_user_location(self, lat: float, lng: float):
        """Set user's location manually"""
        self.user_location = {"lat": lat, "lng": lng}
    
    def search_places(
        self, 
        query: str, 
        location: Optional[Dict[str, float]] = None,
        rank_by: str = "distance"
    ) -> List[Dict]:
        """
        Search for places using Google Places API
        
        Args:
            query: Search query (e.g., "hospital", "restaurant")
            location: User location {"lat": float, "lng": float}
            rank_by: "distance" or "prominence" (for best rated)
            
        Returns:
            List of place dictionaries
        """
        if not self.api_key:
            return []
        
        try:
            # Use Text Search API (simpler, no need for place type restrictions)
            url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
            
            params = {
                "query": query,
                "key": self.api_key
            }
            
            # Add location bias if available
            if location:
                params["location"] = f"{location['lat']},{location['lng']}"
                params["radius"] = "5000"  # 5km radius
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "OK":
                    places = data.get("results", [])
                    
                    # Sort by distance if location provided
                    if location and rank_by == "distance":
                        places = sorted(
                            places,
                            key=lambda p: self._calculate_distance(
                                location,
                                p.get("geometry", {}).get("location", {})
                            )
                        )
                    elif rank_by == "prominence":
                        # Sort by rating (best rated first)
                        places = sorted(
                            places,
                            key=lambda p: p.get("rating", 0),
                            reverse=True
                        )
                    
                    # Store first result as last searched
                    if places:
                        self.last_searched_place = places[0]
                    
                    return places[:5]  # Return top 5 results
            
            return []
            
        except Exception as e:
            print(f"Maps search error: {e}")
            return []
    
    def get_distance_and_eta(
        self,
        origin: Dict[str, float],
        destination: Dict[str, float],
        mode: str = "driving"
    ) -> Optional[Dict[str, str]]:
        """
        Get distance and ETA using Distance Matrix API
        
        Args:
            origin: {"lat": float, "lng": float}
            destination: {"lat": float, "lng": float}
            mode: "driving", "walking", "transit"
            
        Returns:
            {"distance": str, "duration": str} or None
        """
        if not self.api_key:
            return None
        
        try:
            url = "https://maps.googleapis.com/maps/api/distancematrix/json"
            
            params = {
                "origins": f"{origin['lat']},{origin['lng']}",
                "destinations": f"{destination['lat']},{destination['lng']}",
                "mode": mode,
                "key": self.api_key
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "OK":
                    element = data.get("rows", [{}])[0].get("elements", [{}])[0]
                    if element.get("status") == "OK":
                        return {
                            "distance": element.get("distance", {}).get("text", ""),
                            "duration": element.get("duration", {}).get("text", "")
                        }
            
            return None
            
        except Exception as e:
            print(f"Distance Matrix error: {e}")
            return None
    
    def open_directions(
        self,
        origin: Dict[str, float],
        destination: Dict[str, float],
        mode: str = "driving"
    ):
        """
        Open Google Maps directions in browser
        
        Args:
            origin: {"lat": float, "lng": float}
            destination: {"lat": float, "lng": float}
            mode: "driving", "walking", "transit"
        """
        try:
            origin_str = f"{origin['lat']},{origin['lng']}"
            dest_str = f"{destination['lat']},{destination['lng']}"
            
            url = f"https://www.google.com/maps/dir/?api=1&origin={origin_str}&destination={dest_str}&travelmode={mode}"
            
            webbrowser.open(url)
            
        except Exception as e:
            print(f"Directions error: {e}")
    
    def get_place_phone(self, place: Dict) -> Optional[str]:
        """
        Get phone number for a place (requires Place Details API)
        
        Args:
            place: Place dictionary from search results
            
        Returns:
            Phone number string or None
        """
        if not self.api_key or not place.get("place_id"):
            return None
        
        try:
            url = "https://maps.googleapis.com/maps/api/place/details/json"
            
            params = {
                "place_id": place["place_id"],
                "fields": "formatted_phone_number",
                "key": self.api_key
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "OK":
                    result = data.get("result", {})
                    return result.get("formatted_phone_number")
            
            return None
            
        except Exception as e:
            print(f"Place details error: {e}")
            return None
    
    def _calculate_distance(
        self,
        point1: Dict[str, float],
        point2: Dict[str, float]
    ) -> float:
        """
        Calculate approximate distance between two points (Haversine formula)
        
        Args:
            point1: {"lat": float, "lng": float}
            point2: {"lat": float, "lng": float}
            
        Returns:
            Distance in kilometers
        """
        import math
        
        lat1, lng1 = point1.get("lat", 0), point1.get("lng", 0)
        lat2, lng2 = point2.get("lat", 0), point2.get("lng", 0)
        
        # Haversine formula
        R = 6371  # Earth radius in km
        
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlng / 2) ** 2)
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c
        
        return distance
    
    def format_place_response(self, place: Dict) -> str:
        """
        Format place information for voice response
        
        Args:
            place: Place dictionary
            
        Returns:
            Formatted string
        """
        name = place.get("name", "Unknown place")
        rating = place.get("rating", 0)
        address = place.get("formatted_address", "")
        
        response = f"Found {name}"
        
        if rating > 0:
            response += f", rated {rating:.1f} stars"
        
        if address:
            # Shorten address if too long
            parts = address.split(",")
            if len(parts) > 2:
                address = ", ".join(parts[:2])
            response += f" at {address}"
        
        return response

# Global instance
_maps_helper = None

def get_maps_helper() -> MapsHelper:
    """Get global MapsHelper instance"""
    global _maps_helper
    if _maps_helper is None:
        _maps_helper = MapsHelper()
    return _maps_helper

