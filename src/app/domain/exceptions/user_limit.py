from domain.exceptions.base import DomainException


class InsufficientLimitsException(DomainException):
    """Недостаточно лимитов"""

    pass


class ReservationExpiredException(DomainException):
    """Резервирование истекло"""

    pass


class TemporaryLimitOverlapException(DomainException):
    """Пересечение временных лимитов"""

    pass
