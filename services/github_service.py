"""
Outbound GitHub Portfolio Service - GitHub REST API Integration (External Service #2)
Fetches live developer profile, repository list, star counts, and detected programming
languages for Istanbul University Students, Alumni, and Recruiters.
Reads configuration securely from .env (supports optional GITHUB_API_TOKEN for 5,000 req/hr).
"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from dotenv import dotenv_values
from middlewares.logger import log_error_to_file

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

# GitHub usernames: 1-39 chars, alphanumeric or single hyphens, cannot begin or end with hyphen
GITHUB_USERNAME_REGEX = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")

PLACEHOLDER_TOKENS = {
    "",
    "your_github_token",
    "ghp_example",
    "changeme",
    "placeholder",
}


def _get_env_value(key: str, default: str = "") -> str:
    """
    Reads configuration from .env (live edits without restart) with fallback to
    process environment variables. During pytest runs, process environment takes precedence.
    """
    file_vals = dotenv_values(ENV_PATH) if ENV_PATH.exists() else {}

    if os.getenv("PYTEST_CURRENT_TEST"):
        val = os.getenv(key)
        if val is not None:
            return val.strip()
        file_val = file_vals.get(key)
        return (file_val or default).strip()

    file_val = file_vals.get(key)
    if file_val is not None and file_val != "":
        return file_val.strip()

    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val.strip()

    return default.strip()


def _get_github_settings() -> Dict[str, Any]:
    """Loads GitHub API settings from .env"""
    base_url = _get_env_value("GITHUB_API_BASE_URL", "https://api.github.com").rstrip("/")
    token = _get_env_value("GITHUB_API_TOKEN", "")
    timeout_raw = _get_env_value("GITHUB_API_TIMEOUT", "8")
    try:
        timeout = float(timeout_raw)
        if timeout <= 0:
            timeout = 8.0
    except ValueError:
        timeout = 8.0

    default_username = _get_env_value("GITHUB_DEFAULT_USERNAME", "zsudedogan")
    has_token = token.lower() not in PLACEHOLDER_TOKENS

    return {
        "base_url": base_url,
        "token": token if has_token else "",
        "timeout": timeout,
        "default_username": default_username,
        "has_token": has_token,
    }


def _mask_token(token: str) -> str:
    """Masks sensitive API tokens for safe UI/API diagnostics"""
    if not token or token.lower() in PLACEHOLDER_TOKENS:
        return "Public Tier (Token opsiyonel)"
    if len(token) <= 8:
        return "****"
    return f"{token[:4]}{'*' * 8}{token[-4:]}"


def validate_github_username(username: str) -> bool:
    """Validates whether a string matches GitHub username constraints"""
    if not username:
        return False
    return bool(GITHUB_USERNAME_REGEX.match(username.strip()))


def get_github_config_status() -> Dict[str, Any]:
    """
    Returns non-sensitive GitHub API integration status for UI and diagnostics.
    Never exposes raw GITHUB_API_TOKEN.
    """
    cfg = _get_github_settings()
    return {
        "service": "GitHub REST API",
        "base_url": cfg["base_url"],
        "timeout_seconds": cfg["timeout"],
        "default_username": cfg["default_username"],
        "authenticated": cfg["has_token"],
        "token_masked": _mask_token(cfg["token"]),
        "rate_limit_tier": "5,000 istek/saat (Token Aktif)" if cfg["has_token"] else "60 istek/saat (Ücretsiz Public Tier)",
    }


def fetch_github_portfolio(username: str, max_repos: int = 6) -> Dict[str, Any]:
    """
    Fetches live developer profile and recently updated public repositories from GitHub REST API.
    Returns structured dictionary with explicit error codes and human-readable messages.
    """
    clean_username = (username or "").strip().lstrip("@")
    if not validate_github_username(clean_username):
        return {
            "success": False,
            "status_code": 400,
            "error": "invalid_username",
            "message": "Geçersiz GitHub kullanıcı adı. Sadece harf, rakam ve tire (-) kullanılabilir (maks. 39 karakter).",
            "profile": None,
            "repositories": [],
            "languages": [],
            "total_stars": 0,
            "rate_limit_remaining": None,
        }

    cfg = _get_github_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "UniBridge-IstanbulUniversity-AlumniPortal",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if cfg["has_token"]:
        headers["Authorization"] = f"Bearer {cfg['token']}"

    user_url = f"{cfg['base_url']}/users/{clean_username}"
    repos_url = f"{cfg['base_url']}/users/{clean_username}/repos"

    try:
        with httpx.Client(timeout=cfg["timeout"], headers=headers) as http_client:
            user_resp = http_client.get(user_url)

            if user_resp.status_code == 404:
                return {
                    "success": False,
                    "status_code": 404,
                    "error": "github_user_not_found",
                    "message": f"'{clean_username}' kullanıcı adına sahip bir GitHub profili bulunamadı.",
                    "profile": None,
                    "repositories": [],
                    "languages": [],
                    "total_stars": 0,
                    "rate_limit_remaining": user_resp.headers.get("x-ratelimit-remaining"),
                }

            if user_resp.status_code == 401:
                err_msg = "GitHub API token doğrulanamadı (401). Lütfen .env içindeki GITHUB_API_TOKEN değerini kontrol edin."
                log_error_to_file(f"[GitHubService] 401 Unauthorized for {clean_username}", status_code=401)
                return {
                    "success": False,
                    "status_code": 401,
                    "error": "github_auth_failed",
                    "message": err_msg,
                    "profile": None,
                    "repositories": [],
                    "languages": [],
                    "total_stars": 0,
                    "rate_limit_remaining": user_resp.headers.get("x-ratelimit-remaining"),
                }

            if user_resp.status_code in (403, 429):
                err_msg = (
                    "GitHub API istek limiti (rate limit) aşıldı. "
                    ".env dosyasına ücretsiz bir GITHUB_API_TOKEN ekleyerek saatlik 5.000 istek limitine geçebilirsiniz."
                )
                log_error_to_file(f"[GitHubService] Rate limited ({user_resp.status_code}) for {clean_username}", status_code=429)
                return {
                    "success": False,
                    "status_code": 429,
                    "error": "github_rate_limited",
                    "message": err_msg,
                    "profile": None,
                    "repositories": [],
                    "languages": [],
                    "total_stars": 0,
                    "rate_limit_remaining": user_resp.headers.get("x-ratelimit-remaining", "0"),
                }

            if user_resp.status_code >= 400:
                err_msg = f"GitHub API beklenmeyen yanıt döndürdü (HTTP {user_resp.status_code})."
                log_error_to_file(f"[GitHubService] HTTP {user_resp.status_code}: {user_resp.text[:200]}", status_code=502)
                return {
                    "success": False,
                    "status_code": 502,
                    "error": "github_upstream_error",
                    "message": err_msg,
                    "profile": None,
                    "repositories": [],
                    "languages": [],
                    "total_stars": 0,
                    "rate_limit_remaining": user_resp.headers.get("x-ratelimit-remaining"),
                }

            raw_user = user_resp.json()
            rate_remaining = user_resp.headers.get("x-ratelimit-remaining")

            # Fetch top recently updated public repositories
            repos_resp = http_client.get(
                repos_url,
                params={"sort": "updated", "direction": "desc", "per_page": max(1, min(max_repos, 12))},
            )
            raw_repos: List[Dict[str, Any]] = repos_resp.json() if repos_resp.status_code == 200 else []
            if repos_resp.headers.get("x-ratelimit-remaining") is not None:
                rate_remaining = repos_resp.headers.get("x-ratelimit-remaining")

        profile = {
            "login": raw_user.get("login", clean_username),
            "name": raw_user.get("name") or raw_user.get("login", clean_username),
            "avatar_url": raw_user.get("avatar_url") or "",
            "html_url": raw_user.get("html_url") or f"https://github.com/{clean_username}",
            "bio": raw_user.get("bio") or "",
            "company": raw_user.get("company") or "",
            "location": raw_user.get("location") or "",
            "blog": raw_user.get("blog") or "",
            "public_repos": int(raw_user.get("public_repos", 0) or 0),
            "followers": int(raw_user.get("followers", 0) or 0),
            "following": int(raw_user.get("following", 0) or 0),
            "created_at": (raw_user.get("created_at") or "")[:10],
        }

        repositories: List[Dict[str, Any]] = []
        language_counts: Dict[str, int] = {}
        total_stars = 0

        for r in raw_repos:
            stars = int(r.get("stargazers_count", 0) or 0)
            total_stars += stars
            lang = r.get("language")
            if lang:
                language_counts[lang] = language_counts.get(lang, 0) + 1

            repositories.append({
                "name": r.get("name", ""),
                "full_name": r.get("full_name", ""),
                "html_url": r.get("html_url", ""),
                "description": r.get("description") or "Açıklama eklenmemiş.",
                "language": lang or "Diğer",
                "stargazers_count": stars,
                "forks_count": int(r.get("forks_count", 0) or 0),
                "updated_at": (r.get("updated_at") or "")[:10],
            })

        languages = [
            lang for lang, _ in sorted(language_counts.items(), key=lambda item: item[1], reverse=True)
        ]

        return {
            "success": True,
            "status_code": 200,
            "error": None,
            "message": f"'{profile['login']}' GitHub geliştirici portföyü başarıyla getirildi.",
            "profile": profile,
            "repositories": repositories,
            "languages": languages,
            "total_stars": total_stars,
            "rate_limit_remaining": rate_remaining,
        }

    except httpx.TimeoutException as exc:
        err_msg = f"GitHub API bağlantı zaman aşımına uğradı ({cfg['timeout']}s): {exc}"
        log_error_to_file(f"[GitHubService] Timeout: {exc}", status_code=504)
        return {
            "success": False,
            "status_code": 504,
            "error": "github_timeout",
            "message": err_msg,
            "profile": None,
            "repositories": [],
            "languages": [],
            "total_stars": 0,
            "rate_limit_remaining": None,
        }

    except httpx.RequestError as exc:
        err_msg = f"GitHub API sunucusuna bağlanılamadı: {exc}"
        log_error_to_file(f"[GitHubService] RequestError: {exc}", status_code=502)
        return {
            "success": False,
            "status_code": 502,
            "error": "github_connection_failed",
            "message": err_msg,
            "profile": None,
            "repositories": [],
            "languages": [],
            "total_stars": 0,
            "rate_limit_remaining": None,
        }

    except Exception as exc:
        err_msg = f"GitHub portföy verisi alınırken beklenmeyen hata oluştu: {exc}"
        log_error_to_file(f"[GitHubService] Unexpected Error: {exc}", status_code=500)
        return {
            "success": False,
            "status_code": 500,
            "error": "unexpected_github_error",
            "message": err_msg,
            "profile": None,
            "repositories": [],
            "languages": [],
            "total_stars": 0,
            "rate_limit_remaining": None,
        }
