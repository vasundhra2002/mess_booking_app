from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import auth_router, bookings
import uvicorn


from app.routers.auth_router import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.users import router as users_router
from app.routers.audit import router as audit_router



# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI application
app = FastAPI(
    title="Officers' Mess Booking System",
    description="API for managing mess room bookings",
    version="1.0.0",
)


app.include_router(auth_router)
app.include_router(bookings_router)
app.include_router(users_router)
app.include_router(audit_router)

# Configure CORS (Cross-Origin Resource Sharing)
# This allows frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Root endpoint
@app.get("/")
def root():
    return {"message": "Officers' Mess Booking System API"}


# Health check endpoint
@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    # Run the application
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
