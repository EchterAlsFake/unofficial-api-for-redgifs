# 1.3.0 — 2026-12-24

- Read available feed metadata, including author, dimensions, duration, views, likes, tags and thumbnails, before resolving playback URLs. The detail loader still validates media identity and type.
- Requires `eaf-base-api>=5.1.0`.

# 1.2.0

Read liked GIFs and images, saved collections and followed creators with Client.get_account(). Client.get_media() resolves either media type, and User.items() lists mixed profile media. The live account checks use an opt-in Brave session.

# 1.1.0

Release 1.1.0

Update pagination handling, validation, and documentation.

Changes since v1.0.0:

```text
README.md                     |  14 +++
 pyproject.toml                |   4 +-
 redgifs_api/api.py            | 283 +++++++++++++++++++++++++++++++++---------
 redgifs_api/modules/consts.py |   3 +-
 4 files changed, 241 insertions(+), 63 deletions(-)
```

