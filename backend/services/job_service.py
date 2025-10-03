import logging
from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException, status
from models.job import Candidate, CandidateCreate, JobPosting, JobPostingCreate, JobRole, ExperienceLevel, AvailabilityStatus
from typing import List, Optional, Dict
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class JobService:
    def __init__(self, candidates_collection: AsyncIOMotorCollection, jobs_collection: AsyncIOMotorCollection):
        self.candidates_collection = candidates_collection
        self.jobs_collection = jobs_collection
        logger.info("JobService initialized")
    
    # Candidate Management
    async def create_candidate(self, candidate_data: CandidateCreate, created_by: str) -> Candidate:
        """Create a new candidate profile"""
        logger.info(f"Creating new candidate: {candidate_data.first_name} {candidate_data.last_name} by user: {created_by}")
        
        # Check if candidate with same email exists
        existing_candidate = await self.candidates_collection.find_one({"email": candidate_data.email})
        if existing_candidate:
            logger.warning(f"Candidate creation failed - email already exists: {candidate_data.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Candidate with this email already exists"
            )
        
        # Determine experience level based on years
        experience_level = self._get_experience_level(candidate_data.experience_years)
        
        new_candidate = Candidate(
            first_name=candidate_data.first_name,
            last_name=candidate_data.last_name,
            email=candidate_data.email,
            phone_number=candidate_data.phone_number,
            current_location=candidate_data.current_location,
            target_role=candidate_data.target_role,
            experience_years=candidate_data.experience_years,
            experience_level=experience_level,
            key_skills=candidate_data.key_skills,
            availability=candidate_data.availability,
            current_company=candidate_data.current_company,
            current_position=candidate_data.current_position,
            target_salary=candidate_data.target_salary,
            professional_summary=candidate_data.professional_summary
        )
        
        await self.candidates_collection.insert_one(new_candidate.dict())
        logger.info(f"Candidate created successfully: {new_candidate.first_name} {new_candidate.last_name}")
        
        return new_candidate
    
    def _get_experience_level(self, years: int) -> ExperienceLevel:
        """Determine experience level based on years of experience"""
        if years <= 1:
            return ExperienceLevel.FRESHER
        elif years <= 3:
            return ExperienceLevel.JUNIOR
        elif years <= 5:
            return ExperienceLevel.INTERMEDIATE
        else:
            return ExperienceLevel.SENIOR
    
    async def get_all_candidates(self, skip: int = 0, limit: int = 100) -> List[Candidate]:
        """Get all candidates with pagination"""
        logger.info(f"Fetching candidates with skip={skip}, limit={limit}")
        
        cursor = self.candidates_collection.find().skip(skip).limit(limit).sort("created_at", -1)
        candidates = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(candidates)} candidates from database")
        return [Candidate(**candidate) for candidate in candidates]
    
    async def get_candidate_by_id(self, candidate_id: str) -> Optional[Candidate]:
        """Get candidate by ID"""
        logger.info(f"Fetching candidate by ID: {candidate_id}")
        
        candidate = await self.candidates_collection.find_one({"id": candidate_id})
        if not candidate:
            logger.warning(f"Candidate not found with ID: {candidate_id}")
            return None
        
        logger.info(f"Candidate found: {candidate['first_name']} {candidate['last_name']}")
        return Candidate(**candidate)
    
    async def search_candidates(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        job_role: Optional[JobRole] = None,
        experience_level: Optional[ExperienceLevel] = None,
        availability: Optional[AvailabilityStatus] = None,
        skills: Optional[List[str]] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[Candidate]:
        """Search candidates with filters"""
        logger.info(f"Searching candidates with filters - query: {query}, location: {location}, role: {job_role}")
        
        search_filter = {}
        
        # Text search in name, email, or company
        if query:
            search_filter["$or"] = [
                {"first_name": {"$regex": query, "$options": "i"}},
                {"last_name": {"$regex": query, "$options": "i"}},
                {"email": {"$regex": query, "$options": "i"}},
                {"current_company": {"$regex": query, "$options": "i"}},
                {"current_position": {"$regex": query, "$options": "i"}}
            ]
        
        # Location filter
        if location:
            search_filter["current_location"] = {"$regex": location, "$options": "i"}
        
        # Job role filter
        if job_role:
            search_filter["target_role"] = job_role
        
        # Experience level filter
        if experience_level:
            search_filter["experience_level"] = experience_level
        
        # Availability filter
        if availability:
            search_filter["availability"] = availability
        
        # Skills filter
        if skills and len(skills) > 0:
            search_filter["key_skills"] = {"$in": skills}
        
        cursor = self.candidates_collection.find(search_filter).skip(skip).limit(limit).sort("created_at", -1)
        candidates = await cursor.to_list(length=limit)
        
        logger.info(f"Found {len(candidates)} candidates matching search criteria")
        return [Candidate(**candidate) for candidate in candidates]
    
    async def shortlist_candidate(self, candidate_id: str, user_id: str) -> Candidate:
        """Shortlist a candidate"""
        logger.info(f"Shortlisting candidate {candidate_id} by user: {user_id}")
        
        # Check if candidate exists
        existing_candidate = await self.candidates_collection.find_one({"id": candidate_id})
        if not existing_candidate:
            logger.warning(f"Candidate not found for shortlisting: {candidate_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidate not found"
            )
        
        # Update shortlist status
        await self.candidates_collection.update_one(
            {"id": candidate_id},
            {
                "$set": {
                    "is_shortlisted": True,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        # Get updated candidate
        updated_candidate = await self.get_candidate_by_id(candidate_id)
        logger.info(f"Candidate shortlisted successfully: {candidate_id}")
        
        return updated_candidate
    
    async def get_shortlisted_candidates(self, user_id: str) -> List[Candidate]:
        """Get all shortlisted candidates"""
        logger.info(f"Fetching shortlisted candidates for user: {user_id}")
        
        cursor = self.candidates_collection.find({"is_shortlisted": True}).sort("updated_at", -1)
        candidates = await cursor.to_list(length=100)
        
        logger.info(f"Retrieved {len(candidates)} shortlisted candidates")
        return [Candidate(**candidate) for candidate in candidates]
    
    # Job Posting Management
    async def create_job_posting(self, job_data: JobPostingCreate, created_by: str) -> JobPosting:
        """Create a new job posting"""
        logger.info(f"Creating new job posting: {job_data.title} by user: {created_by}")
        
        new_job = JobPosting(
            title=job_data.title,
            company_name=job_data.company_name,
            job_role=job_data.job_role,
            location=job_data.location,
            experience_required=job_data.experience_required,
            skills_required=job_data.skills_required,
            job_description=job_data.job_description,
            salary_range=job_data.salary_range,
            posted_by=created_by
        )
        
        await self.jobs_collection.insert_one(new_job.dict())
        logger.info(f"Job posting created successfully: {new_job.title}")
        
        return new_job
    
    async def get_all_job_postings(self, skip: int = 0, limit: int = 100, active_only: bool = True) -> List[JobPosting]:
        """Get all job postings"""
        logger.info(f"Fetching job postings with skip={skip}, limit={limit}, active_only={active_only}")
        
        search_filter = {"is_active": True} if active_only else {}
        cursor = self.jobs_collection.find(search_filter).skip(skip).limit(limit).sort("created_at", -1)
        jobs = await cursor.to_list(length=limit)
        
        logger.info(f"Retrieved {len(jobs)} job postings from database")
        return [JobPosting(**job) for job in jobs]
    
    async def get_job_statistics(self) -> dict:
        """Get job and candidate statistics for dashboard"""
        logger.info("Calculating job statistics")
        
        # Count total candidates
        total_candidates = await self.candidates_collection.count_documents({})
        
        # Count shortlisted candidates
        shortlisted_candidates = await self.candidates_collection.count_documents({"is_shortlisted": True})
        
        # Count active job postings
        active_job_posts = await self.jobs_collection.count_documents({"is_active": True})
        
        # Count total job postings
        total_job_posts = await self.jobs_collection.count_documents({})
        
        # Get recent candidates (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_candidates = await self.candidates_collection.count_documents({
            "created_at": {"$gte": thirty_days_ago}
        })
        
        # Get candidates by availability
        immediate_joiners = await self.candidates_collection.count_documents({
            "availability": AvailabilityStatus.IMMEDIATE
        })
        
        # Get candidates by experience level
        experience_breakdown = {}
        for level in ExperienceLevel:
            count = await self.candidates_collection.count_documents({"experience_level": level})
            experience_breakdown[level.value] = count
        
        # Get top skills
        pipeline = [
            {"$unwind": "$key_skills"},
            {"$group": {"_id": "$key_skills", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        
        top_skills_cursor = self.candidates_collection.aggregate(pipeline)
        top_skills = await top_skills_cursor.to_list(length=10)
        
        statistics = {
            "total_candidates": total_candidates,
            "shortlisted_candidates": shortlisted_candidates,
            "active_job_posts": active_job_posts,
            "total_job_posts": total_job_posts,
            "recent_candidates": recent_candidates,
            "immediate_joiners": immediate_joiners,
            "experience_breakdown": experience_breakdown,
            "top_skills": [{"skill": skill["_id"], "count": skill["count"]} for skill in top_skills]
        }
        
        logger.info(f"Job statistics calculated: {statistics}")
        return statistics
    
    async def update_candidate(self, candidate_id: str, candidate_data: dict, updated_by: str) -> Candidate:
        """Update candidate information"""
        logger.info(f"Updating candidate {candidate_id} by user: {updated_by}")
        
        # Check if candidate exists
        existing_candidate = await self.candidates_collection.find_one({"id": candidate_id})
        if not existing_candidate:
            logger.warning(f"Candidate not found for update: {candidate_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidate not found"
            )
        
        # Update experience level if years changed
        if "experience_years" in candidate_data:
            candidate_data["experience_level"] = self._get_experience_level(candidate_data["experience_years"])
        
        # Update candidate data
        candidate_data["updated_at"] = datetime.utcnow()
        
        await self.candidates_collection.update_one(
            {"id": candidate_id},
            {"$set": candidate_data}
        )
        
        # Get updated candidate
        updated_candidate = await self.get_candidate_by_id(candidate_id)
        logger.info(f"Candidate updated successfully: {candidate_id}")
        
        return updated_candidate
    
    async def add_sample_candidates(self) -> List[Candidate]:
        """Add sample candidates for demonstration"""
        logger.info("Adding sample candidates for demonstration")
        
        sample_candidates = [
            {
                "first_name": "Pratik",
                "last_name": "K",
                "email": "pratik.k@example.com",
                "phone_number": "+91-9876543210",
                "current_location": "Mumbai, Maharashtra",
                "target_role": JobRole.STORE_MANAGEMENT,
                "experience_years": 4,
                "key_skills": ["Inventory Control", "POS", "Tally"],
                "availability": AvailabilityStatus.IMMEDIATE,
                "current_company": "Retail Plus",
                "current_position": "Store Supervisor",
                "professional_summary": "Experienced store management professional with 4 years of experience in retail operations, inventory management, and team leadership."
            },
            {
                "first_name": "Rahul",
                "last_name": "Sharma",
                "email": "rahul.sharma@example.com",
                "phone_number": "+91-9876543211",
                "current_location": "Delhi, NCR",
                "target_role": JobRole.LOGISTICS,
                "experience_years": 2,
                "key_skills": ["Warehouse Management", "Supply Chain", "MS Excel"],
                "availability": AvailabilityStatus.ONE_MONTH,
                "current_company": "LogiTech Solutions",
                "current_position": "Logistics Coordinator",
                "professional_summary": "Dedicated logistics professional with expertise in warehouse operations and supply chain management."
            },
            {
                "first_name": "Priya",
                "last_name": "Singh",
                "email": "priya.singh@example.com",
                "phone_number": "+91-9876543212",
                "current_location": "Bangalore, Karnataka",
                "target_role": JobRole.SALES,
                "experience_years": 3,
                "key_skills": ["Customer Service", "Sales Strategy", "CRM"],
                "availability": AvailabilityStatus.IMMEDIATE,
                "current_company": "SalesCorp India",
                "current_position": "Sales Executive",
                "professional_summary": "Results-driven sales professional with proven track record in B2B sales and customer relationship management."
            }
        ]
        
        created_candidates = []
        for candidate_data in sample_candidates:
            # Check if candidate already exists
            existing = await self.candidates_collection.find_one({"email": candidate_data["email"]})
            if not existing:
                candidate_create = CandidateCreate(**candidate_data)
                candidate = await self.create_candidate(candidate_create, "system")
                created_candidates.append(candidate)
            else:
                logger.info(f"Sample candidate already exists: {candidate_data['email']}")
        
        logger.info(f"Created {len(created_candidates)} sample candidates")
        return created_candidates