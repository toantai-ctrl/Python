from __future__ import annotations

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings for the stock evaluator."""

    model_config = SettingsConfigDict(
        env_prefix="STOCK_EVALUATOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    provider: str = Field(default="yfinance")
    cache_dir: str = Field(default=".cache")
    request_timeout: float = Field(default=10.0, ge=0.0)
    max_retries: int = Field(default=3, ge=0)
    log_level: str = Field(default="INFO")
    database_driver: str = Field(default="ODBC Driver 18 for SQL Server")
    database_server: str = Field(default="localhost")
    database_name: str = Field(default="StockEvaluatorDB")
    database_trusted_connection: bool = Field(default=True)
    database_username: str | None = None
    database_password: SecretStr | None = None
    database_timeout: int = Field(default=10, ge=1)

    @property
    def cache_path(self) -> Path:
        return Path(self.cache_dir)

    @property
    def database_connection_string(self) -> str:
        parts = [
            f"DRIVER={{{self.database_driver}}}",
            f"SERVER={self.database_server}",
            f"DATABASE={self.database_name}",
            "TrustServerCertificate=yes",
        ]
        if self.database_trusted_connection:
            parts.append("Trusted_Connection=yes")
        else:
            if not self.database_username or self.database_password is None:
                raise ValueError(
                    "SQL authentication requires STOCK_EVALUATOR_DATABASE_USERNAME "
                    "and STOCK_EVALUATOR_DATABASE_PASSWORD."
                )
            parts.extend(
                [
                    f"UID={self.database_username}",
                    f"PWD={self.database_password.get_secret_value()}",
                ]
            )
        return ";".join(parts) + ";"
