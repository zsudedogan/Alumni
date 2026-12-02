"""
GitHub Developer Portfolio View - UniBridge Design System (Istanbul University Theme)
Displays live Student / Alumni GitHub profiles, repositories, star counts, and skills
fetched from the external GitHub REST API (External Service #2).
"""

import html
from typing import Any, Dict, Optional
from views.components import get_base_css, render_navbar, render_footer


def render_github_portfolio_page(
    query_username: str,
    result: Optional[Dict[str, Any]],
    config_status: Dict[str, Any],
    current_user: Any = None,
) -> str:
    """Renders the interactive UniBridge GitHub Developer Portfolio Lookup page"""
    safe_query = html.escape(query_username or "")
    safe_tier = html.escape(str(config_status.get("rate_limit_tier", "60 istek/saat")))
    safe_base = html.escape(str(config_status.get("base_url", "https://api.github.com")))
    safe_token_info = html.escape(str(config_status.get("token_masked", "Public Tier")))

    result_html = ""
    if result is not None:
        if not result.get("success"):
            err_msg = html.escape(str(result.get("message", "GitHub verisi alınamadı.")))
            err_code = html.escape(str(result.get("error", "error")))
            result_html = f"""
            <div style="background: #fef2f2; border: 1px solid rgba(239, 68, 68, 0.35); color: #991b1b; padding: 1.25rem 1.5rem; border-radius: 12px; margin-bottom: 2rem;">
                <div style="font-weight: 800; font-size: 1.05rem; margin-bottom: 0.3rem;">⚠️ GitHub Portföy Sorgusu Başarısız ({err_code})</div>
                <div style="font-size: 0.92rem;">{err_msg}</div>
            </div>
            """
        else:
            profile = result["profile"]
            repos = result.get("repositories", [])
            languages = result.get("languages", [])
            total_stars = result.get("total_stars", 0)
            rate_rem = result.get("rate_limit_remaining")

            p_name = html.escape(str(profile.get("name", "")))
            p_login = html.escape(str(profile.get("login", "")))
            p_avatar = html.escape(str(profile.get("avatar_url", "")))
            p_url = html.escape(str(profile.get("html_url", "")))
            p_bio = html.escape(str(profile.get("bio") or "GitHub biyografisi eklenmemiş."))
            p_company = html.escape(str(profile.get("company") or ""))
            p_location = html.escape(str(profile.get("location") or ""))
            p_created = html.escape(str(profile.get("created_at") or "-"))

            meta_bits = []
            if p_company:
                meta_bits.append(f"🏢 {p_company}")
            if p_location:
                meta_bits.append(f"📍 {p_location}")
            meta_bits.append(f"📅 Katılım: {p_created}")
            meta_line = " &nbsp;•&nbsp; ".join(meta_bits)

            lang_badges = "".join(
                f'<span class="badge badge-info" style="margin-right: 0.4rem; margin-bottom: 0.4rem;">💻 {html.escape(str(lang))}</span>'
                for lang in languages
            ) or '<span style="color: var(--text-muted); font-size: 0.85rem;">Dil bilgisi tespit edilmedi</span>'

            repo_cards = ""
            for repo in repos:
                r_name = html.escape(str(repo.get("name", "")))
                r_url = html.escape(str(repo.get("html_url", "")))
                r_desc = html.escape(str(repo.get("description", "")))
                r_lang = html.escape(str(repo.get("language", "Diğer")))
                r_stars = int(repo.get("stargazers_count", 0))
                r_forks = int(repo.get("forks_count", 0))
                r_upd = html.escape(str(repo.get("updated_at", "-")))

                repo_cards += f"""
                <div class="card" style="display: flex; flex-direction: column; justify-content: space-between; padding: 1.35rem;">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; margin-bottom: 0.6rem;">
                            <a href="{r_url}" target="_blank" rel="noopener noreferrer" style="font-weight: 800; font-size: 1.05rem; color: var(--primary); text-decoration: none;">
                                📦 {r_name} ↗
                            </a>
                            <span class="badge badge-alumni">{r_lang}</span>
                        </div>
                        <p style="font-size: 0.86rem; color: var(--text-muted); line-height: 1.5; margin-bottom: 1rem;">
                            {r_desc}
                        </p>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.8rem; color: var(--text-muted); border-top: 1px solid var(--border-glass); padding-top: 0.75rem;">
                        <span>⭐ {r_stars} &nbsp;&nbsp; 🍴 {r_forks}</span>
                        <span>Güncelleme: {r_upd}</span>
                    </div>
                </div>
                """

            if not repo_cards:
                repo_cards = '<div class="card" style="grid-column: 1 / -1; text-align: center; color: var(--text-muted);">Bu kullanıcıya ait herkese açık repository bulunamadı.</div>'

            rate_badge_html = (
                f'<span class="badge badge-accepted">Kalan API Limiti: {html.escape(str(rate_rem))}</span>'
                if rate_rem is not None
                else ""
            )

            result_html = f"""
            <!-- Profile Summary Banner -->
            <div class="card" style="margin-bottom: 1.75rem; border-top: 4px solid var(--primary);">
                <div style="display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 1.25rem; flex-wrap: wrap;">
                        <img src="{p_avatar}" alt="{p_login}" style="width: 84px; height: 84px; border-radius: 50%; border: 3px solid var(--accent-gold); object-fit: cover; box-shadow: 0 4px 12px rgba(32,71,41,0.18);">
                        <div>
                            <div style="display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap;">
                                <h2 style="font-size: 1.5rem; color: var(--primary); margin: 0;">{p_name}</h2>
                                <span class="badge badge-student">@{p_login}</span>
                                {rate_badge_html}
                            </div>
                            <p style="color: var(--text-main); margin: 0.45rem 0; font-size: 0.94rem;">{p_bio}</p>
                            <div style="font-size: 0.82rem; color: var(--text-muted);">{meta_line}</div>
                        </div>
                    </div>
                    <a href="{p_url}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">
                        🐙 GitHub Profilini Aç ↗
                    </a>
                </div>

                <!-- Live Portfolio Stats -->
                <div class="stats-grid" style="margin-top: 1.5rem; margin-bottom: 1.25rem;">
                    <div class="stat-card" style="background: #f8faf9;">
                        <div class="stat-label">Açık Repository</div>
                        <div class="stat-value">{profile['public_repos']}</div>
                    </div>
                    <div class="stat-card" style="background: #f8faf9;">
                        <div class="stat-label">Takipçi (Followers)</div>
                        <div class="stat-value">{profile['followers']}</div>
                    </div>
                    <div class="stat-card" style="background: #f8faf9;">
                        <div class="stat-label">Takip Edilen</div>
                        <div class="stat-value">{profile['following']}</div>
                    </div>
                    <div class="stat-card" style="background: #f8faf9;">
                        <div class="stat-label">Son Repolarda Yıldız</div>
                        <div class="stat-value">⭐ {total_stars}</div>
                    </div>
                </div>

                <div>
                    <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-muted); margin-bottom: 0.5rem; text-transform: uppercase; letter-spacing: 0.04em;">
                        Tespit Edilen Programlama Dilleri
                    </div>
                    <div>{lang_badges}</div>
                </div>
            </div>

            <!-- Repositories Grid -->
            <div style="margin-bottom: 2.5rem;">
                <h3 style="font-size: 1.25rem; color: var(--primary); margin-bottom: 1rem;">📂 Güncel Açık Projeler (Son Güncellenenler)</h3>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.25rem;">
                    {repo_cards}
                </div>
            </div>
            """

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GitHub Geliştirici Portföyü • UniBridge İstanbul Üniversitesi</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <style>
        {get_base_css()}

        .github-hero {{
            background: linear-gradient(135deg, #1b3d23 0%, #204729 60%, #2f5e3a 100%);
            color: white;
            border-radius: var(--radius-card);
            padding: 2rem 2.25rem;
            margin-bottom: 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 1.5rem;
            box-shadow: 0 10px 25px rgba(32, 71, 41, 0.15);
        }}
        .search-bar-form {{
            display: flex;
            gap: 0.75rem;
            flex-wrap: wrap;
            align-items: center;
        }}
    </style>
</head>
<body>
    {render_navbar(active_route="github", current_user=current_user)}

    <main class="container">
        <!-- Hero -->
        <div class="github-hero">
            <div>
                <div style="display: inline-block; background: rgba(255,255,255,0.18); padding: 0.3rem 0.75rem; border-radius: 9999px; font-size: 0.78rem; font-weight: 700; margin-bottom: 0.6rem; color: #fef08a;">
                    🔌 HARİCİ SERVİS #2 • GITHUB REST API
                </div>
                <h1 style="font-size: 1.9rem; font-weight: 800; margin: 0 0 0.4rem;">🐙 Öğrenci & Mezun GitHub Portföy Doğrulama</h1>
                <p style="margin: 0; color: rgba(255,255,255,0.85); font-size: 0.95rem;">
                    Adayların ve mezunların güncel GitHub projelerini, kullandıkları dilleri ve açık kaynak katkılarını canlı inceleyin.
                </p>
            </div>
            <div style="background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25); padding: 0.75rem 1rem; border-radius: 10px; font-size: 0.8rem;">
                <div><strong>Servis:</strong> <code>{safe_base}</code></div>
                <div><strong>Yetkilendirme:</strong> {safe_token_info}</div>
                <div><strong>Limit:</strong> {safe_tier}</div>
            </div>
        </div>

        <!-- Search Box -->
        <div class="card" style="margin-bottom: 1.75rem;">
            <form action="/github-portfolio/" method="GET" class="search-bar-form">
                <div style="flex: 1; min-width: 240px;">
                    <label class="form-label" for="usernameInput" style="margin-bottom: 0.35rem;">GitHub Kullanıcı Adı</label>
                    <input type="text" id="usernameInput" name="username" class="form-input" value="{safe_query}" placeholder="Örn: zsudedogan, tiangolo, torvalds" required>
                </div>
                <div style="align-self: flex-end; display: flex; gap: 0.5rem;">
                    <button type="submit" class="btn btn-primary" style="padding: 0.7rem 1.3rem;">
                        🔍 Portföyü Getir
                    </button>
                    <a href="/api/integrations/github/{safe_query or 'zsudedogan'}" target="_blank" class="btn btn-secondary" style="padding: 0.7rem 1rem;">
                        { '{ }' } JSON API
                    </a>
                </div>
            </form>
        </div>

        {result_html}
    </main>

    {render_footer()}
</body>
</html>"""
