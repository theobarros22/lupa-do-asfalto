class ApiError(Exception):
    """Erro do contrato: status, código da lista fechada e mensagem sem dado interno."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


def token_expired():
    return ApiError(401, "token_expired", "Token expirado.")


def credential_invalid():
    return ApiError(401, "credential_invalid", "Credencial inválida.")


def device_revoked():
    return ApiError(401, "device_revoked", "Dispositivo revogado.")


def not_found():
    return ApiError(404, "not_found", "Não encontrado.")


def invalid_request(message="Requisição inválida."):
    return ApiError(422, "invalid_request", message)


def invalid_image(message="Imagem inválida."):
    return ApiError(422, "invalid_image", message)


def too_large():
    return ApiError(413, "payload_too_large", "Arquivo acima do limite.")
