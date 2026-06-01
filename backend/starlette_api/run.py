import os
import sys
from pathlib import Path

import uvicorn

# Переходим в директорию starlette_api, чтобы uvicorn нашёл app.main
STARLETTE_DIR = Path(__file__).resolve().parent
os.chdir(STARLETTE_DIR)

if __name__ == '__main__':
    uvicorn.run('app.main:app', host='0.0.0.0', port=8001, reload=True)
