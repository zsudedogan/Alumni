"""
GitHub Integration Controller - MVC Architecture (External Service #2)
Provides Web View (/github-portfolio/) and REST API (/api/integrations/github/*)
for verifying Student & Alumni developer portfolios via GitHub REST API.
"""

from typing import Optional
from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from services.github_service import fetch_github_portfolio, get_github_config_status
from views.github_portfolio_view import render_github_portfolio_page

github_router = APIRouter(tags=["External Integrations (GitHub)"])


# ---------------------------------------------------------
# Web View Layer: GitHub Developer Portfolio Lookup
# ---------------------------------------------------------

@github_router.get(
    "/github-portfolio/",
    response_class=HTMLResponse,
    summary="GitHub Developer Portfolio Explorer (View Layer)"
)
def show_github_portfolio_page(
    request: Request,
    username: Optional[str] = Query(None, description="GitHub username to inspect")
):
    """Renders the UniBridge GitHub Developer Portfolio verification page"""
    config_status = get_github_config_status()
    target_username = (username or "").strip() or config_status["default_username"]
    result = fetch_github_portfolio(target_username) if target_username else None
    current_user = getattr(request.state, "user", None)

    return HTMLResponse(
        content=render_github_portfolio_page(
            query_username=target_username,
            result=result,
            config_status=config_status,
            current_user=current_user,
        )
    )


@github_router.get("/github-portfolio", response_class=HTMLResponse, include_in_schema=False)
def show_github_portfolio_page_no_slash(
    request: Request,
    username: Optional[str] = Query(None)
):
    """Fallback without trailing slash"""
    return show_github_portfolio_page(request, username=username)


# ---------------------------------------------------------
# REST API Layer: GitHub Integration Endpoints
# ---------------------------------------------------------

@github_router.get(
    "/api/integrations/github/status",
    summary="GitHub REST API Integration Status",
    description="Returns non-sensitive GitHub API configuration metadata and rate-limit tier."
)
def api_github_status():
    """Returns safe GitHub API configuration status (never exposes raw token)"""
    return get_github_config_status()


@github_router.get(
    "/api/integrations/github/{username}",
    summary="Fetch Live GitHub Developer Portfolio",
    description="Queries GitHub REST API for a student/alumni profile, top repositories, star count, and languages."
)
def api_get_github_portfolio(
    username: str,
    max_repos: int = Query(6, ge=1, le=12, description="Maximum number of repositories to return")
):
    """Returns live GitHub developer portfolio JSON with structured error handling"""
    result = fetch_github_portfolio(username=username, max_repos=max_repos)
    if not result["success"]:
        return JSONResponse(status_code=result["status_code"], content=result)
    return result
