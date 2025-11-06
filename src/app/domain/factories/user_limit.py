from typing import List

from datetime import datetime, timedelta

from uuid import uuid4

from domain.value_objects.base import (
    # TemporaryLimit
    TemporaryLimitId,
    UserId,
    LimitValue,
    TimeRange,
    AdminId,
    OperationReason,
    # Reservation
)

from domain.entities.user_limit import TemporaryLimit

from domain.aggregates.user_limit import UserLimitsAggregate

from utils.time import get_current_utc_time


class UserLimitsFactory:
    @staticmethod
    def create_new_user(user_id: UserId, base_limit: int = 10) -> UserLimitsAggregate:
        return UserLimitsAggregate(user_id, LimitValue(base_limit))

    @staticmethod
    def create_from_snapshot(
        user_id: UserId,
        base_limit: int,
        current_usage: int,
        total_reserved: int,
        temporary_limits_data: List[dict],
    ) -> UserLimitsAggregate:
        aggregate = UserLimitsAggregate(user_id, LimitValue(base_limit))
        aggregate._current_usage = LimitValue(current_usage)
        aggregate._total_reserved = LimitValue(total_reserved)

        for temp_data in temporary_limits_data:
            temporary_limit = TemporaryLimit(
                TemporaryLimitId(temp_data["id"]),
                UserId(temp_data["user_id"]),
                LimitValue(temp_data["additional_limit"]),
                TimeRange(temp_data["start"], temp_data["end"]),
                AdminId(temp_data["granted_by"]),
                OperationReason(temp_data["reason"]),
            )
            if not temp_data["is_active"]:
                temporary_limit.deactivate()
            aggregate._temporary_limits.append(temporary_limit)

        return aggregate


class TemporaryLimitFactory:
    @staticmethod
    def create(
        user_id: UserId,
        additional_limit: int,
        duration_hours: int,
        granted_by: AdminId,
        reason: str,
    ) -> TemporaryLimit:
        start_time = get_current_utc_time()
        end_time = start_time + timedelta(hours=duration_hours)

        return TemporaryLimit(
            TemporaryLimitId(str(uuid4())),
            user_id,
            LimitValue(additional_limit),
            TimeRange(start_time, end_time),
            granted_by,
            OperationReason(reason),
        )
