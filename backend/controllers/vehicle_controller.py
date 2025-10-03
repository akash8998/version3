import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from models.vehicle import Vehicle, VehicleCreate, Driver, DriverCreate, Booking, BookingCreate, BookingStatus
from models.user import UserResponse, UserRole
from services.vehicle_service import VehicleService
from controllers.auth_controller import AuthController
from typing import List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VehicleController:
    def __init__(self, vehicle_service: VehicleService, auth_controller: AuthController):
        self.vehicle_service = vehicle_service
        self.auth_controller = auth_controller
        self.router = APIRouter(prefix="/vehicles", tags=["vehicle management"])
        self._setup_routes()
        logger.info("VehicleController initialized")
    
    def _setup_routes(self):
        """Setup vehicle management routes"""
        
        # Vehicle Management Routes
        @self.router.get("/", response_model=List[Vehicle])
        async def get_all_vehicles(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all vehicles (Admin only)"""
            logger.info(f"Get all vehicles request by admin: {current_user.email}")
            try:
                vehicles = await self.vehicle_service.get_all_vehicles(skip, limit)
                logger.info(f"Retrieved {len(vehicles)} vehicles")
                return vehicles
            except Exception as e:
                logger.error(f"Error getting all vehicles: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve vehicles"
                )
        
        @self.router.get("/available", response_model=List[Vehicle])
        async def get_available_vehicles(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get available vehicles (Admin only)"""
            logger.info(f"Get available vehicles request by admin: {current_user.email}")
            try:
                vehicles = await self.vehicle_service.get_available_vehicles()
                logger.info(f"Retrieved {len(vehicles)} available vehicles")
                return vehicles
            except Exception as e:
                logger.error(f"Error getting available vehicles: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve available vehicles"
                )
        
        @self.router.get("/statistics")
        async def get_vehicle_statistics(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get vehicle statistics for dashboard (Admin only)"""
            logger.info(f"Get vehicle statistics request by admin: {current_user.email}")
            try:
                stats = await self.vehicle_service.get_vehicle_statistics()
                logger.info("Vehicle statistics retrieved successfully")
                return stats
            except Exception as e:
                logger.error(f"Error getting vehicle statistics: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve vehicle statistics"
                )
        
        @self.router.get("/{vehicle_id}", response_model=Vehicle)
        async def get_vehicle_by_id(
            vehicle_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get vehicle by ID (Admin only)"""
            logger.info(f"Get vehicle by ID request by admin: {current_user.email} for vehicle: {vehicle_id}")
            try:
                vehicle = await self.vehicle_service.get_vehicle_by_id(vehicle_id)
                if not vehicle:
                    logger.warning(f"Vehicle not found: {vehicle_id}")
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Vehicle not found"
                    )
                logger.info(f"Vehicle retrieved: {vehicle.registration_number}")
                return vehicle
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Error getting vehicle by ID: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve vehicle"
                )
        
        @self.router.post("/", response_model=Vehicle)
        async def create_vehicle(
            vehicle_data: VehicleCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new vehicle (Admin only)"""
            logger.info(f"Create vehicle request by admin: {current_user.email} for reg: {vehicle_data.registration_number}")
            try:
                new_vehicle = await self.vehicle_service.create_vehicle(vehicle_data, current_user.id)
                logger.info(f"Vehicle created successfully: {new_vehicle.registration_number}")
                return new_vehicle
            except HTTPException as e:
                logger.error(f"Vehicle creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating vehicle: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create vehicle"
                )
        
        @self.router.put("/{vehicle_id}", response_model=Vehicle)
        async def update_vehicle(
            vehicle_id: str,
            vehicle_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update vehicle information (Admin only)"""
            logger.info(f"Update vehicle request by admin: {current_user.email} for vehicle: {vehicle_id}")
            try:
                updated_vehicle = await self.vehicle_service.update_vehicle(vehicle_id, vehicle_data, current_user.id)
                logger.info(f"Vehicle updated successfully: {vehicle_id}")
                return updated_vehicle
            except HTTPException as e:
                logger.error(f"Vehicle update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating vehicle: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update vehicle"
                )
        
        @self.router.delete("/{vehicle_id}")
        async def delete_vehicle(
            vehicle_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Delete vehicle (Admin only)"""
            logger.info(f"Delete vehicle request by admin: {current_user.email} for vehicle: {vehicle_id}")
            try:
                success = await self.vehicle_service.delete_vehicle(vehicle_id, current_user.id)
                logger.info(f"Vehicle deleted successfully: {vehicle_id}")
                return {"message": "Vehicle deleted successfully"}
            except HTTPException as e:
                logger.error(f"Vehicle deletion failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error deleting vehicle: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to delete vehicle"
                )
        
        # Driver Management Routes
        @self.router.get("/drivers/", response_model=List[Driver])
        async def get_all_drivers(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all drivers (Admin only)"""
            logger.info(f"Get all drivers request by admin: {current_user.email}")
            try:
                drivers = await self.vehicle_service.get_all_drivers(skip, limit)
                logger.info(f"Retrieved {len(drivers)} drivers")
                return drivers
            except Exception as e:
                logger.error(f"Error getting all drivers: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve drivers"
                )
        
        @self.router.get("/drivers/available", response_model=List[Driver])
        async def get_available_drivers(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get available drivers (Admin only)"""
            logger.info(f"Get available drivers request by admin: {current_user.email}")
            try:
                drivers = await self.vehicle_service.get_available_drivers()
                logger.info(f"Retrieved {len(drivers)} available drivers")
                return drivers
            except Exception as e:
                logger.error(f"Error getting available drivers: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve available drivers"
                )
        
        @self.router.get("/drivers/{driver_id}", response_model=Driver)
        async def get_driver_by_id(
            driver_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get driver by ID (Admin only)"""
            logger.info(f"Get driver by ID request by admin: {current_user.email} for driver: {driver_id}")
            try:
                driver = await self.vehicle_service.get_driver_by_id(driver_id)
                if not driver:
                    logger.warning(f"Driver not found: {driver_id}")
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Driver not found"
                    )
                logger.info(f"Driver retrieved: {driver.first_name} {driver.last_name}")
                return driver
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Error getting driver by ID: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve driver"
                )
        
        @self.router.post("/drivers/", response_model=Driver)
        async def create_driver(
            driver_data: DriverCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new driver (Admin only)"""
            logger.info(f"Create driver request by admin: {current_user.email} for: {driver_data.first_name} {driver_data.last_name}")
            try:
                new_driver = await self.vehicle_service.create_driver(driver_data, current_user.id)
                logger.info(f"Driver created successfully: {new_driver.first_name} {new_driver.last_name}")
                return new_driver
            except HTTPException as e:
                logger.error(f"Driver creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating driver: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create driver"
                )
        
        # Booking Management Routes
        @self.router.get("/bookings/")
        async def get_all_bookings(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Get all bookings with vehicle and driver details (Admin only)"""
            logger.info(f"Get all bookings request by admin: {current_user.email}")
            try:
                bookings = await self.vehicle_service.get_all_bookings(skip, limit)
                logger.info(f"Retrieved {len(bookings)} bookings")
                return bookings
            except Exception as e:
                logger.error(f"Error getting all bookings: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve bookings"
                )
        
        @self.router.post("/bookings/", response_model=Booking)
        async def create_booking(
            booking_data: BookingCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new booking (Admin only)"""
            logger.info(f"Create booking request by admin: {current_user.email} for customer: {booking_data.customer_name}")
            try:
                new_booking = await self.vehicle_service.create_booking(booking_data, current_user.id)
                logger.info(f"Booking created successfully: {new_booking.id}")
                return new_booking
            except HTTPException as e:
                logger.error(f"Booking creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating booking: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create booking"
                )
        
        @self.router.put("/bookings/{booking_id}/status", response_model=Booking)
        async def update_booking_status(
            booking_id: str,
            status_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update booking status (Admin only)"""
            logger.info(f"Update booking status request by admin: {current_user.email} for booking: {booking_id}")
            try:
                new_status = status_data.get("status")
                if not new_status:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Status is required"
                    )
                
                # Validate status
                try:
                    booking_status = BookingStatus(new_status)
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid status. Valid statuses: {[s.value for s in BookingStatus]}"
                    )
                
                updated_booking = await self.vehicle_service.update_booking_status(
                    booking_id, booking_status, current_user.id
                )
                logger.info(f"Booking status updated successfully: {booking_id}")
                return updated_booking
            except HTTPException as e:
                logger.error(f"Booking status update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating booking status: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update booking status"
                )