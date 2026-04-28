#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIキット サムネイル生成スクリプト（Gemini API）

note有料記事のサムネイルを1280x670pxで生成する。

使い方:
  python AIキット_サムネイル生成.py --main "重い女の逆転復縁" --sub "42日で彼が戻ってきた全記録" --style romance
  python AIキット_サムネイル生成.py --main "スマホ副業で月30万" --sub "AIが全自動で稼ぐ仕組み" --style business
  python AIキット_サムネイル生成.py --main "メインコピー" --style auto

スタイル:
  romance  … 恋愛系（ローズ＋ゴールド）
  business … ビジネス・副業系（ダークネイビー＋ゴールド）
  skill    … スキルアップ・勉強系（クリーン白＋ブルー）
  health   … 美容・健康系（ミント＋コーラル）
  auto     … AIが自動判定

初回セットアップ:
  pip install google-genai Pillow
"""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# ─── 設定 ───
# ユーザーのGemini APIキーをここに入れる（初期設定時に1回だけ）
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyAOWDx2UdgKH6y5PiRX_JGrggej2yXxnKQ")

DEFAULT_MODEL = "gemini-3.1-flash-image-preview"
BASE = Path(__file__).resolve().parent.parent  # ナレッジフォルダ
OUTPUT_DIR = BASE / "note_tools" / "fig_images"

# noteサムネイルの推奨サイズ
THUMBNAIL_WIDTH = 1280
THUMBNAIL_HEIGHT = 670

# ─── ジャンル別スタイルプロンプト ───
STYLE_PROMPTS = {
    "romance": """
