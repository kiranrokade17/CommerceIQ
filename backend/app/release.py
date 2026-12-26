"""Single-origin release for the trusted local workstation."""

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import ROOT, Settings
from .main import create_app

dist = ROOT / "frontend/dist"
if not (dist / "index.html").is_file():
    raise RuntimeError("Build the frontend first.")
app = create_app(Settings(environment="production", allowed_origins=()))
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def local_policy(request: Request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse({"detail": "Use the local application."}, status_code=403)
    response = await call_next(request)
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'",
        }
    )
    if request.url.path.startswith("/assets/") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")


@app.get("/logo.svg")
def logo():
    return FileResponse(dist / "logo.svg")


@app.get("/")
@app.get("/{page}")
def index(page: str = ""):
    if page not in {
        "",
        "overview",
        "sales",
        "products",
        "customers",
        "sellers",
        "delivery",
        "geography",
        "reviews",
        "settings",
        "dictionary",
        "setup",
        "diagnosis",
        "forecasting",
        "anomalies",
        "insights",
        "simulator",
        "pipeline",
        "quality",
        "replay",
        "reports",
    }:
        raise HTTPException(404, "Unknown workspace page.")
    return FileResponse(dist / "index.html")
