from datetime import datetime

from pydantic import BaseModel, Field

from backend.models.project import Budget, ProjectStatus
from beanie import Link

class ProjectCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=20)
    skills: list[str] = Field(default_factory=list)
    budget_amount: str
    budget_token: str = "USDC"
    deadline: datetime


class ProjectOut(BaseModel):
    id: str
    client_id: str
    title: str
    description: str
    skills: list[str]
    budget: Budget
    deadline: datetime
    status: ProjectStatus
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "ProjectOut":
        print(doc)
        client = doc.client
        client_id = client.ref.id if isinstance(client, Link) else client.id

        return cls(
            id=str(doc.id),
            client_id=str(client_id),
            title=doc.title,
            description=doc.description,
            skills=doc.skills,
            budget=doc.budget,
            deadline=doc.deadline,
            status=doc.status,
            created_at=doc.created_at,
        )