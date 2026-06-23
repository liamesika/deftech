import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.geo import bbox_filter, feature_row_to_response, geojson_to_geom, parse_bbox
from app.models import (
    BuildingPolygon,
    Export,
    LightingPoint,
    RuleFinding,
    RoadPolyline,
)
from app.models.upload import Upload, UploadStatus
from app.rules import RuleLoadError, evaluate_rules, load_rules_dir
from app.schemas.features import (
    BuildingFeature,
    BuildingFeatureCreate,
    LightingFeature,
    LightingFeatureCreate,
    RoadFeature,
    RoadFeatureCreate,
)
from app.schemas.rules import RuleFindingRead, RulesRunRequest, RulesRunResponse
from app.schemas.uploads import UploadRead

load_dotenv()

settings = get_settings()
UPLOAD_DIR = settings.upload_dir
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Geo Platform MVP API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "ok", "service": "Geo Platform MVP API"}

@app.post("/uploads", response_model=UploadRead)
async def upload_file(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    if file.content_type not in [
        "image/tiff",
        "image/geotiff",
        "image/png",
        "image/jpeg",
        "application/octet-stream",
    ]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    destination = UPLOAD_DIR / f"{uuid.uuid4().hex}_{Path(file.filename).name}"
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    size_bytes = destination.stat().st_size
    upload = Upload(
        filename=Path(file.filename).name,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
        storage_path=str(destination),
        status=UploadStatus.received,
    )
    session.add(upload)
    await session.commit()
    await session.refresh(upload)

    return upload

@app.get("/uploads", response_model=list[UploadRead])
async def list_uploads(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Upload).order_by(Upload.created_at.desc()))
    return result.scalars().all()


# Feature CRUD endpoints ---------------------------------------------------

