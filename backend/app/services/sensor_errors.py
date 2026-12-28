"""Public Sensors write failures, independent from SQL diagnostic text."""
class SensorWriteError(ValueError):
    def __init__(self, code: str, message: str, *, status: int = 409, field: str | None = None):
        super().__init__(message)
        self.code, self.message, self.status, self.field = code, message, status, field

    def detail(self) -> dict:
        return {"code": self.code, "message": self.message, **({"field": self.field} if self.field else {})}


def code_conflict():
    return SensorWriteError("SENSOR_CODE_CONFLICT", "Ce code de capteur est déjà utilisé. Choisissez un autre code.", field="code")


def equipment_unavailable():
    return SensorWriteError("SENSOR_EQUIPMENT_UNAVAILABLE", "L’équipement demandé est indisponible. Vérifiez le rattachement.", field="equipment_id")


def concurrent_write():
    return SensorWriteError("SENSOR_CONCURRENT_WRITE", "Un conflit de modification est survenu. Actualisez la fiche avant de réessayer.")


def unconfirmed_write():
    return SensorWriteError("SENSOR_WRITE_UNCONFIRMED", "L’enregistrement n’a pas pu être confirmé. Vérifiez la fiche ou la liste avant toute nouvelle soumission.", status=503)


def integrity_failure(error, operation):
    original = error.orig
    state = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
    diag = getattr(original, "diag", None)
    table, constraint = getattr(diag, "table_name", None), getattr(diag, "constraint_name", None)
    # PostgreSQL diagnostics identify the actual constraint, not arbitrary text.
    if state == "23505" and table == "sensors" and constraint == "ix_sensors_code":
        return code_conflict()
    if state == "23503" and table == "sensors" and operation in ("create", "update"):
        return equipment_unavailable()
    # Only the existing isolated SQLite harness uses these exact diagnostics.
    if getattr(original, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_UNIQUE" and str(original) == "UNIQUE constraint failed: sensors.code":
        return code_conflict()
    if getattr(original, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_FOREIGNKEY" and operation in ("create", "update"):
        return equipment_unavailable()
    return SensorWriteError("SENSOR_CONSTRAINT_CONFLICT", "Les données du capteur ne respectent pas une contrainte. Vérifiez la saisie et le rattachement.")
