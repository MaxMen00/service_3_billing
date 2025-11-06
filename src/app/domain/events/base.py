from dataclasses import dataclass, field

from datetime import datetime

from utils.time import get_current_utc_time


@dataclass(frozen=True)
class DomainEvent:
    timestamp: datetime = field(default_factory=get_current_utc_time)
