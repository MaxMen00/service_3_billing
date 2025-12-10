# domain/services/rental_service.py
from datetime import datetime
from uuid import uuid4


from domain.value_objects.base import (
    UserId,
    VMId,
    LimitValue,
    CostPerHour,
    OperationReason,
    RentalId,
    ReservationId,
)
from domain.aggregates.rental import RentalAggregate
from service_layer.uow import AsyncAbstractBillingUoW
from domain.services.user_limits_service import UserLimitsDomainService
from domain.exceptions.base import DomainException
from domain.events.rental import (
    RentalCreationFailed,
    RentalCloseFailed,
    RentalCloseForVmIdFailed,
)


class RentalDomainService:
    """Доменный сервис для управления арендой виртуальных машин"""

    def __init__(
        self,
        uow: AsyncAbstractBillingUoW,
        # uow_user_limits: AsyncAbstractBillingUoW,
    ):
        self.uow = uow
        # self.user_limits_service = UserLimitsDomainService(uow_user_limits)

    async def start_rental(
        self,
        user_id: UserId,
        vm_id: VMId,
        cost_per_hour: CostPerHour,
        slots: LimitValue,
    ) -> RentalAggregate:
        # Используем фабричный метод
        try:
            rental = RentalAggregate.start_rental(
                user_id=user_id,
                vm_id=vm_id,
                cost_per_hour=cost_per_hour,
                slots=slots,
            )

            async with self.uow:
                await self.uow.rentals.add(rental)
                await self.uow.commit()

            return rental
        except DomainException as exc:
            event = RentalCreationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            # raise
            return  # noqa TODO

        except Exception as exc:
            event = RentalCreationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

    async def complete_rental(self, rental_id: RentalId, end_time: datetime) -> None:
        """Завершение аренды"""
        try:
            async with self.uow:
                rental = await self.uow.rentals.get(rental_id)
                if not rental:
                    raise ValueError("Rental not found")

                rental.complete(end_time)
                await self.uow.rentals.update(rental)

                await self.uow.commit()
        except DomainException as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

        except Exception as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

    async def complete_rental_for_vm_id(self, vm_id: VMId, end_time: datetime) -> None:
        """Завершение аренды"""
        try:
            async with self.uow:
                rental = await self.uow.rentals.get_for_vm_id(vm_id)
                if not rental:
                    raise ValueError("Rental not found")

                rental.complete(end_time)
                await self.uow.rentals.update(rental)

                await self.uow.commit()
        except DomainException as exc:
            event = RentalCloseForVmIdFailed(
                vm_id=vm_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

        except Exception as exc:
            event = RentalCloseForVmIdFailed(
                vm_id=vm_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

    async def cancel_rental(self, rental_id: RentalId, reason: OperationReason) -> None:
        """Отмена аренды"""
        try:
            async with self.uow:
                rental = await self.uow.rentals.get(rental_id)
                if not rental:
                    raise ValueError("Rental not found")

                rental.cancel(reason)
                await self.uow.rentals.update(rental)
                await self.uow.commit()

        except DomainException as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

        except Exception as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

    async def cancel_rental_for_vm_id(
        self, vm_id: VMId, reason: OperationReason
    ) -> None:
        """Отмена аренды"""
        try:
            async with self.uow:
                rental = await self.uow.rentals.get_for_vm_id(vm_id)
                if not rental:
                    raise ValueError("Rental not found")

                rental_id = rental.rental_id

                rental.cancel(reason)
                await self.uow.rentals.update(rental)
                await self.uow.commit()

        except DomainException as exc:
            event = RentalCloseForVmIdFailed(
                vm_id=vm_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

        except Exception as exc:
            event = RentalCloseForVmIdFailed(
                vm_id=vm_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

    async def fail_rental(self, rental_id: RentalId, reason: OperationReason) -> None:
        """Ошибка аренды"""
        try:
            async with self.uow:
                rental = await self.uow.rentals.get(rental_id)
                if not rental:
                    raise ValueError("Rental not found")

                rental.fail(reason)
                await self.uow.rentals.update(rental)
                await self.uow.commit()

        except DomainException as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO

        except Exception as exc:
            event = RentalCloseFailed(
                rental_id=rental_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            return  # noqa TODO
