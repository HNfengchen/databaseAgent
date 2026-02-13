"""
配置管理模块
管理数据库连接、LLM配置、日志配置等
"""

import os
from pathlib import Path
from typing import Dict, Any
from pydantic import BaseModel


class DatabaseConfig(BaseModel):
    """数据库配置"""
    host: str = "localhost"
    port: int = 3306
    user: str = "agent_readonly"
    password: str = "AgentRead0nly!@#$"
    database: str = "enterprise_data"
    
    # PostgreSQL元数据库配置
    metadata_host: str = "localhost"
    metadata_port: int = 5432
    metadata_user: str = "agent_readonly"
    metadata_password: str = "PostgresRead0nly!@#$"
    metadata_database: str = "database_metadata"


class LLMConfig(BaseModel):
    """LLM配置"""
    provider: str = "ollama"
    model: str = "qwen2.5:7b-instruct"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.1
    max_tokens: int = 2000


class LogConfig(BaseModel):
    """日志配置"""
    log_dir: str = "/home/fengchen/projects/agent/logs"
    log_level: str = "INFO"
    log_format: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    rotation: str = "10 MB"
    retention: str = "7 days"


class Settings:
    """全局配置"""
    
    def __init__(self):
        self.base_dir = Path("/home/fengchen/projects/agent")
        self.database = DatabaseConfig()
        self.llm = LLMConfig()
        self.log = LogConfig()
        
        # 创建必要目录
        self._create_directories()
    
    def _create_directories(self):
        """创建必要的目录"""
        dirs = [
            self.base_dir / "logs",
            self.base_dir / "data",
            self.base_dir / "cache"
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
    
    def get_mysql_connection_string(self) -> str:
        """获取MySQL连接字符串"""
        return (
            f"mysql+mysqlconnector://{self.database.user}:{self.database.password}"
            f"@{self.database.host}:{self.database.port}/{self.database.database}"
        )
    
    def get_postgres_connection_string(self) -> str:
        """获取PostgreSQL连接字符串"""
        return (
            f"postgresql://{self.database.metadata_user}:{self.database.metadata_password}"
            f"@{self.database.metadata_host}:{self.database.metadata_port}/{self.database.metadata_database}"
        )


# 全局配置实例
settings = Settings()
