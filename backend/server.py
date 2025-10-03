import logging
from fastapi import FastAPI, APIRouter, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os
import uvicorn
from datetime import datetime

# Import services
from services.auth_service import AuthService
from services.user_service import UserService
from services.vehicle_service import VehicleService
from services.job_service import JobService
from services.shop_service import ShopService

# Import controllers
from controllers.auth_controller import AuthController
from controllers.user_controller import UserController
from controllers.vehicle_controller import VehicleController
from controllers.job_controller import JobController
from controllers.shop_controller import ShopController

# Configure logging with detailed format
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Database configuration
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'wefmcg_db')
cors_origins = os.environ.get('CORS_ORIGINS', '*').split(',')

logger.info(f"Starting WeFMCG Application with database: {db_name}")
logger.info(f"CORS origins configured: {cors_origins}")

# Initialize database connection immediately
logger.info(f"Connecting to MongoDB at: {mongo_url}")
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

# Initialize collections
users_collection = db.users
roles_collection = db.roles
vehicles_collection = db.vehicles
drivers_collection = db.drivers
bookings_collection = db.bookings
candidates_collection = db.candidates
jobs_collection = db.job_postings
shops_collection = db.shops
feedback_collection = db.feedback

logger.info("✅ Database collections initialized")

# Initialize services
logger.info("Initializing services...")
auth_service = AuthService(users_collection)
user_service = UserService(users_collection, roles_collection, auth_service)
vehicle_service = VehicleService(vehicles_collection, drivers_collection, bookings_collection)
job_service = JobService(candidates_collection, jobs_collection)
shop_service = ShopService(shops_collection, feedback_collection)

logger.info("✅ All services initialized successfully")

# Initialize controllers
logger.info("Initializing controllers...")
auth_controller = AuthController(auth_service)
user_controller = UserController(user_service, auth_controller)
vehicle_controller = VehicleController(vehicle_service, auth_controller)
job_controller = JobController(job_service, auth_controller)
shop_controller = ShopController(shop_service, auth_controller)

