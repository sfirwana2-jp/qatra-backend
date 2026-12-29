from contextlib import asynccontextmanager
import os
from typing import Annotated, Literal
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from . import auth, crud
from .database import init_db
from .schemas import Token, WaterPoint, WaterPointCreate, WaterPointList, WaterPointStats, WaterPointUpdate

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    admin_user = os.environ.get("QATRA_ADMIN_USER", "admin")
    admin_pass = os.environ.get("QATRA_ADMIN_PASS", "admin123")
    if not crud.get_user_by_username(admin_user):
        crud.create_user(admin_user, auth.hash_password(admin_pass), role="admin")
    yield

app = FastAPI(
    title='شبكة الأمل - قطرة API',
    description='REST API لإدارة نقاط توزيع المياه ومواردها.',
    version='1.0.0',
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*']
)

@app.get('/api/health', tags=['النظام'])
def health():
    return {'status': 'ok', 'service': 'qatra-api'}

@app.post('/api/auth/login', response_model=Token, tags=['المصادقة'])
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = crud.get_user_by_username(form_data.username)
    if not user or not auth.verify_password(form_data.password, user['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='اسم المستخدم أو كلمة المرور غير صحيحة'
        )
    token = auth.create_access_token({'sub': user['username'], 'role': user['role']})
    return {
        'access_token': token,
        'token_type': 'bearer',
        'username': user['username'],
        'role': user['role']
    }

@app.get('/api/water-points', response_model=WaterPointList, tags=['نقاط المياه'])
def list_water_points(
    area: str | None = None,
    water_type: str | None = None,
    point_status: Annotated[Literal['available', 'soon', 'empty', 'nothing'] | None, Query(alias='status')] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    items, total = crud.list_points(area, water_type, point_status, limit, offset)
    return {'items': items, 'total': total, 'limit': limit, 'offset': offset}

@app.get('/api/water-points/stats', response_model=WaterPointStats, tags=['نقاط المياه'])
def water_point_stats():
    return crud.stats()

@app.get('/api/water-points/{point_id}', response_model=WaterPoint, tags=['نقاط المياه'])
def get_water_point(point_id: int):
    point = crud.get_point(point_id)
    if not point:
        raise HTTPException(status_code=404, detail='نقطة المياه غير موجودة')
    return point

@app.post('/api/water-points', response_model=WaterPoint, status_code=status.HTTP_201_CREATED, tags=['نقاط المياه'])
def create_water_point(point: WaterPointCreate, current_user: dict = Depends(auth.get_current_user)):
    return crud.create_point(point)

@app.put('/api/water-points/{point_id}', response_model=WaterPoint, tags=['نقاط المياه'])
def update_water_point(point_id: int, point: WaterPointUpdate, current_user: dict = Depends(auth.get_current_user)):
    updated = crud.update_point(point_id, point)
    if not updated:
        raise HTTPException(status_code=404, detail='نقطة المياه غير موجودة')
    return updated

@app.delete('/api/water-points/{point_id}', status_code=status.HTTP_204_NO_CONTENT, tags=['نقاط المياه'])
def delete_water_point(point_id: int, current_user: dict = Depends(auth.get_current_user)):
    if current_user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='الحذف متاح للمشرف (Admin) فقط')
    if not crud.delete_point(point_id):
        raise HTTPException(status_code=404, detail='نقطة المياه غير موجودة')