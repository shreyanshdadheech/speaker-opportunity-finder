import re, sys, html
for path in sys.argv[1:]:
    try: t = open(path, encoding='utf-8', errors='ignore').read()
    except Exception as e:
        print('ERR', path, e); continue
    t = re.sub(r'<script.*?</script>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S | re.I)
    links = sorted(set(re.findall(
        r'(https?://(?:sessionize\.com/[a-z0-9][^"\'<> ]*|docs\.google\.com/forms[^"\'<> ]*|whova\.com[^"\'<> ]*|forms\.gle[^"\'<> ]*|[a-z0-9.-]*airtable[^"\'<> ]*|[a-z0-9.-]*typeform[^"\'<> ]*))', t, flags=re.I)))
    txt = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    txt = re.sub(r'\s+', ' ', txt)
    print('##########', path)
    seen = set()
    for m in re.findall(r'[^.!?]{0,130}(?:deadline|submissions? close|closes on|call for (?:speakers?|talks?|papers?|proposals?|sessions?|abstracts?) (?:is|are|opens?|closes?)|submit by|last date to submit|extended to|now closed|now open)[^.!?]{0,160}[.!?]', txt, flags=re.I)[:10]:
        s = m.strip()[:300]
        if s.lower() not in seen:
            seen.add(s.lower()); print('  DATE>', s)
    cal = sorted(set(re.findall(r'[^.!?]{0,70}(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:st|nd|rd|th)?,?\s*20\d\d[^.!?]{0,50}', txt)))
    for m in cal[:10]: print('  CAL >', m.strip()[:190])
    for l in links[:8]: print('  LINK>', l)
