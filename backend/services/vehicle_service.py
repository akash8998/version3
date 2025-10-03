import logging
from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException, status
from models.vehicle import Vehicle, VehicleCreate, Driver, DriverCreate, Booking, BookingCreate, BookingStatus
from typing import List, Optional
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VehicleService:
    def __init__(self, vehicles_collection: AsyncIOMotorCollection, drivers_collection: AsyncIOMotorCollection, bookings_collection: AsyncIOMotorCollection):
        self.vehicles_collection = vehicles_collection
        self.drivers_collection = drivers_collection
        self.bookings_collection = bookings_collection
        logger.info("VehicleService initialized")
    
    # Vehicle Management
    async def create_vehicle(self, vehicle_data: VehicleCreate, created_by: str) -> Vehicle:
        """Create a new vehicle"""
        logger.info(f"Creating new vehicle: {vehicle_data.registration_number} by user: {created_by}")
        
        # Check if vehicle with same registration number exists
        existing_vehicle = await self.vehicles_collection.find_one({"registration_number": vehicle_data.registration_number})
        if existing_vehicle:
            logger.warning(f"Vehicle creation failed - registration number already exists: {vehicle_data.registration_number}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle with this registration number already exists"
            )
        
        new_vehicle = Vehicle(
            registration_number=vehicle_data.registration_number,
            vehicle_type=vehicle_data.vehicle_type,
            make=vehicle_data.make,
            model=vehicle_data.model,
            year=vehicle_data.year,
            capacity=vehicle_data.capacity
        )
        
        await self.vehicles_collection.insert_one(new_vehicle.dict())
        logger.info(f"Vehicle created successfully: {new_vehicle.registration_number}")
        
        return new_vehicle
    
    async def get_all_vehicles(self, skip: int = 0, limit: int = 100) -> List[Vehicle]:
        """Get all vehicles"""
        logger.info(f"Fetching vehicles with skip={skip}, limit={limit}")
        
        cursor = self.vehicles_collection.find().skip(skip).limit(limit)
        vehicles = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(vehicles)} vehicles from database")
        return [Vehicle(**vehicle) for vehicle in vehicles]
    
    async def get_vehicle_by_id(self, vehicle_id: str) -> Optional[Vehicle]:
        """Get vehicle by ID"""
        logger.info(f"Fetching vehicle by ID: {vehicle_id}")
        
        vehicle = await self.vehicles_collection.find_one({"id": vehicle_id})
        if not vehicle:
            logger.warning(f"Vehicle not found with ID: {vehicle_id}")
            return None
        
        logger.info(f"Vehicle found: {vehicle['registration_number']}")
        return Vehicle(**vehicle)
    
    async def update_vehicle(self, vehicle_id: str, vehicle_data: dict, updated_by: str) -> Vehicle:
        """Update vehicle information"""
        logger.info(f"Updating vehicle {vehicle_id} by user: {updated_by}")
        
        # Check if vehicle exists
        existing_vehicle = await self.vehicles_collection.find_one({"id": vehicle_id})
        if not existing_vehicle:
            logger.warning(f"Vehicle not found for update: {vehicle_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vehicle not found"
            )
        
        # Update vehicle data
        vehicle_data["updated_at"] = datetime.utcnow()
        
        await self.vehicles_collection.update_one(
            {"id": vehicle_id},
            {"$set": vehicle_data}
        )
        
        # Get updated vehicle
        updated_vehicle = await self.get_vehicle_by_id(vehicle_id)
        logger.info(f"Vehicle updated successfully: {vehicle_id}")
        
        return updated_vehicle
    
    async def delete_vehicle(self, vehicle_id: str, deleted_by: str) -> bool:
        """Delete vehicle"""
        logger.info(f"Deleting vehicle {vehicle_id} by user: {deleted_by}")
        
        # Check if vehicle exists
        existing_vehicle = await self.vehicles_collection.find_one({"id": vehicle_id})
        if not existing_vehicle:
            logger.warning(f"Vehicle not found for deletion: {vehicle_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vehicle not found"
            )
        
        # Check if vehicle has active bookings
        active_bookings = await self.bookings_collection.count_documents({
            "vehicle_id": vehicle_id,
            "status": {"$in": [BookingStatus.PENDING, BookingStatus.CONFIRMED, BookingStatus.IN_PROGRESS]}
        })
        
        if active_bookings > 0:
            logger.warning(f"Cannot delete vehicle {vehicle_id} - has {active_bookings} active bookings")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete vehicle. It has {active_bookings} active bookings."
            )
        
        # Delete vehicle
        await self.vehicles_collection.delete_one({"id": vehicle_id})
        logger.info(f"Vehicle deleted successfully: {vehicle_id}")
        
        return True
    
    # Driver Management
    async def create_driver(self, driver_data: DriverCreate, created_by: str) -> Driver:
        """Create a new driver"""
        logger.info(f"Creating new driver: {driver_data.first_name} {driver_data.last_name} by user: {created_by}")
        
        # Check if driver with same license number exists
        existing_driver = await self.drivers_collection.find_one({"license_number": driver_data.license_number})
        if existing_driver:
            logger.warning(f"Driver creation failed - license number already exists: {driver_data.license_number}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Driver with this license number already exists"
            )
        
        new_driver = Driver(
            first_name=driver_data.first_name,
            last_name=driver_data.last_name,
            license_number=driver_data.license_number,
            phone_number=driver_data.phone_number,
            email=driver_data.email,
            address=driver_data.address
        )
        
        await self.drivers_collection.insert_one(new_driver.dict())
        logger.info(f"Driver created successfully: {new_driver.first_name} {new_driver.last_name}")
        
        return new_driver
    
    async def get_all_drivers(self, skip: int = 0, limit: int = 100) -> List[Driver]:
        """Get all drivers"""
        logger.info(f"Fetching drivers with skip={skip}, limit={limit}")
        
        cursor = self.drivers_collection.find().skip(skip).limit(limit)
        drivers = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(drivers)} drivers from database")
        return [Driver(**driver) for driver in drivers]
    
    async def get_driver_by_id(self, driver_id: str) -> Optional[Driver]:
        """Get driver by ID"""
        logger.info(f"Fetching driver by ID: {driver_id}")
        
        driver = await self.drivers_collection.find_one({"id": driver_id})
        if not driver:
            logger.warning(f"Driver not found with ID: {driver_id}")
            return None
        
        logger.info(f"Driver found: {driver['first_name']} {driver['last_name']}")
        return Driver(**driver)
    
    # Booking Management
    async def create_booking(self, booking_data: BookingCreate, created_by: str) -> Booking:
        """Create a new booking"""
        logger.info(f"Creating new booking for customer: {booking_data.customer_name} by user: {created_by}")
        
        # Check if vehicle exists and is available
        vehicle = await self.vehicles_collection.find_one({"id": booking_data.vehicle_id})
        if not vehicle:
            logger.warning(f"Booking creation failed - vehicle not found: {booking_data.vehicle_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vehicle not found"
            )
        
        if not vehicle.get("is_available", False):
            logger.warning(f"Booking creation failed - vehicle not available: {booking_data.vehicle_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle is not available"
            )
        
        # Check if driver exists and is available (if driver is specified)
        if booking_data.driver_id:
            driver = await self.drivers_collection.find_one({"id": booking_data.driver_id})
            if not driver:
                logger.warning(f"Booking creation failed - driver not found: {booking_data.driver_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Driver not found"
                )
            
            if not driver.get("is_available", False):
                logger.warning(f"Booking creation failed - driver not available: {booking_data.driver_id}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Driver is not available"
                )
        
        new_booking = Booking(
            customer_name=booking_data.customer_name,
            customer_phone=booking_data.customer_phone,
            vehicle_id=booking_data.vehicle_id,
            driver_id=booking_data.driver_id,
            pickup_location=booking_data.pickup_location,
            drop_location=booking_data.drop_location,
            booking_date=booking_data.booking_date,
            pickup_time=booking_data.pickup_time,
            notes=booking_data.notes
        )
        
        await self.bookings_collection.insert_one(new_booking.dict())
        logger.info(f"Booking created successfully: {new_booking.id}")
        
        return new_booking
    
    async def get_all_bookings(self, skip: int = 0, limit: int = 100) -> List[dict]:
        """Get all bookings with vehicle and driver details"""
        logger.info(f"Fetching bookings with skip={skip}, limit={limit}")
        
        cursor = self.bookings_collection.find().skip(skip).limit(limit).sort("created_at", -1)
        bookings = await cursor.to_list(length=limit)
        
        enriched_bookings = []
        for booking in bookings:
            # Get vehicle details
            vehicle = await self.vehicles_collection.find_one({"id": booking["vehicle_id"]})
            vehicle_info = {
                "registration_number": vehicle["registration_number"] if vehicle else "N/A",
                "vehicle_type": vehicle["vehicle_type"] if vehicle else "N/A"
            }
            
            # Get driver details (if assigned)
            driver_info = None
            if booking.get("driver_id"):
                driver = await self.drivers_collection.find_one({"id": booking["driver_id"]})
                if driver:
                    driver_info = {
                        "name": f"{driver['first_name']} {driver['last_name']}",
                        "phone": driver["phone_number"]
                    }
            
            enriched_booking = {
                **booking,
                "vehicle_info": vehicle_info,
                "driver_info": driver_info
            }
            enriched_bookings.append(enriched_booking)
        
        logger.info(f"Retrieved {len(enriched_bookings)} bookings from database")
        return enriched_bookings
    
    async def update_booking_status(self, booking_id: str, status: BookingStatus, updated_by: str) -> Booking:
        """Update booking status"""
        logger.info(f"Updating booking {booking_id} status to {status} by user: {updated_by}")
        
        # Check if booking exists
        existing_booking = await self.bookings_collection.find_one({"id": booking_id})
        if not existing_booking:
            logger.warning(f"Booking not found for status update: {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        
        # Update booking status
        await self.bookings_collection.update_one(
            {"id": booking_id},
            {
                "$set": {
                    "status": status,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        # Get updated booking
        updated_booking = await self.bookings_collection.find_one({"id": booking_id})
        logger.info(f"Booking status updated successfully: {booking_id}")
        
        return Booking(**updated_booking)
    
    async def get_vehicle_statistics(self) -> dict:
        """Get vehicle statistics for dashboard"""
        logger.info("Calculating vehicle statistics")
        
        # Count total vehicles
        total_vehicles = await self.vehicles_collection.count_documents({})
        
        # Count available vehicles
        available_vehicles = await self.vehicles_collection.count_documents({"is_available": True})
        
        # Count total drivers
        total_drivers = await self.drivers_collection.count_documents({})
        
        # Count available drivers
        available_drivers = await self.drivers_collection.count_documents({"is_available": True})
        
        # Count total bookings
        total_bookings = await self.bookings_collection.count_documents({})
        
        # Count active bookings
        active_bookings = await self.bookings_collection.count_documents({
            "status": {"$in": [BookingStatus.PENDING, BookingStatus.CONFIRMED, BookingStatus.IN_PROGRESS]}
        })
        
        # Get recent bookings (last 7 days)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        recent_bookings = await self.bookings_collection.count_documents({
            "created_at": {"$gte": seven_days_ago}
        })
        
        statistics = {
            "total_vehicles": total_vehicles,
            "available_vehicles": available_vehicles,
            "total_drivers": total_drivers,
            "available_drivers": available_drivers,
            "total_bookings": total_bookings,
            "active_bookings": active_bookings,
            "recent_bookings": recent_bookings
        }
        
        logger.info(f"Vehicle statistics calculated: {statistics}")
        return statistics
    
    async def get_available_vehicles(self) -> List[Vehicle]:
        """Get all available vehicles"""
        logger.info("Fetching available vehicles")
        
        cursor = self.vehicles_collection.find({"is_available": True})
        vehicles = await cursor.to_list(length=100)
        
        logger.info(f"Retrieved {len(vehicles)} available vehicles")
        return [Vehicle(**vehicle) for vehicle in vehicles]
    
    async def get_available_drivers(self) -> List[Driver]:
        """Get all available drivers"""
        logger.info("Fetching available drivers")
        
        cursor = self.drivers_collection.find({"is_available": True})
        drivers = await cursor.to_list(length=100)
        
        logger.info(f"Retrieved {len(drivers)} available drivers")
        return [Driver(**driver) for driver in drivers]