from pydantic import BaseModel,EmailStr, Field

class OTPVerify(BaseModel):
    email: EmailStr
    code: str

class ResendOTP(BaseModel):
    email: EmailStr

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    email: EmailStr
    code: str
    new_password: str = Field(..., min_length=8, description="The new secure password")