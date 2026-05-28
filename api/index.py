import sys
import os

# Vercel serverless 진입점
# 루트의 app.py와 templates/를 참조
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_db

# Cold start 시 DB 테이블 생성 및 초기 데이터 삽입
init_db()
