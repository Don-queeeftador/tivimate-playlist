# TiviMate playlist

Free public TV channels in one list, tested every day. Channels that stop working are removed, and return if they come back. Each channel is listed once, using the best copy that works. The Anime, Animation and Kids groups are English only. National US news channels are in one group (`usnews.py` has that list). Channels that show films and series made in Africa are in one group (`african.m3u` has that list). The World groups only cover the USA, the UK and Canada; France and Switzerland have their own groups. Film and series channels have one group per country (`films.py`, with extra French links in `french.m3u`). Free channels that only play in the US are listed in `usonly.py`, with their group, guide and logo. Only channels in French or English are listed, and channels from some parts of the world are left out of every group. `regions.py` has both lists. Channels that show a stand-in picture instead of programmes, such as a holiday fireplace, are hidden until it ends (`placeholder.py`).

**Link for TiviMate:** `https://raw.githubusercontent.com/Don-queeeftador/tivimate-playlist/main/TiviMate_Playlist.m3u`

- `REPORT.md`: what worked and what was removed in the last check
- To run a check now: **Actions** > **Test channels and update playlist** > **Run workflow**

## TV guide

The playlist links to its own guide, so TiviMate can load it without extra setup. It is rebuilt every night and refreshed every six hours. `EPG.md` shows which channels have a schedule. If TiviMate asks for a guide link, use:

`https://raw.githubusercontent.com/Don-queeeftador/tivimate-playlist/epg/guide.xml.gz`

Channels that no ready-made guide covers are looked up each night with [iptv-org/epg](https://github.com/iptv-org/epg). It runs in its own step (`collect.py`) with read-only access, locked to one version.

Guide data: [i.mjh.nz](https://github.com/matthuisman/i.mjh.nz), epgshare01.online, epg.pw, broadcastatlas.com, epg.kanya.io. Channel details: [iptv-org/database](https://github.com/iptv-org/database).

Channel links come from [iptv-org/iptv](https://github.com/iptv-org/iptv) and [Free-TV/IPTV](https://github.com/Free-TV/IPTV). Free sports and music channels also come straight from Pluto TV's and Samsung TV Plus's own channel lists, through [i.mjh.nz](https://github.com/matthuisman/i.mjh.nz).

## How the TV guide stays right

The guide is rebuilt many times a day (`guide.yml`). `match.py` decides which guide belongs to which channel: by a channel number in the link, by the service and country the link was made for, and by how many guides agree on what is on. Schedules that have run out are not used. Channels that share a name with a different channel are listed in `NOGUIDE` in `epg.py`.
