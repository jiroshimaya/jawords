

from pathlib import Path
from jawords.semantic_filter import ExtendedFAISS

class TestExtendedFAISS:
    
    def test_正常系(self, tmp_path):
        csv_path = Path(__file__).parent / "data" / "sample.csv"
        vectorstore = ExtendedFAISS.from_csv(csv_path)
        assert isinstance(vectorstore, ExtendedFAISS)
        assert vectorstore.index.ntotal == 20

        vectorstore.save_local(str(tmp_path))

        loaded_vectorstore = ExtendedFAISS.load_local(str(tmp_path))
        assert isinstance(loaded_vectorstore, ExtendedFAISS)
        assert loaded_vectorstore.index.ntotal == 20

        result = loaded_vectorstore.search("愛情", top_k=5, min_similarity=0.5)
        for r in result:
            print(r)
        assert len(result) <= 5
        assert result[0].surface == "愛"