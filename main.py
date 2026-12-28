from fastapi import FastAPI
from sqlalchemy import text

from db import engine
from equipment_routes import router as equipment_router
from booking_routes import router as booking_router
from auth_routes import router as auth_router
from qualification_routes import router as qualification_router

app = FastAPI()
app.include_router(equipment_router)
app.include_router(booking_router)
app.include_router(auth_router)
app.include_router(qualification_router)

@app.get("/health/db")
def check_database():
    with engine.connect() as connection:
        database = connection.execute(text("SELECT current_database()")).scalar_one()
    return {"database": database}


