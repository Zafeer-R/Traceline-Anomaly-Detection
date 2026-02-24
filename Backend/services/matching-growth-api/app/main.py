from __future__ import annotations

import io
from typing import Optional

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

from .analysis import add_predictions, calculate_growth_metrics, get_growth_summary
from .matching import get_match_summary, match_anomalies_fast

app = FastAPI(title="ILI Matching & Growth API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def parse_bool(value) -> Optional[bool]:
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in {"true", "t", "1", "yes", "y"}:
        return True
    if s in {"false", "f", "0", "no", "n"}:
        return False
    return None


async def read_csv_upload(upload: UploadFile) -> pd.DataFrame:
    data = await upload.read()
    return pd.read_csv(io.BytesIO(data))


def normalize_input_df(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()

    if "clock_position" not in work.columns and "clock_position_decimal" in work.columns:
        work["clock_position"] = work["clock_position_decimal"]
    if "clock_position" in work.columns:
        work["clock_position"] = pd.to_numeric(work["clock_position"], errors="coerce")

    if "feature_type" not in work.columns:
        if "event" in work.columns:
            work["feature_type"] = work["event"]
        elif "event_description" in work.columns:
            work["feature_type"] = work["event_description"]

    return work


def maybe_filter_anomalies(df: pd.DataFrame, only_anomalies: bool) -> pd.DataFrame:
    if not only_anomalies:
        return df
    if "is_anomaly" not in df.columns:
        return df
    flag = df["is_anomaly"].apply(parse_bool)
    return df[flag == True].copy()


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ILI Matching & Growth API"}


@app.post("/match")
async def match(
    source_file: UploadFile = File(..., description="Newer inspection CSV"),
    target_file: UploadFile = File(..., description="Older inspection CSV"),
    distance_tolerance_ft: float = Query(10.0),
    clock_tolerance_hours: float = Query(1.5),
    only_anomalies: bool = Query(True),
):
    try:
        source_df = await read_csv_upload(source_file)
        target_df = await read_csv_upload(target_file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSVs: {e}")

    source_df = normalize_input_df(source_df)
    target_df = normalize_input_df(target_df)
    source_df = maybe_filter_anomalies(source_df, only_anomalies)
    target_df = maybe_filter_anomalies(target_df, only_anomalies)

    match_df = match_anomalies_fast(
        source_df,
        target_df,
        distance_tolerance=distance_tolerance_ft,
        clock_tolerance=clock_tolerance_hours,
    )
    summary = get_match_summary(match_df)

    return {
        "summary": summary,
        "matches": jsonable_encoder(match_df.to_dict(orient="records")),
    }


@app.post("/growth")
async def growth(
    source_file: UploadFile = File(..., description="Newer inspection CSV"),
    target_file: UploadFile = File(..., description="Older inspection CSV"),
    source_year: int = Query(...),
    target_year: int = Query(...),
    years_ahead: Optional[int] = Query(5),
    distance_tolerance_ft: float = Query(10.0),
    clock_tolerance_hours: float = Query(1.5),
    only_anomalies: bool = Query(True),
):
    if source_year <= target_year:
        raise HTTPException(
            status_code=400, detail="source_year must be greater than target_year"
        )

    try:
        source_df = await read_csv_upload(source_file)
        target_df = await read_csv_upload(target_file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSVs: {e}")

    source_df = normalize_input_df(source_df)
    target_df = normalize_input_df(target_df)
    source_df = maybe_filter_anomalies(source_df, only_anomalies)
    target_df = maybe_filter_anomalies(target_df, only_anomalies)

    match_df = match_anomalies_fast(
        source_df,
        target_df,
        distance_tolerance=distance_tolerance_ft,
        clock_tolerance=clock_tolerance_hours,
    )

    growth_df = calculate_growth_metrics(
        source_df,
        target_df,
        match_df,
        source_year,
        target_year,
    )
    summary = get_growth_summary(growth_df)

    if years_ahead is not None:
        growth_df = add_predictions(growth_df, years_ahead=years_ahead)

    return {
        "summary": summary,
        "growth": jsonable_encoder(growth_df.to_dict(orient="records")),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
