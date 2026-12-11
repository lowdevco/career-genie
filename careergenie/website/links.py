"""Check that links suggested by the AI actually exist before students see them."""
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TIMEOUT = 6
LINK_TYPES = {'video', 'course', 'docs', 'article', 'practice'}
# shortcut: sites that refuse bots (403/429) count as alive, so a wrong path on such a site can slip through;
# switch to a headless browser check if that becomes a problem.
BOT_BLOCKED = {401, 403, 405, 429}
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; CareerGenie link check)', 'Accept': 'text/html,*/*'}


def is_public_url(url):
    """Only http(s) URLs whose host resolves to public addresses, so AI output cannot reach internal services."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        return False
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, None)}
    except (OSError, UnicodeError):
        return False
    return all(ipaddress.ip_address(address.split('%')[0]).is_global for address in addresses)


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_public_url(newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_PublicRedirects)


def _youtube_check_url(url):
    """YouTube answers 200 even for missing videos, so videos and playlists are checked through oEmbed."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or '').lower()
    is_video = host == 'youtu.be' or (
        host.endswith('youtube.com') and parts.path.startswith(('/watch', '/playlist', '/shorts/'))
    )
    if is_video:
        return 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(url, safe='')
    return None


def is_alive(url):
    if not is_public_url(url):
        return False
    oembed = _youtube_check_url(url)
    request = urllib.request.Request(oembed or url, headers=HEADERS)
    try:
        with _opener.open(request, timeout=TIMEOUT) as response:
            return response.status < 400
    except urllib.error.HTTPError as exc:
        return not oembed and exc.code in BOT_BLOCKED
    except Exception:
        return False


def clean_links(value, limit=4):
    """Normalise the AI's link list: valid http(s) URLs, known types, no duplicates."""
    links, seen = [], set()
    for item in value if isinstance(value, list) else []:
        if not isinstance(item, dict):
            continue
        url = str(item.get('url', '')).strip()[:500]
        if not url.startswith(('https://', 'http://')) or url in seen:
            continue
        seen.add(url)
        kind = str(item.get('type', '')).lower()
        links.append({
            'title': str(item.get('title') or url).strip()[:120],
            'url': url,
            'type': kind if kind in LINK_TYPES else 'article',
        })
    return links[:limit]


def keep_working(links):
    """Return only the links that respond, checked in parallel."""
    if not links:
        return []
    with ThreadPoolExecutor(max_workers=min(12, len(links))) as pool:
        alive = list(pool.map(is_alive, [link['url'] for link in links]))
    return [link for link, ok in zip(links, alive) if ok]
