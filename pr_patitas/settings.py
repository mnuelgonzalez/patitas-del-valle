import os
from pathlib import Path

import dj_database_url
from django.contrib.messages import constants as mensajes

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-ciuadxfop8ufhad)_$%m7&s-1muh!t#bkrk@(lde3)n(x+qe3_",
)

DEBUG = os.environ.get("DEBUG", "True") == "True"

if not DEBUG and "SECRET_KEY" not in os.environ:
    raise RuntimeError("Falta la variable de entorno SECRET_KEY en el servidor.")

ALLOWED_HOSTS = []
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS = [f"https://{RENDER_EXTERNAL_HOSTNAME}"]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# Application definition

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "app_usuarios",
    "app_catalogo",
    "app_pedidos",
    "app_agenda",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # ✅ NUEVO: justo debajo de SecurityMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pr_patitas.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "app_pedidos.context_processors.datos_carrito",
            ],
        },
    },
]

WSGI_APPLICATION = "pr_patitas.wsgi.application"


# Database
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=300,
        conn_health_checks=True,
    )
}


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Internationalization

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

# STATIC_ROOT siempre debe existir (collectstatic lo necesita en desarrollo y producción)
STATIC_ROOT = BASE_DIR / "staticfiles"

# En el servidor (DEBUG = False) los estáticos los sirve WhiteNoise con compresión.
if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }


# Media files (fotos subidas por el admin)

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# Default primary key field type

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Mensajes de Django

MESSAGE_TAGS = {mensajes.ERROR: "danger"}


# Sesión y login

LOGIN_URL = "/usuarios/login/"
SESSION_COOKIE_AGE = 60 * 60 * 24


# Separador de miles en precios

USE_THOUSAND_SEPARATOR = True


# DJANGO-JAZZMIN · Tema del panel de administración

JAZZMIN_SETTINGS = {
    "site_title": "Patitas del Valle",
    "site_header": "Patitas del Valle",
    "site_brand": "🐾 Patitas del Valle",
    "site_logo": None,
    "welcome_sign": "Bienvenido(a) al panel de administración",
    "copyright": "Patitas del Valle · Cali, Valle del Cauca",
    "search_model": ["app_catalogo.Producto", "app_usuarios.Perfil"],
    "topmenu_links": [
        {"name": "Inicio", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "Ver sitio", "url": "/"},
        {"model": "app_catalogo.Producto"},
        {"model": "app_pedidos.Pedido"},
        {"model": "app_agenda.Cita"},
    ],
    "user_avatar": None,
    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],
    "order_with_respect_to": [
        "app_catalogo",
        "app_pedidos",
        "app_agenda",
        "app_usuarios",
        "auth",
    ],
    "icons": {
        "app_catalogo": "fas fa-bone",
        "app_catalogo.Producto": "fas fa-box-open",
        "app_catalogo.Categoria": "fas fa-tags",
        "app_catalogo.Servicio": "fas fa-cut",
        "app_pedidos": "fas fa-shopping-cart",
        "app_pedidos.Pedido": "fas fa-receipt",
        "app_pedidos.DetallePedido": "fas fa-list",
        "app_agenda": "fas fa-calendar-alt",
        "app_agenda.Cita": "fas fa-clock",
        "app_usuarios": "fas fa-paw",
        "app_usuarios.Perfil": "fas fa-user-circle",
        "app_usuarios.Mascota": "fas fa-dog",
        "auth": "fas fa-users-cog",
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
    },
    "changeform_format": "horizontal_tabs",
    "default_ui_theme": "Cerulean",
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": False,
    "accent": "accent-primary",
    "navbar": "navbar-primary navbar-dark",
    "no_navbar_border": False,
    "navbar_fixed": False,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": False,
    "sidebar": "sidebar-dark-primary",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": False,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "Cerulean",
    "dark_mode_theme": "Slate",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
    "actions_sticky_top": False,
}