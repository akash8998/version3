import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from models.job import Candidate, CandidateCreate, JobPosting, JobPostingCreate, JobRole, ExperienceLevel, AvailabilityStatus
from models.user import UserResponse, UserRole
from services.job_service import JobService
from controllers.auth_controller import AuthController
from typing import List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class JobController:
    def __init__(self, job_service: JobService, auth_controller: AuthController):
        self.job_service = job_service
        self.auth_controller = auth_controller
        self.router = APIRouter(prefix="/jobs", tags=["job management"])
        self._setup_routes()
        logger.info("JobController initialized")
    
    def _setup_routes(self):
        """Setup job management routes"""
        
        # Candidate Management Routes
        @self.router.get("/candidates/", response_model=List[Candidate])
        async def get_all_candidates(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get all candidates"""
            logger.info(f"Get all candidates request by user: {current_user.email}")
            try:
                candidates = await self.job_service.get_all_candidates(skip, limit)
                logger.info(f"Retrieved {len(candidates)} candidates")
                return candidates
            except Exception as e:
                logger.error(f"Error getting all candidates: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve candidates"
                )
        
        @self.router.get("/candidates/search", response_model=List[Candidate])
        async def search_candidates(
            query: Optional[str] = Query(None),
            location: Optional[str] = Query(None),
            job_role: Optional[JobRole] = Query(None),
            experience_level: Optional[ExperienceLevel] = Query(None),
            availability: Optional[AvailabilityStatus] = Query(None),
            skills: Optional[List[str]] = Query(None),
            skip: int = Query(0, ge=0),
            limit: int = Query(50, ge=1, le=1000),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Search candidates with filters (Talent Pool Search)"""
            logger.info(f"Search candidates request by user: {current_user.email} with filters")
            try:
                candidates = await self.job_service.search_candidates(
                    query=query,
                    location=location,
                    job_role=job_role,
                    experience_level=experience_level,
                    availability=availability,
                    skills=skills,
                    skip=skip,
                    limit=limit
                )
                logger.info(f"Found {len(candidates)} candidates matching search criteria")
                return candidates
            except Exception as e:
                logger.error(f"Error searching candidates: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to search candidates"
                )
        
        @self.router.get("/candidates/shortlisted", response_model=List[Candidate])
        async def get_shortlisted_candidates(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get all shortlisted candidates"""
            logger.info(f"Get shortlisted candidates request by user: {current_user.email}")
            try:
                candidates = await self.job_service.get_shortlisted_candidates(current_user.id)
                logger.info(f"Retrieved {len(candidates)} shortlisted candidates")
                return candidates
            except Exception as e:
                logger.error(f"Error getting shortlisted candidates: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve shortlisted candidates"
                )
        
        @self.router.get("/candidates/{candidate_id}", response_model=Candidate)
        async def get_candidate_by_id(
            candidate_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get candidate profile details by ID"""
            logger.info(f"Get candidate profile request by user: {current_user.email} for candidate: {candidate_id}")
            try:
                candidate = await self.job_service.get_candidate_by_id(candidate_id)
                if not candidate:
                    logger.warning(f"Candidate not found: {candidate_id}")
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Candidate not found"
                    )
                logger.info(f"Candidate profile retrieved: {candidate.first_name} {candidate.last_name}")
                return candidate
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Error getting candidate by ID: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve candidate"
                )
        
        @self.router.post("/candidates/", response_model=Candidate)
        async def create_candidate(
            candidate_data: CandidateCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Create a new candidate profile (Admin only)"""
            logger.info(f"Create candidate request by admin: {current_user.email} for: {candidate_data.first_name} {candidate_data.last_name}")
            try:
                new_candidate = await self.job_service.create_candidate(candidate_data, current_user.id)
                logger.info(f"Candidate created successfully: {new_candidate.first_name} {new_candidate.last_name}")
                return new_candidate
            except HTTPException as e:
                logger.error(f"Candidate creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating candidate: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create candidate"
                )
        
        @self.router.post("/candidates/{candidate_id}/shortlist", response_model=Candidate)
        async def shortlist_candidate(
            candidate_id: str,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Shortlist a candidate"""
            logger.info(f"Shortlist candidate request by user: {current_user.email} for candidate: {candidate_id}")
            try:
                shortlisted_candidate = await self.job_service.shortlist_candidate(candidate_id, current_user.id)
                logger.info(f"Candidate shortlisted successfully: {candidate_id}")
                return shortlisted_candidate
            except HTTPException as e:
                logger.error(f"Candidate shortlisting failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error shortlisting candidate: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to shortlist candidate"
                )
        
        @self.router.put("/candidates/{candidate_id}", response_model=Candidate)
        async def update_candidate(
            candidate_id: str,
            candidate_data: dict,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Update candidate information (Admin only)"""
            logger.info(f"Update candidate request by admin: {current_user.email} for candidate: {candidate_id}")
            try:
                updated_candidate = await self.job_service.update_candidate(candidate_id, candidate_data, current_user.id)
                logger.info(f"Candidate updated successfully: {candidate_id}")
                return updated_candidate
            except HTTPException as e:
                logger.error(f"Candidate update failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error updating candidate: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update candidate"
                )
        
        # Job Posting Management Routes
        @self.router.get("/postings/", response_model=List[JobPosting])
        async def get_all_job_postings(
            skip: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=1000),
            active_only: bool = Query(True),
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get all job postings"""
            logger.info(f"Get all job postings request by user: {current_user.email}")
            try:
                job_postings = await self.job_service.get_all_job_postings(skip, limit, active_only)
                logger.info(f"Retrieved {len(job_postings)} job postings")
                return job_postings
            except Exception as e:
                logger.error(f"Error getting all job postings: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve job postings"
                )
        
        @self.router.post("/postings/", response_model=JobPosting)
        async def create_job_posting(
            job_data: JobPostingCreate,
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Create a new job posting"""
            logger.info(f"Create job posting request by user: {current_user.email} for: {job_data.title}")
            try:
                new_job = await self.job_service.create_job_posting(job_data, current_user.id)
                logger.info(f"Job posting created successfully: {new_job.title}")
                return new_job
            except HTTPException as e:
                logger.error(f"Job posting creation failed: {e.detail}")
                raise e
            except Exception as e:
                logger.error(f"Error creating job posting: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create job posting"
                )
        
        # Statistics and Dashboard Routes
        @self.router.get("/statistics")
        async def get_job_statistics(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN, UserRole.OWNER, UserRole.COMPANY]))
        ):
            """Get job and candidate statistics for dashboard"""
            logger.info(f"Get job statistics request by user: {current_user.email}")
            try:
                stats = await self.job_service.get_job_statistics()
                logger.info("Job statistics retrieved successfully")
                return stats
            except Exception as e:
                logger.error(f"Error getting job statistics: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve job statistics"
                )
        
        # Sample Data Route (for testing/demo)
        @self.router.post("/candidates/add-samples")
        async def add_sample_candidates(
            current_user: UserResponse = Depends(self.auth_controller.require_role([UserRole.ADMIN]))
        ):
            """Add sample candidates for demonstration (Admin only)"""
            logger.info(f"Add sample candidates request by admin: {current_user.email}")
            try:
                candidates = await self.job_service.add_sample_candidates()
                logger.info(f"Added {len(candidates)} sample candidates")
                return {
                    "message": f"Successfully added {len(candidates)} sample candidates",
                    "candidates": [f"{c.first_name} {c.last_name}" for c in candidates]
                }
            except Exception as e:
                logger.error(f"Error adding sample candidates: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to add sample candidates"
                )