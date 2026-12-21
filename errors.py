"""Erreurs métier converties en réponses HTTP par les routes."""

class AppError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message):
        super().__init__(message)
        self.message = message

    def payload(self):
        return {"error": self.code, "message": self.message}

class ValidationError(AppError):
    status = 422
    code = "validation_error"

class NotFound(AppError):
    status = 404
    code = "not_found"

class Conflict(AppError):
    status = 409
    code = "conflict"

class Unauthorized(AppError):
    status = 401
    code = "unauthorized"
