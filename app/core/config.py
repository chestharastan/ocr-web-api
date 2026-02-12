from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Any

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "FastAPI Big"
    ENV: str = "dev"
    DATABASE_URL: str = "sqlite:///./app.db"
    JWT_SECRET: str = "change_me"
    JWT_ALG: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    FRONTEND_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173"]

    # OCR Paths
    OCR_PYTHON_PATH: str = "/home/hellodev/miniconda3/envs/ocr/bin/python"
    OCR_PREDICT_SCRIPT: str = "/home/hellodev/Desktop/ocr/img-to-doc/mechanism/PaddleOCR/tools/infer/predict_system.py"
    OCR_DET_MODEL_DIR: str = "/home/hellodev/Desktop/ocr/img-to-doc/web/backend/app/artifacts/models/ch_PP-OCRv4_det_infer"
    OCR_REC_MODEL_DIR: str = "/home/hellodev/Desktop/ocr/img-to-doc/web/backend/app/artifacts/models/PP-OCRv1_reg_infer"
    OCR_DICT_PATH: str = "/home/hellodev/Desktop/ocr/img-to-doc/web/backend/app/artifacts/models/dict/khmer_dict.txt"
    OCR_VIS_FONT_PATH: str = "/usr/share/fonts/truetype/noto/NotoSansKhmer-Regular.ttf"
    OCR_USE_GPU: bool = True

    @field_validator("FRONTEND_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

settings = Settings()
