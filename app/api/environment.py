from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.projects import get_project
from app.core.encryption import encrypt
from app.db.session import get_db
from app.models.environment_variable import EnvironmentVariable
from app.models.user import User
from app.schemas.environment import (
    EnvironmentVariableRead,
    EnvironmentVariableSet,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/env",
    tags=["Environment variables"],
)


@router.get("", response_model=list[EnvironmentVariableRead])
def list_variables(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project(project_id, db, current_user)

    return db.scalars(
        select(EnvironmentVariable)
        .where(EnvironmentVariable.project_id == project.id)
        .order_by(EnvironmentVariable.key)
    ).all()


@router.put("", response_model=EnvironmentVariableRead)
def set_variable(
    project_id: int,
    data: EnvironmentVariableSet,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a variable, or replace the value of an existing one."""
    project = get_project(project_id, db, current_user)

    try:
        encrypted_value = encrypt(data.value)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Encryption key is missing or invalid.",
        ) from exc

    variable = db.scalar(
        select(EnvironmentVariable).where(
            EnvironmentVariable.project_id == project.id,
            EnvironmentVariable.key == data.key,
        )
    )

    if variable is None:
        variable = EnvironmentVariable(project_id=project.id, key=data.key)
        db.add(variable)

    variable.encrypted_value = encrypted_value
    db.commit()
    db.refresh(variable)

    return variable


@router.delete("/{variable_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_variable(
    project_id: int,
    variable_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project(project_id, db, current_user)
    variable = db.get(EnvironmentVariable, variable_id)

    if variable is None or variable.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variable not found",
        )

    db.delete(variable)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
