from __future__ import annotations

from sqlalchemy import func, select

from .db import session
from .models import Order, Project, ProjectPhoto, Setting


# ---------- Проекты ----------
async def list_projects(category: str | None = None) -> list[Project]:
    async with session() as s:
        query = select(Project).order_by(Project.id.desc())
        if category and category != "all":
            query = query.where(Project.category == category)
        return list((await s.scalars(query)).all())


async def get_project(project_id: int) -> Project | None:
    async with session() as s:
        return await s.get(Project, project_id)


async def add_project(
    category: str, title: str, description: str, link: str | None, file_ids: list[str]
) -> int:
    async with session() as s:
        project = Project(
            category=category,
            title=title,
            description=description,
            link=link,
            photos=[ProjectPhoto(file_id=fid, position=i) for i, fid in enumerate(file_ids)],
        )
        s.add(project)
        await s.commit()
        return project.id


async def delete_project(project_id: int) -> bool:
    async with session() as s:
        project = await s.get(Project, project_id)
        if project is None:
            return False
        await s.delete(project)
        await s.commit()
        return True


# ---------- Заявки ----------
async def create_order(
    user_id: int,
    username: str | None,
    name: str,
    contact: str,
    service: str,
    description: str,
    budget: str | None,
) -> Order:
    async with session() as s:
        order = Order(
            user_id=user_id,
            username=username,
            name=name,
            contact=contact,
            service=service,
            description=description,
            budget=budget,
        )
        s.add(order)
        await s.commit()
        return order


async def list_orders(limit: int = 10) -> list[Order]:
    async with session() as s:
        query = select(Order).order_by(Order.id.desc()).limit(limit)
        return list((await s.scalars(query)).all())


async def get_order(order_id: int) -> Order | None:
    async with session() as s:
        return await s.get(Order, order_id)


async def mark_order_done(order_id: int) -> None:
    async with session() as s:
        order = await s.get(Order, order_id)
        if order:
            order.status = "done"
            await s.commit()


async def count_projects() -> int:
    async with session() as s:
        return (await s.scalar(select(func.count(Project.id)))) or 0


async def count_orders(status: str | None = None) -> int:
    async with session() as s:
        query = select(func.count(Order.id))
        if status:
            query = query.where(Order.status == status)
        return (await s.scalar(query)) or 0


# ---------- Настройки (тексты) ----------
async def get_setting(key: str) -> str | None:
    async with session() as s:
        row = await s.get(Setting, key)
        return row.value if row else None


async def set_setting(key: str, value: str) -> None:
    async with session() as s:
        await s.merge(Setting(key=key, value=value))
        await s.commit()


async def delete_setting(key: str) -> None:
    async with session() as s:
        row = await s.get(Setting, key)
        if row:
            await s.delete(row)
            await s.commit()
