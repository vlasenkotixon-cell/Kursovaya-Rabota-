import os
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from asgiref.sync import sync_to_async
from django.contrib.auth import authenticate
from starlette.requests import Request
from starlette.responses import JSONResponse

JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret')
JWT_ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
JWT_EXPIRE_MINUTES = int(os.getenv('JWT_EXPIRE_MINUTES', '60'))


def create_access_token(*, user_id: int, username: str) -> str:
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        'sub': str(user_id),
        'username': username,
        'exp': expire_at,
        'iat': datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])


@sync_to_async
def auth_user(username: str, password: str):
    return authenticate(username=username, password=password)


async def require_auth(request: Request):
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return JSONResponse({'detail': 'Отсутствует заголовок авторизации Bearer'}, status_code=401)

    token = header.replace('Bearer ', '', 1)
    try:
        payload = decode_token(token)
        request.state.user_id = int(payload['sub'])
        request.state.username = payload.get('username', '')
    except Exception:
        return JSONResponse({'detail': 'Токен недействителен или истек'}, status_code=401)
    return None
