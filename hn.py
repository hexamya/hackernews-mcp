"""Read-only clients for public Hacker News data."""
import asyncio
import html
import re
import time
from typing import Literal
from datetime import datetime, timezone
import httpx

FIREBASE = 'https://hacker-news.firebaseio.com/v0'
ALGOLIA = 'https://hn.algolia.com/api/v1'
Feed = Literal['top', 'new', 'best', 'ask', 'show', 'job']
Kind = Literal['story', 'comment', 'ask_hn', 'show_hn', 'job']


def plain(value, max_chars=3000):
    return html.unescape(re.sub(r'<[^>]+>', ' ', value or '')).strip()[:max_chars]


def compact(item):
    result = {k: item[k] for k in ('id', 'type', 'by', 'score', 'time', 'url', 'descendants', 'parent') if k in item}
    if 'id' in item:
        result['hn_url'] = f"https://news.ycombinator.com/item?id={item['id']}"
    if item.get('time'):
        result['created_at'] = datetime.fromtimestamp(item['time'], timezone.utc).isoformat()
    for k in ('title', 'text'):
        if item.get(k): result[k] = plain(item[k])
    return result


async def get(client, url, params=None):
    response = await client.get(url, params=params)
    response.raise_for_status()
    return response.json()


async def item(client, item_id):
    data = await get(client, f'{FIREBASE}/item/{int(item_id)}.json')
    return data if isinstance(data, dict) and not data.get('deleted') and not data.get('dead') else None


async def feed(client, category: Feed='top', limit=20):
    if category not in ('top','new','best','ask','show','job'): raise ValueError('Invalid feed')
    limit = max(1, min(50, limit))
    ids = await get(client, f'{FIREBASE}/{category}stories.json') or []
    result = []
    for offset in range(0, min(len(ids), limit + 20), 10):
        batch = await asyncio.gather(*(item(client, i) for i in ids[offset:offset+10]))
        result.extend(compact(x) for x in batch if x)
        if len(result) >= limit: break
    return result[:limit]


async def search(client, query, kind: Kind='story', days=7, limit=20, sort='relevance', min_points=0):
    if kind not in ('story','comment','ask_hn','show_hn','job'): raise ValueError('Invalid kind')
    if sort not in ('relevance','newest'): raise ValueError('Invalid sort')
    days = max(0, min(3650, days))
    filters = []
    if days: filters.append(f'created_at_i>{int(time.time())-days*86400}')
    if min_points: filters.append(f'points>={max(0,min_points)}')
    params = {'query': query[:500], 'tags':kind, 'hitsPerPage':max(1,min(50,limit))}
    if filters: params['numericFilters'] = ','.join(filters)
    data = await get(client, f'{ALGOLIA}/'+('search_by_date' if sort=='newest' else 'search'), params)
    rows = []
    for h in data.get('hits', []):
        row = {k:h[k] for k in ('objectID','author','points','num_comments','created_at','url','story_id','story_url') if h.get(k) is not None}
        for k in ('title','story_title','story_text','comment_text'):
            if h.get(k): row[k] = plain(h[k])
        if h.get('objectID'): row['hn_url'] = f"https://news.ycombinator.com/item?id={h['objectID']}"
        rows.append(row)
    return {'total_hits':data.get('nbHits'), 'hits':rows}


async def thread(client, item_id, max_comments=30, max_depth=3):
    root = await item(client, item_id)
    if not root: raise ValueError('Item not found or removed')
    max_comments = max(0,min(100,max_comments))
    max_depth = max(0,min(8,max_depth))
    queue = [(i,1) for i in root.get('kids', [])][:max_comments] if max_depth else []
    comments, seen = [], {item_id}
    while queue and len(comments)<max_comments:
        batch, queue = queue[:10], queue[10:]
        children = await asyncio.gather(*(item(client,i) for i,d in batch))
        for (i,d), child in zip(batch,children):
            if i in seen or not child: continue
            seen.add(i)
            comments.append({**compact(child),'depth':d})
            if len(comments)>=max_comments: break
            if d<max_depth:
                queue.extend((k,d+1) for k in child.get('kids',[])[:max_comments] if k not in seen)
    return {'item':compact(root), 'comments':comments, 'returned_comments':len(comments), 'limits':{'max_comments':max_comments,'max_depth':max_depth}, 'note':'Bounded breadth-first sample, not necessarily all comments.'}
