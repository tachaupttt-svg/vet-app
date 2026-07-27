# Tra triệu chứng thú y (Vet symptom checker)

Web app tra triệu chứng → bệnh khả dĩ, thuốc & liều tham khảo, chạy trên
cơ sở dữ liệu tự soạn (`diseases.json`). Không phụ thuộc API/internet để tra cứu.

## Tính năng
- **Tra cứu**: chọn loài + triệu chứng → xếp hạng bệnh theo số triệu chứng trùng,
  kèm xét nghiệm đề xuất, thuốc/liều tham khảo, dấu hiệu cấp cứu.
- **Quản lý dữ liệu**: thêm/sửa/xóa bệnh bằng form, bảng thuốc sửa trực tiếp,
  tải xuống / nhập lại JSON.
- **Lưu tự động qua GitHub** (tùy chọn): nút Lưu/Xóa commit thẳng `diseases.json`
  lên repo; app nạp dữ liệu từ GitHub khi khởi động.

## Chạy cục bộ
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy lên Streamlit Cloud
1. Đẩy toàn bộ thư mục này lên một repo GitHub.
2. Trên share.streamlit.io → New app → chọn repo, file `app.py`.
3. (Tùy chọn) Bật lưu tự động: vào **Settings → Secrets**, dán nội dung
   `.streamlit/secrets.toml.example` và điền token thật.

## Bật lưu tự động qua GitHub
- Tạo **fine-grained PAT** với quyền *Contents: Read and write* trên repo này.
- Đặt 4 khóa `GITHUB_*` trong Secrets (xem file mẫu).
- Không có cấu hình này, app vẫn chạy ở chế độ cục bộ (lưu bằng nút Tải xuống).

## Lưu ý
Công cụ chỉ mang tính **tham khảo**, không thay thế chẩn đoán/kê đơn của bác sĩ thú y.
Liều thuốc là khoảng gợi ý, phải được bác sĩ xác nhận theo cân nặng, giống và tình
trạng cụ thể của con vật.
