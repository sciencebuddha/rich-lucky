#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py —— 把「幸运彩票/lucky-numbers.html」打成可装进手机的 APK（WebView 套壳）

为什么离线可打、不走 Gradle：
  本机没有 Android Studio；本工程只有 1 个 Java 文件（MainActivity，含开奖原生代理）、
  0 个第三方 Java 库。用 SDK 自带的 aapt2 / javac / d8 / zipalign / apksigner 手搓，
  纯离线、更快、更可复现。

用法（在任意位置直接跑这个文件）：
  python android-app/build.py            # 出包到 android-app/dist/，默认保留最新 2 个版本
  python android-app/build.py --clean    # 先清中间产物目录
  python android-app/build.py --keep 0   # 不清理，全留着

⚠️ 出包前必须先把用户对当前版本的确认写进 docs/BUILD_APPROVAL.md（本地文档，不随仓库分发）。
    第 0 步会硬校验：没有该文件 / 没有当前版本号的确认记录，直接退出，不碰任何打包动作。

产物：android-app/dist/幸运彩票-<VERSION_NAME>.apk

⚠️ 关键坑（脚本内已自动处理，别改回去）：
  1. aapt2 打不开中文路径 —— 目录名「幸运彩票」是中文。所有中间产物（res.zip / base.apk /
     gen / classes / dex / aligned.apk）一律放到无中文临时目录（默认 E:/tmp_apk_build/lucky，
     可用环境变量 APK_BUILD_ROOT 覆盖），最后只把签名好的 APK 拷回 android-app/dist/。
  2. d8 用 build-tools 35.0.0（34.0.0 的 R8 对匿名内部类会 NPE）。
  3. VERSION_CODE 必须递增，手机靠 code 判断能否覆盖安装。
  4. HTML 改动后，必须先把根目录 lucky-numbers.html 同步到 app/src/main/assets/ 再打包。
     本脚本第 1 步会强制再同步一次，双保险。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 幸运彩票/
APP = os.path.join(ROOT, 'android-app')
SRC_MAIN = os.path.join(APP, 'app', 'src', 'main')
WEB = os.path.join(ROOT, 'lucky-numbers.html')                        # 源码 HTML
ASSETS_HTML = os.path.join(SRC_MAIN, 'assets', 'lucky-numbers.html')  # 打包用 HTML
DIST = os.path.join(APP, 'dist')

SDK_CANDIDATES = [
    'D:/tools/android-sdk',
    'E:/tools/android-sdk',
    os.path.expanduser('~/AppData/Local/Android/Sdk'),
    'C:/Android/sdk',
]
SDK = os.environ.get('ANDROID_SDK_ROOT') or next(
    (p for p in SDK_CANDIDATES if os.path.isdir(p)), SDK_CANDIDATES[0])
BUILD_TOOLS = os.path.join(SDK, 'build-tools', '35.0.0')
if not os.path.isdir(BUILD_TOOLS):
    BUILD_TOOLS = os.path.join(SDK, 'build-tools', '34.0.0')
D8 = os.path.join(SDK, 'build-tools', '35.0.0', 'd8.bat')
if not os.path.exists(D8):
    D8 = os.path.join(BUILD_TOOLS, 'd8.bat')
PLATFORM = os.path.join(SDK, 'platforms', 'android-34', 'android.jar')
JAVA_HOME = os.environ.get('JAVA_HOME') or 'E:/tools/jdk-21'

# 中间产物目录：必须无中文（aapt2 编码坑），不写在项目树里
BUILD_ROOT = os.environ.get('APK_BUILD_ROOT', 'E:/tmp_apk_build/lucky')

APP_NAME = '幸运彩票'
VERSION_NAME = '1.9'   # v1.9 六项 BUG 修复 —— 快乐8多彩球 / 守号区单行等分 / 生成只补齐(≠重摇) / 采纳参考号合并入池 / 号码池直列(删频次图) / 加组同步STATE；页脚版本号+文案精简
VERSION_CODE = '10'    # v1.8 是 code 9；必须递增才能覆盖安装
MIN_SDK = '24'
TARGET_SDK = '34'
PKG = 'com.lucky.app'
PKG_PATH = 'com/lucky/app'

EXE = '.exe' if os.name == 'nt' else ''


def tool(name):
    candidates = []
    for d in (BUILD_TOOLS, os.path.join(JAVA_HOME, 'bin')):
        for suf in (EXE, '.bat', '.cmd', ''):
            candidates.append(os.path.join(d, name + suf))
    for d in candidates:
        if os.path.exists(d):
            return d
    sys.exit('找不到工具 %s（检查 ANDROID_SDK_ROOT / JAVA_HOME）' % name)


