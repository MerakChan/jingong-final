import json
import logging
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List
from urllib.parse import quote

import httpx
import asyncio
from playwright.sync_api import sync_playwright

from backend.core.config import settings

logger = logging.getLogger(__name__)


async def fetch_xhs_notes(keyword: str) -> List[Dict[str, Any]]:
    kw = str(keyword or '').strip()
    if not kw:
        return []

    url = f'https://www.xiaohongshu.com/search_result?keyword={quote(kw)}&source=web_explore_feed'
    logger.info('Fetching XHS search URL: %s', url)

    storage_state_path = Path(settings.xhs_storage_state_path)
    if storage_state_path.exists():
        notes = await _fetch_with_playwright(kw, url, storage_state_path)
        if notes:
            return notes
        logger.warning('Playwright XHS fetch returned no notes, falling back to anonymous HTTP fetch')
    else:
        logger.info('XHS storage state file not found: %s', storage_state_path)

    notes = await _fetch_with_http(kw, url)
    if notes:
        return notes

    return _generate_mock_data(kw)


async def _fetch_with_playwright(keyword: str, url: str, storage_state_path: Path) -> List[Dict[str, Any]]:
    return await asyncio.to_thread(_fetch_with_playwright_sync, keyword, url, storage_state_path)


def _fetch_with_playwright_sync(keyword: str, url: str, storage_state_path: Path) -> List[Dict[str, Any]]:
    browser = None
    context = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=settings.xhs_playwright_headless)
            context = browser.new_context(
                storage_state=str(storage_state_path),
                viewport={'width': 1440, 'height': 1080},
                user_agent=(
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/124.0.0.0 Safari/537.36'
                ),
                locale='zh-CN',
            )
            page = context.new_page()
            page.goto(url, wait_until='domcontentloaded', timeout=20000)
            page.wait_for_timeout(settings.xhs_wait_after_load_ms)
            page.mouse.wheel(0, 1200)
            page.wait_for_timeout(800)
            html = page.content()
            notes = _extract_notes_from_html(html, keyword)
            if notes:
                logger.info('Fetched %s xiaohongshu notes via Playwright. keyword=%s', len(notes), keyword)
                return notes[:15]

            lowered = html.lower()
            flags = []
            if 'captcha' in lowered or '验证' in html:
                flags.append('captcha')
            if '__initial_state__' in lowered:
                flags.append('has_initial_state')
            if 'noteid' in lowered or 'note_id' in lowered:
                flags.append('has_noteid')
            logger.warning('No XHS notes found via Playwright (%s)', ', '.join(flags) or 'no_markers')
            return []
    except Exception as exc:
        logger.warning('Playwright XHS fetch failed: %s', exc)
        return []


async def _fetch_with_http(keyword: str, url: str) -> List[Dict[str, Any]]:
    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        ),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh-Hans;q=0.9',
        'Cache-Control': 'no-cache',
        'Pragma': 'no-cache',
        'Referer': 'https://www.xiaohongshu.com/',
    }

    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers, trust_env=False) as client:
            resp = await client.get(url)
        if resp.status_code != 200:
            logger.warning('XHS search failed with status %s, falling back to mock data', resp.status_code)
            return []

        html = resp.text
        notes = _extract_notes_from_html(html, keyword)
        if notes:
            logger.info('Fetched %s xiaohongshu notes via HTTP. keyword=%s', len(notes), keyword)
            return notes[:15]

        flags = []
        lowered = html.lower()
        if 'captcha' in lowered or '验证' in html:
            flags.append('captcha')
        if '__initial_state__' in lowered:
            flags.append('has_initial_state')
        if 'noteid' in lowered or 'note_id' in lowered:
            flags.append('has_noteid')
        logger.warning('No XHS notes found in response (%s), falling back to mock data', ', '.join(flags) or 'no_markers')
        return []
    except Exception as exc:
        logger.warning('Fetch xiaohongshu notes failed: %s, using mock data', exc)
        return []


