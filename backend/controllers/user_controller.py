import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from models.user import UserCreate, UserResponse, Role, RoleCreate, UserRole
from services.user_service import UserService
from controllers.auth_controller import AuthController
from typing import List, Optional, Dict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UserController:
    def __init__(self, user_service: UserService, auth_controller: AuthController):
        self.user_service = user_service
        self.auth_controller = auth_controller
        self.router = APIRouter(prefix="/users", tags=["user management"])
        self._setup_routes()
        logger.info("UserController initialized")
    
    def _setup_routes(self):
        """Setup user management routes"""
        
        @self.router.get("/", response_model=List[UserResponse])
        async def get_all_users(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all users (Admin only)"""
            logger.info(f"Get all users request by admin: {current_user.email}")
            try:
                users = await self.user_service.get_all_users(skip, limit)
                logger.info(f"Retrieved {len(users)} users")
                return users
            except Exception as e:
                logger.error(f"Error getting all users: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve users"
                )
        
        @self.router.get("/statistics")
        async def get_user_statistics(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get user statistics for dashboard (Admin only)"""
            logger.info(f"Get user statistics request by admin: {current_user.email}")
            try:
                stats = await self.user_service.get_user_statistics()
                logger.info("User statistics retrieved successfully")
                return stats
            except Exception as e:
                logger.error(f"Error getting user statistics: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve user statistics"
                )
        
        @self.router.get("/search", response_model=List[UserResponse])
        async def search_users(
            query: str = Query(..., min_length=1),
            role: Optional[UserRole] = Query(None),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Search users by name, email, or phone (Admin only)"""
            logger.info(f"Search users request by admin: {current_user.email} with query: {query}")
            try:
                users = await self.user_service.search_users(query, role)
                logger.info(f"Found {len(users)} users matching search criteria")
                return users
            except Exception as e:
                logger.error(f"Error searching users: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to search users"
                )
        
        @self.router.get("/{user_id}", response_model=UserResponse)
        async def get_user_by_id(
            user_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get user by ID (Admin only)"""
            logger.info(f"Get user by ID request by admin: {current_user.email} for user: {user_id}")
            try:
                user = await self.user_service.get_user_by_id(user_id)
                if not user:
                    logger.warning(f"User not found: {user_id}")
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="User not found"
                    )
                logger.info(f"User retrieved: {user.email}")
                return user
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Error getting user by ID: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve user"
                )
        
        @self.router.post("/", response_model=UserResponse)
        async def create_user(
            user_data: UserCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new user (Admin only)"""
            logger.info(f"Create user request by admin: {current_user.email} for email: {user_data.email}")
            try:
                new_user = await self.user_service.create_user(user_data, current_user.id)
                logger.info(f"User created successfully: {new_user.email}")
                return new_user
            except HTTPException as e:
                logger.error(f"User creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating user: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create user"
                )
        
        @self.router.put("/{user_id}", response_model=UserResponse)
        async def update_user(
            user_id: str,
            user_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update user information (Admin only)"""
            logger.info(f"Update user request by admin: {current_user.email} for user: {user_id}")
            try:
                updated_user = await self.user_service.update_user(user_id, user_data, current_user.id)
                logger.info(f"User updated successfully: {user_id}")
                return updated_user
            except HTTPException as e:
                logger.error(f"User update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating user: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update user"
                )
        
        @self.router.post("/{user_id}/reset-password")
        async def reset_user_password(
            user_id: str,
            password_data: Dict[str, str],
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Reset user password (Admin only)"""
            logger.info(f"Reset password request by admin: {current_user.email} for user: {user_id}")
            try:
                new_password = password_data.get("new_password")
                if not new_password:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="New password is required"
                    )
                
                success = await self.user_service.reset_user_password(user_id, new_password, current_user.id)
                logger.info(f"Password reset successfully for user: {user_id}")
                return {"message": "Password reset successfully"}
            except HTTPException as e:
                logger.error(f"Password reset failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error resetting password: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to reset password"
                )
        
        @self.router.post("/{user_id}/toggle-status", response_model=UserResponse)
        async def toggle_user_status(
            user_id: str,
            status_data: Dict[str, bool],
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Toggle user active status (Admin only)"""
            logger.info(f"Toggle user status request by admin: {current_user.email} for user: {user_id}")
            try:
                is_active = status_data.get("is_active")
                if is_active is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="is_active field is required"
                    )
                
                updated_user = await self.user_service.toggle_user_status(user_id, is_active, current_user.id)
                logger.info(f"User status updated successfully: {user_id}")
                return updated_user
            except HTTPException as e:
                logger.error(f"Toggle user status failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error toggling user status: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update user status"
                )
        
        # Role Management Routes
        @self.router.get("/roles/", response_model=List[Role])
        async def get_all_roles(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all roles (Admin only)"""
            logger.info(f"Get all roles request by admin: {current_user.email}")
            try:
                roles = await self.user_service.get_all_roles()
                logger.info(f"Retrieved {len(roles)} roles")
                return roles
            except Exception as e:
                logger.error(f"Error getting all roles: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve roles"
                )
        
        @self.router.post("/roles/", response_model=Role)
        async def create_role(
            role_data: RoleCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new role (Admin only)"""
            logger.info(f"Create role request by admin: {current_user.email} for role: {role_data.name}")
            try:
                new_role = await self.user_service.create_role(role_data, current_user.id)
                logger.info(f"Role created successfully: {new_role.name}")
                return new_role
            except HTTPException as e:
                logger.error(f"Role creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating role: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create role"
                )
        
        @self.router.put("/roles/{role_id}", response_model=Role)
        async def update_role(
            role_id: str,
            role_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update role (Admin only)"""
            logger.info(f"Update role request by admin: {current_user.email} for role: {role_id}")
            try:
                updated_role = await self.user_service.update_role(role_id, role_data, current_user.id)
                logger.info(f"Role updated successfully: {role_id}")
                return updated_role
            except HTTPException as e:
                logger.error(f"Role update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating role: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update role"
                )
        
        @self.router.delete("/roles/{role_id}")
        async def delete_role(
            role_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Delete role (Admin only)"""
            logger.info(f"Delete role request by admin: {current_user.email} for role: {role_id}")
            try:
                success = await self.user_service.delete_role(role_id, current_user.id)
                logger.info(f"Role deleted successfully: {role_id}")
                return {"message": "Role deleted successfully"}
            except HTTPException as e:
                logger.error(f"Role deletion failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error deleting role: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to delete role"
                )