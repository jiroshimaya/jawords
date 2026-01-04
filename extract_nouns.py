import csv

input_file = 'unidic_dict/lex.csv'
output_file = 'nouns.csv'

with open(input_file, 'r', encoding='utf-8') as infile, \
     open(output_file, 'w', encoding='utf-8', newline='') as outfile:

    reader = csv.reader(infile)
    writer = csv.writer(outfile)

    # ヘッダー行を書き込み
    writer.writerow(['surface', 'pronunciation', 'id'])

    seen_surface_pronunciation: set[tuple[str, str]] = set()
    seen_pronunciation_id: set[tuple[str, str]] = set()

    written_count = 0
    skipped_surface_pronunciation = 0
    skipped_pronunciation_id = 0

    for row in reader:
        if len(row) < 32:  # 行が不完全な場合はスキップ
            continue

        # カラム4が品詞（名詞かどうか）
        pos = row[4]

        # 名詞（固有名詞含む）のみ抽出
        if pos == '名詞':
            surface = row[0]  # 表層形
            pronunciation = row[13]  # 発音（13番目のカラム）
            word_id = row[-1]  # 最後のカラムがID

            surface_pron = (surface, pronunciation)
            if surface_pron in seen_surface_pronunciation:
                skipped_surface_pronunciation += 1
                continue

            pron_id = (pronunciation, word_id)
            if pron_id in seen_pronunciation_id:
                skipped_pronunciation_id += 1
                continue

            seen_surface_pronunciation.add(surface_pron)
            seen_pronunciation_id.add(pron_id)
            writer.writerow([surface, pronunciation, word_id])
            written_count += 1

print(
    f'名詞を抽出して {output_file} に保存しました'
    f' (書き込み {written_count} 件 / surface+pronunciation 重複 {skipped_surface_pronunciation} 件'
    f' / pronunciation+id 重複 {skipped_pronunciation_id} 件)'
)
