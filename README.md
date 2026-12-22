# Quản lý thanh toán định kỳ và cảnh báo gia hạn

Đồ án BAF713, Nhóm 7, lớp L12. Dữ liệu mẫu là mô phỏng, chỉ phục vụ học tập.

| File | Vai trò |
|---|---|
| `thuat_toan.py` | Dict, Set, Min-Heap, Trie, List, quy hoạch động, sắp xếp, tìm kiếm; thẻ và số dư, gói dùng thử, đọc sao kê, sao lưu JSON |
| `app.py` | Giao diện Streamlit 11 trang, chỉ gọi `thuat_toan.py` |
| `menu.py` | Giao diện dòng lệnh |
| `test_thuat_toan.py`, `test_thuc_te.py`, `test_ngau_nhien.py` | Kiểm thử (26 + 13 ca và 30.000 thao tác ngẫu nhiên) |
| `sao_ke_mau.csv` | Sao kê giả lập 3 tháng để thử trang Đọc sao kê |

```bash
pip install -r requirements.txt
python -m unittest -v test_thuat_toan.py test_thuc_te.py
python test_ngau_nhien.py
streamlit run app.py
```

Dùng thật: vào trang **Dữ liệu của tôi**, bấm **Bắt đầu với danh sách trống**, thêm thẻ (chỉ cần tên gợi nhớ, không nhập số thẻ) rồi thêm gói hoặc đọc sao kê. App không tự giữ dữ liệu khi đóng trang, nên tải **file sao lưu** về máy và nạp lại lần sau. File sao lưu dùng chung được với app web của nhóm.
