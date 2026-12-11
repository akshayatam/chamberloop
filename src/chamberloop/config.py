"""Runtime settings with environment-variable overrides."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    temporal_address: str = "localhost:7233"
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            temporal_address=os.getenv(
                "CHAMBERLOOP_TEMPORAL_ADDRESS", "localhost:7233"
            ),
            log_level=os.getenv("CHAMBERLOOP_LOG_LEVEL", "INFO").upper(),
        )
