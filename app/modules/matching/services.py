from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from sqlmodel import SQLModel, Field

from app.modules.service_requests.models import ServiceRequest, ServiceRequestStatus
from .engine import MatchingEngine, CandidateProvider, BookingInfo

# NOTE: These models should be in their own modules. 
# I am providing placeholders so the Matching Service can function.
class Provider(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id")
    service_type: str = Field(index=True)
    latitude: float
    longitude: float
    rating: float = Field(default=5.0)
    cancellation_rate: float = Field(default=0.0)
    completed_jobs_count: int = Field(default=0)
    is_cnic_verified: bool = Field(default=False)
    is_phone_verified: bool = Field(default=False)
    is_skill_verified: bool = Field(default=False)

class Booking(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    provider_id: int = Field(foreign_key="provider.id")
    latitude: float
    longitude: float
    end_time: datetime
    status: str = Field(default="confirmed")

async def run_matching_for_request(db: AsyncSession, request_id: int):
    """
    Finds the best provider for a request based on location, schedule, and scoring.
    """
    request = await db.get(ServiceRequest, request_id)
    if not request:
        return None

    request.status = ServiceRequestStatus.MATCHING
    await db.commit()

    # 1. Find Candidate Providers
    statement = select(Provider).where(Provider.service_type == request.service_type)
    result = await db.execute(statement)
    db_providers = result.scalars().all()

    engine = MatchingEngine()
    scored_candidates = []

    for p in db_providers:
        # 2. Get Last Booking
        booking_stmt = select(Booking).where(
            Booking.provider_id == p.id,
            Booking.status == "confirmed"
        ).order_by(Booking.end_time.desc()).limit(1)
        
        b_result = await db.execute(booking_stmt)
        last_booking = b_result.scalar_one_or_none()

        candidate = CandidateProvider(
            id=p.id,
            user_id=p.user_id,
            full_name=f"Provider {p.id}",
            latitude=p.latitude,
            longitude=p.longitude,
            rating=p.rating,
            cancellation_rate=p.cancellation_rate,
            completed_jobs_count=p.completed_jobs_count,
            is_cnic_verified=p.is_cnic_verified,
            is_phone_verified=p.is_phone_verified,
            is_skill_verified=p.is_skill_verified
        )

        b_info = None
        if last_booking:
            b_info = BookingInfo(
                id=last_booking.id,
                latitude=last_booking.latitude,
                longitude=last_booking.longitude,
                end_time=last_booking.end_time
            )

        # 3. Calculate Feasibility & Score
        is_feasible, dist, eta, origin = engine.calculate_feasibility(
            b_info, candidate, request.latitude, request.longitude, request.requested_time
        )

        if is_feasible:
            score, _ = engine.score_provider(candidate, dist, eta, request.urgency_level)
            explanation = engine.generate_explanation(
                candidate, score, dist, eta, origin, is_feasible, request.requested_time, b_info
            )
            scored_candidates.append({
                "provider": p,
                "score": score,
                "explanation": explanation
            })

    # 4. Finalize Match
    if not scored_candidates:
        request.status = ServiceRequestStatus.FAILED
        request.ai_reasoning = "No feasible providers found for this schedule."
        await db.commit()
        return None

    scored_candidates.sort(key=lambda x: x["score"], reverse=True)
    best_match = scored_candidates[0]

    request.status = ServiceRequestStatus.MATCHED
    request.ai_reasoning = best_match["explanation"]
    
    await db.commit()
    await db.refresh(request)
    
    return best_match
