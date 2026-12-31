#!/usr/bin/env python3
"""扫描 debs/ 下的 .deb，生成 Packages / Packages.gz / Packages.bz2。
用法：把 .deb 放进 debs/，运行 python3 update_packages.py，然后上传整个目录。"""
import hashlib, gzip, bz2, io, tarfile, os, sys, json, re, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))

def read_control(deb_path):
    # .deb 是 ar 归档，里面 control.tar.* 存着 control 文件
    with open(deb_path, 'rb') as f:
        assert f.read(8) == b'!<arch>\n', f'{deb_path} 不是有效的 .deb'
        while True:
            header = f.read(60)
            if len(header) < 60:
                break
            name = header[0:16].decode().strip()
            size = int(header[48:58].decode().strip())
            data = f.read(size)
            if size % 2:
                f.read(1)
            if name.startswith('control.tar'):
                if name.endswith('.zst'):
                    data = subprocess.run(['zstd', '-dc'], input=data, capture_output=True, check=True).stdout
                    name = 'control.tar'
                mode = {'control.tar.gz': 'r:gz', 'control.tar.bz2': 'r:bz2',
                        'control.tar.xz': 'r:xz', 'control.tar': 'r:'}.get(name, 'r:*')
                with tarfile.open(fileobj=io.BytesIO(data), mode=mode) as tar:
                    for member in tar.getmembers():
                        if member.name.endswith('control'):
                            return tar.extractfile(member).read().decode('utf-8', 'replace')
    raise ValueError(f'{deb_path} 里找不到 control 文件')

def main():
    debs_dir = os.path.join(ROOT, 'debs')
    entries = []
    for fn in sorted(os.listdir(debs_dir)):
        if not fn.endswith('.deb'):
            continue
        path = os.path.join(debs_dir, fn)
        try:
            control = read_control(path).strip()
        except Exception as e:
            print(f'跳过无法解析的包 {fn}: {e}')
            continue
        # 合并 meta.json 里的上游介绍（名称/描述/图标/详情页），覆盖 control 里的同名字段
        meta_path = os.path.join(ROOT, 'meta.json')
        if os.path.exists(meta_path):
            meta = json.load(open(meta_path, encoding='utf-8'))
            pkg = re.search(r'^Package: (.+)$', control, re.M)
            arc = re.search(r'^Architecture: (.+)$', control, re.M)
            info = meta.get(f"{pkg.group(1).strip()}|{arc.group(1).strip()}") if pkg and arc else None
            if info:
                lines, skip = [], False
                for line in control.split('\n'):
                    if re.match(r'^[A-Za-z-]+: ', line):
                        skip = line.split(':')[0] in info
                    if not skip:
                        lines.append(line)
                control = '\n'.join(lines).rstrip()
                for k, v in info.items():
                    control += f"\n{k}: {v}" 
        # 统一分类：只保留 RootHide / System / zqbb 三个
        sec = re.search(r'^Section: (.+)$', control, re.M)
        cur = sec.group(1).strip() if sec else ''
        new = 'System' if cur == 'System' else ('zqbb' if 'zqbb' in cur else 'RootHide')
        control = re.sub(r'^Section: .+$', f'Section: {new}', control, flags=re.M) if sec else control + f'\nSection: {new}'
        raw = open(path, 'rb').read()
        entries.append(
            f"{control}\n"
            f"Filename: ./debs/{fn}\n"
            f"Size: {len(raw)}\n"
            f"MD5sum: {hashlib.md5(raw).hexdigest()}\n"
            f"SHA1: {hashlib.sha1(raw).hexdigest()}\n"
            f"SHA256: {hashlib.sha256(raw).hexdigest()}\n"
        )
        print(f'已索引 {fn}')
    packages = ('\n'.join(entries)).encode()
    open(os.path.join(ROOT, 'Packages'), 'wb').write(packages)
    open(os.path.join(ROOT, 'Packages.gz'), 'wb').write(gzip.compress(packages))
    open(os.path.join(ROOT, 'Packages.bz2'), 'wb').write(bz2.compress(packages))
    print(f'完成：共 {len(entries)} 个包，已生成 Packages / Packages.gz / Packages.bz2')

if __name__ == '__main__':
    main()
