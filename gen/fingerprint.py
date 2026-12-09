"""Content fingerprint of a built page, used for sitemap <lastmod> and IndexNow.

Only what a reader or search engine would call the page's content counts: the title, the meta
description, structured data, and the visible text and link targets of the body. Shared chrome
(head assets, header, footer, scripts, styles, icons) is ignored, so a site-wide template or
favicon change does not make 11,000 pages look "updated".

Map planners are the exception: their content is the app and its embedded park data, so the
whole <body>, scripts included, is fingerprinted."""
import hashlib, re

_TITLE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
_DESC = re.compile(r'<meta name="description" content="([^"]*)"', re.I)
_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S | re.I)
_BODY = re.compile(r"<body[^>]*>(.*)</body>", re.S | re.I)
_DROP = re.compile(r"<(script|style|svg|header|footer|nav|noscript)\b.*?</\1>", re.S | re.I)
_HREF = re.compile(r'\bhref=(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', re.I)
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def fingerprint(html, path=""):
    title = " ".join(_TITLE.findall(html)[:1])
    desc = " ".join(_DESC.findall(html)[:1])
    ld = "".join(_LD.findall(html))
    m = _BODY.search(html)
    body = m.group(1) if m else html
    if path.endswith("/map/"):
        main = body
    else:
        body = _DROP.sub(" ", body)
        links = " ".join(a or b or c for a, b, c in _HREF.findall(body))
        main = _WS.sub(" ", _TAG.sub(" ", body)) + "\n" + links
    return hashlib.sha1("\n".join((title, desc, ld, main)).encode("utf-8", "ignore")).hexdigest()[:16]
