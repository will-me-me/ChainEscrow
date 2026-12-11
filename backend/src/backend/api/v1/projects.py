from fastapi import APIRouter, Depends, Query

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.project import ProjectCreate, ProjectOut
from backend.schemas.proposal import ProposalCreate, ProposalOut
from backend.services.project_service import ProjectService, ProposalService

router = APIRouter(prefix="/projects", tags=["projects"])


# ---- static routes FIRST (must precede /{project_id}) ----

@router.get("/mine", response_model=list[ProjectOut])
async def my_projects(
    current: User = Depends(get_current_user),
) -> list[ProjectOut]:
    projects = await ProjectService.list_mine(current)
    return [ProjectOut.from_doc(p) for p in projects]


@router.get("/mine/proposals", response_model=list[ProposalOut])
async def my_proposals(
    current: User = Depends(get_current_user),
) -> list[ProposalOut]:
    proposals = await ProjectService.list_my_proposals(current)
    return [ProposalOut.from_doc(p) for p in proposals]


# ---- collection routes ----

@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(
    payload: ProjectCreate, current: User = Depends(get_current_user)
) -> ProjectOut:
    project = await ProjectService.create(current, payload)
    return ProjectOut.from_doc(project)


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)
) -> list[ProjectOut]:
    projects = await ProjectService.list_open(skip=skip, limit=limit)
    return [ProjectOut.from_doc(p) for p in projects]


# ---- parameterized routes LAST ----

@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str) -> ProjectOut:
    project = await ProjectService.get_or_404(project_id)
    print(f"Project: {project}")
    return ProjectOut.from_doc(project)


@router.post("/{project_id}/proposals", response_model=ProposalOut, status_code=201)
async def submit_proposal(
    project_id: str,
    payload: ProposalCreate,
    current: User = Depends(get_current_user),
) -> ProposalOut:
    proposal = await ProposalService.submit(current, project_id, payload)
    return ProposalOut.from_doc(proposal)


@router.get("/{project_id}/proposals", response_model=list[ProposalOut])
async def list_proposals(project_id: str) -> list[ProposalOut]:
    proposals = await ProposalService.list_for_project(project_id)
    return [ProposalOut.from_doc(p) for p in proposals]