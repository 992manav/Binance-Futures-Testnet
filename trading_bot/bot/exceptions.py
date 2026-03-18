"""Custom exceptions used by the trading bot."""


class TradingBotError(Exception):
    """Base exception for all application-specific failures."""


class ValidationError(TradingBotError):
    """Raised when user input fails validation."""


class ConfigurationError(TradingBotError):
    """Raised when runtime configuration is invalid or incomplete."""


class ApiError(TradingBotError):
    """Raised when Binance API returns an error response."""


class NetworkError(TradingBotError):
    """Raised when network calls fail or time out."""
