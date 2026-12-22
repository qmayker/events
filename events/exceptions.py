class EventException(Exception):
    """Base class for exceptions in this module."""


class ConnectionError(EventException):
    """Exception raised for errors in the connection."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class MessageNotHandledError(EventException):
    """Exception raised when a message is not handled by any handler."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class NackMessageError(EventException):
    """Exception raised when an event handler cannot handle a message."""

    def __init__(self, message: str = "Message not acknowledged"):
        self.message = message
        super().__init__(self.message)


class EventValidationError(EventException):
    """Exception raised when an event fails validation."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)
