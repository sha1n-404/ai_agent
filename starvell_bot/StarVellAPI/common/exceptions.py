class StarVellAPIException(Exception):
    pass

class AccountNotInitiatedError(StarVellAPIException):
    pass

class UnauthorizedError(StarVellAPIException):
    pass

class RequestFailedError(StarVellAPIException):
    pass

class MessageNotDeliveredError(StarVellAPIException):
    pass

class ImageUploadError(StarVellAPIException):
    pass

class FeedbackEditingError(StarVellAPIException):
    pass

class RefundError(StarVellAPIException):
    pass

class WithdrawError(StarVellAPIException):
    pass

class RaiseError(StarVellAPIException):
    pass

class LotParsingError(StarVellAPIException):
    pass

class LotSavingError(StarVellAPIException):
    pass

class ConfigParseError(StarVellAPIException):
    pass
