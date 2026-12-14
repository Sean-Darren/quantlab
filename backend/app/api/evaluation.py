"""Local evaluation runs. Each run publishes its snapshot, models and ledgers atomically."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import os
from pathlib import Path
from threading import BoundedSemaphore
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.data.data_matrix import normalize_ticker

router = APIRouter()
worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="evaluation")
capacity = BoundedSemaphore(1)
FILES = {"result.json", "policy_ledger.csv", "benchmark_ledger.csv", "bars.csv", "daily_records.csv"}


class ExecutionCosts(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    buy_fee_bps: float = Field(default=38.7, ge=0, lt=10000)
    sell_fee_bps: float = Field(default=38.7, ge=0, lt=10000)
    spread_bps: float = Field(default=10, ge=0, lt=10000)
    slippage_bps: float = Field(default=5, ge=0, lt=5000)
    fixed_fee: float = Field(default=0, ge=0)


class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9.^=\-]+$")
    start_date: date
    end_date: date
    minimum_return: float = Field(default=0, ge=0)
    minimum_advantage: float = Field(default=0.20, ge=0)
    costs: ExecutionCosts = Field(default_factory=ExecutionCosts)

    @model_validator(mode="after")
    def check_range(self):
        if self.start_date > self.end_date or self.end_date >= date.today():
            raise ValueError("Choose completed historical dates in chronological order")
        return self


def runs_dir():
    return Path(os.getenv("QUANTLAB_EVALUATIONS_DIR", Path(__file__).resolve().parents[2] / "evaluation_runs"))


def run_evaluation(config, progress):
    # Lazy import keeps existing strategy sessions available in either feature worktree.
    from app.ai.policy_evaluation import evaluate
    parent = runs_dir()
    parent.mkdir(parents=True, exist_ok=True)
    run_id = uuid4().hex
    with TemporaryDirectory(dir=parent) as tmp:
        directory = Path(tmp) / "artifacts"
        directory.mkdir()
        (directory / "config.json").write_text(json.dumps(config, indent=2))
        result = evaluate(config, directory, progress)
        result["run_id"] = run_id
        (directory / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False))
        directory.rename(parent / run_id)
    return result


@router.get("/api/evaluations/{run_id}/{filename}")
def evaluation_file(run_id: str, filename: str):
    if len(run_id) != 32 or any(c not in "0123456789abcdef" for c in run_id) or filename not in FILES:
        raise HTTPException(404)
    path = runs_dir() / run_id / filename
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, filename=filename)


@router.websocket("/ws/evaluate")
async def evaluation_socket(ws: WebSocket):
    await ws.accept()
    try:
        request = EvaluationRequest.model_validate(await ws.receive_json())
        config = request.model_dump(mode="json")
        config["ticker"] = normalize_ticker(config["ticker"])
        if not capacity.acquire(blocking=False):
            await ws.send_json({"error": "Another evaluation is running. Try again when it finishes."})
            return
        loop = asyncio.get_running_loop()
        messages = asyncio.Queue()

        def work():
            try:
                return run_evaluation(config, lambda message: loop.call_soon_threadsafe(messages.put_nowait, message))
            finally:
                capacity.release()

        task = loop.run_in_executor(worker, work)
        while not task.done():
            try:
                message = await asyncio.wait_for(messages.get(), timeout=0.5)
                await ws.send_json({"progress": message})
            except asyncio.TimeoutError:
                pass
        await ws.send_json({"result": await task})
    except WebSocketDisconnect:
        return
    except (ValueError, ValidationError, RuntimeError, ImportError, OSError) as exc:
        await ws.send_json({"error": str(exc)})
    finally:
        if ws.application_state.name == "CONNECTED":
            await ws.close()

