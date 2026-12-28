class LibraryError(Exception):
    """Общая ошибка библиотеки научных публикаций."""


class ValidationError(LibraryError):
    pass


class DuplicateError(LibraryError):
    pass


class NotFoundError(LibraryError):
    pass


class StorageError(LibraryError):
    pass
