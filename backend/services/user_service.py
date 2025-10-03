import logging
from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException, status
from models.user import User, UserCreate, UserResponse, Role, RoleCreate, UserRole
from services.auth_service import AuthService
from typing import List, Optional
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UserService:
    def __init__(self, users_collection: AsyncIOMotorCollection, roles_collection: AsyncIOMotorCollection, auth_service: AuthService):
        self.users_collection = users_collection
        self.roles_collection = roles_collection
        self.auth_service = auth_service
        logger.info("UserService initialized")
    
    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[UserResponse]:
        """Get all users with pagination"""
        logger.info(f"Fetching users with skip={skip}, limit={limit}")
        
        cursor = self.users_collection.find().skip(skip).limit(limit)
        users = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(users)} users from database")
        
        return [
            UserResponse(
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
            ) for user in users
        ]
    
    async def get_user_by_id(self, user_id: str) -> Optional[UserResponse]:
        """Get user by ID"""
        logger.info(f"Fetching user by ID: {user_id}")
        
        user = await self.users_collection.find_one({"id": user_id})
        if not user:
            logger.warning(f"User not found with ID: {user_id}")
            return None
        
        logger.info(f"User found: {user['email']}")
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
    
    async def create_user(self, user_data: UserCreate, created_by: str) -> UserResponse:
        """Create a new user (Admin only)"""
        logger.info(f"Creating new user: {user_data.email} by admin: {created_by}")
        
        # Use auth service to register user
        new_user = await self.auth_service.register_user(user_data)
        
        logger.info(f"User created successfully: {new_user.email}")
        return new_user
    
    async def update_user(self, user_id: str, user_data: dict, updated_by: str) -> UserResponse:
        """Update user information"""
        logger.info(f"Updating user {user_id} by admin: {updated_by}")
        
        # Check if user exists
        existing_user = await self.users_collection.find_one({"id": user_id})
        if not existing_user:
            logger.warning(f"User not found for update: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update user data
        user_data["updated_at"] = datetime.utcnow()
        
        # Hash password if provided
        if "password" in user_data and user_data["password"]:
            user_data["password"] = self.auth_service.hash_password(user_data["password"])
            logger.info(f"Password updated for user: {user_id}")
        
        await self.users_collection.update_one(
            {"id": user_id},
            {"$set": user_data}
        )
        
        # Get updated user
        updated_user = await self.get_user_by_id(user_id)
        logger.info(f"User updated successfully: {user_id}")
        
        return updated_user
    
    async def reset_user_password(self, user_id: str, new_password: str, reset_by: str) -> bool:
        """Reset user password (Admin only)"""
        logger.info(f"Resetting password for user {user_id} by admin: {reset_by}")
        
        # Check if user exists
        existing_user = await self.users_collection.find_one({"id": user_id})
        if not existing_user:
            logger.warning(f"User not found for password reset: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Hash new password
        hashed_password = self.auth_service.hash_password(new_password)
        
        # Update password
        await self.users_collection.update_one(
            {"id": user_id},
            {
                "$set": {
                    "password": hashed_password,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        logger.info(f"Password reset successfully for user: {user_id}")
        return True
    
    async def toggle_user_status(self, user_id: str, is_active: bool, updated_by: str) -> UserResponse:
        """Activate or deactivate user"""
        logger.info(f"Setting user {user_id} active status to {is_active} by admin: {updated_by}")
        
        # Check if user exists
        existing_user = await self.users_collection.find_one({"id": user_id})
        if not existing_user:
            logger.warning(f"User not found for status update: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update user status
        await self.users_collection.update_one(
            {"id": user_id},
            {
                "$set": {
                    "is_active": is_active,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        # Get updated user
        updated_user = await self.get_user_by_id(user_id)
        logger.info(f"User status updated successfully: {user_id}")
        
        return updated_user
    
    async def search_users(self, query: str, role: Optional[UserRole] = None) -> List[UserResponse]:
        """Search users by name, email, or phone"""
        logger.info(f"Searching users with query: {query}, role: {role}")
        
        search_filter = {
            "$or": [
                {"first_name": {"$regex": query, "$options": "i"}},
                {"last_name": {"$regex": query, "$options": "i"}},
                {"email": {"$regex": query, "$options": "i"}},
                {"mobile_number": {"$regex": query, "$options": "i"}}
            ]
        }
        
        if role:
            search_filter["role"] = role
        
        cursor = self.users_collection.find(search_filter)
        users = await cursor.to_list(length=100)
        
        logger.info(f"Found {len(users)} users matching search criteria")
        
        return [
            UserResponse(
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
            ) for user in users
        ]
    
    async def get_user_statistics(self) -> dict:
        """Get user statistics for dashboard"""
        logger.info("Calculating user statistics")
        
        # Count total users
        total_users = await self.users_collection.count_documents({})
        
        # Count active users
        active_users = await self.users_collection.count_documents({"is_active": True})
        
        # Count inactive users
        inactive_users = total_users - active_users
        
        # Count online users
        online_users = await self.users_collection.count_documents({"is_online": True})
        
        # Get recently registered users (last 30 days)
        from datetime import timedelta
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_users_cursor = self.users_collection.find(
            {"created_at": {"$gte": thirty_days_ago}}
        ).sort("created_at", -1).limit(5)
        recent_users = await recent_users_cursor.to_list(length=5)
        
        recent_users_list = [
            {
                "id": user["id"],
                "name": f"{user['first_name']} {user['last_name']}",
                "email": user["email"],
                "role": user["role"],
                "created_at": user["created_at"]
            } for user in recent_users
        ]
        
        statistics = {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": inactive_users,
            "online_users": online_users,
            "recent_users": recent_users_list
        }
        
        logger.info(f"User statistics calculated: {statistics}")
        return statistics
    
    # Role Management Methods
    async def create_role(self, role_data: RoleCreate, created_by: str) -> Role:
        """Create a new role"""
        logger.info(f"Creating new role: {role_data.name} by admin: {created_by}")
        
        # Check if role already exists
        existing_role = await self.roles_collection.find_one({"name": role_data.name})
        if existing_role:
            logger.warning(f"Role creation failed - role already exists: {role_data.name}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role already exists"
            )
        
        new_role = Role(
            name=role_data.name,
            description=role_data.description,
            permissions=role_data.permissions
        )
        
        await self.roles_collection.insert_one(new_role.dict())
        logger.info(f"Role created successfully: {role_data.name}")
        
        return new_role
    
    async def get_all_roles(self) -> List[Role]:
        """Get all roles"""
        logger.info("Fetching all roles")
        
        cursor = self.roles_collection.find()
        roles = await cursor.to_list(length=100)
        
        logger.info(f"Retrieved {len(roles)} roles from database")
        
        return [Role(**role) for role in roles]
    
    async def update_role(self, role_id: str, role_data: dict, updated_by: str) -> Role:
        """Update role"""
        logger.info(f"Updating role {role_id} by admin: {updated_by}")
        
        # Check if role exists
        existing_role = await self.roles_collection.find_one({"id": role_id})
        if not existing_role:
            logger.warning(f"Role not found for update: {role_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        # Update role
        await self.roles_collection.update_one(
            {"id": role_id},
            {"$set": role_data}
        )
        
        # Get updated role
        updated_role = await self.roles_collection.find_one({"id": role_id})
        logger.info(f"Role updated successfully: {role_id}")
        
        return Role(**updated_role)
    
    async def delete_role(self, role_id: str, deleted_by: str) -> bool:
        """Delete role"""
        logger.info(f"Deleting role {role_id} by admin: {deleted_by}")
        
        # Check if role exists
        existing_role = await self.roles_collection.find_one({"id": role_id})
        if not existing_role:
            logger.warning(f"Role not found for deletion: {role_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        # Check if any users are using this role
        users_with_role = await self.users_collection.count_documents({"role": existing_role["name"]})
        if users_with_role > 0:
            logger.warning(f"Cannot delete role {role_id} - {users_with_role} users are using this role")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete role. {users_with_role} users are using this role."
            )
        
        # Delete role
        await self.roles_collection.delete_one({"id": role_id})
        logger.info(f"Role deleted successfully: {role_id}")
        
        return True