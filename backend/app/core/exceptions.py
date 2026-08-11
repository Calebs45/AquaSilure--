"""Application-level HTTP exceptions and domain-specific error types."""

from typing import Any, Optional

from fastapi import HTTPException, status


class AppError(HTTPException):
    """Base application error with a stable error code."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        code: str = "app_error",
        headers: Optional[dict[str, str]] = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.code = code


class NotFoundError(AppError):
    def __init__(self, detail: str = "Ressource introuvable", code: str = "not_found") -> None:
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail, code=code)


class ConflictError(AppError):
    def __init__(self, detail: str = "Conflit de données", code: str = "conflict") -> None:
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail, code=code)


class ForbiddenError(AppError):
    def __init__(self, detail: str = "Accès refusé", code: str = "forbidden") -> None:
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail, code=code)


class UnauthorizedError(AppError):
    def __init__(
        self,
        detail: str = "Authentification requise",
        code: str = "unauthorized",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            code=code,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ValidationAppError(AppError):
    def __init__(self, detail: str = "Données invalides", code: str = "validation_error") -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            code=code,
        )


class BadRequestError(AppError):
    def __init__(self, detail: str = "Requête invalide", code: str = "bad_request") -> None:
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail, code=code)


# ---------------------------------------------------------------------------
# Membership / RBAC domain errors
# ---------------------------------------------------------------------------


class SelfDeactivationError(BadRequestError):
    def __init__(
        self,
        detail: str = "Vous ne pouvez pas désactiver votre propre compte.",
    ) -> None:
        super().__init__(detail=detail, code="self_deactivation")


class SelfActivationError(BadRequestError):
    def __init__(
        self,
        detail: str = "Vous ne pouvez pas réactiver votre propre adhésion.",
    ) -> None:
        super().__init__(detail=detail, code="self_activation")


class LastOwnerError(ConflictError):
    def __init__(
        self,
        detail: str = (
            "Impossible : l'exploitation doit conserver au moins un propriétaire actif."
        ),
    ) -> None:
        super().__init__(detail=detail, code="last_owner")


class UnauthorizedMemberError(ForbiddenError):
    def __init__(
        self,
        detail: str = "Vous n'êtes pas autorisé à gérer les membres de cette exploitation.",
    ) -> None:
        super().__init__(detail=detail, code="unauthorized_member")


class CrossExploitationAccessError(ForbiddenError):
    def __init__(
        self,
        detail: str = "Accès refusé : ressource hors du périmètre de votre exploitation.",
    ) -> None:
        super().__init__(detail=detail, code="cross_exploitation")


class InactiveMemberError(ForbiddenError):
    def __init__(
        self,
        detail: str = "Votre adhésion à cette exploitation est désactivée.",
    ) -> None:
        super().__init__(detail=detail, code="inactive_member")


class InactiveOwnerError(ForbiddenError):
    def __init__(
        self,
        detail: str = "Le propriétaire cible est inactif dans cette exploitation.",
    ) -> None:
        super().__init__(detail=detail, code="inactive_owner")


def error_body(exc: AppError) -> dict[str, Any]:
    return {"code": exc.code, "detail": exc.detail}