def run(cmd, **kw):
    # Windows 上 .bat 必须经 cmd /c 才能被 CreateProcess 拉起来
    if cmd[0].lower().endswith('.bat'):
        cmd = ['cmd', '/c', cmd[0]] + cmd[1:]
    print('  $ ' + ' '.join(os.path.basename(c) if os.path.isabs(c) else c for c in cmd[:4]) + ' …')
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:])
        sys.exit('失败：%s (exit %d)' % (os.path.basename(cmd[0]), r.returncode))
    return r


def step(n, title):
    print('\n[%d] %s' % (n, title))


def prune_dist(keep):
    """dist/ 只留最新 keep 个版本的 apk（连带 .idsig 成对删），keep<=0 不清理。
    只在第 9 步签名校验通过之后调用；版本号按数值排，不是字典序。"""
    if keep <= 0:
        return
    pat = re.compile(r'^%s-(\d+(?:\.\d+)*)\.apk(\.idsig)?$' % re.escape(APP_NAME))
    vers = {}
    for f in os.listdir(DIST):
        m = pat.match(f)
        if m and os.path.isfile(os.path.join(DIST, f)):
            vers.setdefault(m.group(1), []).append(f)
    if len(vers) <= keep:
        return
    order = sorted(vers, key=lambda v: tuple(int(x) for x in v.split('.')), reverse=True)
    dropped = []
    for v in order[keep:]:
        for f in sorted(vers[v]):
            os.remove(os.path.join(DIST, f))
            dropped.append(f)
    if dropped:
        print('     清掉 %d 个旧文件：%s' % (len(dropped), ' / '.join(dropped)))
        print('     保留：%s' % ' / '.join(order[:keep]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clean', action='store_true')
    ap.add_argument('--keep', type=int, default=2,
                    help='dist/ 只保留最新几个版本（默认 2；0 = 全留）')
    args = ap.parse_args()

    # ---------- 0. 出包确认门禁 ----------
    # 出包前必须先把用户对当前版本的确认写进本地 docs/BUILD_APPROVAL.md；
    # 没有该文件 / 没有当前版本号的确认记录就直接退出，无 --force 后门。
    approval = os.path.join(ROOT, 'docs', 'BUILD_APPROVAL.md')
    if not os.path.isfile(approval):
        sys.exit('[GATE] 拒绝出包：找不到 docs/BUILD_APPROVAL.md。\n'
                 '       请先把当前版本的用户确认记录写进该文件。')
    approve_txt = open(approval, encoding='utf-8').read()
    if ('v%s' % VERSION_NAME) not in approve_txt:
        sys.exit('[GATE] 拒绝出包：docs/BUILD_APPROVAL.md 中没有 v%s 的用户确认记录。' % VERSION_NAME)
    print('[GATE] 用户审查关卡通过：v%s 已获确认' % VERSION_NAME)

    if not os.path.exists(WEB):
        sys.exit('找不到源码 HTML：%s' % WEB)
    for p, m in ((SDK, 'ANDROID_SDK_ROOT'), (JAVA_HOME, 'JAVA_HOME')):
        if not os.path.isdir(p):
            sys.exit('找不到 %s，请设置 %s' % (p, m))

    # 全部中间产物放无中文目录；--clean 只清这个目录，不碰项目树
    BUILD = os.path.join(BUILD_ROOT, 'build')
    if args.clean and os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    print('SDK : %s' % SDK)
    print('JDK : %s' % JAVA_HOME)
    print('中间产物： %s' % BUILD)
    for d in ('assets', 'res', 'gen', 'classes', 'dex'):
        os.makedirs(os.path.join(BUILD, d), exist_ok=True)
    os.makedirs(DIST, exist_ok=True)

    # ---------- 1. HTML 同步 + 装进 assets ----------
    step(1, '同步源码 HTML 到打包目录并装进 assets')
    shutil.copy2(WEB, ASSETS_HTML)              # 强制同步，双保险
    # 页脚版本号自动同步到 VERSION_NAME，避免「HTML 写 v1.9、APK 是 v1.10」的不一致
    raw = open(ASSETS_HTML, encoding='utf-8').read()
    new_raw, n_ver = re.subn(r'(id="appVer">v)[\d.]+(<)', r'\g<1>%s\g<2>' % VERSION_NAME, raw)
    if n_ver != 1:
        sys.exit('页脚版本号注入失败：期望命中 1 处 id="appVer"，实际 %d 处' % n_ver)
    open(ASSETS_HTML, 'w', encoding='utf-8', newline='\n').write(new_raw)
    print('     已同步 %s -> assets/ (%d 行)，页脚版本号注入 v%s' % (
        os.path.basename(WEB), sum(1 for _ in open(ASSETS_HTML, encoding='utf-8')), VERSION_NAME))
    shutil.copy2(ASSETS_HTML, os.path.join(BUILD, 'assets', 'lucky-numbers.html'))
    n = sum(len(f) for _, _, f in os.walk(os.path.join(BUILD, 'assets')))
    print('     assets 共 %d 个文件' % n)

    # ---------- 2. aapt2 compile ----------
    step(2, '编译资源')
    safe_res = os.path.join(BUILD, 'res')
    if os.path.isdir(safe_res):
        shutil.rmtree(safe_res)
    shutil.copytree(os.path.join(SRC_MAIN, 'res'), safe_res)
    res_zip = os.path.join(BUILD, 'res.zip')
    run([tool('aapt2'), 'compile', '--dir', safe_res, '-o', res_zip])

    # ---------- 3. aapt2 link ----------
    step(3, '链接资源 + manifest + assets')
    base_apk = os.path.join(BUILD, 'base.apk')
    run([tool('aapt2'), 'link',
         '-o', base_apk,
         '-I', PLATFORM,
         '--manifest', os.path.join(SRC_MAIN, 'AndroidManifest.xml'),
         '-R', res_zip,
         '-A', os.path.join(BUILD, 'assets'),
         '--java', os.path.join(BUILD, 'gen'),
         '--min-sdk-version', MIN_SDK,
         '--target-sdk-version', TARGET_SDK,
         '--version-code', VERSION_CODE,
         '--version-name', VERSION_NAME,
         '--auto-add-overlay'])

    # ---------- 4. javac ----------
    step(4, '编译 Java（MainActivity 含开奖原生代理）')
    r_java = os.path.join(BUILD, 'gen', PKG_PATH.replace('/', os.sep), 'R.java')
    srcs = [os.path.join(SRC_MAIN, 'java', PKG_PATH.replace('/', os.sep), 'MainActivity.java')]
    if not os.path.exists(r_java):
        sys.exit('没有生成 R.java：' + r_java)
    srcs.append(r_java)
    run([tool('javac'), '-encoding', 'UTF-8', '-source', '8', '-target', '8',
         '-bootclasspath', PLATFORM, '-classpath', PLATFORM,
         '-d', os.path.join(BUILD, 'classes')] + srcs)

    # ---------- 5. d8 出 dex ----------
    step(5, 'dex')
    jar = os.path.join(BUILD, 'classes.jar')
    run([tool('jar'), 'cf', jar, '-C', os.path.join(BUILD, 'classes'), '.'])
    run(['cmd', '/c', D8, '--lib', PLATFORM, '--min-api', MIN_SDK,
         '--output', os.path.join(BUILD, 'dex'), jar])
    dex = os.path.join(BUILD, 'dex', 'classes.dex')
    print('     classes.dex %.1f KB' % (os.path.getsize(dex) / 1024))

    # ---------- 6. dex 打进 apk ----------
    step(6, 'dex 打进 apk')
    with zipfile.ZipFile(base_apk, 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(dex, 'classes.dex')

    # ---------- 7. zipalign ----------
    step(7, '对齐')
    aligned = os.path.join(BUILD, 'aligned.apk')
    run([tool('zipalign'), '-f', '-p', '4', base_apk, aligned])

    # ---------- 8. 签名 ----------
    step(8, '签名（调试证书）')
    ks_dir = os.path.join(APP, 'keystore')
    os.makedirs(ks_dir, exist_ok=True)
    ks = os.path.join(ks_dir, 'debug.keystore')
    if not os.path.exists(ks):
        run([tool('keytool'), '-genkeypair', '-v',
             '-keystore', ks,
             '-storepass', 'android', '-keypass', 'android',
             '-alias', 'androiddebugkey',
             '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
             '-dname', 'CN=Lucky App, OU=Dev, O=Lucky, C=CN'])
    out = os.path.join(DIST, '%s-%s.apk' % (APP_NAME, VERSION_NAME))
    if os.path.exists(out):
        os.remove(out)
    run([tool('apksigner'), 'sign',
         '--ks', ks, '--ks-pass', 'pass:android', '--key-pass', 'pass:android',
         '--out', out, aligned])

    # ---------- 9. 校验 ----------
    step(9, '校验签名')
    r = run([tool('apksigner'), 'verify', '--print-certs', '-v', out])
    for line in (r.stdout or '').splitlines():
        if 'Verified using' in line or 'Signer #1 certificate DN' in line:
            print('     ' + line.strip())

    print('\n完成：%s' % out)
    print('      %.2f MB / minSdk %s / targetSdk %s'
          % (os.path.getsize(out) / 1048576, MIN_SDK, TARGET_SDK))

    # ---------- 10. 清旧版本 ----------
    step(10, '清理 dist/ 旧版本（保留最新 %d 个）' % args.keep)
    if args.keep <= 0:
        print('     已关闭（--keep 0），dist/ 里 %d 个文件全留着' % len(os.listdir(DIST)))
    else:
        before = len(os.listdir(DIST))
        prune_dist(args.keep)
        if len(os.listdir(DIST)) == before:
            print('     无需清理：版本数没超过 %d' % args.keep)


if __name__ == '__main__':
    main()
