import os
import tomllib
from typing import Optional

from celery.result import AsyncResult
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from mcbom.core.engine import BomEngine
from mcbom.core.exporter import to_mermaid
from mcbom.core.instance_discovery import InstanceDiscovery
from mcbom.core.parser import load_recipes, load_tags
from mcbom.llm.client import extract_targets_from_text
from mcbom.llm.schemas import ExtractedPlan
from mcbom.worker.tasks import calculate_bom_task

# TODO(roadmap-api):
# - Upload endpoint to ingest JEI/RecipeManager dump files and merge into runtime registry.
# - Config endpoint to control preferences (recipe types order, tag strategies).
# - Streaming progress or SSE for long calculations; optional async route parity.
# - Structured logging and correlation IDs; replace prints with logger.
# - Authentication/rate limiting hooks for multi-user deployment.

# --- Application Setup ---
with open("pyproject.toml", "rb") as f:
    pyproject = tomllib.load(f)

app = FastAPI(
    title=pyproject["project"]["name"],
    description=pyproject["project"]["description"],
    version=pyproject["project"]["version"],
)

# Allow local UI and other origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve minimal static UI from /ui
if DEBUG := os.environ.get("DEBUG", "0") == "1":
    from fastapi.staticfiles import StaticFiles

    app.mount("/ui", StaticFiles(directory="frontend", html=True), name="ui")


# --- Data Models ---
class PlanRequest(BaseModel):
    plan_text: str
    prefer_ns: list[str] = ["ae2", "minecraft"]


class BomRequest(BaseModel):
    item_id: str
    quantity: int = 1
    instance_path: str = "instance"


class TaskResponse(BaseModel):
    task_id: str
    status: str


class ResultResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[dict] = None


class DirectCalcRequest(BaseModel):
    """Synchronous calculation request without Celery.

    Args:
        item_id: Fully-qualified item id (e.g., 'minecraft:stick').
        quantity: Target quantity.
        instance_path: Base path inside container/host where datapack data resides.
        diagram: Whether to include Mermaid string in the response.
    """

    item_id: str
    quantity: int = 1
    instance_path: Optional[str] = None
    diagram: bool = False


# --- API Endpoints ---
@app.post("/plan", response_model=ExtractedPlan)
async def create_plan_from_text(request: PlanRequest):
    """
    Takes a user's natural language plan and uses the LLM interface
    to convert it into a structured list of target items.
    """
    print(f"API: Received /plan request with text: '{request.plan_text}'")
    structured_plan = extract_targets_from_text(request.plan_text, request.prefer_ns)
    return structured_plan


@app.post("/bom", response_model=TaskResponse, status_code=202)
async def create_bom_calculation_task(request: BomRequest):
    """
    Accepts a BOM request and submits it as a background task to the worker.
    """
    print(f"API: Submitting BOM task for {request.quantity}x {request.item_id}")
    task = calculate_bom_task.delay(
        item_id=request.item_id,
        quantity=request.quantity,
        instance_path=request.instance_path,
    )
    return TaskResponse(task_id=task.id, status="SUBMITTED")


@app.get("/results/{task_id}", response_model=ResultResponse)
async def get_task_result(task_id: str):
    """
    Retrieves the status and result of a submitted task.
    """
    task_result = AsyncResult(task_id)

    response = {
        "task_id": task_id,
        "status": task_result.status,
        "result": task_result.result if task_result.ready() else None,
    }

    return JSONResponse(response)


@app.post("/calculate")
async def calculate_bom_direct(req: DirectCalcRequest):
    """Synchronously calculates a BOM using on-disk datapacks and mod JARs.

    It reads recipes/tags via parser, runs BomEngine.analyze, and optionally
    returns a Mermaid diagram string.
    """
    base_path = req.instance_path or os.environ.get("MCBOM_DATA_ROOT")

    assert base_path, (
        "Instance path must be provided via request or MCBOM_DATA_ROOT env var"
    )

    print(f"API: /calculate -> {req.quantity}x {req.item_id} using base '{base_path}'")

    recipes = load_recipes(base_path)
    tags = load_tags(base_path)
    engine = BomEngine(recipes, tags)
    analysis = engine.analyze(req.item_id, req.quantity)

    resp = {"analysis": analysis}
    if req.diagram:
        resp["mermaid"] = to_mermaid(analysis)
    return JSONResponse(resp)


@app.get("/instances")
async def get_minecraft_instances():
    """Discover and return all available Minecraft instances from various launchers."""
    print("API: Discovering Minecraft instances...")
    instances = InstanceDiscovery().discover_instances()

    # Convert instances to dictionaries for JSON response
    instances_data = []
    for instance in instances:
        instances_data.append(
            {
                "name": instance.name,
                "path": instance.path,
                "launcher": instance.launcher,
                "version": instance.version,
                "mod_loader": instance.mod_loader,
                "mods_count": instance.mods_count,
            }
        )

    return JSONResponse({"instances": instances_data, "count": len(instances_data)})
