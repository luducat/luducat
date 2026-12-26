# This file is part of luducat. License: GPL-3.0-or-later. Contact: luducat@trinity2k.net
# news.py

"""User-facing changelog/news for luducat

This module contains user-friendly release notes displayed in the News tab
of the About dialog. Entries should be written in plain English, focusing
on what users will notice rather than technical implementation details.

When bumping APP_VERSION, add a new entry at the top of NEWS_ENTRIES
and a corresponding entry in UPDATE_SUMMARIES.
"""

from typing import Any

# News entries - newest first
# Format: list of dicts with version, date, and items
# Each item has optional "section" prefix and required "text"
NEWS_ENTRIES: list[dict[str, Any]] = [
    {
        "version": "0.8.7",
        "date": "2026-12-26",
        "items": [
            {"section": "", "text":
             "New theme: Christmas Eve"},
            {"section": "Downloads", "text":
             "ZOOM games can be downloaded; ZOOM, JAST USA and MangaGamer get "
             "an Enable Downloads switch, off by default"},
            {"section": "Downloads", "text":
             "Download from... picks the store when a game is on several"},
            {"section": "Content filter", "text":
             "Tells adult-only games from games that are merely rated 18"},
            {"section": "Launch", "text":
             "The launch button shows a game's own launch choice, runner or "
             "platform"},
            {"section": "Launch", "text":
             "Launch options from the program picker and the settings tab no "
             "longer overwrite each other"},
            {"section": "Steam", "text":
             "Games the Steam API leaves out are read from the local Steam "
             "client; open betas show up"},
            {"section": "Sync", "text":
             "A cancelled or incomplete sync no longer removes owned games"},
            {"section": "Covers", "text":
             "Fewer repeated image requests when a server is busy"},
            {"section": "", "text":
             "Download links, account ids and names are kept out of the logs"},
            {"section": "UI", "text":
             "Descriptions use the theme's font; all progress bars are striped"},
            {"section": "", "text":
             "The setup wizard logs in to ZOOM, JAST USA and MangaGamer; theme "
             "packages load whatever the Windows account name"},
        ],
    },
    {
        "version": "0.8.6",
        "date": "2026-11-07",
        "items": [
            {"section": "", "text":
             "Config, data and cache live in separate folders on every "
             "platform; existing Windows and macOS installs are migrated once"},
            {"section": "", "text":
             "Data and cache folders can be moved from Settings; the app "
             "restarts into the new location"},
            {"section": "", "text":
             "Only one luducat runs at a time"},
            {"section": "Covers", "text":
             "Covers load for what is on screen first and no longer go "
             "missing when a source is busy"},
            {"section": "Covers", "text":
             "Games without store details yet get them when you scroll to "
             "them; the next sync completes the rest"},
            {"section": "Sync", "text":
             "A cancelled store sync no longer removes games from the library"},
            {"section": "Sync", "text":
             "Games the store API missed are reported separately and no "
             "longer show up as a wave of new games"},
            {"section": "Sync", "text":
             "Metadata shared between a game's stores is kept"},
            {"section": "Steam", "text":
             "Games that never received their store details are fetched again"},
            {"section": "Steam", "text":
             "Install knows when a game is already installed"},
            {"section": "Filters", "text":
             "Filter by platform"},
            {"section": "", "text":
             "PCGamingWiki and IGDB are asked more carefully: fewer pauses, "
             "no hour-long stalls"},
            {"section": "UI", "text":
             "Theme fonts follow the system font size; several theme fixes"},
            {"section": "", "text":
             "Duplicate translations removed in all languages"},
        ],
    },
    {
        "version": "0.8.5",
        "date": "2026-08-18",
        "items": [
            {"section": "Downloader", "text":
             "GOG game details are cached locally so repeated archive "
             "scans start in seconds instead of re-fetching every game"},
            {"section": "Downloader", "text":
             "Cache TTL and clear button available in Settings"},
            {"section": "UI", "text":
             "Sidebar can be collapsed and restored with a double-click "
             "on the splitter handle"},
            {"section": "UI", "text":
             "Wider splitter handle between game list and content area"},
            {"section": "Steam", "text":
             "Free games no longer reappear as new after browser "
             "cookies expire"},
            {"section": "", "text":
             "File encoding hardened for non-UTF-8 Windows locales"},
            {"section": "GOG", "text":
             "Updated to current GOG user data endpoint"},
        ],
    },
    {
        "version": "0.8.3",
        "date": "2026-06-23",
        "items": [
            {"section": "Themes", "text":
             "Ginger Max theme in two warm variants with optional "
             "paw accents and a matching application icon"},
            {"section": "Steam", "text":
             "Free games that the Steam API skips are now picked "
             "up from supplementary sources"},
            {"section": "", "text":
             "Fixed a sync loop that could queue hundreds of "
             "thousands of redundant enrichment requests"},
            {"section": "", "text":
             "Startup backup no longer freezes the UI on slow "
             "storage"},
            {"section": "", "text":
             "Restart after backup restore works correctly when "
             "launched as a Python package"},
            {"section": "", "text":
             "This release is dedicated to a ginger cat who "
             "enjoyed a long life of nineteen years and should "
             "never be forgotten."},
        ],
    },
    {
        "version": "0.8.2",
        "date": "2026-06-10",
        "items": [
            {"section": "", "text":
             "Games removed from store listings are now preserved in "
             "your library instead of silently disappearing during sync"},
            {"section": "Downloader", "text":
             "GOG extras that can't be downloaded (gated DLC, "
             "0-byte stubs) are skipped gracefully with a summary"},
            {"section": "", "text":
             "Backup reminder no longer appears before the main "
             "window has finished loading"},
            {"section": "Plugins", "text":
             "Plugin descriptions are now translated in the settings dialog"},
        ],
    },
    {
        "version": "0.8.1",
        "date": "2026-06-02",
        "items": [
            {"section": "", "text":
             "Fixed browser cookie handling for Firefox profiles using WAL mode"},
            {"section": "", "text":
             "Plugin settings now reflect login status changes immediately"},
        ],
    },
    {
        "version": "0.8.0",
        "date": "2026-05-26",
        "items": [
            {"section": "Downloader", "text":
             "GOG game downloader with installer picker, pause/resume, "
             "chunked downloads, and integrity verification."},
            {"section": "Downloader", "text":
             "DLC installers and extras (soundtracks, manuals) shown "
             "as separate sections in the download picker."},
            {"section": "Downloader", "text":
             "Language-aware auto-selection filters extras and language "
             "packs by your preferred languages."},
            {"section": "Downloader", "text":
             "Download settings tab for archive path, folder organization, "
             "and concurrency limits."},
            {"section": "", "text":
             "Updated translations for all languages"},
        ],
    },
    {
        "version": "0.7.2",
        "date": "2026-05-16",
        "items": [
            {"section": "", "text":
             "Respect PCGamingWiki's new API rate limits and identification policy"},
        ],
    },
    {
        "version": "0.7.1",
        "date": "2026-04-04",
        "items": [
            {"section": "Download Covers", "text":
             "Batch-download missing cover images from the Tools menu or "
             "Settings. Shows progress, error details, and lets you cancel."},
            {"section": "", "text":
             "Fixed cover images that needed format conversion being "
             "re-downloaded on every launch"},
            {"section": "", "text":
             "Store engine handles expired login sessions gracefully"},
            {"section": "", "text": "Collection manager and grid view fixes"},
        ],
    },
    {
        "version": "0.7.0",
        "date": "2026-03-30",
        "items": [
            {"section": "Collections", "text":
             "Organize games into custom collections. Create, rename, reorder, "
             "import and export collections. Dynamic filters convert to static "
             "lists. Right-click any game to add it to a collection."},
            {"section": "Delisted Games", "text":
             "Detect games removed from Steam and GOG storefronts. "
             "Filter and export delisted titles."},
            {"section": "Themes", "text":
             "Steam Classic and GOG Classic theme packages. "
             "Luducat identity theme. Navbar icon tinting."},
            {"section": "Launchers", "text":
             "Smarter Steam launch detection with URI handler fallback. "
             "Lutris metadata provider for tags and favourites."},
            {"section": "", "text": "PCGW caching and rate limit improvements"},
            {"section": "", "text": "Tag chip visual restyle"},
            {"section": "", "text": "Updated translations for all languages"},
        ],
    },
    {
        "version": "0.6.0",
        "date": "2026-03-23",
        "items": [
            {"section": "Store Engine", "text":
             "Declarative store plugin system for adding new DRM-free stores "
             "via JSON rulesets. Ships with three new stores: ZOOM Platform, "
             "JAST USA, and MangaGamer."},
            {"section": "Badges", "text":
             "SVG icon badges replace text store pills in all views. "
             "Corner triangle badges for game modes scale with cover size."},
            {"section": "", "text": "Demo detection separated from free-to-play games"},
            {"section": "", "text": "Content filter keyword scoring for better adult content detection"},
            {"section": "", "text": "Badge visibility toggles in Settings"},
            {"section": "", "text": "Updated translations for all languages"},
        ],
    },
    {
        "version": "0.5.1",
        "date": "2026-03-16",
        "items": [
            {"section": "Playnite Bridge", "text":
             "Enables remote launching of Playnite-managed games from luducat over "
             "the local network. Browse your catalogue on Linux (or a second Windows "
             "machine) and launch games on the Windows PC where Playnite is running. "
             "Requires installing the Luducat Bridge plugin in Playnite, a one-time "
             "setup that pairs both sides securely. Combined with Sunshine and "
             "Moonlight, you can stream the game back to your screen for a seamless "
             "couch gaming experience."},
            {"section": "", "text": "Updated translations for German, French, Spanish, and Italian"},
            {"section": "", "text": "Documentation and packaging improvements"},
        ],
    },
    {
        "version": "0.5.0",
        "date": "2026-03-12",
        "items": [
            {"section": "", "text": "First public release"},
            {"section": "", "text": "Browse and organize games from Steam, GOG, and Epic in one place"},
            {"section": "", "text": "Metadata enrichment via IGDB, SteamGridDB, and PCGamingWiki"},
            {"section": "", "text": "Tag system, filters, sorting, and multiple view modes"},
            {"section": "", "text": "Theme support with 14 bundled themes"},
            {"section": "", "text": "Plugin SDK for third-party extensions"},
        ],
    },
]


