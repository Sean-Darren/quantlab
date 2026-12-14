import asyncio
from typing import Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from app.api.evaluation import router as evaluation_router
from app.ai.lstm_model import predict_return
from app.ai.sentiment import analyze_sentiment
from app.data.data_matrix import build_market_data_matrix, get_single_market_step, normalize_ticker
from app.simulation.engine import (PortfolioSimulator, complete_session_sync, create_session_sync, decide_action_for_strategy, log_trade_sync, normalize_strategy, list_session_sync, list_trades_for_session_sync)
from app.core.supabase_client import getSupabase

app = FastAPI(title="QuantLab Simulation")
app.include_router(evaluation_router)


origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "online", "message": "QuantLab API Engine Ready to Use"}

def _param(params: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in params and params[key] is not None:
            return params[key]

    return default

@app.get("/api/sessions")
async def list_sessions(limit: int = Query(20, ge=1, le=100)):
    client = getSupabase()

    if client is None:
        raise HTTPException(status_code=503, detail="supabase is not configured")

    rows = await asyncio.to_thread(list_session_sync, limit)
    return {"sessions": rows}

@app.get("/api/sessions/{session_id}/trades")
async def list_session_trades(session_id: str):
    client = getSupabase()
    
    if client is None:
        raise HTTPException(status_code=503, detail="supabase is not configured")

    rows = await asyncio.to_thread(list_trades_for_session_sync, session_id)
    return {"session_id": session_id, "trades": rows}
    

@app.websocket("/ws/simulate")
async def websocket_simulatiion(webSocket: WebSocket):
    await webSocket.accept()
    session_id: str | None = None
    simulator = PortfolioSimulator(initial_cash=100_000.0)

    try:
        params = await webSocket.receive_json()
        ticker_raw = _param(params, "ticker")
        start_date = _param(params, "start_date", "startDate")
        end_date = _param(params, "end_date", "endDate")
        strategy = normalize_strategy(str(_param(params, "strategy", default="RL_HYBRID")))
        speed = float(_param(params, "speed", default=0.2))
        sentiment_every = int(_param(params, "sentiment_every", default=5))

        if not ticker_raw:
            await webSocket.send_json({"error": "Missing required field: ticker"})
            await webSocket.close()
            return
        
        if not start_date or not end_date:
            await webSocket.send_json({"error": "Missing required fields: start_date/end_date"})
            await webSocket.close()
            return

        
        ticker = normalize_ticker(str(ticker_raw))
        df = build_market_data_matrix(ticker, str(start_date), str(end_date))
        total_steps = len(df)

        session_id = await asyncio.to_thread(
            create_session_sync,
            ticker,
            str(start_date),
            str(end_date),
            speed,
            strategy,
            simulator.cash,
        )
        last_sentiment = 0.0
        needs_sentiment = strategy in ("RL_HYBRID", "SENTIMENT_ONLY")

        for i in range(total_steps):
            step = get_single_market_step(df, i)
            close = step["close"]
            indicators = step["indicators"]

            predicted = predict_return(df, i)

            if i == 0:
                daily_return = 0.0
            else:
                prev_close = float(df.iloc[i - 1]["Close"])
                daily_return = ((close - prev_close) / prev_close) * 100.0 if prev_close else 0.0

            if needs_sentiment and i % max(sentiment_every, 1) == 0:
                sentiment_result = await asyncio.to_thread(analyze_sentiment, ticker, None, daily_return)

                last_sentiment = float(sentiment_result["sentiment_score"])

            action_id= decide_action_for_strategy(
                strategy,
                simulator,
                step_index = i, 
                close = close,
                rsi = indicators["rsi"],
                sma_10 = indicators["sma_10"],
                sma_30 = indicators["sma_30"],
                predicted_return_pct = predicted,
                sentiment_score = last_sentiment,
            )

            execution = simulator.apply_action(action_id, close)

            payload: dict[str, Any] = {
                **step,
                "ai_signals": {
                    "predicted_return_pct": predicted,
                    "sentiment_score": last_sentiment,
                },
                "execution": {
                    "action": execution["action"],
                    "shares": execution["shares"],
                    "price": execution["price"],
                    "cash": execution["cash"],
                    "portfolio_value": execution["portfolio_value"],
                }
            }

            await webSocket.send_json(payload)

            if execution["action"] in ("BUY", "SELL"):
                asyncio.create_task(
                    asyncio.to_thread(
                        log_trade_sync,
                        session_id,
                        step["step_index"],
                        step["timestamp"],
                        execution,
                    )
                )
            await asyncio.sleep(speed)

        await asyncio.to_thread(
            complete_session_sync,
            session_id,
            simulator.portfolio_value(float(df.iloc[-1]["Close"])),
        )

        await webSocket.send_json({"status": "COMPLETED", "session_id": session_id})

    except WebSocketDisconnect:
        print("Client Disconnect")
    except Exception as e:
        try:
            await webSocket.send_json({"error": str(e)})
        except Exception:
            pass
        
    finally:
        try:
            await webSocket.close()
        except Exception:
            pass


