from app.core.logging import logger
import secrets
# pyrefly: ignore [missing-import]
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status, Response, Cookie
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt, JWTError

# Internal imports
from app.core.db import get_session
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate, UserResponse
from .schema import OTPVerify, ResendOTP, ForgotPassword, ResetPassword
from .security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    SECRET_KEY,
    ALGORITHM
)
from app.core.redis_client import redis_db
from .email import send_otp_email, send_reset_password_email
from app.core.config import settings


router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(request: Request, user_in: UserCreate, db: AsyncSession = Depends(get_session)):
    """
    Step 1: Creates the user (unverified) and triggers the Celery worker 
    to send a 6-digit Email OTP in the background.
    """
    # 1. Check if the email already exists
    existing_user = await db.scalar(select(User).where(User.email == user_in.email))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists."
        )
    
    # 2. Create the user. Notice is_verified and is_phone_verified default to False.
    new_user = User(
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        phone_number=user_in.phone_number,
        date_of_birth=user_in.date_of_birth,
        role=user_in.role,
        is_verified=False 
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    logger.info("user_registered - user_id: %s, email: %s", str(new_user.id), new_user.email)

    # 3. Generate a random 6-digit OTP
    otp_code = str(secrets.randbelow(900000) + 100000)

    # 4. Save to Redis with a strict 10-minute (600 seconds) expiration
    redis_db.setex(name=f"otp:{user_in.email}", time=600, value=otp_code)

    # 5. Dispatch the email task to Celery so the API doesn't freeze
    send_otp_email.delay(user_in.email, otp_code)

    return {"message": "Registration successful. Please check your email for the 6-digit code."}


@router.post("/verify-email")
async def verify_email(
    payload: OTPVerify, 
    response: Response, 
    db: AsyncSession = Depends(get_session)
):
    """
    Step 2: User submits the 6-digit code. Includes Brute-Force protection 
    that destroys the OTP after 5 failed attempts, without punishing the user 
    with rolling timers.
    """
    # 1. Fetch the exact code from Redis
    stored_code = redis_db.get(f"otp:{payload.email}")
    
    if not stored_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="OTP expired or never requested. Please register or request a new one."
        )
        
    attempts_key = f"otp_attempts:{payload.email}"
    
    # 2. Check the attempt counter BEFORE verifying
    # Redis returns bytes, so we decode to int, defaulting to 0
    attempts = int(redis_db.get(attempts_key) or 0)
    
    # If they already failed 4 times, this 5th attempt is their absolute last chance
    if attempts >= 4:
        if stored_code != payload.code:
            # 5th strike! Destroy the OTP and the counter immediately
            redis_db.delete(f"otp:{payload.email}")
            redis_db.delete(attempts_key)
            logger.warning("otp_brute_force_lockout - email: %s", payload.email)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Too many failed attempts. For your security, this code has been invalidated. Please request a new one."
            )
        
    # 3. Check if the code matches
    if stored_code != payload.code:
        # Increment the strike counter
        new_attempts = redis_db.incr(attempts_key)
        
        # ONLY set the 10-minute expiration on the 1st wrong guess
        if new_attempts == 1:
            redis_db.expire(attempts_key, 600)
        
        strikes_left = 5 - new_attempts
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Invalid OTP code. You have {strikes_left} attempts remaining."
        )
        
    # 4. SUCCESS: Find the user in PostgreSQL and flip the switch
    user = await db.scalar(select(User).where(User.email == payload.email))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        
    user.is_verified = True
    await db.commit()

    logger.info("email_verified - user_id: %s, email: %s", str(user.id), payload.email)

    # 5. Clean up Redis immediately to prevent replay attacks and clear the strike counter
    redis_db.delete(f"otp:{payload.email}")
    redis_db.delete(attempts_key)

    # 6. Issue the keys so they bypass the Login screen entirely
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)

    response.set_cookie(
        key="refresh_token", 
        value=refresh_token, 
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax", 
        max_age=7 * 24 * 60 * 60
    )

    return {
        "message": "Email verified successfully.",
        "access_token": access_token, 
        "token_type": "bearer"
    }



