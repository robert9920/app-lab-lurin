class AppError(Exception):
    def __init__(self, status, message, headers=None):
        self.status = status
        self.message = message
        self.headers = headers
        super().__init__(message)
