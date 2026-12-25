from datetime import datetime
import uuid


class AuditManager:

    @staticmethod
    def create(
        processing_time_ms
    ):

        return {

            "event_id":
                str(uuid.uuid4()),

            "timestamp":
                datetime.utcnow().isoformat(),

            "engine_version":
                "3.0",

            "processing_time_ms":
                processing_time_ms
        }