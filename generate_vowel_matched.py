#!/usr/bin/env python
"""CLI tool for generating Japanese text matching vowel patterns.

This script uses a local LLM with beam search to generate natural Japanese text
that matches the vowel pattern of a given target text.
"""

from __future__ import annotations

import argparse
import sys

from jawords.llm_predictor import generate_and_display_vowel_matched_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Japanese text matching vowel patterns using local LLM with beam search."
    )
    parser.add_argument(
        "target",
        help="対象となる日本語の単語または文章",
    )
    parser.add_argument(
        "--beam-width",
        type=int,
        default=10,
        help="ビームサーチのビーム幅 (default: 10)",
    )
    parser.add_argument(
        "--max-length",
        type=int,
        default=20,
        help="生成する最大トークン数 (default: 20)",
    )
    parser.add_argument(
        "--num-results",
        type=int,
        default=10,
        help="表示する結果の最大数 (default: 10)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=1.0,
        help="サンプリングのtemperature。高いほど多様 (default: 1.0)",
    )
    parser.add_argument(
        "--model",
        default="rinna/japanese-gpt2-medium",
        help="使用するHugging Faceモデル名 (default: rinna/japanese-gpt2-medium)",
    )
    parser.add_argument(
        "--device",
        choices=["cuda", "mps", "cpu"],
        help="実行デバイス (省略時は自動検出: CUDA > MPS > CPU)",
    )
    
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_args()
    
    try:
        generate_and_display_vowel_matched_text(
            target=args.target,
            beam_width=args.beam_width,
            max_length=args.max_length,
            num_results=args.num_results,
            temperature=args.temperature,
            model_name=args.model,
            device=args.device,
        )
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

