import os

# Đường dẫn lưu file
save_path = r"C:\DATA"
file_name = "largefile.txt"
os.makedirs(save_path, exist_ok=True)
file_path = os.path.join(save_path, file_name)

# Kích thước file: ~500MB
num_lines = 50_000_000  # có thể giảm xuống 10_000_000 nếu muốn nhẹ hơn

print("🔄 Đang tạo file lớn (~500MB)...")

with open(file_path, "w") as f:
    for i in range(num_lines):
        f.write(f"Line {i}\n")

print(f"✅ File đã tạo thành công tại: {file_path}")
print("💾 Kích thước khoảng ~500MB (tuỳ theo ổ cứng và dòng OS).")