@router.post("/resend-otp")
async def resend_otp(payload: ResendOTP, db: AsyncSession = Depends(get_session)):
    """
    Step 1.5: If the 10-minute window expires, the user can request a new OTP.
    Includes short-term (60s) and long-term (5 per hour) spam protection.
    """
    # 1. Check if the user exists — return same neutral response if not, to prevent enumeration
    user = await db.scalar(select(User).where(User.email == payload.email))
    if not user or user.is_verified:
        return {"message": "If that email is registered and awaiting verification, a new code has been sent."}

    # ==========================================
    # SPAM PROTECTION WALL 1: The Long Throttle (Max 5 per hour)
    # ==========================================
    hourly_key = f"otp_hourly_limit:{payload.email}"
    hourly_requests = int(redis_db.get(hourly_key) or 0)

    if hourly_requests >= 5:
        # Get remaining time and format it nicely for the user
        ttl_seconds = redis_db.ttl(hourly_key)
        ttl_minutes = (ttl_seconds // 60) + 1  # Round up to the nearest minute
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You have reached the maximum number of request per hour. Please try again in {ttl_minutes} minutes."
        )

    # ==========================================
    # SPAM PROTECTION WALL 2: The Short Throttle (60s cooldown)
    # ==========================================
    ttl = redis_db.ttl(f"otp:{payload.email}")
    if ttl and ttl > 540:  # 600s total - 540s = 60s cooldown
        cooldown_left = ttl - 540
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {cooldown_left} seconds before requesting a new code."
        )

    # 3. Wipe the old strike counter so they get 5 fresh guesses for the new code
    redis_db.delete(f"otp_attempts:{payload.email}")

    # 4. Generate a fresh 6-digit OTP
    new_otp_code = str(secrets.randbelow(900000) + 100000)

    # 5. Overwrite the old Redis key and reset the strict 10-minute expiration
    redis_db.setex(name=f"otp:{payload.email}", time=600, value=new_otp_code)

    # 6. Increment the hourly counter
    # If this is their very first request this hour, start the 3600s (1 hour) countdown
    new_hourly_count = redis_db.incr(hourly_key)
    if new_hourly_count == 1:
        redis_db.expire(hourly_key, 3600)

    # 7. Dispatch the new email task to Celery
    send_otp_email.delay(payload.email, new_otp_code)

    return {"message": "A fresh 6-digit code has been sent to your email."}


@router.post("/login")
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session)
):
    """
    Standard login for returning users. Blocked if email is unverified.
    """
    user = await db.scalar(select(User).where(User.email == form_data.username))

    if not user or not verify_password(form_data.password, user.password_hash):
        logger.warning("login_failed_bad_credentials - email: %s", form_data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # THE BOUNCER: Stop unverified users
    if not user.is_verified:
        logger.warning("login_blocked_unverified - user_id: %s, email: %s", str(user.id), user.email)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before logging in."
        )

    if not user.is_active:
        logger.warning("login_blocked_inactive_account - user_id: %s, email: %s", str(user.id), user.email)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Please contact support."
        )

    logger.info("user_login_success - user_id: %s, email: %s", str(user.id), user.email)

    # Issue Tokens
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)

    # Attach Refresh Token to HttpOnly Cookie
    response.set_cookie(
        key="refresh_token", 
        value=refresh_token, 
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax", 
        max_age=7 * 24 * 60 * 60
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/refresh")
async def refresh_token(refresh_token: str | None = Cookie(None), db: AsyncSession = Depends(get_session)):
    """
    When the 15-minute Access Token dies, Next.js calls this endpoint.
    Includes Zombie Session Protection: Blocks tokens issued before a password reset.
    """
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")
    
    try:
        # 1. Decode the token and extract the data
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        issued_at = payload.get("iat") # Extract the "Issued At" timestamp
        
        if user_id is None or payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
            
        # 2. Fetch the user from the database
        user = await db.scalar(select(User).where(User.id == user_id))
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")

        # 3. Enforce account active status
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account has been deactivated."
            )

        # 4. iat must be present — a missing claim is treated as an invalid token
        if issued_at is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token: missing issued-at claim")

        # ==========================================
        # 5. THE ZOMBIE KILLER
        # ==========================================
        if user.password_changed_at:
            if issued_at < user.password_changed_at.timestamp():
                kill_cookie_header = 'refresh_token=""; HttpOnly; Path=/; Max-Age=0; SameSite=Lax'
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired due to a recent password change. Please log in again.",
                    headers={"Set-Cookie": kill_cookie_header}
                )

        # 6. Issue a brand new 15-minute Access Token
        new_access_token = create_access_token(subject=user.id)
        return {"access_token": new_access_token, "token_type": "bearer"}
        
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


@router.post("/logout")
def logout(response: Response):
    """
    Logs the user out by clearing the HttpOnly refresh token cookie.
    (Note: The Next.js frontend is responsible for deleting the short-lived 
    Access Token from its own memory).
    """
    # We overwrite the existing cookie with an expiration time in the past
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
    )
    
    return {"message": "Successfully logged out."}


    

