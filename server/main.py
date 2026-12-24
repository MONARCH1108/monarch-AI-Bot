from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field
from utils.logger import get_logger
from LLM.groq_connection import get_available_models

from auth.signup import signup
from auth.login import login

from chat.chat_service import chat_service
from chat_Management.chat_history import chat_history
from chat_Management.get_all_chats import get_all_chats

from APIAuth.basic_auth import verify_basic_auth
from APIAuth.generate_jwt import generate_jwt
from APIAuth.verify_jwt import verify_jwt
from APIAuth.token_database import store_active_token

logger = get_logger(__name__)

app = FastAPI()

@app.on_event("startup")
def application_startup():
    logger.info("Monarch AI Bot application started")
# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication schemes
basic_security = HTTPBasic()
bearer_security = HTTPBearer()

# Request Models
class SignupRequest(BaseModel):
    username: str
class LoginRequest(BaseModel):
    username: str
    user_uuid: str
class ChatRequest(BaseModel):
    user_uuid: str
    model: str
    message: str
    chat_id: str | None = None
    integrations: list[str] = Field(default_factory=list)
class ChatHistoryRequest(BaseModel):
    user_uuid: str
    chat_id: str
class AllChatsRequest(BaseModel):
    user_uuid: str

# Health Check API
@app.get("/health")
def health_check():
    logger.info("Health check requested")
    return {
        "success": True,
        "status": "healthy",
        "message": "Monarch AI Bot server is running."
    }

# Basic Auth Dependency
def require_basic_auth(
    credentials: HTTPBasicCredentials = Depends(basic_security)
):
    logger.debug("Basic authentication attempt")
    response = verify_basic_auth(
        username=credentials.username,
        password=credentials.password
    )
    if not response["success"]:
        logger.warning("Basic authentication failed")
        raise HTTPException(
            status_code=401,
            detail=response["error"],
            headers={"WWW-Authenticate": "Basic"}
        )
    logger.debug("Basic authentication successful")
    return True

# JWT Verification Dependency
def require_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_security)
):
    response = verify_jwt(credentials.credentials)
    if not response["success"]:
        logger.warning("JWT verification failed")
        raise HTTPException(
            status_code=401,
            detail=response["error"],
            headers={"WWW-Authenticate": "Bearer"}
        )
    logger.debug("JWT verification successful")
    return response["payload"]

# Token Generation API
@app.post("/token")
def create_access_token(
    authenticated: bool = Depends(require_basic_auth)
):
    logger.info("Token generation requested")
    response = generate_jwt()
    if not response["success"]:
        logger.error("JWT generation failed")
        raise HTTPException(
            status_code=500,
            detail=response["error"]
        )
    db_response = store_active_token(response["jti"])
    if not db_response["success"]:
        logger.error("Active token storage failed")
        raise HTTPException(
            status_code=500,
            detail=db_response["error"]
        )
    logger.info("Access token generated and stored successfully")
    return response

# Available Models API
@app.get("/models", dependencies=[Depends(require_jwt)])
def available_models():
    logger.info("Available models requested")
    response = get_available_models()
    if not response["success"]:
        logger.error("Failed to retrieve available models")
        raise HTTPException(
            status_code=500,
            detail=response["error"]
        )
    logger.info("Available models retrieved successfully")
    return response

# Signup API
@app.post("/signup", dependencies=[Depends(require_jwt)])
def user_signup(request: SignupRequest):
    logger.info("Signup requested")
    response = signup(request.username)
    if not response["success"]:
        logger.warning("Signup failed")
        raise HTTPException(
            status_code=400,
            detail=response["error"]
        )
    logger.info("Signup completed successfully")
    return response

# Login API
@app.post("/login", dependencies=[Depends(require_jwt)])
def user_login(request: LoginRequest):
    logger.info("Login requested")
    response = login(
        username=request.username,
        user_uuid=request.user_uuid
    )
    if not response["success"]:
        logger.warning("Login failed")
        raise HTTPException(
            status_code=401,
            detail=response["error"]
        )
    logger.info("Login completed successfully")
    return response

# Chat API
@app.post("/chat", dependencies=[Depends(require_jwt)])
def user_chat(request: ChatRequest):
    logger.info(
        "Chat request received | user_uuid=%s | chat_id=%s | model=%s | integrations=%s",
        request.user_uuid,
        request.chat_id,
        request.model,
        request.integrations
    )
    response = chat_service(
        user_uuid=request.user_uuid,
        model=request.model,
        message=request.message,
        chat_id=request.chat_id,
        integrations=request.integrations
    )
    if not response["success"]:
        logger.error(
            "Chat request failed | user_uuid=%s | chat_id=%s",
            request.user_uuid,
            request.chat_id
        )
        raise HTTPException(
            status_code=400,
            detail=response["error"]
        )
    logger.info(
        "Chat request completed | user_uuid=%s | chat_id=%s",
        request.user_uuid,
        request.chat_id
    )
    return response

# Chat History API
@app.post("/chat/history", dependencies=[Depends(require_jwt)])
def user_chat_history(request: ChatHistoryRequest):
    logger.info(
        "Chat history requested | user_uuid=%s | chat_id=%s",
        request.user_uuid,
        request.chat_id
    )
    response = chat_history(
        user_uuid=request.user_uuid,
        chat_id=request.chat_id
    )
    if not response["success"]:
        logger.error("Chat history retrieval failed")
        raise HTTPException(
            status_code=400,
            detail=response["error"]
        )
    logger.info("Chat history retrieved successfully")
    return response

# All Chats API
@app.post("/chats", dependencies=[Depends(require_jwt)])
def user_all_chats(request: AllChatsRequest):
    logger.info(
        "All chats requested | user_uuid=%s",
        request.user_uuid
    )
    response = get_all_chats(
        user_uuid=request.user_uuid
    )
    if not response["success"]:
        logger.error("All chats retrieval failed")
        raise HTTPException(
            status_code=400,
            detail=response["error"]
        )
    logger.info("All chats retrieved successfully")
    return response
