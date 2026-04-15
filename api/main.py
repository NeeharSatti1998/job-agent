from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from contextlib import asynccontextmanager
from worker.tasks import run_pipeline_now
from fastapi.middleware.cors import CORSMiddleware
from tools.db_tools import async_session, Application, init_db
from dotenv import load_dotenv
from agents.graph import run_pipeline

load_dotenv()


active_connections: list[WebSocket] = []


async def broadcast(message: dict):
    for connection in active_connections:
        try:
            await connection.send_json(message)
        except:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    print("[API] database initialized")
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/run")
async def trigger_pipeline(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_pipeline, broadcast)
    return {"status": "started", "message": "pipeline is running in the background"}


@app.get("/applications")
async def get_applications():
    async with async_session() as session:
        result = await session.execute(
            select(Application).order_by(Application.created_at.desc())
        )

        applications = result.scalars().all()
        return[

            {
                "id": app.id,
                "job_title": app.job_title,
                "company": app.company,
                "critic_score": app.critic_score,
                "iteration_count": app.iteration_count,
                "created_at": str(app.created_at)
            }
            for app in applications
        ]
    
@app.websocket("/ws/pipeline")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    print(f"[WS] client connected — {len(active_connections)} active")
    try:
        while True:
            await websocket.receive_text()  # keep alive
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        print(f"[WS] client disconnected — {len(active_connections)} active")



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)