def get_news_html() -> str:
    """Build HTML content from news entries for display in QTextBrowser.

    Returns:
        HTML string with formatted news entries
    """
    html_parts = ['<html><body>']

    for entry in NEWS_ENTRIES:
        version = entry["version"]
        date = entry["date"]
        items = entry["items"]

        html_parts.append(f'<h3>Version {version} <span style="font-weight: normal;">({date})</span></h3>')
        html_parts.append('<ul>')

        for item in items:
            section = item.get("section", "")
            text = item["text"]
            if section:
                html_parts.append(f'<li><b>{section}:</b> {text}</li>')
            else:
                html_parts.append(f'<li>{text}</li>')

        html_parts.append('</ul>')

    html_parts.append('</body></html>')
    return '\n'.join(html_parts)


# Written at version bump, keyed like NEWS_ENTRIES; only the latest feeds the proxy.
# new: UX features, stores, plugins. improved: changes to existing things. fixed: bugfixes.
UPDATE_SUMMARIES: dict[str, dict[str, list[str]]] = {
    "0.8.7": {
        "new": [
            "Christmas Eve theme",
            "ZOOM downloads, Enable Downloads switch for ZOOM, JAST USA, MangaGamer",
            "Download from... per store",
        ],
        "improved": [
            "Content filter tells adult-only games from 18-rated ones",
            "Launch button shows a game's own runner or platform",
            "Steam games missing from the API read from the local client",
            "Striped progress bars everywhere, descriptions in the theme's font",
        ],
        "fixed": [
            "Cancelled or incomplete sync removed owned games",
            "Launch options overwrote each other",
            "Image request storms on busy servers",
            "Download links and account names in the logs",
            "Setup wizard login for ZOOM, JAST USA, MangaGamer",
            "Theme packages on some Windows account names",
        ],
    },
    "0.8.6": {
        "new": [
            "Platform filter",
            "Data and cache folders movable from Settings",
            "Install detects already installed Steam games",
        ],
        "improved": [
            "Config, data and cache in separate folders, migrated once",
            "Covers load viewport-first and fill in on demand",
            "Gentler PCGamingWiki and IGDB requests",
            "Theme fonts follow the system font size",
        ],
        "fixed": [
            "Cancelled store sync removed games as unowned",
            "Store API gaps reported as a wave of new games",
            "Shared metadata between a game's stores was lost",
            "Steam games never received their store details",
            "Duplicate translations",
        ],
    },
    "0.8.5": {
        "new": [
            "GOG game details cache for archive scans",
            "Collapsible sidebar with double-click fold/unfold",
        ],
        "improved": [
            "Wider main splitter handle with theme support",
            "GOG user data endpoint updated",
        ],
        "fixed": [
            "Steam free games cycling as new on cookie expiry",
            "File encoding on non-UTF-8 Windows locales",
        ],
    },
    "0.8.3": {
        "new": [
            "Ginger Max theme (two warm color variants)",
            "Optional paw accents on section titles",
            "Steam free games gap-filler",
        ],
        "fixed": [
            "Sync enrichment loop causing runaway queue growth",
            "Backup freeze on slow or network storage",
            "Package-mode restart after backup restore",
        ],
    },
    "0.8.2": {
        "new": [
            "Delisted game protection during sync",
        ],
        "fixed": [
            "GOG downloader skips unresolvable extras gracefully",
            "Backup dialog no longer blocks startup",
            "Plugin descriptions translated in settings",
        ],
    },
    "0.8.1": {
        "fixed": [
            "Firefox cookie auth for WAL-mode profiles",
            "Plugin status refresh after login/logout",
        ],
    },
    "0.8.0": {
        "new": [
            "GOG game downloader with pause/resume and integrity checks",
            "Installer picker with DLC and extras sections",
            "Language-aware auto-selection for downloads",
            "Download settings tab",
        ],
    },
    "0.7.2": {
        "fixed": [
            "PCGamingWiki API rate limit compliance",
        ],
    },
    "0.7.1": {
        "new": [
            "Batch cover downloader (Tools menu + Settings)",
        ],
        "fixed": [
            "AVIF cover images re-downloaded every launch",
            "Store engine auth expiry handling",
            "Collection manager and grid view issues",
        ],
    },
    "0.7.0": {
        "new": [
            "Collections with import/export",
            "Delisted game detection (Steam + GOG)",
            "Steam Classic and GOG Classic themes",
            "Lutris metadata provider",
        ],
        "improved": [
            "Steam launcher detection and fallback",
            "PCGW caching and rate limits",
            "Tag chip visuals",
            "Translation updates",
        ],
    },
    "0.6.0": {
        "new": [
            "Declarative store engine with ZOOM, JAST USA, and MangaGamer",
            "SVG icon badges in all views",
            "Demo game detection",
        ],
        "improved": [
            "Content filter keyword scoring",
            "Badge density and visibility controls",
            "Translation updates",
        ],
        "fixed": [
            "Store engine metadata re-enrichment loop",
            "Badge overflow on small covers",
        ],
    },
    "0.5.1": {
        "new": [
            "Playnite bridge for remote game launching",
        ],
        "improved": [
            "Translation updates",
            "Documentation and packaging",
        ],
    },
    "0.5.0": {
        "new": [
            "First public release",
        ],
    },
}

_SUMMARY_LABELS = [("new", "New"), ("improved", "Improved"), ("fixed", "Fixed")]


def get_update_summary(version: str) -> dict[str, list[str]] | None:
    """Get the curated update summary for a specific version."""
    return UPDATE_SUMMARIES.get(version)


def format_summary_text(summary: dict[str, list[str]]) -> str:
    """Format a summary dict into plain text for tooltips.

    Skips empty categories.
    """
    parts: list[str] = []
    for key, label in _SUMMARY_LABELS:
        items = summary.get(key, [])
        if items:
            parts.append(f"{label}:")
            for item in items:
                parts.append(f"  \u2022 {item}")
    return "\n".join(parts)


def format_summary_html(summary: dict[str, list[str]]) -> str:
    """Format a summary dict into HTML for scrollable display.

    Skips empty categories.
    """
    html: list[str] = []
    for key, label in _SUMMARY_LABELS:
        items = summary.get(key, [])
        if items:
            html.append(f"<b>{label}:</b><ul>")
            for item in items:
                html.append(f"<li>{item}</li>")
            html.append("</ul>")
    return "\n".join(html)
