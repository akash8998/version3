import logging
from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException, status
from models.shop import Shop, ShopCreate, Feedback, FeedbackCreate, FeedbackType, ShopWithFeedback
from typing import List, Optional, Dict
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ShopService:
    def __init__(self, shops_collection: AsyncIOMotorCollection, feedback_collection: AsyncIOMotorCollection):
        self.shops_collection = shops_collection
        self.feedback_collection = feedback_collection
        logger.info("ShopService initialized")
    
    # Shop Management
    async def create_shop(self, shop_data: ShopCreate, created_by: str) -> Shop:
        """Create a new shop (Admin only)"""
        logger.info(f"Creating new shop: {shop_data.name} by user: {created_by}")
        
        # Check if shop with same GST number exists
        existing_shop = await self.shops_collection.find_one({"gst_number": shop_data.gst_number})
        if existing_shop:
            logger.warning(f"Shop creation failed - GST number already exists: {shop_data.gst_number}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Shop with this GST number already exists"
            )
        
        new_shop = Shop(
            name=shop_data.name,
            gst_number=shop_data.gst_number,
            phone_number=shop_data.phone_number,
            address=shop_data.address,
            deals_with=shop_data.deals_with,
            owner_name=shop_data.owner_name,
            email=shop_data.email,
            city=shop_data.city,
            state=shop_data.state,
            pincode=shop_data.pincode
        )
        
        await self.shops_collection.insert_one(new_shop.dict())
        logger.info(f"Shop created successfully: {new_shop.name}")
        
        return new_shop
    
    async def bulk_create_shops(self, shops_data: List[ShopCreate], created_by: str) -> List[Shop]:
        """Bulk create shops (Admin only)"""
        logger.info(f"Bulk creating {len(shops_data)} shops by user: {created_by}")
        
        created_shops = []
        failed_shops = []
        
        for shop_data in shops_data:
            try:
                # Check if shop with same GST number exists
                existing_shop = await self.shops_collection.find_one({"gst_number": shop_data.gst_number})
                if existing_shop:
                    failed_shops.append(f"GST {shop_data.gst_number} already exists")
                    continue
                
                new_shop = Shop(
                    name=shop_data.name,
                    gst_number=shop_data.gst_number,
                    phone_number=shop_data.phone_number,
                    address=shop_data.address,
                    deals_with=shop_data.deals_with,
                    owner_name=shop_data.owner_name,
                    email=shop_data.email,
                    city=shop_data.city,
                    state=shop_data.state,
                    pincode=shop_data.pincode
                )
                
                await self.shops_collection.insert_one(new_shop.dict())
                created_shops.append(new_shop)
                logger.info(f"Shop created in bulk: {new_shop.name}")
                
            except Exception as e:
                logger.error(f"Failed to create shop {shop_data.name}: {str(e)}")
                failed_shops.append(f"Failed to create {shop_data.name}: {str(e)}")
        
        logger.info(f"Bulk creation completed: {len(created_shops)} created, {len(failed_shops)} failed")
        if failed_shops:
            logger.warning(f"Failed shops: {failed_shops}")
        
        return created_shops
    
    async def get_all_shops(self, skip: int = 0, limit: int = 100, active_only: bool = True) -> List[Shop]:
        """Get all shops with pagination"""
        logger.info(f"Fetching shops with skip={skip}, limit={limit}, active_only={active_only}")
        
        search_filter = {"is_active": True} if active_only else {}
        cursor = self.shops_collection.find(search_filter).skip(skip).limit(limit).sort("created_at", -1)
        shops = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(shops)} shops from database")
        return [Shop(**shop) for shop in shops]
    
    async def get_shop_by_id(self, shop_id: str) -> Optional[Shop]:
        """Get shop by ID"""
        logger.info(f"Fetching shop by ID: {shop_id}")
        
        shop = await self.shops_collection.find_one({"id": shop_id})
        if not shop:
            logger.warning(f"Shop not found with ID: {shop_id}")
            return None
        
        logger.info(f"Shop found: {shop['name']}")
        return Shop(**shop)
    
    async def get_shops_with_feedback(self, skip: int = 0, limit: int = 100) -> List[ShopWithFeedback]:
        """Get shops with aggregated feedback data"""
        logger.info(f"Fetching shops with feedback data, skip={skip}, limit={limit}")
        
        # Aggregation pipeline to join shops with feedback statistics
        pipeline = [
            {
                "$lookup": {
                    "from": "feedback",
                    "localField": "id",
                    "foreignField": "shop_id",
                    "as": "feedbacks"
                }
            },
            {
                "$addFields": {
                    "total_feedbacks": {"$size": "$feedbacks"},
                    "positive_feedbacks": {
                        "$size": {
                            "$filter": {
                                "input": "$feedbacks",
                                "cond": {"$eq": ["$$this.feedback_type", FeedbackType.POSITIVE]}
                            }
                        }
                    },
                    "negative_feedbacks": {
                        "$size": {
                            "$filter": {
                                "input": "$feedbacks",
                                "cond": {"$eq": ["$$this.feedback_type", FeedbackType.NEGATIVE]}
                            }
                        }
                    },
                    "neutral_feedbacks": {
                        "$size": {
                            "$filter": {
                                "input": "$feedbacks",
                                "cond": {"$eq": ["$$this.feedback_type", FeedbackType.NEUTRAL]}
                            }
                        }
                    },
                    "average_rating": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$feedbacks"}, 0]},
                            "then": {
                                "$avg": {
                                    "$filter": {
                                        "input": "$feedbacks.rating",
                                        "cond": {"$ne": ["$$this", None]}
                                    }
                                }
                            },
                            "else": None
                        }
                    }
                }
            },
            {"$skip": skip},
            {"$limit": limit},
            {"$sort": {"created_at": -1}}
        ]
        
        cursor = self.shops_collection.aggregate(pipeline)
        shops_with_feedback = await cursor.to_list(length=limit)
        
        result = []
        for shop_data in shops_with_feedback:
            # Remove the feedbacks array from shop data
            feedbacks = shop_data.pop('feedbacks', [])
            
            shop = Shop(**{k: v for k, v in shop_data.items() if k in Shop.__fields__})
            
            shop_with_feedback = ShopWithFeedback(
                shop=shop,
                total_feedbacks=shop_data.get('total_feedbacks', 0),
                average_rating=shop_data.get('average_rating'),
                positive_feedbacks=shop_data.get('positive_feedbacks', 0),
                negative_feedbacks=shop_data.get('negative_feedbacks', 0),
                neutral_feedbacks=shop_data.get('neutral_feedbacks', 0)
            )
            result.append(shop_with_feedback)
        
        logger.info(f"Retrieved {len(result)} shops with feedback data")
        return result
    
    async def search_shops(
        self,
        query: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        deals_with: Optional[List[str]] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[Shop]:
        """Search shops with filters"""
        logger.info(f"Searching shops with filters - query: {query}, city: {city}, state: {state}")
        
        search_filter = {"is_active": True}
        
        # Text search in name, GST number, or owner name
        if query:
            search_filter["$or"] = [
                {"name": {"$regex": query, "$options": "i"}},
                {"gst_number": {"$regex": query, "$options": "i"}},
                {"owner_name": {"$regex": query, "$options": "i"}},
                {"phone_number": {"$regex": query, "$options": "i"}}
            ]
        
        # City filter
        if city:
            search_filter["city"] = {"$regex": city, "$options": "i"}
        
        # State filter
        if state:
            search_filter["state"] = {"$regex": state, "$options": "i"}
        
        # Deals with filter
        if deals_with and len(deals_with) > 0:
            search_filter["deals_with"] = {"$in": deals_with}
        
        cursor = self.shops_collection.find(search_filter).skip(skip).limit(limit).sort("created_at", -1)
        shops = await cursor.to_list(length=limit)
        
        logger.info(f"Found {len(shops)} shops matching search criteria")
        return [Shop(**shop) for shop in shops]
    
    # Feedback Management
    async def create_feedback(self, feedback_data: FeedbackCreate, user_id: str) -> Feedback:
        """Create feedback for a shop (Owner/Company role only)"""
        logger.info(f"Creating feedback for shop {feedback_data.shop_id} by user: {user_id}")
        
        # Check if shop exists
        shop = await self.shops_collection.find_one({"id": feedback_data.shop_id})
        if not shop:
            logger.warning(f"Feedback creation failed - shop not found: {feedback_data.shop_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shop not found"
            )
        
        # Check if user has already given feedback for this shop
        existing_feedback = await self.feedback_collection.find_one({
            "shop_id": feedback_data.shop_id,
            "user_id": user_id
        })
        
        if existing_feedback:
            logger.warning(f"User {user_id} has already given feedback for shop {feedback_data.shop_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already provided feedback for this shop"
            )
        
        new_feedback = Feedback(
            shop_id=feedback_data.shop_id,
            user_id=user_id,
            feedback_text=feedback_data.feedback_text,
            feedback_type=feedback_data.feedback_type,
            is_recommended=feedback_data.is_recommended,
            rating=feedback_data.rating
        )
        
        await self.feedback_collection.insert_one(new_feedback.dict())
        logger.info(f"Feedback created successfully for shop: {feedback_data.shop_id}")
        
        return new_feedback
    
    async def get_shop_feedback(self, shop_id: str, skip: int = 0, limit: int = 50) -> List[Feedback]:
        """Get all feedback for a specific shop"""
        logger.info(f"Fetching feedback for shop {shop_id} with skip={skip}, limit={limit}")
        
        cursor = self.feedback_collection.find({"shop_id": shop_id}).skip(skip).limit(limit).sort("created_at", -1)
        feedbacks = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(feedbacks)} feedbacks for shop {shop_id}")
        return [Feedback(**feedback) for feedback in feedbacks]
    
    async def get_all_feedback(self, skip: int = 0, limit: int = 100) -> List[dict]:
        """Get all feedback with shop details"""
        logger.info(f"Fetching all feedback with skip={skip}, limit={limit}")
        
        cursor = self.feedback_collection.find().skip(skip).limit(limit).sort("created_at", -1)
        feedbacks = await cursor.to_list(length=limit)
        
        enriched_feedbacks = []
        for feedback in feedbacks:
            # Get shop details
            shop = await self.shops_collection.find_one({"id": feedback["shop_id"]})
            shop_info = {
                "name": shop["name"] if shop else "Unknown Shop",
                "city": shop.get("city", "N/A") if shop else "N/A",
                "state": shop.get("state", "N/A") if shop else "N/A"
            }
            
            enriched_feedback = {
                **feedback,
                "shop_info": shop_info
            }
            enriched_feedbacks.append(enriched_feedback)
        
        logger.info(f"Retrieved {len(enriched_feedbacks)} feedbacks with shop details")
        return enriched_feedbacks
    
    async def get_shop_statistics(self) -> dict:
        """Get shop statistics for dashboard"""
        logger.info("Calculating shop statistics")
        
        # Count total shops
        total_shops = await self.shops_collection.count_documents({})
        
        # Count active shops
        active_shops = await self.shops_collection.count_documents({"is_active": True})
        
        # Count total feedback
        total_feedback = await self.feedback_collection.count_documents({})
        
        # Count new feedback (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        new_feedback = await self.feedback_collection.count_documents({
            "created_at": {"$gte": thirty_days_ago}
        })
        
        # Get feedback breakdown by type
        feedback_breakdown = {}
        for feedback_type in FeedbackType:
            count = await self.feedback_collection.count_documents({"feedback_type": feedback_type})
            feedback_breakdown[feedback_type.value] = count
        
        # Get active deals (top categories shops deal with)
        pipeline = [
            {"$unwind": "$deals_with"},
            {"$group": {"_id": "$deals_with", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        
        top_deals_cursor = self.shops_collection.aggregate(pipeline)
        top_deals = await top_deals_cursor.to_list(length=10)
        
        # Count recommended vs not recommended
        recommended_shops = await self.feedback_collection.count_documents({"is_recommended": True})
        not_recommended_shops = await self.feedback_collection.count_documents({"is_recommended": False})
        
        statistics = {
            "total_shops": total_shops,
            "active_shops": active_shops,
            "total_feedback": total_feedback,
            "new_feedback": new_feedback,
            "feedback_breakdown": feedback_breakdown,
            "top_deals": [{"category": deal["_id"], "count": deal["count"]} for deal in top_deals],
            "recommended_shops": recommended_shops,
            "not_recommended_shops": not_recommended_shops
        }
        
        logger.info(f"Shop statistics calculated: {statistics}")
        return statistics
    
    async def update_shop(self, shop_id: str, shop_data: dict, updated_by: str) -> Shop:
        """Update shop information (Admin only)"""
        logger.info(f"Updating shop {shop_id} by user: {updated_by}")
        
        # Check if shop exists
        existing_shop = await self.shops_collection.find_one({"id": shop_id})
        if not existing_shop:
            logger.warning(f"Shop not found for update: {shop_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shop not found"
            )
        
        # Update shop data
        shop_data["updated_at"] = datetime.utcnow()
        
        await self.shops_collection.update_one(
            {"id": shop_id},
            {"$set": shop_data}
        )
        
        # Get updated shop
        updated_shop = await self.get_shop_by_id(shop_id)
        logger.info(f"Shop updated successfully: {shop_id}")
        
        return updated_shop
    
    async def add_sample_shops(self) -> List[Shop]:
        """Add sample shops for demonstration"""
        logger.info("Adding sample shops for demonstration")
        
        sample_shops = [
            {
                "name": "Fresh Mart Grocery",
                "gst_number": "27AABCS1234N1Z5",
                "phone_number": "+91-9876543210",
                "address": "123 MG Road, Commercial Street",
                "deals_with": ["Groceries", "Fresh Vegetables", "Dairy Products"],
                "owner_name": "Rajesh Kumar",
                "email": "freshmart@example.com",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001"
            },
            {
                "name": "Tech Electronics Hub",
                "gst_number": "07AABCT5678P1Z9",
                "phone_number": "+91-9876543211",
                "address": "456 Electronics Market, Nehru Place",
                "deals_with": ["Mobile Phones", "Laptops", "Electronics"],
                "owner_name": "Amit Sharma",
                "email": "techub@example.com",
                "city": "Delhi",
                "state": "Delhi",
                "pincode": "110019"
            },
            {
                "name": "Fashion Trends Boutique",
                "gst_number": "29AABCF9012B1Z3",
                "phone_number": "+91-9876543212",
                "address": "789 Fashion Street, Brigade Road",
                "deals_with": ["Clothing", "Accessories", "Footwear"],
                "owner_name": "Priya Singh",
                "email": "fashiontrends@example.com",
                "city": "Bangalore",
                "state": "Karnataka",
                "pincode": "560001"
            }
        ]
        
        created_shops = []
        for shop_data in sample_shops:
            # Check if shop already exists
            existing = await self.shops_collection.find_one({"gst_number": shop_data["gst_number"]})
            if not existing:
                shop_create = ShopCreate(**shop_data)
                shop = await self.create_shop(shop_create, "system")
                created_shops.append(shop)
            else:
                logger.info(f"Sample shop already exists: {shop_data['gst_number']}")
        
        logger.info(f"Created {len(created_shops)} sample shops")
        return created_shops