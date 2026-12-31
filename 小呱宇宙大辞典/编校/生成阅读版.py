"""从辞典正文生成离线阅读版。读取模板、索引、正文及五份原件，不连接网络。

在仓库根目录运行 python -X utf8 小呱宇宙大辞典/编校/生成阅读版.py
加 --check 可只核对，不写文件。Python 3.9+，只用标准库。
"""
from pathlib import Path
import argparse
import json
import re

HERE = Path(__file__).resolve().parent
BOOK = HERE.parent
OUTPUT = BOOK / '辞典阅读版.html'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def plain(s):
    return s.strip().replace(r'\~', '~')


def make_book():
    meta = json.loads(read(HERE / '索引.json'))
    locations = meta['出处']
    index = {ref[0]: ref[2:] for ref in locations.values()}
    # 第 236 条另存了含 Markdown 表格的完整评语，保留换行及标点。
    if '回看236' in index and (BOOK / '图文' / '小枕头.md').read_bytes() != index['回看236'][4].encode('utf-8'):
        raise ValueError('第 236 条评语与离线原文不一致')
    if len(index) != len(locations):
        raise ValueError('有重复的出处编号')
    order, cards, ids, words = [], [], set(), set()
    source = read(BOOK / '辞典正文.md')
    chapters = source.split('\n## ')[1:]
    for chapter in chapters:
        heading, *items = chapter.split('\n### ')
        cat = heading.strip()
        if cat in order or not items or '\n' in cat:
            raise ValueError('检查分类标题和空行：' + cat[:36])
        order.append(cat)
        for part in items:
            body, has_art, extra = part.partition('\n\n<!-- 图文原话 -->\n')
            fields = body.strip().split('\n\n')
            if len(fields) != 4:
                raise ValueError('每条应有标题、释义、用法、出处四段：' + part[:35])
            title, definition, usage, refs = fields
            key, rest = title.split('　', 1)
            name, badge = (plain(s) for s in rest.split('　·　', 1))
            if not re.fullmatch(r'[0-9]{3}', key) or key in ids or name in words:
                raise ValueError('检查三位词号和重名：' + title)
            ids.add(key)
            words.add(name)
            if not refs.startswith('出处　'):
                raise ValueError('缺出处：' + title)
            ref_ids = []
            for entry in re.split(r'、(?=\[|手记 )', refs[3:]):
                if entry.startswith('手记 '):
                    code = entry
                    index[code] = [entry, 0, '栗子老师手动收词']
                else:
                    match = re.fullmatch(r'\[([^\]]+)\]\(([^ )]+)(?: "第 ([0-9]+) 行")?\)', entry)
                    if not match or match[1] not in locations:
                        raise ValueError('需要补全出处索引：' + entry)
                    code, url, path, line, *_ = locations[match[1]]
                    if match[2] != url or int(match[3] or '0') != line:
                        raise ValueError('出处链接或行号与索引不一致：' + entry)
                ref_ids.append(code)
            if has_art:
                # GitHub 的图文附页和离线版的原话必须逐字相符。
                lines = [line[1:].lstrip(' ').replace('<br>', '').replace('**', '')
                         for line in extra.splitlines() if line.startswith('>')]
                excerpts = [index[k][4] for k in ref_ids if len(index[k]) > 4]
                if not lines or '\n'.join(lines) not in excerpts:
                    raise ValueError('图文原话与索引不一致：' + title)
            aliases, related = meta['检索与互引'].get(key, ['', []])
            cards.append(dict(cat=cat, w=name, s=aliases, d=plain(definition), n=plain(usage),
                              r=ref_ids, t=badge, id=key, see=related))

    if '042' not in ids or not set(meta['检索与互引']).issubset(ids):
        raise ValueError('缺少开篇词或索引中的旧词。请先检查词号。')
    for c in cards:
        if any(x not in ids or x == c['id'] for x in c['see']):
            raise ValueError('关联词号异常：' + c['id'])
    log = meta['卷目']
    by_path = {vol['p']: vol for vol in log}
    for vol in log:
        vol['ids'] = []
    for c in sorted(cards, key=lambda row: row['id']):
        for path in {index[k][0] for k in c['r']}:
            if path in by_path:
                by_path[path]['ids'].append(c['id'])
    return dict(order=order, cards=cards, ix=index, log=log)


def main():
    parser = argparse.ArgumentParser(description='生成或检查小呱宇宙大辞典')
    parser.add_argument('--check', action='store_true', help='只检查正文与阅读版是否一致')
    args = parser.parse_args()
    data = make_book()

    import base64
    data['files'] = {}
    for name in ('书房.jpg', '老头子.jpg', '新增.txt', '提膊明天再重置.png', '谁给栗子老师回蓝.png', '操行合一.png',
             '隔壁道歉信开头.png', '提膊道歉信开头.png', '隔壁道歉咱们领赔偿.png', '提膊明天等于重置.png'):
        source = (BOOK / '图文' / name).read_bytes()
        if not source:
            raise ValueError('缺少图文原件 ' + name)
        data['files'][name] = base64.b64encode(source).decode('ascii')
    template = read(HERE / '阅读模板.html')
    marker = '/*BOOK*/null'
    if template.count(marker) != 1:
        raise ValueError('模板应只有一个数据位置')
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    result = template.replace(marker, payload)
    if args.check:
        if not OUTPUT.exists() or read(OUTPUT) != result:
            raise SystemExit('阅读版与正文或索引不一致，请重新生成。')
    else:
        with OUTPUT.open('w', encoding='utf-8', newline='\n') as stream:
            stream.write(result)
    print('正文和阅读版一致，共', len(data['cards']), '条，', len(data['log']), '份旧卷笔记。')


if __name__ == '__main__':
    main()

