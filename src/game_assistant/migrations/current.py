"""Current cloud schema dispatcher; legacy versioned initializers stay strict."""
from .cloud_v5 import migrate_checkin_schema


def initialize_cloud_schema(connection):
    return migrate_checkin_schema(connection)
