import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from dataclasses import dataclass

@dataclass
class CandidateProvider:
    id: int
    user_id: UUID
    full_name: str
    latitude: float
    longitude: float
    rating: float = 5.0
    cancellation_rate: float = 0.0
    completed_jobs_count: int = 0
    average_response_time_mins: int = 15
    is_cnic_verified: bool = False
    is_phone_verified: bool = False
    is_skill_verified: bool = False
    languages: List[str] = None
    price_per_hour: float = 0.0

@dataclass
class BookingInfo:
    id: int
    latitude: float
    longitude: float
    end_time: datetime

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def estimate_travel_time(distance_km: float) -> int:
    """
    Simple ETA calculation based on distance.
    3 minutes per km as per criteria.
    """
    return math.ceil(distance_km * 3)

class MatchingEngine:
    def __init__(
        self, 
        max_radius_km: float = 15.0,
        buffer_minutes: int = 30,
        max_eta_minutes: int = 45
    ):
        self.max_radius_km = max_radius_km
        self.buffer_minutes = buffer_minutes
        self.max_eta_minutes = max_eta_minutes

    def calculate_feasibility(
        self,
        last_booking: Optional[BookingInfo],
        provider: CandidateProvider,
        request_lat: float,
        request_lon: float,
        requested_time: datetime
    ) -> Tuple[bool, float, int, str]:
        """
        Determines if a provider can realistically reach the request.
        Returns (is_feasible, distance, eta, start_origin_name)
        """
        # Step 1: Determine Start Point
        if last_booking:
            start_lat = last_booking.latitude
            start_lon = last_booking.longitude
            start_time = last_booking.end_time
            origin = "last job location"
        else:
            start_lat = provider.latitude
            start_lon = provider.longitude
            start_time = datetime.now(requested_time.tzinfo) # Now if no booking
            origin = "home location"

        # Step 2: Calculate Distance & ETA
        distance = haversine_distance(start_lat, start_lon, request_lat, request_lon)
        eta = estimate_travel_time(distance)

        # Step 3: Check Timing Feasibility
        # Formula: End Time + Buffer + ETA <= Requested Time
        earliest_arrival = start_time + timedelta(minutes=self.buffer_minutes + eta)
        
        is_feasible = earliest_arrival <= requested_time
        
        # Hard radius filter
        if distance > self.max_radius_km:
            is_feasible = False
            
        return is_feasible, distance, eta, origin

    def score_provider(
        self,
        provider: CandidateProvider,
        distance: float,
        eta: int,
        urgency: str = "normal"
    ) -> Tuple[float, Dict[str, float]]:
        """
        Calculates a score from 0-100 based on the criteria.
        """
        scores = {}
        
        # Distance Score (0-100)
        scores['distance'] = max(0, 100 - (distance / self.max_radius_km) * 100)
        
        # ETA Score (0-100)
        scores['eta'] = max(0, 100 - (eta / self.max_eta_minutes) * 100)
        
        # Rating Score
        scores['rating'] = (provider.rating / 5.0) * 100
        
        # Reliability Score
        scores['reliability'] = max(0, 100 - (provider.cancellation_rate * 100))
        
        # Experience Score (Assuming scaling factor of 300 jobs = 100 score)
        scores['experience'] = min(100, (provider.completed_jobs_count / 300) * 100)

        # Verification Score
        v_score = 0
        if provider.is_cnic_verified: v_score += 25
        if provider.is_phone_verified: v_score += 25
        if provider.is_skill_verified: v_score += 50
        scores['verification'] = v_score

        # Weights based on urgency
        if urgency == "urgent":
            weights = {'eta': 0.40, 'distance': 0.25, 'rating': 0.15, 'reliability': 0.10, 'experience': 0.05, 'verification': 0.05}
        elif urgency == "budget":
            weights = {'distance': 0.30, 'eta': 0.20, 'rating': 0.10, 'reliability': 0.10, 'experience': 0.10, 'verification': 0.20}
        elif urgency == "premium":
            weights = {'rating': 0.40, 'experience': 0.20, 'reliability': 0.20, 'eta': 0.10, 'distance': 0.10, 'verification': 0.0}
        else: # Normal
            weights = {'distance': 0.20, 'eta': 0.25, 'rating': 0.20, 'reliability': 0.15, 'experience': 0.10, 'verification': 0.10}

        final_score = sum(scores[k] * weights.get(k, 0) for k in scores)
        
        # Fairness bonus for new providers
        if provider.completed_jobs_count < 5:
            final_score += 10
            
        return min(100, final_score), scores

    def generate_explanation(
        self,
        provider: CandidateProvider,
        score: float,
        distance: float,
        eta: int,
        origin: str,
        is_feasible: bool,
        requested_time: datetime,
        last_booking: Optional[BookingInfo]
    ) -> str:
        if not is_feasible:
            return f"Provider {provider.full_name} is not feasible. Distance: {distance:.2f}km, ETA: {eta}m. Cannot reach by {requested_time}."
        
        explanation = [
            f"{provider.full_name} selected with a score of {score:.1f}/100.",
            f"- Traveling from {origin} ({distance:.2f} km away).",
            f"- Estimated travel time: {eta} minutes."
        ]
        
        if last_booking:
            explanation.append(f"- Previous booking ends at {last_booking.end_time.strftime('%H:%M')}.")
        
        explanation.append(f"- Reliability: {100 - (provider.cancellation_rate * 100):.0f}%.")
        explanation.append(f"- Rating: {provider.rating}/5.0.")
        
        return " ".join(explanation)
