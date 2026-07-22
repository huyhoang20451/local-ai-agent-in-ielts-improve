import json
import re

# Thay 'awl.md' bằng tên file Markdown bạn vừa xuất ra từ markitdown
input_md_file = "document.md" 
output_json_file = "awl_words.json"

awl_words = []

# Danh sách từ khóa hệ thống xuất hiện trong file cần loại bỏ
ignored_keywords = {
    "sublist", "essay", "terms", "statement", "sentence", "paragraph",
    "academic", "word", "list", "page"
}

print(f"Đang đọc và xử lý file {input_md_file}...")

try:
    with open(input_md_file, "r", encoding="utf-8") as f:
        content = f.read()
        
    # Tìm tất cả các chuỗi ký tự chỉ gồm chữ cái tiếng Anh
    # re.findall giúp tách toàn bộ từ ra khỏi định dạng Markdown như dấu *, -, #, hoặc bảng biểu
    raw_tokens = re.findall(r'\b[a-z-]+\b', content.lower())
    
    for token in raw_tokens:
        cleaned = token.strip().lower()
        
        # Điều kiện lọc từ sạch
        if cleaned.isalpha() and cleaned not in ignored_keywords and len(cleaned) > 1:
            awl_words.append(cleaned)

    # Loại bỏ từ trùng và sắp xếp từ A-Z
    awl_words = sorted(list(set(awl_words)))

    print(f"Trích xuất thành công {len(awl_words)} từ học thuật!")

    # Lưu thành file JSON để nạp vào mcp-server/data/
    with open(output_json_file, "w", encoding="utf-8") as f:
        json.dump(awl_words, f, ensure_ascii=False, indent=2)
        
    print(f"Đã tạo file cấu trúc thành công: {output_json_file}")

except FileNotFoundError:
    print(f"Lỗi: Không tìm thấy file {input_md_file}. Hãy kiểm tra lại tên file.")