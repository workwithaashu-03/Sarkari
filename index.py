# index.py
# Main startup entrypoint for Gujarat State Government Exam Practice Agent.

from __future__ import annotations

import sys
import os
import uvicorn
from dotenv import load_dotenv
from fastapi import Request, Response

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment configuration
load_dotenv(override=True)

# Import the FastAPI app from Route.py
from Route import app
from constants import PORT, HOST, DEBUG_MODE

# Set maximum request payload size to 50MB
@app.middleware("http")
async def limit_content_length(request: Request, call_next):
    max_length = 50 * 1024 * 1024  # 50 MB
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > max_length:
        return Response(content="Payload Too Large", status_code=413)
    return await call_next(request)

# Remove Server identification header from responses
@app.middleware("http")
async def remove_server_header(request: Request, call_next):
    response: Response = await call_next(request)
    if "server" in response.headers:
        del response.headers["server"]
    return response

if __name__ == "__main__":
    try:
        bind_host = os.environ.get("HOST", HOST)
        bind_port = int(os.environ.get("PORT", PORT))
        reload_flag = os.environ.get("DEBUG_MODE", str(DEBUG_MODE)).lower() == "true"

        print(f"🚀 SarkariAI Server starting on http://{bind_host}:{bind_port} (Reload: {reload_flag})")
        uvicorn.run(
            app="index:app",
            host=bind_host,
            port=bind_port,
            reload=reload_flag
        )
    except Exception as err:
        print(f"❌ Error starting server: {err}")
        sys.exit(1)