BACKGROUND: Soft gradient from very pale rose (#FFF0F5) at top-left to warm ivory white (#FFFDF9) at bottom-right. Subtle decorative pattern of tiny hearts, small stars, and delicate floral dots in very faint pink (#FFE4EF). A few tiny crown icons and sparkle stars scattered at the edges, slightly transparent.
MAIN_COLOR: dark rose (#8B2252)
SUB_COLOR: champagne gold (#D4A574)
ACCENT: Thin elegant gold divider line. Small crown icon in champagne gold.
STYLE: Premium feminine blog style, romantic and elegant. White rounded card with soft pink shadow.
""",
    "business": """
BACKGROUND: Dark gradient from deep navy (#0A0E27) at top-left to dark blue (#1A1F3A) at bottom-right. Subtle geometric grid lines and abstract chart patterns in very faint blue-gray.
MAIN_COLOR: white (#FFFFFF)
SUB_COLOR: gold (#FFD700)
ACCENT: Thin gold divider line. Subtle golden glow effect around text area.
STYLE: Dark premium business card style, wealth and authority. Bold fonts.
""",
    "skill": """
BACKGROUND: Clean gradient from white (#FAFAFA) to light gray (#F0F0F0). Subtle dot grid pattern.
MAIN_COLOR: dark gray (#2D2D2D)
SUB_COLOR: blue (#4A90D9)
ACCENT: Blue accent line. Checkmark or book icon.
STYLE: Clean modern infographic style, educational and trustworthy.
""",
    "health": """
BACKGROUND: Soft gradient from mint (#F0FFF4) to pale green (#E8F5E9). Subtle leaf and natural patterns.
MAIN_COLOR: dark green (#1B5E20)
SUB_COLOR: coral pink (#FF8A80)
ACCENT: Natural leaf decoration. Soft rounded elements.
STYLE: Fresh natural style, clean and healthy.
""",
    "auto": """
BACKGROUND: Dark gradient from dark gray (#1A1A2E) to navy (#16213E). Minimal decoration.
MAIN_COLOR: white (#FFFFFF)
SUB_COLOR: orange (#FF6B35)
ACCENT: Subtle gradient glow.
STYLE: Modern minimal dark card style.
""",
}


def build_prompt(main_text: str, sub_text: str, style: str) -> str:
    """ジャンルスタイルとテキストからサムネ生成プロンプトを組み立てる"""
    style_prompt = STYLE_PROMPTS.get(style, STYLE_PROMPTS["auto"])

    prompt = f"""Create a premium note article thumbnail image.

SIZE: Exactly {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT} pixels (landscape, 16:9 ratio).
The image must be {THUMBNAIL_WIDTH} pixels wide and {THUMBNAIL_HEIGHT} pixels tall.

{style_prompt}

MAIN TEXT: "{main_text}" — large, bold, using the MAIN_COLOR specified above. Centered horizontally. Maximum visual impact. Clean Japanese font.
"""

    if sub_text:
        prompt += f"""
SUB TEXT: "{sub_text}" — smaller, using the SUB_COLOR specified above. Positioned below the main text.
"""

    prompt += """
LAYOUT:
- Text is centered both horizontally and vertically
- Main text is the dominant element
- Plenty of whitespace around text
- Do not overcrowd

REQUIREMENTS:
- No photographs, no people, no faces
- All Japanese text must be crisp, clear, and perfectly legible
- Professional quality suitable for a paid content thumbnail on note.com
- The overall impression should feel premium and high-quality
"""
    return prompt


def generate_thumbnail(prompt: str, output_path: Path):
    """Gemini APIでサムネイルを生成"""
    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY が設定されていません。")
        print("   スクリプトの GEMINI_API_KEY 変数にAPIキーを貼り付けてください。")
        print("   取得方法: https://aistudio.google.com/apikey")
        sys.exit(1)

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("❌ google-genai がインストールされていません。")
        print("   実行: pip install google-genai")
        sys.exit(1)

    client = genai.Client(api_key=GEMINI_API_KEY)

    print(f"🎨 サムネイル生成中...")
    print(f"   サイズ: {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT}px")

    def _call():
        return client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            ),
        )

    try:
        with ThreadPoolExecutor(max_workers=1) as ex:
            future = ex.submit(_call)
            try:
                response = future.result(timeout=120)
            except FuturesTimeout:
                print(f"   ❌ タイムアウト（120秒）")
                return False

        if response.candidates:
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    output_path.parent.mkdir(parents=True, exist_ok=True)

                    # 一旦保存してからリサイズ
                    raw_path = output_path.with_suffix(".raw.png")
                    raw_path.write_bytes(part.inline_data.data)

                    # Pillowでリサイズして正確なサイズにする
                    try:
                        from PIL import Image
                        img = Image.open(raw_path)
                        img = img.resize((THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT), Image.LANCZOS)
                        img.save(output_path, "PNG")
                        raw_path.unlink()  # 元ファイル削除
                        print(f"   ✅ 保存: {output_path}")
                        print(f"   📐 サイズ: {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT}px")
                    except ImportError:
                        # Pillowがない場合はそのまま保存
                        raw_path.rename(output_path)
                        print(f"   ✅ 保存: {output_path}")
                        print(f"   ⚠️ Pillow未インストールのためリサイズなし（pip install Pillow）")

                    return True

        print(f"   ❌ 画像生成失敗（画像がレスポンスに含まれていません）")
        return False

    except Exception as e:
        print(f"   ❌ エラー: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="AIキット サムネイル生成（Gemini API / 1280x670px）"
    )
    parser.add_argument("--main", required=True, help="メインコピー（15文字以内推奨）")
    parser.add_argument("--sub", default="", help="サブコピー（20文字以内推奨・省略可）")
    parser.add_argument("--style", default="auto",
                        choices=["romance", "business", "skill", "health", "auto"],
                        help="デザインスタイル（デフォルト: auto）")
    parser.add_argument("--name", default="thumbnail", help="出力ファイル名（拡張子不要）")
    parser.add_argument("--output", "-o", help="出力フォルダ", default=str(OUTPUT_DIR))

    args = parser.parse_args()
    output_dir = Path(args.output)
    output_path = output_dir / f"{args.name}.png"

    print(f"📝 メインコピー: {args.main}")
    if args.sub:
        print(f"📝 サブコピー: {args.sub}")
    print(f"🎨 スタイル: {args.style}")
    print(f"📁 出力先: {output_path}")
    print()

    prompt = build_prompt(args.main, args.sub, args.style)
    generate_thumbnail(prompt, output_path)


if __name__ == "__main__":
    main()
