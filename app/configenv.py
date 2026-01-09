import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "dev"
    STAGING = "stg"
    PRODUCTION = "prd"


class Settings(BaseSettings):
    # 环境配置
    environment: Environment = Environment.DEVELOPMENT

    # 数据库配置
    database_url: str
    database_host: str
    database_port: int
    database_name: str
    database_user: str
    database_password: str

    # API配置
    zhipu_api_key: str

    # 会话配置
    max_history_length: int = 10

    # 使用 SettingsConfigDict 来定义配置
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "config", f".env.{os.getenv('ENVIRONMENT', 'dev')}"),
        env_file_encoding="utf-8"
    )


# 创建settings实例
settings = Settings()
print('out')