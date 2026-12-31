# king 的 Sileo 源模板

## 目录结构
- `Release` — 源的基本信息（名字、架构），改成你自己的
- `Packages` / `Packages.gz` / `Packages.bz2` — 包索引，由脚本自动生成，不要手改
- `debs/` — 放 .deb 插件包
- `depictions/` — （可选）Sileo 原生详情页 JSON
- `CydiaIcon.png` — （可选）源图标，放在根目录，Sileo 会自动显示
- `update_packages.py` — 索引生成脚本

## 日常更新流程
1. 把新的 .deb 放进 `debs/`
2. 运行 `python3 update_packages.py`
3. 把整个目录上传/推送到托管处
用户在 Sileo 里刷新源就能看到新包。

## 托管（免费，任选其一）
- GitHub Pages：建一个公开仓库，把本目录内容推上去，在仓库 Settings → Pages 开启，
  源地址就是 https://你的用户名.github.io/仓库名/
- Cloudflare Pages / Netlify / Vercel：拖拽上传目录即可
- 自己的服务器：任何能提供 HTTPS 静态文件的服务器都行

## 在 Sileo 里添加
Sileo → 软件源 → + → 输入上面的源地址。
注意：Sileo 要求 HTTPS，地址末尾带不带 / 都可以。

## .deb 包怎么打
一个插件 .deb 本质是目录结构 + DEBIAN/control 文件，例如：

    MyTweak/
      DEBIAN/control
      Library/MobileSubstrate/DynamicLibraries/MyTweak.dylib
      Library/MobileSubstrate/DynamicLibraries/MyTweak.plist
      Library/PreferenceBundles/MyTweakPrefs.bundle/...

control 文件示例：

    Package: com.king.mytweak
    Name: MyTweak
    Version: 1.0
    Architecture: iphoneos-arm64
    Description: 插件说明
    Maintainer: king
    Author: king
    Section: Tweaks
    Depends: mobilesubstrate (>= 0.9.5000), firmware (>= 15.0)
    Depiction: https://你的源地址/depictions/com.king.mytweak.json
    SileoDepiction: https://你的源地址/depictions/com.king.mytweak.json

打包命令（Mac/Linux）：
    dpkg-deb -b -Zgzip MyTweak com.king.mytweak_1.0_iphoneos-arm64.deb
没有 dpkg-deb 时可以用 Theos（make package）直接产出 .deb。

架构选哪个：
- iphoneos-arm64：rootless 越狱（Dopamine 等，iOS 15+ 主流）
- iphoneos-arm64e：部分 rootful/旧环境
两个架构的包可以共存于同一个源，Release 里已声明两者。

## 注意
- Package 字段（com.king.xxx）是插件的唯一标识，发布后不要改，改了会被当成新插件
- 每次更新必须提升 Version，否则用户收不到更新
- 不要盗传付费插件，会被各大源拉黑
