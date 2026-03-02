from motor.motor_asyncio import AsyncIOMotorDatabase

async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.profiles.create_index("created_at")
    await db.runs.create_index("created_at")
    await db.runs.create_index("profile_id")

    await db.jobs_it.create_index("country")
    await db.jobs_it.create_index("title")
    await db.living_cost.create_index("country")
    await db.visa_required.create_index("country")