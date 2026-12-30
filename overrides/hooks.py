"""사이트에 보일 때만 붙이는 모양. study-cs의 Markdown은 고치지 않는다.

- 노트: 제목 위에 분야, 아래에 핵심어를 넣고 '핵심'과 '면접 꼬리 질문'을 상자로 묶는다.
- 기업 사례: 제목 아래의 기울임 글이 핵심어 자리를 대신한다.
- 목차: 줄 전체를 누를 수 있는 목록으로 바꾼다.
- 공통: 줄이 바뀔 때 조사가 앞말에서 떨어지지 않게 한다.

Markdown 원문도 사이트에 함께 올린다. my-dashboard의 공부 화면이 이것을 읽는다.
"""
import re
import shutil
from pathlib import Path

WORDS = {}   # 노트 경로 → 목차에 적은 핵심어


def on_config(config):
    readme = Path(config["docs_dir"], "README.md").read_text(encoding="utf-8")
    for path, words in re.findall(r"^- \[.+?\]\((.+?\.md)\) — (.+)$", readme, re.M):
        WORDS[path] = words.strip()
    return config


def on_page_content(html, page, config, files):
    if page.file.src_uri == "README.md":
        return contents(html)
    return note(html, page)


def contents(html):
    return re.sub(
        r'<li><a href="([^"]+)">(.+?)</a> — (.+?)</li>',
        r'<li><a class="toc-item" href="\1"><span class="toc-item__title">\2</span>'
        r'<span class="toc-item__words">\3</span></a></li>',
        html,
    ).replace("<ul>", '<ul class="toc-list">')


def note(html, page):
    field = page.parent.title if page.parent else ""
    words = WORDS.get(page.file.src_uri, "")
    html = re.sub(r"(<h1.*?</h1>)(?:\s*<p><em>(.+?)</em></p>)?", lambda m: (
        f'<p class="note-field">{field}</p>{m[1]}<p class="note-words">{m[2] or words}</p>'), html, count=1, flags=re.S)
    html = re.sub(r"<p><strong>핵심</strong> · (.+?)</p>",
                  r'<div class="note-key"><p class="note-label">핵심</p><p>\1</p></div>', html, flags=re.S)
    html = follow_ups(html)
    html = re.sub(r"<p>(근거|원문|관련): (.+?)</p>",
                  r'<p class="note-source"><span>\1</span> \2</p>', html, flags=re.S)
    # 물음표로 끝나는 소제목은 앞의 원리를 적용해 보는 실무 질문이다. 기업 사례에서는 숫자로 푸는 연습이다
    label = "숫자로 풀어 보기" if page.file.src_uri.startswith("08-") else "실무에서는"
    return re.sub(r'<h2 (id="[^"]*">[^<]*\?<)', rf'<h2 class="note-practice" data-label="{label}" \1', html)


def follow_ups(html):
    """'면접 꼬리 질문' 아래의 질문과 답을 하나씩 상자로 묶는다."""
    title = re.search(r'<h2 id="[^"]*">면접 꼬리 질문.*?</h2>', html, re.S)
    if not title:
        return html
    body, source, rest = html[title.end():].partition('<p>근거: ')
    if not source:
        body, source, rest = html[title.end():].partition('<p>원문: ')
    first, *parts = re.split(r"<p><strong>([^<]*(?:<code>[^<]*</code>[^<]*)*\?)</strong></p>", body)
    cards = "".join(f'<div class="note-check"><p class="note-check__q">{q}</p>{a.strip()}</div>'
                    for q, a in zip(parts[::2], parts[1::2]))
    return html[:title.end()] + first + cards + source + rest


def on_post_page(output, page, config):
    # 'HashMap / 이', '5% / 가'처럼 갈라지지 않도록 앞말과 조사 사이에 줄바꿈 금지 문자(U+2060)를 넣는다
    start, end = output.find("<article"), output.find("</article>")
    parts = re.split(r"(<pre.*?</pre>)", output[start:end], flags=re.S)
    parts[::2] = [re.sub(r"(</code>|[)%’”])(?=[가-힣])|(?<=\bBig-)(?=O)", "\\g<0>\u2060", p) for p in parts[::2]]
    # '-XX:...' 같은 옵션이 '-' 뒤에서 갈라지지 않게 한다
    parts[::2] = [re.sub(r"<code>(?=-)", '<code class="no-break">', p) for p in parts[::2]]
    return output[:start] + "".join(parts) + output[end:]


def on_post_build(config):
    for name in ["README.md", *WORDS]:
        shutil.copyfile(Path(config["docs_dir"], name), Path(config["site_dir"], name))
