"""menu.py: GIAO DIỆN DÒNG LỆNH (mức 1, bắt buộc). Không chứa giải thuật."""
from thuat_toan import *


def in_bang(ds, them=()):
    if not ds:
        print("  (không có gói nào)")
        return
    print(f"  {'Mã':<5}{'Dịch vụ':<24}{'Nhà cung cấp':<14}{'Số tiền':>12}  {'Chu kỳ':<7}{'Gia hạn':<12}", *them)
    for g in ds:
        phu = [str(g[c]) for c in them]
        print(f"  {g['ma_goi']:<5}{g['ten_dv'][:22]:<24}{g['nha_cung_cap'][:12]:<14}"
              f"{g['so_tien']:>12,}  {g['chu_ky']:<7}{g['ngay_gia_han']:%d/%m/%Y}  ", *phu)


def in_ket_qua(loi):
    print("  Thành công." if not loi else "  Từ chối: " + "; ".join(loi))


MENU = """
===== QUẢN LÝ THANH TOÁN ĐỊNH KỲ =====  (hôm nay: {ngay:%d/%m/%Y})
 1. Thêm gói            6. Cảnh báo gia hạn 7 ngày
 2. Hiển thị danh sách  7. Xử lý các gói đến hạn
 3. Tra cứu / tìm kiếm  8. Sắp xếp theo chi phí, gợi ý cắt giảm
 4. Sửa / xóa gói       9. Thống kê chi tiêu
 5. Chặn / bỏ chặn     10. Đọc / ghi CSV
11. Gợi ý tên khi gõ   12. Chọn gói giữ theo ngân sách
 0. Kết thúc"""


def chay_menu(ql, hom_nay, hoi=input):
    """hoi là hàm nhập; khi demo tự động ta truyền hàm đọc từ kịch bản có sẵn."""
    while True:
        print(MENU.format(ngay=hom_nay))
        chon = hoi("Chọn: ").strip()
        if chon == "0":
            print("Đã kết thúc.")
            return
        elif chon == "1":
            goi = {c: hoi(f"  {c}: ") for c in COT[:-1]}
            in_ket_qua(ql.them_goi(**goi))
        elif chon == "2":
            in_bang(ql.danh_sach(), ("trang_thai",))
        elif chon == "3":
            tu = hoi("  Mã gói hoặc từ khóa: ")
            goi = ql.tra_cuu(tu)
            in_bang([goi] if goi else tim_theo_tu_khoa(ql.danh_sach(), tu))
        elif chon == "4":
            ma = hoi("  Mã gói: ")
            viec = hoi("  Trường cần sửa (hoặc gõ xoa): ").strip()
            if viec == "xoa":
                print("  Đã xóa." if ql.xoa_goi(ma) else "  Không tìm thấy mã gói.")
            else:
                in_ket_qua(ql.sua_goi(ma, **{viec: hoi("  Giá trị mới: ")}))
        elif chon == "5":
            ten = hoi("  Nhà cung cấp: ")
            if ql.bi_chan(ten):
                ql.bo_chan(ten)
                print("  Đã bỏ chặn", ten)
            else:
                ql.chan(ten)
                print("  Đã chặn", ten)
        elif chon == "6":
            for g in ql.canh_bao(hom_nay):
                ghi_chu = " | đã chặn, sẽ từ chối" if g["bi_chan"] else ""
                print(f"  {g['muc']:<20}{g['ma_goi']} {g['ten_dv']:<22}{g['so_tien']:>10,} đ"
                      f"  {g['ngay_gia_han']:%d/%m}{ghi_chu}")
        elif chon == "7":
            for gd in ql.xu_ly_den_han(hom_nay) or ["  Không có gói nào đến hạn."]:
                print(gd if isinstance(gd, str) else
                      f"  {gd['ma_goi']} {gd['nha_cung_cap']:<14}{gd['so_tien']:>10,} đ  {gd['ket_qua']}")
        elif chon == "8":
            ds = ql.danh_sach(chi_dang_tra=True)
            for g in sap_xep_tron(ds, chi_phi_nam, giam_dan=True):
                print(f"  {g['ma_goi']} {g['ten_dv']:<24}{chi_phi_nam(g):>12,} đ/năm")
            print("  Nên xem lại trước:", ", ".join(g["ten_dv"] for g in goi_y_cat_giam(ds)))
        elif chon == "9":
            tk = thong_ke(ql.danh_sach(chi_dang_tra=True))
            print(f"  {tk['so_goi']} gói | {tk['tong_thang']:,} đ/tháng | {tk['tong_nam']:,} đ/năm")
            for nhom, tien in sap_xep_tron(list(tk["theo_nhom"].items()), lambda x: x[1], True):
                print(f"    {nhom:<12}{tien:>12,} đ/năm")
        elif chon == "10":
            if hoi("  Gõ ghi hoặc doc: ").strip() == "ghi":
                print("  Đã ghi", ghi_csv(ql, "goi_dich_vu.csv"), "gói vào goi_dich_vu.csv")
            else:
                try:
                    ql, loi = doc_csv(hoi("  Tên file: ").strip())
                    print("  Đã đọc", len(ql.kho), "gói; dòng lỗi:", loi or "không có")
                except OSError:
                    print("  Không mở được file.")
        elif chon == "11":
            in_bang(ql.goi_y_ten(hoi("  Gõ vài chữ đầu: ")))
        elif chon == "12":
            ngan_sach = doc_so_tien(hoi("  Ngân sách mỗi tháng: "))
            if ngan_sach is None or ngan_sach < 0:
                print("  Ngân sách không hợp lệ.")
                continue
            kq = chon_goi_giu(ql.danh_sach(chi_dang_tra=True), ngan_sach)
            if kq["thieu"]:
                print(f"  Riêng hóa đơn và bảo hiểm đã vượt ngân sách {kq['thieu']:,} đ.")
            print("  Nên giữ:", ", ".join(g["ten_dv"] for g in kq["giu"]) or "không có")
            print("  Nên bỏ :", ", ".join(g["ten_dv"] for g in kq["bo"]) or "không có")
            print(f"  Tổng {kq['tong_thang']:,} đ/tháng")
        else:
            print("  Lựa chọn không hợp lệ.")
