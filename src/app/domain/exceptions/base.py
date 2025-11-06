class DomainException(Exception):
    """Базовое исключение домена"""

    @property
    def message(self) -> str:
        return "An error occurred in the domain layer."


class OptimisticLockError(DomainException):
    """Ошибка оптимистичной блокировки"""

    pass
