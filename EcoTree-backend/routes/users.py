from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from auth import criar_token, gerar_hash_senha, verificar_senha, verificar_token
from database import (
    executar_select_todos,
    executar_select_um,
    timestamp_para_api,
    transacao,
    tree_status_table,
    users_table,
)
from email_service import (
    EmailConfigurationError,
    EmailDeliveryError,
    send_verification_email,
)
from schemas import (
    ResendVerificationRequest,
    UserCreate,
    UserLogin,
    VerifyEmailRequest,
)
from verification_service import (
    VerificationError,
    create_verification,
    may_resend,
    verify_email,
)

router = APIRouter(prefix="/users", tags=["Usuários"])


def _normalizar_email(email: str) -> str:
    return email.strip().lower()


@router.get("/")
def listar_usuarios(usuario_logado: dict = Depends(verificar_token)):
    usuarios = executar_select_todos(select(
        users_table.c.id,
        users_table.c.nome,
        users_table.c.email,
        users_table.c.created_at,
    ))
    return {
        "mensagem": "Usuários cadastrados",
        "usuarios": [{
            "id": usuario["id"],
            "nome": usuario["nome"],
            "email": usuario["email"],
            "created_at": timestamp_para_api(usuario["created_at"]),
        } for usuario in usuarios],
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(usuario: UserCreate):
    email = _normalizar_email(str(usuario.email))
    email_existente = executar_select_um(
        select(users_table.c.id, users_table.c.email_verified)
        .where(users_table.c.email == email)
    )
    if email_existente:
        if not email_existente["email_verified"]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "ACCOUNT_PENDING_VERIFICATION",
                    "message": "Esta conta já existe e ainda precisa confirmar o e-mail.",
                },
            )
        raise HTTPException(status_code=400, detail="Este email já está cadastrado.")

    try:
        with transacao() as conn:
            result = conn.execute(insert(users_table).values(
                nome=usuario.nome.strip(),
                email=email,
                senha=gerar_hash_senha(usuario.senha),
                email_verified=False,
            ))
            user_id = result.inserted_primary_key[0]
            conn.execute(insert(tree_status_table).values(user_id=user_id))
            _verification_id, verification_code = create_verification(conn, user_id)
    except VerificationError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": exc.code, "message": str(exc)},
        )
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Este email já está cadastrado.")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Erro ao cadastrar usuário.")

    try:
        send_verification_email(email, verification_code)
    except (EmailConfigurationError, EmailDeliveryError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "VERIFICATION_EMAIL_FAILED",
                "message": (
                    f"{exc} A conta foi criada; tente reenviar o código em instantes."
                ),
            },
        )

    return {
        "message": (
            "Cadastro realizado. Enviamos um código de verificação para seu e-mail."
        ),
        "requires_email_verification": True,
        "email": email,
    }


@router.post("/verify-email")
def verificar_email(payload: VerifyEmailRequest):
    email = _normalizar_email(str(payload.email))
    pending_error = None
    with transacao() as conn:
        usuario = conn.execute(
            select(users_table.c.id, users_table.c.email_verified)
            .where(users_table.c.email == email)
        ).mappings().first()
        if usuario is None:
            pending_error = VerificationError(
                "INVALID_CODE", "Código de verificação inválido."
            )
        else:
            try:
                verify_email(conn, dict(usuario), payload.code)
            except VerificationError as exc:
                pending_error = exc

    if pending_error:
        http_status = (
            status.HTTP_429_TOO_MANY_REQUESTS
            if pending_error.code == "TOO_MANY_ATTEMPTS"
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=http_status,
            detail={"code": pending_error.code, "message": str(pending_error)},
        )
    return {"message": "E-mail verificado com sucesso."}


@router.post("/resend-verification")
def reenviar_verificacao(payload: ResendVerificationRequest):
    email = _normalizar_email(str(payload.email))
    generic = {
        "message": (
            "Se existir uma conta pendente para este e-mail, "
            "um novo código será enviado."
        )
    }
    verification_code = None
    with transacao() as conn:
        usuario = conn.execute(
            select(users_table.c.id, users_table.c.email_verified)
            .where(users_table.c.email == email)
        ).mappings().first()
        if (
            usuario is None
            or usuario["email_verified"]
            or not may_resend(conn, usuario["id"])
        ):
            return generic
        _verification_id, verification_code = create_verification(
            conn, usuario["id"]
        )

    try:
        send_verification_email(email, verification_code)
    except (EmailConfigurationError, EmailDeliveryError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "VERIFICATION_EMAIL_FAILED", "message": str(exc)},
        )
    return generic


@router.post("/login")
def login_usuario(dados_login: UserLogin):
    email = _normalizar_email(str(dados_login.email))
    usuario = executar_select_um(
        select(
            users_table.c.id,
            users_table.c.nome,
            users_table.c.email,
            users_table.c.senha,
            users_table.c.created_at,
            users_table.c.email_verified,
        ).where(users_table.c.email == email)
    )
    if usuario is None or not verificar_senha(dados_login.senha, usuario["senha"]):
        raise HTTPException(status_code=401, detail="Email ou senha incorretos.")
    if not usuario["email_verified"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "EMAIL_NOT_VERIFIED",
                "message": "Confirme seu e-mail antes de entrar.",
            },
        )

    access_token = criar_token({"user_id": usuario["id"], "email": usuario["email"]})
    return {
        "mensagem": "Login realizado com sucesso!",
        "usuario": {
            "id": usuario["id"],
            "nome": usuario["nome"],
            "email": usuario["email"],
            "created_at": timestamp_para_api(usuario["created_at"]),
        },
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me")
def meu_perfil(usuario_logado: dict = Depends(verificar_token)):
    return {"mensagem": "Usuário autenticado", "usuario": usuario_logado}