logger.info("✅ All controllers initialized successfully")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager"""
    logger.info("=== WeFMCG APPLICATION STARTUP ===")
    
    try:
        # Initialize database connection
        logger.info(f"Connecting to MongoDB at: {mongo_url}")
        global client, db
        client = AsyncIOMotorClient(mongo_url)
        db = client[db_name]
        
        # Test database connection
        await client.admin.command('ping')
        logger.info("✅ Database connection established successfully")
        
        # Initialize collections
        users_collection = db.users
        roles_collection = db.roles
        vehicles_collection = db.vehicles
        drivers_collection = db.drivers
        bookings_collection = db.bookings
        candidates_collection = db.candidates
        jobs_collection = db.job_postings
        shops_collection = db.shops
        feedback_collection = db.feedback
        
        logger.info("✅ Database collections initialized")
        
        # Initialize services
        global auth_service, user_service, vehicle_service, job_service, shop_service
        
        logger.info("Initializing services...")
        auth_service = AuthService(users_collection)
        user_service = UserService(users_collection, roles_collection, auth_service)
        vehicle_service = VehicleService(vehicles_collection, drivers_collection, bookings_collection)
        job_service = JobService(candidates_collection, jobs_collection)
        shop_service = ShopService(shops_collection, feedback_collection)
        
        logger.info("✅ All services initialized successfully")
        
        # Initialize controllers
        global auth_controller, user_controller, vehicle_controller, job_controller, shop_controller
        
        logger.info("Initializing controllers...")
        auth_controller = AuthController(auth_service)
        user_controller = UserController(user_service, auth_controller)
        vehicle_controller = VehicleController(vehicle_service, auth_controller)
        job_controller = JobController(job_service, auth_controller)
        shop_controller = ShopController(shop_service, auth_controller)
        
        logger.info("✅ All controllers initialized successfully")
        
        # Setup API routes
        await setup_api_routes()
        
        # Create default admin user
        logger.info("Setting up default admin user...")
        await auth_service.create_default_admin()
        logger.info("✅ Default admin setup completed")
        
        # Add sample data for demonstration
        logger.info("Adding sample data for demonstration...")
        try:
            await job_service.add_sample_candidates()
            await shop_service.add_sample_shops()
            logger.info("✅ Sample data added successfully")
        except Exception as e:
            logger.warning(f"Sample data creation failed: {str(e)}")
        
        logger.info("=== 🚀 WeFMCG APPLICATION STARTED SUCCESSFULLY ===")
        logger.info("""        
        📋 APPLICATION FEATURES:
        🔐 Authentication System (JWT-based)
        👥 User Management (Admin, Owner, Company, Employee roles)
        🚗 Vehicle Management (Vehicles, Drivers, Bookings)
        💼 Job Management (Candidate search, Job postings)
        🏪 Shop Management (Shop listings, Feedback system)
        
        🔑 DEFAULT ADMIN CREDENTIALS:
        📧 Email: admin@wefmcg.com
        🔒 Password: Admin
        
        📊 API Documentation: /docs
        """)
        
        yield
        
    except Exception as e:
        logger.error(f"❌ Application startup failed: {str(e)}")
        raise e
    
    finally:
        # Cleanup on shutdown
        logger.info("=== APPLICATION SHUTDOWN ===")
        if client:
            logger.info("Closing database connection...")
            client.close()
            logger.info("✅ Database connection closed")
        logger.info("✅ Application shutdown completed")

# Create FastAPI application
app = FastAPI(
    title="WeFMCG Business Management Platform",
    description="""        
    ## WeFMCG - Comprehensive Business Management Platform
    
    A complete business management solution with:
    
    ### 🔐 **Authentication & User Management**
    - JWT-based authentication
    - Role-based access control (Admin, Owner, Company, Employee)
    - User registration, login, and profile management
    
    ### 🚗 **Vehicle Management**
    - Vehicle fleet management
    - Driver management
    - Booking and tracking system
    
    ### 💼 **Job & Talent Management**
    - Candidate profile management
    - Advanced talent search with filters
    - Job posting and candidate shortlisting
    
    ### 🏪 **Shop Management**
    - Shop directory with GST details
    - Feedback and rating system
    - Business relationship management
    
    ### 📊 **Dashboard & Analytics**
    - Real-time statistics
    - Comprehensive reporting
    - Business insights
    
    ---
    
    **Default Admin Access:**
    - Email: `admin@wefmcg.com`
    - Password: `Admin`
    
    **Tech Stack:**
    - Backend: FastAPI + Python
    - Database: MongoDB
    - Authentication: JWT
    - Frontend: React (served separately)
    """,
    version="2.0.0",
    contact={
        "name": "WeFMCG Support",
        "email": "support@wefmcg.com"
    },
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = datetime.now()
    
    # Log request
    logger.info(f"➡️  {request.method} {request.url.path} - Client: {request.client.host if request.client else 'Unknown'}")
    
    response = await call_next(request)
    
    # Log response
    process_time = (datetime.now() - start_time).total_seconds()
    logger.info(f"⬅️  {request.method} {request.url.path} - Status: {response.status_code} - Time: {process_time:.3f}s")
    
    return response

# Create API router with prefix
api_router = APIRouter(prefix="/api")

# Include all controller routers in API router (statically registered)
# These controllers will be initialized during the lifespan startup
# We need to register them here to be available from the start

# Health check endpoints
@api_router.get("/")
async def root():
    """Root endpoint for API health check"""
    logger.info("Health check endpoint accessed")
    return {
        "message": "WeFMCG Business Management Platform API",
        "version": "2.0.0",
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "features": [
            "Authentication & User Management",
            "Vehicle Management", 
            "Job & Talent Management",
            "Shop Management",
            "Dashboard & Analytics"
        ]
    }

@api_router.get("/health")
async def health_check():
    """Detailed health check with database status"""
    logger.info("Detailed health check endpoint accessed")
    
    try:
        # Test database connection
        if client:
            await client.admin.command('ping')
            db_status = "connected"
        else:
            db_status = "disconnected"
            
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "2.0.0",
            "database": {
                "status": db_status,
                "name": db_name,
                "type": "MongoDB"
            },
            "services": {
                "auth_service": "active" if auth_service else "inactive",
                "user_service": "active" if user_service else "inactive",
                "vehicle_service": "active" if vehicle_service else "inactive",
                "job_service": "active" if job_service else "inactive",
                "shop_service": "active" if shop_service else "inactive"
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }

@api_router.get("/status")
async def status_endpoint():
    """Legacy status endpoint for backward compatibility"""
    logger.info("Legacy status endpoint accessed")
    return {
        "message": "WeFMCG API is running",
        "status": "active",
        "timestamp": datetime.now().isoformat()
    }

# Include the basic API router
app.include_router(api_router)

# Define a function to setup routers after initialization
async def setup_api_routes():
    \"\"\"Setup API routes after services are initialized\"\"\"
    if auth_controller:
        api_router.include_router(auth_controller.router, prefix=\"\")
    if user_controller:
        api_router.include_router(user_controller.router, prefix=\"\")
    if vehicle_controller:
        api_router.include_router(vehicle_controller.router, prefix=\"\")
    if job_controller:
        api_router.include_router(job_controller.router, prefix=\"\")
    if shop_controller:
        api_router.include_router(shop_controller.router, prefix=\"\")
    logger.info("✅ All API routes registered successfully")

# Custom exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"❌ Unhandled exception in {request.method} {request.url.path}: {str(exc)}")
    return {
        "error": "Internal server error",
        "detail": "An unexpected error occurred",
        "timestamp": datetime.now().isoformat()
    }

# Development server configuration
if __name__ == "__main__":
    logger.info("Starting development server...")
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )