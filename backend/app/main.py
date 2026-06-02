from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import captures, images, tiles
from app.api.media import mount_dev_media

app = FastAPI(title="Åland Street View")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(tiles.router)
app.include_router(images.router)
app.include_router(captures.router)

mount_dev_media(app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
