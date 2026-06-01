import asyncio
import logging
import os
import sys
from pathlib import Path

from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404
from pydantic import ValidationError as PydanticValidationError
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

CURRENT_DIR = Path(__file__).resolve().parent
DJANGO_APP_PATH = CURRENT_DIR.parent.parent / 'django_app'
if str(DJANGO_APP_PATH) not in sys.path:
    sys.path.insert(0, str(DJANGO_APP_PATH))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django  # noqa: E402

django.setup()

from apps.content.models import Category, Post  # noqa: E402
from .auth import auth_user, create_access_token, require_auth  # noqa: E402
from .schemas import ItemCreate, ItemUpdate, TokenRequest  # noqa: E402

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s %(name)s: %(message)s')
logger = logging.getLogger('starlette_api')


@sync_to_async
def _serialize_post(post: Post) -> dict:
    return {
        'id': post.id,
        'title': post.title,
        'slug': post.slug,
        'content': post.content,
        'status': post.status,
        'category': {'id': post.category.id, 'name': post.category.name, 'slug': post.category.slug},
        'author_id': post.author_id,
        'created_at': post.created_at.isoformat(),
        'updated_at': post.updated_at.isoformat(),
    }


@sync_to_async
def _all_posts() -> list[Post]:
    return list(Post.objects.select_related('category').all())


@sync_to_async
def _get_post(item_id: int) -> Post:
    return get_object_or_404(Post.objects.select_related('category'), id=item_id)


@sync_to_async
def _create_post(payload: dict, user_id: int) -> Post:
    category = get_object_or_404(Category, id=payload['category_id'])
    return Post.objects.create(
        title=payload['title'],
        slug=payload['slug'],
        content=payload['content'],
        category=category,
        author_id=user_id,
        status=payload.get('status', 'draft'),
    )


@sync_to_async
def _update_post(item_id: int, payload: dict) -> Post:
    post = get_object_or_404(Post, id=item_id)
    if payload.get('category_id') is not None:
        post.category = get_object_or_404(Category, id=payload['category_id'])

    for field in ('title', 'slug', 'content', 'status'):
        if payload.get(field) is not None:
            setattr(post, field, payload[field])

    post.full_clean()
    post.save()
    return Post.objects.select_related('category').get(id=post.id)


@sync_to_async
def _delete_post(item_id: int) -> None:
    post = get_object_or_404(Post, id=item_id)
    post.delete()


@sync_to_async
def _category_stats() -> list[dict]:
    return list(Category.objects.annotate(posts_count=Count('posts')).values('id', 'name', 'posts_count'))


@sync_to_async
def _draft_posts_count() -> int:
    return Post.objects.filter(status='draft').count()


async def health(_: Request) -> JSONResponse:
    return JSONResponse({'status': 'ok', 'message': 'Сервис работает'})


async def get_items(_: Request) -> JSONResponse:
    posts = await _all_posts()
    serialized = [await _serialize_post(post) for post in posts]
    return JSONResponse({'items': serialized})


async def get_item(request: Request) -> JSONResponse:
    try:
        post = await _get_post(int(request.path_params['id']))
    except Http404:
        return JSONResponse({'detail': 'Запись не найдена'}, status_code=404)
    return JSONResponse(await _serialize_post(post))


async def create_item(request: Request) -> JSONResponse:
    auth_error = await require_auth(request)
    if auth_error:
        return auth_error

    try:
        payload = ItemCreate.model_validate(await request.json()).model_dump()
        post = await _create_post(payload, request.state.user_id)
        return JSONResponse(await _serialize_post(post), status_code=201)
    except Http404:
        return JSONResponse({'detail': 'Категория не найдена'}, status_code=404)
    except PydanticValidationError as exc:
        return JSONResponse({'detail': exc.errors()}, status_code=422)
    except IntegrityError as exc:
        return JSONResponse({'detail': f'Ошибка целостности данных: {exc}'}, status_code=409)
    except DjangoValidationError as exc:
        return JSONResponse({'detail': exc.message_dict}, status_code=400)


async def update_item(request: Request) -> JSONResponse:
    auth_error = await require_auth(request)
    if auth_error:
        return auth_error

    try:
        payload = ItemUpdate.model_validate(await request.json()).model_dump()
        post = await _update_post(int(request.path_params['id']), payload)
        return JSONResponse(await _serialize_post(post))
    except Http404:
        return JSONResponse({'detail': 'Запись не найдена'}, status_code=404)
    except PydanticValidationError as exc:
        return JSONResponse({'detail': exc.errors()}, status_code=422)
    except IntegrityError as exc:
        return JSONResponse({'detail': f'Ошибка целостности данных: {exc}'}, status_code=409)
    except DjangoValidationError as exc:
        return JSONResponse({'detail': exc.message_dict}, status_code=400)


async def delete_item(request: Request) -> JSONResponse:
    auth_error = await require_auth(request)
    if auth_error:
        return auth_error

    try:
        await _delete_post(int(request.path_params['id']))
    except Http404:
        return JSONResponse({'detail': 'Запись не найдена'}, status_code=404)
    return JSONResponse({'detail': 'Запись удалена'})


async def token(request: Request) -> JSONResponse:
    try:
        creds = TokenRequest.model_validate(await request.json())
        user = await auth_user(creds.username, creds.password)
        if not user:
            return JSONResponse({'detail': 'Неверный логин или пароль'}, status_code=401)
        access_token = create_access_token(user_id=user.id, username=user.username)
        return JSONResponse({'access_token': access_token, 'token_type': 'bearer'})
    except PydanticValidationError as exc:
        return JSONResponse({'detail': exc.errors()}, status_code=422)


async def async_demo(_: Request) -> JSONResponse:
    categories_task = asyncio.create_task(_category_stats())
    drafts_task = asyncio.create_task(_draft_posts_count())
    categories, draft_count = await asyncio.gather(categories_task, drafts_task)
    return JSONResponse({'category_stats': categories, 'draft_posts': draft_count})


async def app_error_handler(request: Request, exc: Exception):
    logger.exception('Необработанная ошибка на %s %s', request.method, request.url.path)
    return JSONResponse({'detail': 'Внутренняя ошибка сервера'}, status_code=500)


async def http_error_handler(_: Request, exc: HTTPException):
    return JSONResponse({'detail': exc.detail}, status_code=exc.status_code)


routes = [
    Route('/health', health, methods=['GET']),
    Route('/auth/token', token, methods=['POST']),
    Route('/items', get_items, methods=['GET']),
    Route('/items/{id:int}', get_item, methods=['GET']),
    Route('/items', create_item, methods=['POST']),
    Route('/items/{id:int}', update_item, methods=['PUT']),
    Route('/items/{id:int}', delete_item, methods=['DELETE']),
    Route('/async-demo', async_demo, methods=['GET']),
]

app = Starlette(
    debug=False,
    routes=routes,
    exception_handlers={
        HTTPException: http_error_handler,
        Exception: app_error_handler,
    },
)
