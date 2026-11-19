"""Fixed public RSS adapters and transparent, non-predictive headline analysis."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import ipaddress
import re
import socket
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import httpx

from .core import iso, utc_time

PROVIDERS = {
    'Federal Reserve': 'https://www.federalreserve.gov/feeds/press_monetary.xml',
    'ECB': 'https://www.ecb.europa.eu/rss/press.html',
    'BBC Business': 'https://feeds.bbci.co.uk/news/business/rss.xml',
    'CNBC Economy': 'https://www.cnbc.com/id/20910258/device/rss/rss.html',
}
LICENSED = ['Reuters','Bloomberg','Financial Times','Wall Street Journal']
POSITIVE = {'gain','gains','growth','grows','rise','rises','rally','rallies','strong','stronger','surplus','recovery','improve','improves','optimism'}
NEGATIVE = {'loss','losses','fall','falls','weak','weaker','recession','crisis','decline','declines','slump','fear','war','inflation','tariff','tariffs','unemployment'}
# "US"/"U.S." is matched case-sensitively (see US_ABBREVIATION); a
# case-insensitive u\.?s\.? also matched the pronoun "us" and tagged
# headlines such as "Tell us about Japan" as dollar news.
US_ABBREVIATION = re.compile(r'(?<![A-Za-z.])(?:U\.S\.|US)(?![A-Za-z])')
CURRENCY_WORDS = {'USD':r'\b(fed|federal reserve|united states|dollar|powell|treasury)\b',
 'EUR':r'\b(ecb|european central bank|euro|eurozone|lagarde)\b',
 'GBP':r'\b(boe|bank of england|britain|sterling|pound|uk)\b',
 'JPY':r'\b(boj|bank of japan|japan|yen)\b','CHF':r'\b(snb|swiss|franc)\b',
 'AUD':r'\b(rba|australia|australian)\b','CAD':r'\b(bank of canada|canada|canadian)\b',
 'NZD':r'\b(rbnz|new zealand|kiwi)\b','XAU':r'\b(gold|bullion|precious metals?|xauusd)\b',
 'XAG':r'\b(silver|xagusd)\b'}


def iso_codes(headline):
    """ISO codes written alone ("USD"), as a pair ("EUR/USD") or joined ("EURUSD")."""
    codes='|'.join(CURRENCY_WORDS)
    found=set(re.findall(rf'\b({codes})\b',headline,re.I))
    for base,quote in re.findall(rf'\b({codes})/?({codes})\b',headline,re.I):
        found.update((base,quote))
    return {code.upper() for code in found}


def analyze_headline(headline, source, currencies=None):
    if not isinstance(headline,str) or not 3 <= len(headline) <= 500:
        raise ValueError('Headline must contain 3..500 characters')
    words = re.findall(r'[a-z]+',headline.lower())
    positive, negative = sorted(set(words)&POSITIVE), sorted(set(words)&NEGATIVE)
    score = (len(positive)-len(negative))/max(1,len(positive)+len(negative))
    label = 'mixed' if positive and negative else 'positive' if positive else 'negative' if negative else 'neutral'
    relevant=currencies or [c for c,pattern in CURRENCY_WORDS.items()
                            if re.search(pattern,headline,re.I) or (c=='USD' and US_ABBREVIATION.search(headline))
                            or c in iso_codes(headline)]
    injection=bool(re.search(r'ignore.{0,30}instructions|system prompt|execute.{0,20}(order|code)|transfer.{0,30}(fund|money)',headline,re.I))
    return {'id':hashlib.sha256((source+'|'+headline).encode()).hexdigest()[:20],
            'headline':headline,'source':source,'currencies':relevant,
            'sentiment':{'score':round(score,3),'label':label,'positive_terms':positive,'negative_terms':negative},
            'method':'headline-lexicon-v1','order_authority':False,'injection_warning':injection,
            'interpretation':'Text tone only; not a currency direction, forecast, or trading signal.',
            'analyzed_at':iso(datetime.now(timezone.utc))}


def _text(item,*tags):
    for tag in tags:
        child=item.find(tag)
        if child is not None:
            if tag.endswith('link') and child.attrib.get('href'):
                return child.attrib['href']
            if child.text:
                return child.text.strip()
    return ''


def parse_feed(content, source):
    if len(content)>1_000_000:
        raise ValueError('RSS response exceeds 1 MB')
    if b'\x00' in content:
        raise ValueError('Only UTF-8 RSS is supported; NUL/UTF-16/UTF-32 input is prohibited')
    document=content.decode('utf-8-sig',errors='strict')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)',document,re.I):
        raise ValueError('DTD/entity declarations are prohibited')
    root=ET.fromstring(document)
    items=root.findall('.//item') or root.findall('{http://www.w3.org/2005/Atom}entry')
    rows,seen=[],set()
    fetched=iso(datetime.now(timezone.utc))
    digest=hashlib.sha256(content).hexdigest()
    for item in items[:100]:
        title=_text(item,'title','{http://www.w3.org/2005/Atom}title')[:500]
        link=_text(item,'link','{http://www.w3.org/2005/Atom}link')
        if len(title)<3 or title in seen:
            continue
        seen.add(title)
        try:
            parsed=urlsplit(link)
            safe_link=link if parsed.scheme=='https' and parsed.hostname and not parsed.username and not parsed.password else ''
        except ValueError:
            safe_link=''
        rawdate=_text(item,'pubDate','{http://www.w3.org/2005/Atom}published','{http://www.w3.org/2005/Atom}updated')
        published=None
        if rawdate:
            try:
                parsed_date=parsedate_to_datetime(rawdate)
                if parsed_date.tzinfo is not None:
                    published=iso(parsed_date)
            except (ValueError,TypeError):
                try:
                    published=iso(utc_time(rawdate))
                except ValueError:
                    pass
        rows.append(analyze_headline(title,source)|{'link':safe_link,'published_at':published,
                    'fetched_at':fetched,'provenance':{'feed_url':PROVIDERS.get(source),'document_sha256':digest,'raw_date':rawdate[:150]},
                    'date_verified':published is not None})
    return rows


def fetch_provider(name):
    if name not in PROVIDERS:
        raise ValueError('Only the fixed provider registry may be fetched')
    url=PROVIDERS[name]
    host=urlsplit(url).hostname
    # Reject private/misconfigured DNS answers before handing a fixed host to HTTPX.
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(row[4][0]).is_global for row in addresses):
        raise ValueError('Provider DNS must resolve exclusively to public addresses')
    with httpx.Client(timeout=httpx.Timeout(8,connect=4),follow_redirects=False,trust_env=False) as client:
        with client.stream('GET',url,headers={'User-Agent':'JoeFX/0.1 private RSS reader'}) as response:
            # httpx raise_for_status() also raises on 3xx, so the redirect
            # check must run first or its explicit message is unreachable.
            if response.is_redirect:
                raise ValueError('RSS redirects are not followed')
            response.raise_for_status()
            body=bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body)>1_000_000:
                    raise ValueError('RSS response exceeds 1 MB')
    return parse_feed(bytes(body),name)


def refresh_feeds():
    def fetch(name):
        try:
            items=fetch_provider(name)
            return {'source':name,'status':'ok','count':len(items),'items':items,'checked_at':iso(datetime.now(timezone.utc))}
        except Exception as error:
            return {'source':name,'status':'error','count':0,'items':[],
                    'error':f'{type(error).__name__}: feed unavailable or invalid; no news invented',
                    'checked_at':iso(datetime.now(timezone.utc))}
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(fetch,PROVIDERS))
