class ToolError(Exception):
    def __init__(self, code, message, retryable=False, stage=""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.stage = stage