def _extract_notes_from_html(html: str, keyword: str) -> List[Dict[str, Any]]:
    states = _extract_state_candidates(html)
    for state in states:
        notes = _collect_notes_from_state(state, keyword)
        if notes:
            return notes

    notes = _extract_note_cards(html, keyword)
    if notes:
        return notes

    patterns = [
        re.compile(
            r'"note_id":"(?P<id>[^"]+)".{0,1200}?"display_title":"(?P<title>[^"]+)".{0,2000}?"(?:desc|display_desc|displayDesc)":"(?P<desc>[^"]*)"(?:.{0,400}?"(?:liked_count|likedCount|likeCount)":"?(?P<liked>[0-9\.w万]+)"?)?',
            re.S,
        ),
        re.compile(
            r'"noteId":"(?P<id>[^"]+)".{0,1200}?"(?:displayTitle|title)":"(?P<title>[^"]+)".{0,2000}?"(?:desc|displayDesc)":"(?P<desc>[^"]*)"(?:.{0,400}?"(?:likedCount|liked_count|likeCount)":"?(?P<liked>[0-9\.w万]+)"?)?',
            re.S,
        ),
    ]
    notes = []
    seen = set()
    for pattern in patterns:
        for match in pattern.finditer(html):
            note_id = match.group('id')
            if note_id in seen:
                continue
            seen.add(note_id)
            notes.append(
                {
                    'platform': 'xiaohongshu',
                    'keyword': keyword,
                    'note_id': note_id,
                    'title': _clean_text(match.group('title'))[:100],
                    'content': _clean_text(match.group('desc'))[:200],
                    'like_count': _parse_count(match.group('liked')),
                    'comment_count': 0,
                    'share_count': 0,
                    'publish_time': datetime.now(timezone.utc).isoformat(),
                    'comments': _mock_comments(),
                    'data_origin': 'live',
                    'link': f'https://www.xiaohongshu.com/explore/{note_id}',
                }
            )
    return notes


def _extract_state_candidates(html: str) -> List[Any]:
    states = []
    for marker in ('window.__INITIAL_STATE__', '__INITIAL_STATE__', 'window.__INITIAL_DATA__'):
        payload = _extract_assigned_json(html, marker)
        if payload:
            try:
                states.append(json.loads(payload))
            except json.JSONDecodeError:
                pass
    return states


def _extract_assigned_json(html: str, marker: str) -> str:
    idx = html.find(marker)
    if idx == -1:
        return ''
    brace_start = html.find('{', idx)
    if brace_start == -1:
        return ''
    return _extract_balanced_braces(html, brace_start)


def _extract_balanced_braces(text: str, brace_start: int) -> str:
    depth = 0
    in_string = False
    escape = False
    for pos in range(brace_start, len(text)):
        char = text[pos]
        if escape:
            escape = False
            continue
        if char == '\\':
            escape = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
            if depth == 0:
                return text[brace_start:pos + 1]
    return ''


def _collect_notes_from_state(state: Any, keyword: str) -> List[Dict[str, Any]]:
    notes = []
    seen = set()

    try:
        search = state.get('search') or {}
        feeds = (search.get('feeds') or {}).get('value') or []
    except Exception:
        feeds = []

    if isinstance(feeds, list):
        for item in feeds:
            note = _normalize_note(item, keyword)
            if not note or note['note_id'] in seen:
                continue
            seen.add(note['note_id'])
            notes.append(note)

    if notes:
        return notes

    for candidate in _walk_candidates(state):
        note = _normalize_note(candidate, keyword)
        if not note:
            continue
        note_id = note['note_id']
        if note_id in seen:
            continue
        seen.add(note_id)
        notes.append(note)
    return notes


def _extract_note_cards(html: str, keyword: str) -> List[Dict[str, Any]]:
    notes = []
    seen = set()
    for key in ('"note_card":{', '"noteCard":{'):
        start = 0
        while True:
            idx = html.find(key, start)
            if idx == -1:
                break
            brace_start = html.find('{', idx)
            if brace_start == -1:
                break
            block = _extract_balanced_braces(html, brace_start)
            start = brace_start + 1
            if not block:
                continue
            try:
                note_card = json.loads(block)
            except json.JSONDecodeError:
                continue
            note = _normalize_note({'note_card': note_card}, keyword)
            if not note or note['note_id'] in seen:
                continue
            seen.add(note['note_id'])
            notes.append(note)
    return notes


