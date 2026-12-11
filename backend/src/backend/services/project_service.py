from beanie import PydanticObjectId
from fastapi import HTTPException, status

from backend.models.project import Budget, Project, ProjectStatus
from backend.models.proposal import Proposal, ProposalStatus
from backend.models.user import User, UserRole
from backend.schemas.project import ProjectCreate
from backend.schemas.proposal import ProposalCreate
from bson.errors import InvalidId

class ProjectService:
    @staticmethod
    async def create(client: User, payload: ProjectCreate) -> Project:
        if client.role not in (UserRole.CLIENT, UserRole.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only clients can create projects",
            )
        project = Project(
            client=client,
            title=payload.title,
            description=payload.description,
            skills=payload.skills,
            budget=Budget(
                amount=payload.budget_amount,
                token=payload.budget_token,
            ),
            deadline=payload.deadline,
        )
        await project.insert()
        return project

    @staticmethod
    async def list_open(skip: int = 0, limit: int = 20) -> list[Project]:
        return (
            await Project.find(Project.status == ProjectStatus.OPEN)
            .sort(-Project.created_at)
            .skip(skip)
            .limit(limit)
            .to_list()
        )

    @staticmethod
    async def get_or_404(project_id: str) -> Project:
        try:
            oid = PydanticObjectId(project_id)
        except (InvalidId, TypeError):
            raise HTTPException(status_code=404, detail="Project not found")
        project = await Project.get(oid, fetch_links=True)
        print(f"ProjectService.get_or_404: project_id={project_id}, project={project}")
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        return project

# project


    
    @staticmethod
    async def list_mine(user: User) -> list[Project]:
        return await Project.find(Project.client.ref.id == user.id).sort(-Project.created_at).to_list()

    @staticmethod
    async def list_my_proposals(user: User) -> list[Proposal]:
        return await Proposal.find(Proposal.freelancer.ref.id == user.id).sort(-Proposal.created_at).to_list()


class ProposalService:
    @staticmethod
    async def submit(
        freelancer: User, project_id: str, payload: ProposalCreate
    ) -> Proposal:
        if freelancer.role not in (UserRole.FREELANCER, UserRole.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only freelancers can submit proposals",
            )
        project = await ProjectService.get_or_404(project_id)
        if project.status != ProjectStatus.OPEN:
            raise HTTPException(status_code=400, detail="Project is not open")

        existing = await Proposal.find_one(
            Proposal.project.ref.id == project.id,
            Proposal.freelancer.ref.id == freelancer.id,
            Proposal.status == ProposalStatus.PENDING,
        )
        if existing:
            raise HTTPException(
                status_code=409, detail="You already have a pending proposal"
            )

        proposal = Proposal(
            project=project,
            freelancer=freelancer,
            cover_letter=payload.cover_letter,
            proposed_amount=payload.proposed_amount,
            estimated_days=payload.estimated_days,
        )
        await proposal.insert()
        return proposal

    @staticmethod
    async def list_for_project(project_id: str) -> list[Proposal]:
        return (
            await Proposal.find(Proposal.project.ref.id == PydanticObjectId(project_id))
            .sort(-Proposal.created_at)
            .to_list()
        )

    @staticmethod
    async def accept(client: User, proposal_id: str) -> Proposal:
        proposal = await Proposal.get(
            PydanticObjectId(proposal_id), fetch_links=True
        )
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found")
        project = await ProjectService.get_or_404(str(proposal.project.ref.id))
        if str(project.client.ref.id) != str(client.id):
            raise HTTPException(status_code=403, detail="Not your project")

        proposal.status = ProposalStatus.ACCEPTED
        await proposal.save()
        project.status = ProjectStatus.IN_PROGRESS
        await project.save()
        return proposal
    
    # @staticmethod
    # async def list_my_proposals(user: User) -> list[Proposal]:
    #     return await Proposal.find(Proposal.freelancer.ref.id == user.id).sort(-Proposal.created_at).to_list()