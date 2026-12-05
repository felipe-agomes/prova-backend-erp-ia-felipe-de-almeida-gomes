from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Usuario


class UsuarioRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_usuario_by_email(self, email: str) -> Usuario | None:
        stmt = select(Usuario).where(Usuario.email == email)

        return await self.session.scalar(stmt)
