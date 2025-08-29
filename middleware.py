from fastapi import Request
from fastapi.responses import RedirectResponse
from typing import Optional
from database import get_db
from models import User
from auth import verify_token

async def get_current_user_from_request(request: Request) -> Optional[User]:
    """Get the current user from either query params or Authorization header"""
    token = request.query_params.get("token")
    
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
    
    if not token:
        return None
        
    try:
        payload = verify_token(token)
        if not payload:
            return None
            
        user_id = payload.get("sub")
        if not user_id:
            return None
            
        db = next(get_db())
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception as e:
        print(f"Auth error: {str(e)}")
        return None
