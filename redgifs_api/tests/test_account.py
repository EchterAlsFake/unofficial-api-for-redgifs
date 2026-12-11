"""Opt-in live account checks using cookies from the user's signed-in Brave profile."""
import os

import pytest
from base_api import LoginFailed

from redgifs_api import Collection, Image, User, Video
from .conftest import collect


@pytest.mark.skipif(os.environ.get("REDGIFS_LIVE_ACCOUNT") != "1",
                    reason="Set REDGIFS_LIVE_ACCOUNT=1 to use the signed-in Brave profile")
async def test_brave_account(client):
    import browser_cookie3

    account = client.get_account(browser_cookie3.brave(domain_name="redgifs.com"))
    await account.verify_session()
    for media_type in ("all", "gif", "image"):
        media = await collect(account.get_favorites(media_type=media_type, count=10))
        for item in media:
            assert type(item) is {1: Video, 2: Image}[item.media_type]
            if media_type != "all":
                assert type(item) is (Image if media_type == "image" else Video)

    folders = await collect(account.get_collections(pages="all"))
    for folder in folders:
        assert isinstance(folder, Collection)
        for item in await collect(folder.items()):
            assert type(item) is {1: Video, 2: Image}[item.media_type]

    following = await collect(account.get_subscriptions(pages="all", count=2))
    baseline = await account._reader.get("v2/me/following?page=1&count=100")
    assert len(following) == baseline["total"]
    assert [user.username for user in following[:100]] == [u["username"].lower() for u in baseline["items"]]
    assert all(type(user) is User for user in following)
    assert len({user.username for user in following}) == len(following)
    assert not await collect(account.get_subscriptions(start_page=len(following) + 2))
    assert not client.core.session.cookies.get("refresh_token")
    assert all(cookie.domain.lstrip(".") == "auth2.redgifs.com"
               for cookie in account.copy_session_cookies())
    account.clear_session()
    with pytest.raises(LoginFailed):
        await account.verify_session()

async def test_resolve_both_media_types(client):
    from .conftest import IMAGE_ID, VIDEO_IDS

    assert type(await client.get_media(VIDEO_IDS[0])) is Video
    image = await client.get_media(IMAGE_ID, load_html=True)
    assert type(image) is Image and image.title
    owner = await image.get_author()
    for media in await collect(owner.items(count=10)):
        assert type(media) is {1: Video, 2: Image}[media.media_type]
