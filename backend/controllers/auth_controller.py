import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models.user import UserCreate, UserLogin, UserResponse
from services.auth_service import AuthService
from typing import Dict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer()

class AuthController:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service
        self.router = APIRouter(prefix="/auth", tags=["authentication"])
        self._setup_routes()
        logger.info("AuthController initialized")
    
    def _setup_routes(self):
        """Setup authentication routes"""
        
        @self.router.post("/register", response_model=UserResponse)
        async def register(user_data: UserCreate):
            """Register a new user"""
            logger.info(f"Registration request for email: {user_data.email}")
            try:
                user = await self.auth_service.register_user(user_data)
                logger.info(f"User registered successfully: {user.email}")
                return user
            except HTTPException as e:
                logger.error(f"Registration failed for {user_data.email}: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Unexpected error during registration for {user_data.email}: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Registration failed due to server error"
                )
        
        @self.router.post("/login")
        async def login(login_data: UserLogin) -> Dict:
            """Login user and return access token"""
            logger.info(f"Login request for email: {login_data.email}")
            try:
                result = await self.auth_service.login_user(login_data)
                logger.info(f"User logged in successfully: {login_data.email}")
                return result
            except HTTPException as e:
                logger.error(f"Login failed for {login_data.email}: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Unexpected error during login for {login_data.email}: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Login failed due to server error"
                )
        
        @self.router.post("/logout")
        async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Logout user"""
            logger.info("Logout request received")
            try:
                # Verify token and get user info
                payload = self.auth_service.verify_token(credentials.credentials)
                email = payload.get("sub")
                
                # Update user online status
                await self.auth_service.logout_user(email)
                
                logger.info(f"User logged out successfully: {email}")
                return {"message": "Logged out successfully"}
            except HTTPException as e:
                logger.error(f"Logout failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Unexpected error during logout: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Logout failed due to server error"
                )
        
        @self.router.get("/me", response_model=UserResponse)
        async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Get current user information"""
            logger.debug("Get current user request received")
            try:
                user = await self.auth_service.get_current_user(credentials.credentials)
                logger.debug(f"Current user retrieved: {user.email}")
                return user
            except HTTPException as e:
                logger.error(f"Get current user failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Unexpected error getting current user: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to get user information"
                )
        
        @self.router.get("/verify-token")
        async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Verify if token is valid"""
            logger.debug("Token verification request received")
            try:
                payload = self.auth_service.verify_token(credentials.credentials)
                logger.debug(f"Token verified for user: {payload.get('sub')}")
                return {"valid": True, "payload": payload}
            except HTTPException as e:
                logger.error(f"Token verification failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Unexpected error during token verification: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Token verification failed"
                )
    
    async def get_current_user_dependency(self, credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserResponse:
        """Dependency to get current user from token"""
        logger.debug("Getting current user from token dependency")
        try:
            user = await self.auth_service.get_current_user(credentials.credentials)
            logger.debug(f"Current user from dependency: {user.email}")
            return user
        except HTTPException as e:
            logger.error(f"Get current user dependency failed: {e.detail}")
            raise e
        except Exception as e:
            logger.error(f"Unexpected error in get current user dependency: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authentication failed"
            )
    
    def require_role(self, required_roles: list):
        """Dependency to check if user has required role"""
        async def role_checker(current_user: UserResponse = Depends(self.get_current_user_dependency)):
            logger.debug(f"Checking role {current_user.role} against required roles: {required_roles}")
            if current_user.role not in required_roles:
                logger.warning(f"Access denied for user {current_user.email} with role {current_user.role}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. Required roles: {required_roles}"
                )
            logger.debug(f"Role check passed for user: {current_user.email}")
            return current_user
        return role_checker