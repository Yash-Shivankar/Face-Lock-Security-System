"""FaceLock settings. Everything configurable comes from environment variables (.env)."""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me-0123456789abcdef")
if not DEBUG and SECRET_KEY.startswith("dev-only"):
    raise RuntimeError("Set DJANGO_SECRET_KEY when DJANGO_DEBUG=0")
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "apps.accounts",
    "apps.organizations",
    "apps.members",
    "apps.enrollment",
    "apps.verification",
    "apps.passes",
    "apps.attendance",
    "apps.audit",
    "apps.applications",
    "apps.oidc",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": [
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]},
    }
]

# SQLite for quick local dev; set DATABASE_URL-style vars for PostgreSQL.
if os.getenv("POSTGRES_DB"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB"),
        "USER": os.getenv("POSTGRES_USER", "facelock"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATA_UPLOAD_MAX_MEMORY_SIZE = 25 * 1024 * 1024  # frames are base64 JPEGs

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"login": "10/min", "verify": "120/min", "enroll": "60/min", "register": "20/hour"},
    "EXCEPTION_HANDLER": "core.exceptions.api_exception_handler",
}
SIMPLE_JWT = {"ACCESS_TOKEN_LIFETIME": timedelta(minutes=30), "REFRESH_TOKEN_LIFETIME": timedelta(days=1)}

CORS_ALLOWED_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# --- FaceLock specific ---
FACELOCK = {
    "MODELS_DIR": Path(os.getenv("FACELOCK_MODELS_DIR", BASE_DIR / "models_onnx")),
    "DETECTOR_MODEL": "face_detection_yunet_2023mar.onnx",
    "RECOGNIZER_MODEL": "face_recognition_sface_2021dec.onnx",
    # Cosine similarity needed to call two faces the same person in a 1:1 check. OpenCV quotes 0.363 for clean LFW images;
    # on poor webcam photos we measured different people scoring up to ~0.6, so the default is stricter. Calibrate per deployment.
    "DEFAULT_MATCH_THRESHOLD": float(os.getenv("FACELOCK_MATCH_THRESHOLD", "0.5")),
    # Face-only (1:N) search over many people needs a stricter bar: extra threshold + a gap to the runner-up.
    "IDENTIFY_EXTRA_THRESHOLD": 0.15,
    "IDENTIFY_MARGIN": 0.08,
    "MIN_FACE_PX": 80,
    "MIN_DETECTION_SCORE": 0.85,
    "MIN_SHARPNESS": 30.0,
    "BRIGHTNESS_RANGE": (45, 225),
    "CHALLENGE_TTL_SECONDS": 30,
    "MIN_LIVENESS_FRAMES": 4,
    "MAX_LIVENESS_FRAMES": 20,
    "YAW_NEUTRAL_MAX": 0.15,
    "YAW_TURN_MIN": 0.22,
    # Passive spoof heuristic: "off", "log" (record score only) or "enforce" (deny). See core/passive_liveness.py.
    "PASSIVE_LIVENESS": os.getenv("FACELOCK_PASSIVE_LIVENESS", "log"),
    "CARD_TTL_DAYS": int(os.getenv("FACELOCK_CARD_TTL_DAYS", "365")),
    # Key used to encrypt face templates at rest (Fernet). Derived from SECRET_KEY if unset (dev only).
    "TEMPLATE_KEY": os.getenv("FACELOCK_TEMPLATE_KEY", ""),
}

# --- "Sign in with FaceLock" (OpenID Connect provider) ---
FACELOCK_OIDC = {
    # Public base URL of this backend; appears as "iss" in every token.
    "ISSUER": os.getenv("FACELOCK_ISSUER", "http://127.0.0.1:8000"),
    # Where the FaceLock sign-in screen (React) is served; /oidc/authorize forwards the browser there.
    "FRONTEND_URL": os.getenv("FACELOCK_FRONTEND_URL", "http://127.0.0.1:5173"),
    "PRIVATE_KEY_FILE": Path(os.getenv("FACELOCK_OIDC_PRIVATE_KEY_FILE", BASE_DIR / "keys" / "oidc_private.pem")),
    "CODE_TTL": 60,
    "ID_TOKEN_TTL": 300,
    "ACCESS_TOKEN_TTL": 600,
}
