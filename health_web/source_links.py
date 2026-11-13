"""Stable presentation deduplication by document URL, not source-record ID."""
from urllib.parse import urlsplit, urlunsplit


def document_key(source):
    url=source.get('url','').strip()
    if not url:return ('id',source.get('id'))
    parts=urlsplit(url)
    return ('url',urlunsplit((parts.scheme.lower(),parts.netloc.lower(),parts.path.rstrip('/'),parts.query,'')))


def unique_sources(refs):
    seen=set();result=[]
    for source in refs:
        key=document_key(source)
        if key not in seen:
            seen.add(key);result.append(source)
    return result