@app.post("/features/buildings", response_model=BuildingFeature)
async def create_building(
    feature_in: BuildingFeatureCreate,
    session: AsyncSession = Depends(get_session),
):
    row = BuildingPolygon(
        upload_id=feature_in.upload_id,
        status=feature_in.status,
        confidence=feature_in.confidence,
        source_date=feature_in.source_date,
        detection_model=feature_in.detection_model,
        lia_rules_version=feature_in.lia_rules_version,
        classification_level=feature_in.classification_level,
        geom=geojson_to_geom(feature_in.geometry),
        building_type=feature_in.building_type,
        height_m=feature_in.height_m,
        floors_est=feature_in.floors_est,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return feature_row_to_response(row)


@app.get("/features/buildings", response_model=list[BuildingFeature])
async def list_buildings(
    session: AsyncSession = Depends(get_session),
    bbox: str | None = None,
    limit: int = 100,
):
    query = select(BuildingPolygon)
    if bbox is not None:
        try:
            envelope = parse_bbox(bbox)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        query = query.where(bbox_filter(BuildingPolygon, envelope))
    query = query.limit(min(limit, 1000))
    result = await session.execute(query)
    return [feature_row_to_response(row) for row in result.scalars().all()]


@app.post("/features/roads", response_model=RoadFeature)
async def create_road(
    feature_in: RoadFeatureCreate,
    session: AsyncSession = Depends(get_session),
):
    row = RoadPolyline(
        upload_id=feature_in.upload_id,
        status=feature_in.status,
        confidence=feature_in.confidence,
        source_date=feature_in.source_date,
        detection_model=feature_in.detection_model,
        lia_rules_version=feature_in.lia_rules_version,
        classification_level=feature_in.classification_level,
        geom=geojson_to_geom(feature_in.geometry),
        road_class=feature_in.road_class,
        surface_type=feature_in.surface_type,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return feature_row_to_response(row)


@app.get("/features/roads", response_model=list[RoadFeature])
async def list_roads(
    session: AsyncSession = Depends(get_session),
    bbox: str | None = None,
    limit: int = 100,
):
    query = select(RoadPolyline)
    if bbox is not None:
        try:
            envelope = parse_bbox(bbox)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        query = query.where(bbox_filter(RoadPolyline, envelope))
    query = query.limit(min(limit, 1000))
    result = await session.execute(query)
    return [feature_row_to_response(row) for row in result.scalars().all()]


@app.post("/features/lighting", response_model=LightingFeature)
async def create_lighting(
    feature_in: LightingFeatureCreate,
    session: AsyncSession = Depends(get_session),
):
    row = LightingPoint(
        upload_id=feature_in.upload_id,
        status=feature_in.status,
        confidence=feature_in.confidence,
        source_date=feature_in.source_date,
        detection_model=feature_in.detection_model,
        lia_rules_version=feature_in.lia_rules_version,
        classification_level=feature_in.classification_level,
        geom=geojson_to_geom(feature_in.geometry),
        fixture_type=feature_in.fixture_type,
        wattage_est=feature_in.wattage_est,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return feature_row_to_response(row)


@app.get("/features/lighting", response_model=list[LightingFeature])
async def list_lighting(
    session: AsyncSession = Depends(get_session),
    bbox: str | None = None,
    limit: int = 100,
):
    query = select(LightingPoint)
    if bbox is not None:
        try:
            envelope = parse_bbox(bbox)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        query = query.where(bbox_filter(LightingPoint, envelope))
    query = query.limit(min(limit, 1000))
    result = await session.execute(query)
    return [feature_row_to_response(row) for row in result.scalars().all()]


async def run_gdb_export(job_id: str):
    """Background task to create and upload GDB export."""
    from sqlalchemy.ext.asyncio import async_sessionmaker
    from app.db import engine
    
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        # Update status to running
        result = await session.execute(select(Export).where(Export.id == job_id))
        export = result.scalar_one()
        export.status = "running"
        await session.commit()
        
        try:
            # Fetch all features
            buildings = await session.execute(select(BuildingPolygon))
            roads = await session.execute(select(RoadPolyline))
            lighting = await session.execute(select(LightingPoint))
            
            # Create GDB (placeholder - would use GDAL/OGR)
            # For now, just simulate success
            object_key = f"exports/{job_id}.gdb.zip"
            
            # Update to done
            export.status = "done"
            export.object_key = object_key
            export.completed_at = func.now()
            await session.commit()
        except Exception as e:
            export.status = "failed"
            export.error = str(e)
            await session.commit()


# Export endpoints -------------------------------------------------------------

@app.post("/exports/gdb")
async def create_gdb_export(
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Trigger a GDB export job."""
    export = Export()
    session.add(export)
    await session.commit()
    await session.refresh(export)
    
    background_tasks.add_task(run_gdb_export, export.id)
    return {"job_id": export.id}


@app.get("/exports/{job_id}")
async def get_export_status(
    job_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get export job status."""
    result = await session.execute(select(Export).where(Export.id == job_id))
    export = result.scalar_one_or_none()
    if not export:
        raise HTTPException(status_code=404, detail="Export job not found")
    
    response = {
        "status": export.status.value,
        "created_at": export.created_at.isoformat(),
    }
    if export.completed_at:
        response["completed_at"] = export.completed_at.isoformat()
    if export.status == "done" and export.object_key:
        # Generate presigned URL
        response["download_url"] = f"/minio/{export.object_key}"  # Placeholder
    if export.status == "failed" and export.error:
        response["error"] = export.error
    return response


# Rules endpoints -------------------------------------------------------------

@app.post("/rules/run", response_model=RulesRunResponse)
async def run_rules(
    request: RulesRunRequest | None = None,
    session: AsyncSession = Depends(get_session),
):
    """Run the rules engine against all features."""
    rules_dir = request.rules_dir if request else DEFAULT_RULES_DIR
    try:
        rules = load_rules_dir(rules_dir)
    except RuleLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    findings = await evaluate_rules(session, rules)
    await session.commit()

    # Return findings from this run
    run_id = findings[0].run_id if findings else None
    if run_id:
        result = await session.execute(
            select(RuleFinding).where(RuleFinding.run_id == run_id)
        )
        findings = result.scalars().all()

    return RulesRunResponse(findings=[RuleFindingRead.from_orm(f) for f in findings])


@app.get("/rules/findings", response_model=list[RuleFindingRead])
async def list_findings(
    session: AsyncSession = Depends(get_session),
    limit: int = 50,
):
    """List recent rule findings."""
    result = await session.execute(
        select(RuleFinding).order_by(RuleFinding.created_at.desc()).limit(limit)
    )
    return [RuleFindingRead.from_orm(f) for f in result.scalars().all()]


# Default location for rule YAML files inside the api container.
DEFAULT_RULES_DIR = Path(__file__).resolve().parents[1] / "rules" / "examples"


@app.post("/rules/run", response_model=RulesRunResponse)
async def run_rules(
    request: RulesRunRequest | None = None,
    session: AsyncSession = Depends(get_session),
):
    """Load rules from a directory, evaluate against PostGIS, persist findings.

    Mutating actions (set_status / set_attribute) are committed in the same
    transaction as the findings rows so the audit trail and the feature
    state stay consistent.
    """
    request = request or RulesRunRequest()
    rules_dir = Path(request.rules_dir) if request.rules_dir else DEFAULT_RULES_DIR
    if not rules_dir.is_dir():
        raise HTTPException(status_code=400, detail=f"Rules dir not found: {rules_dir}")

    try:
        rules = load_rules_dir(rules_dir)
    except RuleLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await evaluate_rules(session, rules, persist_findings=True)
    await session.commit()

    # Return the findings created in this run. We can't easily key by run-id
    # yet, so for now return the most-recent N where N == number of newly-
    # created findings.
    # (A future migration will add a `run_id` to RuleFinding.)
    result = await session.execute(
        select(RuleFinding).order_by(RuleFinding.created_at.desc()).limit(500)
    )
    findings = list(result.scalars().all())
    return RulesRunResponse(
        rules_loaded=len(rules),
        findings_count=len(findings),
        findings=findings,
    )


@app.get("/rules/findings", response_model=list)
async def list_findings(
    session: AsyncSession = Depends(get_session),
    limit: int = 100,
):
    """List the most recent rule findings."""
    result = await session.execute(
        select(RuleFinding).order_by(RuleFinding.created_at.desc()).limit(limit)
    )
    rows = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "rule_id": r.rule_id,
            "rule_version": r.rule_version,
            "feature_class": r.feature_class.value,
            "feature_id": str(r.feature_id),
            "severity": r.severity.value,
            "message": r.message,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
