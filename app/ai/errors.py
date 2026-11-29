class AIError(Exception):
    def __init__(self, message, status=503):
        super().__init__(message)
        self.message = message
        self.status = status
