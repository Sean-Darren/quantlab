import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.ai.lstm_model import predict_return
from app.ai.sentiment import analyze_sentiment
from app.data.data_matrix import build_market_data_matrix, get_single_market_step, normalize_ticker

app = FastAPI(title="QuantLab Simulation")


origins = [
    "http://localhost",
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

@app.websocket("/ws/simulate")
async def websocket_simulatiion(webSocket: WebSocket):
    await webSocket.accept()

    try:
        params = await webSocket.receive_json()
        ticker = params.get("ticker")
        if not ticker:
            await webSocket.send_json({"error": "Missing required field: ticker"})
            await webSocket.close()
            return
        
        startDate = params.get("startDate")
        if not startDate:
            await webSocket.send_json({"error": "Missing required field: startDate"})
            await webSocket.close()
            return

        endDate = params.get("endDate")
        if not endDate:
            await webSocket.send_json({"error": "Missing required field: startDate"})
            await webSocket.close()
            return

        speed = float(params.get("speed", 0.3))

        df = build_market_data_matrix(ticker, startDate, endDate)
        totSteps = len(df)

        for i in range(totSteps):
            payload = get_single_market_step(df, i)
            payload["progressPCT"] = round(((i+1) / totSteps), 1)

            await webSocket.send_json(payload)
            await asyncio.sleep(speed)

        await webSocket.send_json({"status": "COMPLETED"})

    except WebSocketDisconnect:
        print("Client Disconnect")
    except Exception:
        await webSocket.send_json({"error": str(Exception)})

    finally:
        await webSocket.close()

