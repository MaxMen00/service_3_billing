from domain.exceptions.base import DomainException


class RentalAlreadyCompletedException(DomainException):
    """Аренда уже завершена"""

    pass