def _walk_candidates(node: Any) -> Iterator[Dict[str, Any]]:
    if isinstance(node, dict):
        if _looks_like_note(node):
            yield node
        for value in node.values():
            yield from _walk_candidates(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_candidates(item)


def _looks_like_note(node: Dict[str, Any]) -> bool:
    if 'note_card' in node or 'noteCard' in node:
        return True
    keys = set(node.keys())
    return bool({'noteId', 'note_id'} & keys) or (('display_title' in keys or 'displayTitle' in keys or 'title' in keys) and ('desc' in keys or 'display_desc' in keys or 'displayDesc' in keys))


def _normalize_note(node: Dict[str, Any], keyword: str) -> Dict[str, Any] | None:
    source = node.get('note_card') or node.get('noteCard') or node
    interact = source.get('interact_info') or source.get('interactInfo') or {}

    note_id = str(
        source.get('note_id')
        or source.get('noteId')
        or node.get('note_id')
        or node.get('noteId')
        or node.get('id')
        or ''
    ).strip()
    title = _clean_text(source.get('display_title') or source.get('displayTitle') or source.get('title') or node.get('displayTitle') or node.get('title') or '')
    content = _clean_text(source.get('desc') or source.get('display_desc') or source.get('displayDesc') or source.get('content') or node.get('displayDesc') or node.get('desc') or '')
    if not note_id or not title:
        return None

    like_count = _parse_count(interact.get('liked_count') or interact.get('likedCount') or source.get('liked_count') or source.get('likedCount') or source.get('likeCount') or 0)
    comment_count = _parse_count(interact.get('comment_count') or interact.get('commentCount') or source.get('comment_count') or source.get('commentCount') or source.get('commentsCount') or 0)
    share_count = _parse_count(interact.get('share_count') or interact.get('shareCount') or source.get('share_count') or source.get('shareCount') or source.get('sharesCount') or 0)
    publish_time = str(source.get('publish_time') or source.get('time') or source.get('last_update_time') or datetime.now(timezone.utc).isoformat())

    return {
        'platform': 'xiaohongshu',
        'keyword': keyword,
        'note_id': note_id,
        'title': title[:100],
        'content': content[:200],
        'like_count': like_count,
        'comment_count': comment_count,
        'share_count': share_count,
        'publish_time': publish_time,
        'comments': _mock_comments(),
        'data_origin': 'live',
        'link': f'https://www.xiaohongshu.com/explore/{note_id}',
    }


def _parse_count(raw: Any) -> int:
    text = str(raw or '').strip().lower().replace(',', '')
    if not text:
        return 0
    text = text.replace('万', 'w')
    if text.endswith('w'):
        try:
            return int(float(text[:-1]) * 10000)
        except ValueError:
            return 0
    match = re.search(r'(\d+(?:\.\d+)?)', text)
    if not match:
        return 0
    try:
        return int(float(match.group(1)))
    except ValueError:
        return 0


def _generate_mock_data(keyword: str) -> List[Dict[str, Any]]:
    titles = [
        f'零添加测评 | {keyword}值得买吗',
        f'厨房回购清单 | {keyword}使用心得',
        f'{keyword}开箱分享，配料表到底干不干净',
        f'凉拌菜用什么更香？{keyword}实测记录',
        f'减盐调味怎么选？{keyword}对比体验',
        f'{keyword}做红烧好不好吃',
        f'有机调味推荐 | {keyword}口感分析',
        f'{keyword}值不值得囤货',
    ]
    contents = [
        '配料表比较干净，适合关注零添加和健康饮食的人群。',
        '口感偏鲜，凉拌和热炒都比较稳，属于家里会回购的类型。',
        '价格略高，但整体体验不错，适合做厨房升级尝试。',
        '评论区对健康、减盐和配料表的关注度都比较高。',
    ]

    notes = []
    for index, title in enumerate(titles, start=1):
        likes = random.randint(500, 15000)
        comments_count = int(likes * random.uniform(0.12, 0.36))
        shares_count = int(likes * random.uniform(0.06, 0.18))
        note_id = f'mock-{index}'
        notes.append(
            {
                'platform': 'xiaohongshu',
                'keyword': keyword,
                'note_id': note_id,
                'title': title,
                'content': random.choice(contents),
                'like_count': likes,
                'comment_count': comments_count,
                'share_count': shares_count,
                'publish_time': (datetime.now(timezone.utc) - timedelta(days=random.randint(0, 15))).isoformat(),
                'comments': _mock_comments(),
                'data_origin': 'mock',
                'link': f'https://www.xiaohongshu.com/explore/{note_id}',
            }
        )

    logger.info('Generated %s mock xiaohongshu notes for keyword=%s', len(notes), keyword)
    return notes


def _mock_comments() -> List[str]:
    return random.sample(
        [
            '这个零添加方向挺有吸引力，评论区也很关注。',
            '价格有点高，但如果配料表干净的话可以接受。',
            '适合做厨房长期回购，味道比较稳。',
            '做菜和凉拌都能用，整体反馈偏正面。',
            '如果促销力度再大一些，转化可能会更好。',
        ],
        k=3,
    )


def _clean_text(value: Any) -> str:
    text = re.sub(r'<[^>]+>', '', str(value or ''))
    text = text.replace('\\n', ' ').replace('\\t', ' ').replace('&nbsp;', ' ')
    return re.sub(r'\s+', ' ', text).strip()



