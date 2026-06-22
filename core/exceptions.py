"""Application exception hierarchy — all domain errors extend AppException."""
from __future__ import annotations
from typing import Any


class AppException(Exception):
    """Base for all application exceptions."""
    status_code: int = 500
    error_code:  str = "INTERNAL_ERROR"

    def __init__(self, message: str, detail: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail  = detail

    def to_dict(self) -> dict:
        return {
            "error":   self.error_code,
            "message": self.message,
            "detail":  self.detail,
        }


class PortfolioError(AppException):
    status_code = 422
    error_code  = "PORTFOLIO_BUILD_ERROR"


class LLMError(AppException):
    status_code = 503
    error_code  = "LLM_UNAVAILABLE"


class ValidationError(AppException):
    status_code = 422
    error_code  = "VALIDATION_ERROR"


class RateLimitError(AppException):
    status_code = 429
    error_code  = "RATE_LIMIT_EXCEEDED"


class AuthenticationError(AppException):
    status_code = 401
    error_code  = "AUTHENTICATION_REQUIRED"


class InstrumentNotFoundError(AppException):
    status_code = 404
    error_code  = "INSTRUMENT_NOT_FOUND"


class ProviderNotConfiguredError(LLMError):
    error_code = "LLM_PROVIDER_NOT_CONFIGURED"
