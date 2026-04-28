#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIキット（逆転LINE術）用 note統合投稿スクリプト
テキスト＋画像を一括投稿（アンカーテキスト方式）
"""
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(__file__).resolve().parent

NOTE_ID = "xxxxxxxxxx"       # ← 初期設定シートで入力したnoteのログインID
NOTE_PASSWORD = "xxxxxxxxxx" # ← 初期設定シートで入力したnoteのパスワード

# 画像マッピング: アンカーテキスト → 画像パス
DIAGRAMS = BASE / "diagrams"

IMAGE_MAP = [
    # ===== コンテンツ画像 =====
    {
        "anchor": "全体のロードマップを見てね",
        "image": str(DIAGRAMS / "01_roadmap.png"),
        "desc": "01: 全体ロードマップ",
    },
    {
        "anchor": "回避型の既読無視のメカニズムを図にするとこうなる",
        "image": str(DIAGRAMS / "02_mechanism.png"),
        "desc": "02: 既読無視のメカニズム",
    },
    {
        "anchor": "OK/NGの使い分けを整理するとこう",
        "image": str(DIAGRAMS / "03_ok_ng.png"),
        "desc": "03: OK/NG LINE比較",
    },
    {
        "anchor": "なぜ効くのかを図にするとこう",
        "image": str(DIAGRAMS / "04_why_works.png"),
        "desc": "04: 報告型LINEが効く理由",
    },
    {
        "anchor": "既読無視された時の対応フローを確認しておいて",
        "image": str(DIAGRAMS / "05_ignore_flow.png"),
        "desc": "05: 既読無視対応フロー",
    },
    {
        "anchor": "7日間で彼の中で何が起きるかをタイムラインにするとこう",
        "image": str(DIAGRAMS / "06_timeline.png"),
        "desc": "06: 7日間タイムライン",
    },
    {
        "anchor": "変化の全体像を見てみて",
        "image": str(DIAGRAMS / "07_change.png"),
        "desc": "07: 変化Before/After",
    },
    {
        "anchor": "距離を縮める流れを図にするとこう",
        "image": str(DIAGRAMS / "08_spiral.png"),
        "desc": "08: 螺旋階段アプローチ",
    },
    {
        "anchor": "このサイクルの仕組みを図にするとこう",
        "image": str(DIAGRAMS / "09_cycle.png"),
        "desc": "09: 追う→逃げるサイクル",
    },
    {
        "anchor": "セルフチェックリストをまとめたので確認してみて",
        "image": str(DIAGRAMS / "10_checklist.png"),
        "desc": "10: セルフチェックリスト",
    },
]

CONTENT_FILE = BASE / "【note投稿用】AIキット_逆転LINE術_完成版.md"


def find_editor(page):
    for sel in ['.ProseMirror', '[contenteditable="true"]', 'div[role="textbox"]']:
        try:
            el = page.locator(sel).first
            el.wait_for(timeout=3000)
            return el
        except Exception:
            pass
    return None


def copy_image_to_clipboard(image_path):
    ps_cmd = f"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
try {{
    $img = [System.Drawing.Image]::FromFile('{image_path}')
    [System.Windows.Forms.Clipboard]::SetImage($img)
    $img.Dispose()
    Write-Output "OK"
}} catch {{
    Write-Output "ERROR: $_"
}}
"""
    result = subprocess.run(
        ["powershell", "-Command", ps_cmd],
        capture_output=True, text=True, timeout=15
    )
    return result.stdout.strip()


def insert_image_after_anchor(page, anchor_text, image_path):
    """アンカーテキストを見つけて、その行の末尾にカーソルを置き、改行して画像をペースト"""
    try:
        search_text = anchor_text[:40] if len(anchor_text) > 40 else anchor_text
        loc = page.locator(f'text="{search_text}"').first

        if not loc.is_visible(timeout=5000):
            print(f"  ⚠ アンカー未検出: {anchor_text[:30]}...", flush=True)
            return False

        loc.click()
        time.sleep(0.3)

        page.keyboard.press("End")
        page.keyboard.press("Enter")
        time.sleep(0.3)

        clip_result = copy_image_to_clipboard(image_path)
        if "ERROR" in clip_result:
            print(f"  ✗ クリップボード失敗: {clip_result}", flush=True)
            return False

        page.keyboard.press("Control+v")
        time.sleep(3)

        return True
    except Exception as e:
        print(f"  ✗ エラー: {e}", flush=True)
        return False


