"""Legal visual asset search & provenance tracking (Wikimedia Commons, NASA, Pexels)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import requests

from tiktok_auto.models import LicenseInfo, LicenseType

USER_AGENT = "AutomaticTikTokBeta/0.1 (legal-media-fetcher; contact: local-tool)"


@dataclass
class AssetSearchResult:
    title: str
    download_url: str
    page_url: str
    license: LicenseInfo


def search_wikimedia_commons(query: str, limit: int = 5, timeout: int = 20) -> list[AssetSearchResult]:
    """Search Wikimedia Commons for Public Domain / CC0 / CC-BY images with provenance."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": "6",
        "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
    }
    resp = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})
    results: list[AssetSearchResult] = []

    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        meta = info.get("extmetadata") or {}
        short_lic = (meta.get("LicenseShortName", {}).get("value") or "").lower()
        artist = (meta.get("Artist", {}).get("value") or "Wikimedia Commons contributor").strip()
        if "public domain" in short_lic or "pd" in short_lic:
            lic_type = LicenseType.PUBLIC_DOMAIN
        elif "cc0" in short_lic:
            lic_type = LicenseType.CC0
        elif "cc by" in short_lic or "cc-by" in short_lic:
            lic_type = LicenseType.CC_BY
        else:
            # Skip non-commercial or unclear licenses automatically
            continue

        results.append(
            AssetSearchResult(
                title=page.get("title", "Wikimedia Image"),
                download_url=info.get("url", ""),
                page_url=info.get("descriptionurl", ""),
                license=LicenseInfo(
                    license_type=lic_type,
                    source_name="Wikimedia Commons",
                    source_url=info.get("descriptionurl"),
                    attribution=f"{artist} ({short_lic.upper()}, Wikimedia Commons)",
                ),
            )
        )
    return results


def search_nasa_images(query: str, limit: int = 5, timeout: int = 20) -> list[AssetSearchResult]:
    """Search NASA Image & Video Library (public media, attribution recommended)."""
    resp = requests.get(
        "https://images-api.nasa.gov/search",
        params={"q": query, "media_type": "image"},
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    items = resp.json().get("collection", {}).get("items", [])[:limit]
    results: list[AssetSearchResult] = []
    for item in items:
        data_list = item.get("data") or []
        links = item.get("links") or []
        if not data_list or not links:
            continue
        data = data_list[0]
        href = links[0].get("href", "")
        nasa_id = data.get("nasa_id", "")
        results.append(
            AssetSearchResult(
                title=data.get("title", nasa_id),
                download_url=href,
                page_url=f"https://images.nasa.gov/details/{nasa_id}",
                license=LicenseInfo(
                    license_type=LicenseType.NASA_PUBLIC,
                    source_name="NASA Image and Video Library",
                    source_url=f"https://images.nasa.gov/details/{nasa_id}",
                    attribution=f"NASA / {data.get('center', 'Public Domain')}",
                ),
            )
        )
    return results


def search_pexels_photos(
    query: str,
    api_key: str | None = None,
    limit: int = 5,
    timeout: int = 20,
) -> list[AssetSearchResult]:
    """Search Pexels portrait photos (requires PEXELS_API_KEY env var or argument)."""
    key = api_key or os.getenv("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("PEXELS_API_KEY is not set.")

    resp = requests.get(
        "https://api.pexels.com/v1/search",
        params={"query": query, "orientation": "portrait", "per_page": limit},
        headers={"Authorization": key, "User-Agent": USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    photos = resp.json().get("photos", [])
    results: list[AssetSearchResult] = []
    for photo in photos:
        src = photo.get("src", {})
        results.append(
            AssetSearchResult(
                title=photo.get("alt") or f"Pexels {photo.get('id')}",
                download_url=src.get("large2x") or src.get("original", ""),
                page_url=photo.get("url", ""),
                license=LicenseInfo(
                    license_type=LicenseType.PEXELS,
                    source_name="Pexels",
                    source_url=photo.get("url"),
                    attribution=f"Photo by {photo.get('photographer', 'Unknown')} on Pexels",
                ),
            )
        )
    return results


def download_asset(result: AssetSearchResult, dest_path: Path, timeout: int = 30) -> Path:
    """Download a verified legal asset and save a sidecar `.license.json` file."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(result.download_url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    resp.raise_for_status()
    dest_path.write_bytes(resp.content)
    sidecar = dest_path.with_suffix(dest_path.suffix + ".license.json")
    sidecar.write_text(result.license.model_dump_json(indent=2), encoding="utf-8")
    return dest_path
