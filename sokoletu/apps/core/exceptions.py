"""
Core exceptions used across SokoLetu
"""


class SokoLetuException(Exception):
    """Base exception for SokoLetu"""
    pass


class InsufficientStockError(SokoLetuException):
    """Raised when product stock is insufficient"""
    pass


class InvalidOrderStatusError(SokoLetuException):
    """Raised when order status transition is invalid"""
    pass


class PricingError(SokoLetuException):
    """Raised when pricing calculation fails"""
    pass


class UnauthorizedOperationError(SokoLetuException):
    """Raised when user is not authorized for operation"""
    pass
