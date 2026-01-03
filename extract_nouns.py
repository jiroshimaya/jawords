import csv

input_file = 'unidic_dict/lex.csv'
output_file = 'nouns.csv'

with open(input_file, 'r', encoding='utf-8') as infile, \
     open(output_file, 'w', encoding='utf-8', newline='') as outfile:
    
    reader = csv.reader(infile)
    writer = csv.writer(outfile)
    
    # ヘッダー行を書き込み
    writer.writerow(['surface', 'pronunciation', 'id'])
    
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
            
            writer.writerow([surface, pronunciation, word_id])

print(f'名詞を抽出して {output_file} に保存しました')