def main():
    if not CONTENT_FILE.exists():
        print(f"ERROR: ファイルが見つかりません: {CONTENT_FILE}", flush=True)
        sys.exit(1)

    content = CONTENT_FILE.read_text(encoding="utf-8-sig")

    title_match = re.search(r'^#{1,2}\s+(.+)$', content, re.MULTILINE)
    note_title = title_match.group(1).strip() if title_match else CONTENT_FILE.stem

    body = re.sub(r'^#{1,2}[^#].*\n?', '', content, count=1).strip()

    print(f"タイトル: {note_title}", flush=True)
    print(f"テキスト文字数: {len(body)}", flush=True)
    print(f"画像: {len(IMAGE_MAP)}枚", flush=True)

    # 画像存在チェック
    for item in IMAGE_MAP:
        exists = Path(item["image"]).exists()
        print(f"  {'✓' if exists else '✗'} {item['desc']}: {Path(item['image']).name}", flush=True)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 900},
            locale="ja-JP",
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = ctx.new_page()

        # STEP1: ログイン
        print("\n[STEP1] noteにログイン中...", flush=True)
        page.goto("https://note.com/login", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2000)

        try:
            id_input = page.locator('input[name="email"], input[type="email"], input[placeholder*="メール"], input[placeholder*="ID"]').first
            id_input.wait_for(timeout=5000)
            id_input.fill(NOTE_ID)
            print("OK: ID入力", flush=True)
        except Exception as e:
            print(f"!! ID入力失敗: {e}", flush=True)

        try:
            pw_input = page.locator('input[type="password"]').first
            pw_input.wait_for(timeout=5000)
            pw_input.fill(NOTE_PASSWORD)
            print("OK: パスワード入力", flush=True)
        except Exception as e:
            print(f"!! パスワード入力失敗: {e}", flush=True)

        try:
            btn = page.locator('button[type="submit"], button:has-text("ログイン")').first
            btn.click()
            print("OK: ログインボタンクリック", flush=True)
        except Exception as e:
            print(f"!! ログインボタン失敗: {e}", flush=True)

        page.wait_for_timeout(4000)
        print(f"ログイン完了: {page.url}", flush=True)

        # STEP2: 新規記事
        print("\n[STEP2] 新規記事ページへ...", flush=True)
        page.goto("https://note.com/new", wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(3000)

        for sel in ['input[placeholder*="タイトル"]', '[data-placeholder*="タイトル"]', 'textarea']:
            try:
                el = page.locator(sel).first
                el.wait_for(timeout=3000)
                el.fill(note_title)
                print("OK: タイトル入力完了", flush=True)
                break
            except Exception:
                pass

        # STEP3: テキスト貼り付け
        print("\n[STEP3] テキスト貼り付け中...", flush=True)
        editor = find_editor(page)
        if not editor:
            print("!! エディタが見つかりません", flush=True)
            browser.close()
            return

        editor.click()
        page.wait_for_timeout(500)
        page.evaluate("(t) => navigator.clipboard.writeText(t)", body)
        page.wait_for_timeout(300)
        page.keyboard.press("Control+v")
        page.wait_for_timeout(3000)
        print("OK: テキスト一括ペースト完了", flush=True)

        # STEP4: アンカーテキスト方式で画像挿入
        print(f"\n[STEP4] 画像挿入中（{len(IMAGE_MAP)}枚）...", flush=True)
        success = 0
        for item in IMAGE_MAP:
            if not Path(item["image"]).exists():
                print(f"  ✗ 画像ファイルなし: {item['image']}", flush=True)
                continue

            print(f"  → {item['desc']}", flush=True)
            result = insert_image_after_anchor(page, item["anchor"], item["image"])
            if result:
                print(f"  ✓ 成功", flush=True)
                success += 1
            else:
                print(f"  ✗ 失敗", flush=True)
            page.wait_for_timeout(1000)

        print(f"\n画像挿入結果: {success}/{len(IMAGE_MAP)}枚成功", flush=True)

        print("\n===== 全工程完了！ =====", flush=True)
        print("ブラウザで確認して公開してください。", flush=True)

        try:
            page.wait_for_timeout(600000)
        except Exception:
            pass
        browser.close()


if __name__ == "__main__":
    main()
