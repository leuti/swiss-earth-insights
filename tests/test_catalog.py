from __future__ import annotations

from swiss_earth_insights.catalog import metadata_table


def test_metadata_table_extracts_core_fields() -> None:
    item = {
        "id": "S2_TEST",
        "properties": {
            "datetime": "2025-07-01T10:00:00Z",
            "eo:cloud_cover": 3.2,
            "platform": "sentinel-2b",
            "grid:code": "MGRS-32TMT",
        },
        "assets": {"thumbnail": {"href": "https://example.test/image.jpg"}},
    }
    table = metadata_table([item])
    assert table.loc[0, "item_id"] == "S2_TEST"
    assert table.loc[0, "cloud_cover_percent"] == 3.2
    assert table.loc[0, "thumbnail_url"].endswith("image.jpg")