@router.post("/forgot-password")
async def forgot_password(payload: ForgotPassword, db: AsyncSession = Depends(get_session)):
    """
    Step 1: User enters their email. We generate a 6-digit OTP, store it in Redis 
    under a specific 'reset_otp' prefix, and email it to them.
    Includes dual-layer spam protection (60s cooldown, 5 per hour) and protects
    against Email Enumeration.
    """
    # ==========================================
    # SPAM PROTECTION WALL 1: The Long Throttle (Max 5 per hour)
    # ==========================================
    # We use a specific prefix for password resets so it doesn't conflict with registration
    hourly_key = f"reset_hourly_limit:{payload.email}"
    hourly_requests = int(redis_db.get(hourly_key) or 0)

    if hourly_requests >= 5:
        ttl_seconds = redis_db.ttl(hourly_key)
        ttl_minutes = (ttl_seconds // 60) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You have reached the maximum number of reset requests (5 per hour). Please try again in {ttl_minutes} minutes."
        )

    
    # Increment the hourly counter and start the 1-hour stopwatch if it's their first request
    new_hourly_count = redis_db.incr(hourly_key)
    if new_hourly_count == 1:
        redis_db.expire(hourly_key, 3600)
        
    # ==========================================
    # SPAM PROTECTION WALL 2: The Short Throttle (60s cooldown)
    # ==========================================
    ttl = redis_db.ttl(f"reset_otp:{payload.email}")
    if ttl and ttl > 540:  # 600s total - 540s = 60s cooldown
        cooldown_left = ttl - 540
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {cooldown_left} seconds before requesting a new reset code."
        )

    # Now that we know they aren't a spam bot, we can safely query the database
    user = await db.scalar(select(User).where(User.email == payload.email))
    
    # SECURITY BEST PRACTICE: Even if the user doesn't exist, we return the exact 
    # same success message. This prevents hackers from using this endpoint to 
    # guess which emails are registered in your database.
    if user:
        # Wipe the old strike counter so they get 5 fresh guesses for the new reset code
        redis_db.delete(f"reset_attempts:{payload.email}")

        otp_code = str(secrets.randbelow(900000) + 100000)
        
        # Save the new code with a strict 10-minute expiration
        redis_db.setex(name=f"reset_otp:{payload.email}", time=600, value=otp_code)
    
        
        # Send the background email
        send_reset_password_email.delay(payload.email, otp_code)

    return {"message": "If an account with that email exists, a 6-digit reset code has been sent."}


@router.post("/reset-password")
async def reset_password(payload: ResetPassword, db: AsyncSession = Depends(get_session)):
    """
    Step 2: User submits the email, the 6-digit code, and their new password.
    Includes Brute-Force protection to prevent account takeovers.
    """
    # 1. Fetch the exact code from Redis
    stored_code = redis_db.get(f"reset_otp:{payload.email}")
    
    if not stored_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Reset code expired or never requested."
        )
        
    attempts_key = f"reset_attempts:{payload.email}"
    
    # 2. Check the attempt counter BEFORE verifying
    attempts = int(redis_db.get(attempts_key) or 0)
    
    # If they already failed 4 times, this 5th attempt is their absolute last chance
    if attempts >= 4:
        if stored_code != payload.code:
            # 5th strike! Destroy the OTP and the counter immediately
            redis_db.delete(f"reset_otp:{payload.email}")
            redis_db.delete(attempts_key)
            logger.warning("password_reset_brute_force_lockout - email: %s", payload.email)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Too many failed attempts. This reset code has been invalidated. Please request a new one."
            )
            
    # 3. Check if the code matches
    if stored_code != payload.code:
        # Increment the strike counter
        new_attempts = redis_db.incr(attempts_key)
        
        # ONLY set the 10-minute expiration on the 1st wrong guess
        if new_attempts == 1:
            redis_db.expire(attempts_key, 600)
        
        strikes_left = 5 - new_attempts
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Invalid reset code. You have {strikes_left} attempts remaining."
        )
        
    # 4. SUCCESS: Find the user
    user = await db.scalar(select(User).where(User.email == payload.email))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        
    # 5. Hash the new password and save it
    user.password_hash = get_password_hash(payload.new_password)
    # NEW: Record the exact moment the password was changed
    user.password_changed_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info("password_reset_success - user_id: %s, email: %s", str(user.id), payload.email)

    # 6. Clean up Redis immediately
    redis_db.delete(f"reset_otp:{payload.email}")
    redis_db.delete(attempts_key)

    return {"message": "Password has been successfully reset. You can now log in."}