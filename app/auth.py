import jwt
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

# API Key header security scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Bearer HTTP security scheme for JWT authentication
http_bearer = HTTPBearer(auto_error=False)

def verify_api_access(
    api_key: str = Security(api_key_header),
    bearer_credentials: HTTPAuthorizationCredentials = Security(http_bearer)
) -> str:
    """
    FastAPI security dependency validating telemetry requests.
    Supports two authentication modes:
    1. X-API-Key header (matches local configuration)
    2. Bearer JWT validation (decrypted via JWT_SECRET config)
    
    Returns:
        str: Subject or identity of the authenticated client.
    """
    # 1. Check for API key in custom header
    if api_key:
        if api_key == settings.API_KEY:
            return "api_key_auth_client"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or unauthorized API key"
        )

    # 2. Check for JWT authentication in Bearer authorization header
    if bearer_credentials:
        token = bearer_credentials.credentials
        try:
            payload = jwt.decode(
                token, 
                settings.JWT_SECRET, 
                algorithms=["HS256"]
            )
            client_id = payload.get("sub")
            if not client_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token payload: missing 'sub' claim"
                )
            return client_id
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="JWT token has expired"
            )
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed or invalid JWT token"
            )

    # 3. Fallback: No authorization credentials provided
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Access denied. Missing X-API-Key header or Bearer JWT token"
    )
