import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from models.shop import Shop, ShopCreate, Feedback, FeedbackCreate, ShopWithFeedback
from models.user import UserResponse, UserRole
from services.shop_service import ShopService
from controllers.auth_controller import AuthController
from typing import List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ShopController:
    def __init__(self, shop_service: ShopService, auth_controller: AuthController):
        self.shop_service = shop_service
        self.auth_controller = auth_controller
        self.router = APIRouter(prefix="/shops", tags=["shop management"])
        self._setup_routes()
        logger.info("ShopController initialized")
    
    def _setup_routes(self):
        """Setup shop management routes"""
        
        # Shop Management Routes
        @self.router.get("/", response_model=List[Shop])
        async def get_all_shops(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            active_only: bool = Query(True),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get all shops (View access for Owner/Company, Full access for Admin)"""
            logger.info(f"Get all shops request by user: {current_user.email}")
            try:
                shops = await self.shop_service.get_all_shops(skip, limit, active_only)
                logger.info(f"Retrieved {len(shops)} shops")
                return shops
            except Exception as e:
                logger.error(f"Error getting all shops: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shops"
                )
        
        @self.router.get("/with-feedback", response_model=List[ShopWithFeedback])
        async def get_shops_with_feedback(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get shops with aggregated feedback data"""
            logger.info(f"Get shops with feedback request by user: {current_user.email}")
            try:
                shops = await self.shop_service.get_shops_with_feedback(skip, limit)
                logger.info(f"Retrieved {len(shops)} shops with feedback data")
                return shops
            except Exception as e:
                logger.error(f"Error getting shops with feedback: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shops with feedback"
                )
        
        @self.router.get("/search", response_model=List[Shop])
        async def search_shops(
            query: Optional[str] = Query(None),
            city: Optional[str] = Query(None),
            state: Optional[str] = Query(None),
            deals_with: Optional[List[str]] = Query(None),
            skip: int = Query(0, ge=0),
            limit: int = Query(50, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Search shops with filters"""
            logger.info(f"Search shops request by user: {current_user.email} with query: {query}")
            try:
                shops = await self.shop_service.search_shops(
                    query=query,
                    city=city,
                    state=state,
                    deals_with=deals_with,
                    skip=skip,
                    limit=limit
                )
                logger.info(f"Found {len(shops)} shops matching search criteria")
                return shops
            except Exception as e:
                logger.error(f"Error searching shops: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to search shops"
                )
        
        @self.router.get("/statistics")
        async def get_shop_statistics(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get shop statistics for dashboard"""
            logger.info(f"Get shop statistics request by user: {current_user.email}")
            try:
                stats = await self.shop_service.get_shop_statistics()
                logger.info("Shop statistics retrieved successfully")
                return stats
            except Exception as e:
                logger.error(f"Error getting shop statistics: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shop statistics"
                )
        
        @self.router.get("/{shop_id}", response_model=Shop)
        async def get_shop_by_id(
            shop_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get shop by ID"""
            logger.info(f"Get shop by ID request by user: {current_user.email} for shop: {shop_id}")
            try:
                shop = await self.shop_service.get_shop_by_id(shop_id)
                if not shop:
                    logger.warning(f"Shop not found: {shop_id}")
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Shop not found"
                    )
                logger.info(f"Shop retrieved: {shop.name}")
                return shop
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Error getting shop by ID: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shop"
                )
        
        @self.router.post("/", response_model=Shop)
        async def create_shop(
            shop_data: ShopCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new shop (Admin only)"""
            logger.info(f"Create shop request by admin: {current_user.email} for shop: {shop_data.name}")
            try:
                new_shop = await self.shop_service.create_shop(shop_data, current_user.id)
                logger.info(f"Shop created successfully: {new_shop.name}")
                return new_shop
            except HTTPException as e:
                logger.error(f"Shop creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating shop: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create shop"
                )
        
        @self.router.post("/bulk-create")
        async def bulk_create_shops(
            shops_data: List[ShopCreate],
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Bulk create shops (Admin only)"""
            logger.info(f"Bulk create shops request by admin: {current_user.email} for {len(shops_data)} shops")
            try:
                created_shops = await self.shop_service.bulk_create_shops(shops_data, current_user.id)
                logger.info(f"Bulk creation completed: {len(created_shops)} shops created")
                return {
                    "message": f"Successfully created {len(created_shops)} shops",
                    "created_count": len(created_shops),
                    "total_requested": len(shops_data),
                    "shops": [shop.name for shop in created_shops]
                }
            except Exception as e:
                logger.error(f"Error in bulk creating shops: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to bulk create shops"
                )
        
        @self.router.put("/{shop_id}", response_model=Shop)
        async def update_shop(
            shop_id: str,
            shop_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update shop information (Admin only)"""
            logger.info(f"Update shop request by admin: {current_user.email} for shop: {shop_id}")
            try:
                updated_shop = await self.shop_service.update_shop(shop_id, shop_data, current_user.id)
                logger.info(f"Shop updated successfully: {shop_id}")
                return updated_shop
            except HTTPException as e:
                logger.error(f"Shop update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating shop: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update shop"
                )
        
        # Feedback Management Routes
        @self.router.post("/{shop_id}/feedback", response_model=Feedback)
        async def create_feedback(
            shop_id: str,
            feedback_data: dict,  # Simplified to accept shop_id in URL
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Create feedback for a shop (Owner/Company role only)"""
            logger.info(f"Create feedback request by user: {current_user.email} for shop: {shop_id}")
            try:
                # Add shop_id to feedback data
                feedback_create_data = FeedbackCreate(
                    shop_id=shop_id,
                    **feedback_data
                )
                
                new_feedback = await self.shop_service.create_feedback(feedback_create_data, current_user.id)
                logger.info(f"Feedback created successfully for shop: {shop_id}")
                return new_feedback
            except HTTPException as e:
                logger.error(f"Feedback creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating feedback: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create feedback"
                )
        
        @self.router.get("/{shop_id}/feedback", response_model=List[Feedback])
        async def get_shop_feedback(
            shop_id: str,
            skip: int = Query(0, ge=0),
            limit: int = Query(50, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get all feedback for a specific shop"""
            logger.info(f"Get shop feedback request by user: {current_user.email} for shop: {shop_id}")
            try:
                feedbacks = await self.shop_service.get_shop_feedback(shop_id, skip, limit)
                logger.info(f"Retrieved {len(feedbacks)} feedbacks for shop: {shop_id}")
                return feedbacks
            except Exception as e:
                logger.error(f"Error getting shop feedback: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shop feedback"
                )
        
        @self.router.get("/feedback/all")
        async def get_all_feedback(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all feedback with shop details (Admin only)"""
            logger.info(f"Get all feedback request by admin: {current_user.email}")
            try:
                feedbacks = await self.shop_service.get_all_feedback(skip, limit)
                logger.info(f"Retrieved {len(feedbacks)} feedbacks")
                return feedbacks
            except Exception as e:
                logger.error(f"Error getting all feedback: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve feedback"
                )
        
        # Sample Data Route (for testing/demo)
        @self.router.post("/add-samples")
        async def add_sample_shops(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Add sample shops for demonstration (Admin only)"""
            logger.info(f"Add sample shops request by admin: {current_user.email}")
            try:
                shops = await self.shop_service.add_sample_shops()
                logger.info(f"Added {len(shops)} sample shops")
                return {
                    "message": f"Successfully added {len(shops)} sample shops",
                    "shops": [shop.name for shop in shops]
                }
            except Exception as e:
                logger.error(f"Error adding sample shops: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to add sample shops"
                )