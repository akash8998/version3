import logging
import jwt
from datetime import datetime, timedelta
from passlib.context import CryptContext
from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException, status
from models.user import User, UserCreate, UserLogin, UserResponse, UserRole
import os
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "wefmcg-secret-key-2024-super-secure")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, users_collection: AsyncIOMotorCollection):
        self.users_collection = users_collection
        logger.info("AuthService initialized")
    
    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt"""
        logger.debug(f"Hashing password")
        return pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        logger.debug("Verifying password")
        return pwd_context.verify(plain_password, hashed_password)
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        logger.info(f"Creating access token for user: {data.get('sub')}")
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        logger.info(f"Access token created successfully, expires at: {expire}")
        return encoded_jwt
    
    def verify_token(self, token: str) -> dict:
        """Verify and decode JWT token"""
        try:
            logger.debug("Verifying JWT token")
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            email: str = payload.get("sub")
            if email is None:
                logger.error("Token payload missing 'sub' field")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication credentials"
                )
            logger.debug(f"Token verified successfully for user: {email}")
            return payload
        except jwt.PyJWTError as e:
            logger.error(f"JWT verification failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
    
    async def create_default_admin(self):
        """Create default admin user if it doesn't exist"""
        logger.info("Checking for default admin user")
        
        admin_email = "admin@wefmcg.com"
        existing_admin = await self.users_collection.find_one({"email": admin_email})
        
        if not existing_admin:
            logger.info("Default admin not found, creating new admin user")
            
            admin_user = User(
                first_name="Admin",
                last_name="User",
                email=admin_email,
                mobile_number="+91-9999999999",
                password=self.hash_password("Admin"),
                role=UserRole.ADMIN,
                address="WeFMCG Headquarters",
                is_active=True
            )
            
            await self.users_collection.insert_one(admin_user.dict())
            logger.info(f"Default admin user created successfully: {admin_email}")
        else:
            logger.info("Default admin user already exists")
    
    async def register_user(self, user_data: UserCreate) -> UserResponse:
        """Register a new user"""
        logger.info(f"Registering new user: {user_data.email}")
        
        # Check if user already exists
        existing_user = await self.users_collection.find_one({"email": user_data.email})
        if existing_user:
            logger.warning(f"User registration failed - email already exists: {user_data.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Validate password confirmation
        if user_data.password != user_data.confirm_password:
            logger.warning(f"User registration failed - password mismatch for: {user_data.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match"
            )
        
        # Create new user
        new_user = User(
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            email=user_data.email,
            mobile_number=user_data.mobile_number,
            password=self.hash_password(user_data.password),
            role=user_data.role,
            address=user_data.address,
            allowed_ip=user_data.allowed_ip
        )
        
        # Insert user into database
        result = await self.users_collection.insert_one(new_user.dict())
        logger.info(f"User registered successfully with ID: {result.inserted_id}")
        
        # Return user response (without password)
        return UserResponse(
            id=new_user.id,
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            email=new_user.email,
            mobile_number=new_user.mobile_number,
            role=new_user.role,
            address=new_user.address,
            is_active=new_user.is_active,
            is_online=new_user.is_online,
            created_at=new_user.created_at,
            last_login=new_user.last_login
        )
    
    async def login_user(self, login_data: UserLogin) -> dict:
        """Authenticate user and return access token"""
        logger.info(f"User login attempt: {login_data.email}")
        
        # Find user by email
        user = await self.users_collection.find_one({"email": login_data.email})
        if not user:
            logger.warning(f"Login failed - user not found: {login_data.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Verify password
        if not self.verify_password(login_data.password, user["password"]):
            logger.warning(f"Login failed - invalid password for: {login_data.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Check if user is active
        if not user.get("is_active", False):
            logger.warning(f"Login failed - user account inactive: {login_data.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive"
            )
        
        # Update last login and online status
        await self.users_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "last_login": datetime.utcnow(),
                    "is_online": True,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        # Create access token
        access_token = self.create_access_token(
            data={"sub": user["email"], "role": user["role"], "user_id": user["id"]}
        )
        
        logger.info(f"User logged in successfully: {login_data.email}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": UserResponse(
                id=user["id"],
                first_name=user["first_name"],
                last_name=user["last_name"],
                email=user["email"],
                mobile_number=user["mobile_number"],
                role=user["role"],
                address=user.get("address"),
                is_active=user["is_active"],
                is_online=user["is_online"],
                created_at=user["created_at"],
                last_login=user.get("last_login")
            )
        }
    
    async def get_current_user(self, token: str) -> UserResponse:
        """Get current user from JWT token"""
        logger.debug("Getting current user from token")
        
        payload = self.verify_token(token)
        email = payload.get("sub")
        
        user = await self.users_collection.find_one({"email": email})
        if not user:
            logger.error(f"User not found in database: {email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        logger.debug(f"Current user retrieved: {email}")
        return UserResponse(
            id=user["id"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            mobile_number=user["mobile_number"],
            role=user["role"],
            address=user.get("address"),
            is_active=user["is_active"],
            is_online=user["is_online"],
            created_at=user["created_at"],
            last_login=user.get("last_login")
        )
    
    async def logout_user(self, email: str):
        """Update user online status on logout"""
        logger.info(f"User logout: {email}")
        
        await self.users_collection.update_one(
            {"email": email},
            {
                "$set": {
                    "is_online": False,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        logger.info(f"User logged out successfully: {email}")