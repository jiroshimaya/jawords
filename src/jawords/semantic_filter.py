from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Iterable, Sequence
import pandas as pd

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.faiss import DistanceStrategy

@dataclass
class SemanticResult:
    surface: str
    pronunciation: str
    noun_id: str
    similarity: float


class ExtendedFAISS(FAISS):
    """FAISS vector store with extended search functionality."""

    MODEL_NAME = "text-embedding-3-small"
    EMBEDDING = OpenAIEmbeddings

    @classmethod
    def load_local(
        cls,
        folder_path: str,
    ) -> ExtendedFAISS:
        base_instance = FAISS.load_local(
            folder_path,
            cls.EMBEDDING(model=cls.MODEL_NAME),
            allow_dangerous_deserialization=True,
        )
        # FAISSインスタンスをExtendedFAISSに変換
        base_instance.__class__ = cls
        return base_instance  # type: ignore
    
    @classmethod
    def from_csv(
        cls,
        csv_path: str | Path
    ) -> ExtendedFAISS:
        df = pd.read_csv(csv_path)
        documents = [
            Document(
                page_content=surface,
                metadata={
                    "pronunciation": pronunciation,
                    "noun_id": noun_id,
                },
            )
            for surface, pronunciation, noun_id in zip(
                df['surface'], df['pronunciation'], df['id']
            )
        ]
        return cls.from_documents(documents, cls.EMBEDDING(model=cls.MODEL_NAME))

    def search(
        self,
        query: str,
        top_k: int = 10,
        min_similarity: float | None = None,
    ) -> list[SemanticResult]:
        results = self.similarity_search_with_score(
            query,
            k=top_k * 5,  # 多めに取得してからフィルタリング
        )
        semantic_results: list[SemanticResult] = []
        for doc, score in results:
            similarity = 1.0 - score  # コサイン距離から類似度へ変換
            if min_similarity is not None and similarity < min_similarity:
                continue
            semantic_results.append(
                SemanticResult(
                    surface=doc.page_content,
                    pronunciation=doc.metadata.get("pronunciation", ""),
                    noun_id=doc.metadata.get("noun_id", ""),
                    similarity=similarity,
                )
            )
            if len(semantic_results) >= top_k:
                break
        return semantic_results
    
    def search_within_candidates(
        self,
        query: str,
        candidate_ids: set[str],
        top_k: int = 10,
    ) -> list[SemanticResult]:
        """Search for similar documents within a specific set of candidate IDs.
        
        Args:
            query: Query text for semantic search
            candidate_ids: Set of noun IDs to search within
            top_k: Maximum number of results to return
        
        Returns:
            List of semantic results sorted by similarity (highest first)
        """
        # 候補が少ない場合でも十分な数を検索する必要がある
        # semanticとphoneticは相関が低いため、かなり多めに取得
        # 経験的に、25件の候補を見つけるには10万件程度の検索が必要
        k_value = min(max(10000, len(candidate_ids) * 5000), self.index.ntotal)
        
        # IDを整数に変換（vectorstoreは整数で保存されている可能性がある）
        candidate_ids_int = {int(id_str) for id_str in candidate_ids if id_str.isdigit()}
        
        results = self.similarity_search_with_score(
            query,
            k=k_value,
        )
        
        # 候補IDがどの位置にあるかチェック（デバッグ用）
        found_positions = []
        for idx, (doc, score) in enumerate(results):
            noun_id = doc.metadata.get('noun_id')
            # 文字列と整数の両方で比較
            if noun_id in candidate_ids or noun_id in candidate_ids_int or str(noun_id) in candidate_ids:
                found_positions.append((idx, doc.page_content))
                if len(found_positions) >= 3:
                    break
        
        if found_positions:
            print(f"  [情報] 候補が見つかった位置の例: {', '.join([f'{pos}位({surf})' for pos, surf in found_positions])}")

        
        semantic_results: list[SemanticResult] = []
        for doc, score in results:
            noun_id = doc.metadata.get("noun_id")
            # 文字列と整数の両方で比較
            if noun_id in candidate_ids or noun_id in candidate_ids_int or str(noun_id) in candidate_ids:
                similarity = 1.0 - score  # コサイン距離から類似度へ変換
                semantic_results.append(
                    SemanticResult(
                        surface=doc.page_content,
                        pronunciation=doc.metadata.get("pronunciation", ""),
                        noun_id=str(noun_id),  # 文字列として統一
                        similarity=similarity,
                    )
                )
                if len(semantic_results) >= top_k:
                    break
        
        if len(semantic_results) == 0 and len(candidate_ids) > 0:
            print(f"  [警告] vectorstore内に候補IDが見つかりませんでした")
            print(f"  [警告] vectorstoreのサイズ ({self.index.ntotal}) が辞書全体より小さい可能性があります")
        
        return semantic_results
    
def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Semantic filter that narrows nouns.csv using embedding similarity.",
    )
    parser.add_argument("target", help="検索対象の単語")
    parser.add_argument("--csv-path", default="nouns.csv", help="名詞一覧CSVへのパス (default: nouns.csv)")
    parser.add_argument("--top", type=int, default=10, help="取得する上位件数")
    parser.add_argument("--threshold", type=float, default=None, help="類似度のしきい値 (0.0-1.0)")
    parser.add_argument("--preview", type=int, default=10, help="表示する件数")
    parser.add_argument("--store-path", help="FAISSベクトルストアを保存/読み込みするディレクトリパス")
    parser.add_argument(
        "--load-store",
        action="store_true",
        help="指定されたstore-pathから既存のベクトルストアを読み込む",
    )
    parser.add_argument(
        "--save-store",
        action="store_true",
        help="構築したベクトルストアをstore-pathに保存する",
    )
    return parser.parse_args()

def _format_semantic_results(
    results: Sequence[SemanticResult],
    preview: int,
) -> Iterable[str]:
    for result in results[:preview]:
        yield f"{result.surface} (発音: {result.pronunciation}, ID: {result.noun_id}, 類似度: {result.similarity:.3f})"
        

def main() -> None:
    args = _parse_args()
    store_path = Path(args.store_path) if args.store_path else None

    if args.load_store and args.save_store:
        raise SystemExit("--load-store と --save-store は同時に指定できません")
    if args.load_store and store_path is None:
        raise SystemExit("--load-store を使う場合は --store-path でディレクトリを指定してください")
    if args.save_store and store_path is None:
        raise SystemExit("--save-store を使う場合は --store-path で保存先ディレクトリを指定してください")

    if args.load_store:
        store = ExtendedFAISS.load_local(
            store_path,
        )
    else:
        store = ExtendedFAISS.from_csv(
            args.csv_path,
        )
        if args.save_store and store_path is not None:
            store.save_local(store_path)

    results = store.search(
        args.target,
        top_k=args.top,
        min_similarity=args.threshold,
    )

    print(f"辞書件数: {store.index.ntotal} / 対象語: {args.target}")
    print(f"[Semantic Filter]")
    if store_path is not None:
        mode = "load" if args.load_store else ("save" if args.save_store else None)
        if mode == "load":
            print(f"  ベクトルストア: {store_path} から読み込み")
        elif mode == "save":
            print(f"  ベクトルストア: {store_path} に保存済み")
    if args.threshold is not None:
        print(f"  類似度しきい値: {args.threshold:.3f}")
    print(f"  上位{min(args.preview, len(results))}件を表示")
    for line in _format_semantic_results(results, args.preview):
        print(f"    {line}")


if __name__ == "__main__":
    main()
