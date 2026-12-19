def make_transfer_request(code="200000005e", appearance_extras=None):
    appearance_base = {
        "APPEARANCE_TRANSPARENCY": 0,
        "APPEARANCE_COLOUR": "",
        "APPEARANCE_TEXT_FAMILY": "",
        "APPEARANCE_TEXT_STYLE": "",
        "APPEARANCE_TEXT_SIZE": 0,
        "APPEARANCE_TEXT_COLOUR": "",
        "APPEARANCE_TOOLBAR_COLOUR": "",
        "APPEARANCE_TOOLBAR_FIRST": False,
        "APPEARANCE_TOOLBAR_PREVIOUS": True,
        "APPEARANCE_TOOLBAR_FAVOURITE": True,
        "APPEARANCE_TOOLBAR_SHARE": True,
        "APPEARANCE_TOOLBAR_RANDOM": True,
        "APPEARANCE_TOOLBAR_SEQUENTIAL": False,
    }
    if appearance_extras:
        appearance_base.update(appearance_extras)

    return {
        "code": code,
        "settings": [
            _make_widget_settings(12, appearance_base),
            _make_widget_settings(13, appearance_base),
        ],
        "current": [
            {"digest": "bb4685f4", "widget_id": 12},
            {"digest": "1a2dbc82", "widget_id": 13},
        ],
        "previous": [
            {
                "content_type": 1,
                "digest": "1624c314",
                "navigation": 1,
                "widget_id": 12,
            },
            {
                "content_type": 1,
                "digest": "1624c314",
                "navigation": 2,
                "widget_id": 13,
            },
        ],
        "favourite": [
            {"digest": "bb4685f4", "navigation": 1},
            {"digest": "1a2dbc82", "navigation": 2},
        ],
    }


def _make_widget_settings(widget_id, appearance):
    return {
        "quotations": {
            "CONTENT_ADD_TO_PREVIOUS_ALL": True,
            "CONTENT_ALL": True,
            "CONTENT_AUTHOR": False,
            "CONTENT_AUTHOR_NAME": "",
            "CONTENT_FAVOURITES": False,
            "CONTENT_SEARCH": False,
            "CONTENT_SEARCH_COUNT": 0,
            "CONTENT_SEARCH_TEXT": "",
        },
        "appearance": dict(appearance),
        "schedule": {
            "EVENT_NEXT_RANDOM": False,
            "EVENT_NEXT_SEQUENTIAL": True,
            "EVENT_DISPLAY_WIDGET": False,
            "EVENT_DISPLAY_WIDGET_AND_NOTIFICATION": True,
            "EVENT_DAILY": False,
            "EVENT_DEVICE_UNLOCK": False,
            "EVENT_DAILY_MINUTE": 0,
            "EVENT_DAILY_HOUR": 0,
        },
        "widget_id": widget_id,
    }
