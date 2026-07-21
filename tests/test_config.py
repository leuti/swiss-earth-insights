from swiss_earth_insights.config import default_settings


def test_official_current_endpoints_are_configured() -> None:
    settings = default_settings()
    assert settings.stac_url == "https://stac.dataspace.copernicus.eu/v1"
    assert "swissboundaries3d_2026-01" in settings.boundaries_url
    assert settings.collection == "sentinel-2-l2a"

