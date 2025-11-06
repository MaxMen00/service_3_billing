from datetime import datetime
from uuid import uuid4

from domain.value_objects.base import RentalId, UserId, VMId, CostPerHour

from domain.aggregates.rental import RentalAggregate

from utils.time import get_current_utc_time


class RentalFactory:
    @staticmethod
    def create_rental(
        user_id: UserId, vm_id: VMId, cost_per_hour: CostPerHour
    ) -> RentalAggregate:
        return RentalAggregate(
            RentalId(str(uuid4())), user_id, vm_id, CostPerHour, get_current_utc_time()
        )
