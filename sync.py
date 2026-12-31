#!/usr/bin/env python3
"""从上游源自动同步插件：读取 sync.json，检查上游 Packages，
有新版就下载 .deb 到 debs/ 并删除同包旧版，最后重建 Packages 索引。"""
import json, os, re, sys, urllib.request, gzip, bz2

ROOT = os.path.dirname(os.path.abspath(__file__))
DEBS = os.path.join(ROOT, 'debs')

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Sileo/2.0 (iPhone; iOS 17.0)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def fetch_packages(source):
    base = source.rstrip('/') + '/'
    for name, opener in [('Packages.gz', gzip.decompress), ('Packages.bz2', bz2.decompress), ('Packages', lambda b: b)]:
        try:
            return opener(fetch(base + name)).decode('utf-8', 'replace')
        except Exception:
            continue
    raise RuntimeError(f'无法读取上游索引: {source}')

def parse_packages(text):
    pkgs = []
    for block in text.strip().split('\n\n'):
        fields = {}
        key = None
        for line in block.split('\n'):
            if line.startswith(' ') and key:
                fields[key] += '\n' + line
            elif ': ' in line:
                key, val = line.split(': ', 1)
                fields[key] = val
        if 'Package' in fields:
            pkgs.append(fields)
    return pkgs

def version_key(v):
    # 简化版 Debian 版本比较：数字段按数值比
    return [int(p) if p.isdigit() else p for p in re.split(r'(\d+)', v)]

def main():
    cfg = json.load(open(os.path.join(ROOT, 'sync.json'), encoding='utf-8'))
    os.makedirs(DEBS, exist_ok=True)
    changed = False
    for item in cfg.get('items', []):
        source, package, arch = item['source'], item['package'], item.get('arch', 'iphoneos-arm64')
        try:
            upstream = [p for p in parse_packages(fetch_packages(source))
                        if p['Package'] == package and p.get('Architecture') == arch]
        except Exception as e:
            print(f'[跳过] {package}: {e}'); continue
        if not upstream:
            print(f'[跳过] {package}: 上游源里没找到 {arch} 版本'); continue
        latest = max(upstream, key=lambda p: version_key(p['Version']))
        # 保存上游的介绍信息（名称/描述/图标/详情页），供索引合并
        meta_path = os.path.join(ROOT, 'meta.json')
        meta = json.load(open(meta_path, encoding='utf-8')) if os.path.exists(meta_path) else {}
        keep = {k: latest[k] for k in ('Name','Description','Icon','Depiction','Sileodepiction','Author','Section') if latest.get(k)}
        if keep and meta.get(f'{package}|{arch}') != keep:
            meta[f'{package}|{arch}'] = keep
            json.dump(meta, open(meta_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            changed = True
        filename = f"{package}_{latest['Version']}_{arch}.deb"
        dest = os.path.join(DEBS, filename)
        if os.path.exists(dest):
            print(f'[已最新] {package} {latest["Version"]}'); continue
        url = latest['Filename']
        if not url.startswith('http'):
            url = source.rstrip('/') + '/' + url.lstrip('./')
        print(f'[下载] {package} {latest["Version"]} <- {url}')
        data = fetch(url)
        with open(dest, 'wb') as f:
            f.write(data)
        # 删除同包同架构的旧版
        for fn in os.listdir(DEBS):
            if fn.startswith(package + '_') and fn.endswith(f'_{arch}.deb') and fn != filename:
                os.remove(os.path.join(DEBS, fn))
                print(f'[删除旧版] {fn}')
        changed = True
    # 清理已移除的插件
    for fn in os.listdir(DEBS):
        if fn.startswith('com.xyrith.xrkit_'):
            os.remove(os.path.join(DEBS, fn)); print(f'[移除] {fn}')
    # 重建索引（包含手动上传的包）
    sys.path.insert(0, ROOT)
    import update_packages
    update_packages.main()
    print('同步完成，有更新' if changed else '同步完成，无更新')

if __name__ == '__main__':
    main()
