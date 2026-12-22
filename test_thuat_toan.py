"""test_thuat_toan.py: KIỂM THỬ TỰ ĐỘNG. Chạy: python -m unittest -v test_thuat_toan.py

Mỗi hàm tcXX trả về (mong đợi, thực tế). Bảng kiểm thử trong báo cáo lấy từ chay_bang().
"""
import os
import tempfile
import unittest

from thuat_toan import *


def mot_goi(**doi):
    """Một gói hợp lệ; truyền tham số để làm sai hoặc thay đổi từng trường."""
    return {"ma_goi": "T01", "ten_dv": "Gói thử", "nha_cung_cap": "NCC thử", "nhom": "Khác",
            "so_tien": 100000, "chu_ky": "thang", "ngay_gia_han": "2026-12-24", **doi}


def ql_voi(*cac_goi):
    ql = QuanLyGoi()
    for g in cac_goi:
        assert ql.them_goi(**g) == []
    return ql


def ma(ds):
    return [g["ma_goi"] for g in ds]



def tc01():
    ql = QuanLyGoi()
    return ([], None, [], 0), (ql.canh_bao(HOM_NAY), ql.goi_gap_nhat(),
                               sap_xep_tron([], chi_phi_nam), thong_ke([])["tong_nam"])


def tc02():
    ql = ql_voi(mot_goi())
    return (["T01"], ["T01"]), (ma(ql.canh_bao(HOM_NAY)), ma(sap_xep_tron(ql.danh_sach(), chi_phi_nam)))


def tc03():
    return "Netflix Cao cấp", tao_du_lieu_mau().tra_cuu(" g01 ")["ten_dv"]


def tc04():
    ql = tao_du_lieu_mau()
    return (None, None, ["Không tìm thấy mã gói"]), (ql.tra_cuu("G99"), ql.xoa_goi("G99"), ql.sua_goi("G99", so_tien=1))


def tc05():
    ql = ql_voi(mot_goi())
    return (["Mã T01 đã tồn tại"], 1), (ql.them_goi(**mot_goi(ma_goi="t01")), len(ql.kho))


def tc06():
    ql = QuanLyGoi()
    return [["Số tiền phải lớn hơn 0"]] * 2 + [["Số tiền không phải số nguyên"]], \
           [ql.them_goi(**mot_goi(so_tien=x)) for x in (-50000, 0, "99.5")]


def tc07():
    ql = QuanLyGoi()
    return [["Ngày gia hạn không đúng dạng YYYY-MM-DD hoặc không có thật"]] * 3, \
           [ql.them_goi(**mot_goi(ngay_gia_han=x)) for x in ("24/12/2026", "2026-02-30", "")]


def tc08():
    ql = ql_voi(mot_goi())
    loi = ql.sua_goi("T01", so_tien=-1)
    return (["Số tiền phải lớn hơn 0"], 100000), (loi, ql.tra_cuu("T01")["so_tien"])


def tc09():
    ql = QuanLyGoi()
    ql.chan("Fit Trial"); ql.chan("  FIT   trial ")
    so_luong, co = len(ql.ds_chan), ql.bi_chan("fit trial")
    ql.bo_chan("Fit Trial"); ql.bo_chan("Chưa từng chặn")
    return (1, True, False), (so_luong, co, ql.bi_chan("fit trial"))


def tc10():
    ql = ql_voi(mot_goi(nha_cung_cap="Fit Trial", ngay_gia_han="2026-12-23"))
    ql.chan("fit trial")
    gd = ql.xu_ly_den_han(HOM_NAY)
    return ("TU_CHOI", "tam_dung", None), (gd[0]["ket_qua"], ql.tra_cuu("T01")["trang_thai"], ql.goi_gap_nhat())


def tc11():
    ngay = {"H": -1, "A": 0, "B": 1, "C": 2, "D": 3, "E": 4, "F": 7, "G": 8}
    ql = ql_voi(*[mot_goi(ma_goi=m, ngay_gia_han=HOM_NAY + timedelta(days=d)) for m, d in ngay.items()])
    return [("H", "QUÁ"), ("A", "KHẨN"), ("B", "KHẨN"), ("C", "GẤP"), ("D", "GẤP"), ("E", "SẮP"), ("F", "SẮP")], \
           [(g["ma_goi"], g["muc"].split()[0]) for g in ql.canh_bao(HOM_NAY)]


def tc12():
    ql = ql_voi(*[mot_goi(ma_goi=m) for m in ("Z1", "A1", "M1")])
    return ["Z1", "A1", "M1"], ma(ql.canh_bao(HOM_NAY))


def tc13():
    ql = tao_du_lieu_mau()
    a, b = ma(ql.canh_bao(HOM_NAY)), ma(ql.canh_bao(HOM_NAY))
    return (True, 18), (a == b, len(ql.heap))


def tc14():
    ql = ql_voi(mot_goi(ma_goi="X"), mot_goi(ma_goi="Y", ngay_gia_han="2026-12-25"))
    ql.sua_goi("X", ngay_gia_han="2026-12-28")
    truoc = ma(ql.canh_bao(HOM_NAY))
    ql.xoa_goi("Y")
    return (["Y", "X"], ["X"]), (truoc, ma(ql.canh_bao(HOM_NAY)))


def tc15():
    ngay, ds = date(2027, 1, 31), []
    for _ in range(3):
        ngay = cong_chu_ky(ngay, "thang", 31)
        ds.append(str(ngay))
    return ["2027-02-28", "2027-03-31", "2027-04-30"], ds


def tc16():
    ql = ql_voi(mot_goi(ngay_gia_han="2026-10-23"))
    gd = ql.xu_ly_den_han(HOM_NAY)
    return (3, "2027-01-23"), (len(gd), str(ql.tra_cuu("T01")["ngay_gia_han"]))


def tc17():
    tang = [mot_goi(ma_goi=f"S{i}", so_tien=i * 1000) for i in range(1, 8)]
    xau = ma(sap_xep_tron(tang, chi_phi_nam, True))
    return (xau, xau), (ma(sap_xep_tron(tang[::-1], chi_phi_nam, True)), ma(sap_xep_chen(tang, chi_phi_nam, True)))


def tc18():
    ds = [mot_goi(ma_goi="N", so_tien=1200000, chu_ky="nam"), mot_goi(ma_goi="T"),
          mot_goi(ma_goi="Q", so_tien=300000, chu_ky="quy"), mot_goi(ma_goi="L", so_tien=200000)]
    return ["L", "N", "T", "Q"], ma(sap_xep_tron(ds, chi_phi_nam, True))


def tc19():
    ds = sap_xep_tron(tao_du_lieu_mau().danh_sach(), lambda g: g["so_tien"])
    dung = [g for g in ds if 100000 <= g["so_tien"] <= 260000]
    return (ma(dung), []), (ma(loc_khoang_tien(ds, 100000, 260000)), loc_khoang_tien(ds, 5_000_000, 9_000_000))


def tc20():
    ql = tao_du_lieu_mau()
    with tempfile.TemporaryDirectory() as thu_muc:
        ten_file = os.path.join(thu_muc, "kiem_thu.csv")
        ghi_csv(ql, ten_file)
        with open(ten_file, "a", encoding="utf-8") as f:
            f.write("G01,Trùng,X,Khác,1000,thang,2026-12-24,hoat_dong\n")
        doc, loi = doc_csv(ten_file)
    return (True, [(20, ["Mã G01 đã tồn tại"])]), (doc.kho == ql.kho, loi)


def ten(ds):
    return [g["ten_dv"] for g in ds]


def tc21():
    ql = tao_du_lieu_mau()
    return (["Khóa học tiếng Anh"], ["Spotify Premium", "YouTube Premium"], ["G01"]), \
           (ten(ql.goi_y_ten("KHOA ho")), ten(ql.goi_y_ten("pre")), ma(ql.goi_y_ten("netf")))


def tc22():
    ql = tao_du_lieu_mau()
    return ([], [], [], 2), (ql.goi_y_ten("zzz"), ql.goi_y_ten(""), Trie().goi_y("a"), len(ql.goi_y_ten("g", 2)))


def tc23():
    ql = tao_du_lieu_mau()
    ql.sua_goi("G01", ten_dv="Phim gia đình")
    ql.xoa_goi("G02")
    truoc = (ma(ql.goi_y_ten("netflix")), ma(ql.goi_y_ten("phim")), ma(ql.goi_y_ten("spotify")))
    for m in list(ql.kho):
        ql.xoa_goi(m)
    return (([], ["G01"], []), 0), (truoc, len(ql.trie.goc.con))      # xóa hết thì cây rỗng


def tc24():
    rd, lech = random.Random(7), 0
    for _ in range(300):
        n = rd.randint(0, 9)
        nang, gia = [rd.randint(1, 30) for _ in range(n)], [rd.randint(1, 5) for _ in range(n)]
        suc = rd.randint(0, 120)
        a, b = cai_tui(nang, gia, suc), cai_tui_vet_can(nang, gia, suc)
        lech += sum(gia[i] for i in a) != sum(gia[i] for i in b) or sum(nang[i] for i in a) > suc
    return 0, lech


def tc25():
    ds = tao_du_lieu_mau().danh_sach()
    a, b = chon_goi_giu(ds, 0), chon_goi_giu(ds, 10**12)
    return (["G13", "G14", "G15"], 670000, 18, []), (ma(a["giu"]), a["thieu"], len(b["giu"]), b["bo"])


def tc26():
    ds = tao_du_lieu_mau().danh_sach()
    a, b = chon_goi_giu(ds, 1500000), chon_goi_giu(ds, 1500000, cach=cai_tui_tham_lam)
    return (31, 30, True), (a["tong_diem"], b["tong_diem"], a["tong_thang"] <= 1500000)


KIEM_THU = [
    ("TC01", "Danh sách rỗng", "Không lỗi, trả về rỗng / None / 0", tc01),
    ("TC02", "Chỉ có một gói", "Cảnh báo và sắp xếp trả về đúng gói đó", tc02),
    ("TC03", "Tra mã ' g01 ' (thừa khoảng trắng, chữ thường)", "Trả về Netflix Cao cấp", tc03),
    ("TC04", "Tra, xóa, sửa mã G99 không tồn tại", "None / None / báo không tìm thấy", tc04),
    ("TC05", "Thêm mã trùng T01", "Từ chối, kho vẫn có 1 gói", tc05),
    ("TC06", "Số tiền -50000, 0 và '99.5'", "Từ chối cả ba, đúng lý do", tc06),
    ("TC07", "Ngày 24/12/2026, 2026-02-30 và rỗng", "Từ chối cả ba", tc07),
    ("TC08", "Sửa số tiền thành -1", "Từ chối, dữ liệu cũ giữ nguyên", tc08),
    ("TC09", "Chặn trùng tên khác hoa thường; bỏ chặn tên không có", "Set chỉ có 1 phần tử, không lỗi", tc09),
    ("TC10", "Gói của nhà cung cấp bị chặn đến hạn", "TU_CHOI, chuyển tạm dừng, rời heap", tc10),
    ("TC11", "Còn -1, 0, 1, 2, 3, 4, 7, 8 ngày", "Đúng mức; gói còn 8 ngày không hiện", tc11),
    ("TC12", "Ba gói cùng ngày gia hạn", "Giữ thứ tự thêm vào", tc12),
    ("TC13", "Gọi cảnh báo hai lần liên tiếp", "Kết quả giống nhau, heap còn đủ 18", tc13),
    ("TC14", "Dời ngày gói X rồi xóa gói Y", "Heap bỏ qua phần tử cũ", tc14),
    ("TC15", "Gói tháng gia hạn ngày 31/01", "28/02, 31/03, 30/04", tc15),
    ("TC16", "Gói quá hạn từ 23/10 đến 23/12", "Xử lý đủ 3 kỳ, hẹn 23/01/2027", tc16),
    ("TC17", "Danh sách đã có thứ tự và thứ tự ngược", "Hai thuật toán cho cùng kết quả", tc17),
    ("TC18", "Gói tháng, quý, năm có chi phí năm bằng nhau", "Quy đổi đúng, giữ thứ tự ban đầu", tc18),
    ("TC19", "Lọc 100.000–260.000 đ và khoảng không có gói", "Khớp kết quả duyệt tuần tự; rỗng", tc19),
    ("TC20", "Ghi CSV, thêm một dòng trùng mã, đọc lại", "Dữ liệu khớp, báo lỗi đúng dòng 20", tc20),
    ("TC21", "Trie: gõ 'KHOA ho', 'pre', 'netf'", "Bỏ qua dấu và hoa thường, khớp đầu mỗi từ", tc21),
    ("TC22", "Trie: tiền tố không có, rỗng, cây rỗng, k = 2", "Danh sách rỗng; không quá k kết quả", tc22),
    ("TC23", "Trie: đổi tên một gói, xóa một gói, xóa hết", "Tên cũ biến mất, tên mới có, cây rỗng", tc23),
    ("TC24", "Cái túi: 300 bộ dữ liệu ngẫu nhiên", "Không lệch điểm so với vét cạn lần nào", tc24),
    ("TC25", "Cái túi: ngân sách 0 và ngân sách rất lớn", "Chỉ giữ nhóm thiết yếu, báo thiếu; giữ đủ 18 gói", tc25),
    ("TC26", "Cái túi: ngân sách 1.500.000 đ trên dữ liệu mẫu", "Quy hoạch động 31 điểm, tham lam 30", tc26),
]


def chay_bang():
    bang = []
    for so, dau_vao, mong_doi, ham in KIEM_THU:
        can, thuc = ham()
        bang.append({"Mã": so, "Đầu vào": dau_vao, "Mong đợi": mong_doi,
                     "Thực tế": str(thuc), "Đánh giá": "Đạt" if can == thuc else "KHÔNG ĐẠT"})
    return bang


class KiemThu(unittest.TestCase):
    maxDiff = None


def _tao_ca(ham, mo_ta):
    def ca(self):
        can, thuc = ham()
        self.assertEqual(can, thuc)
    ca.__doc__ = mo_ta
    return ca


for _so, _vao, _mong, _ham in KIEM_THU:                 # mỗi dòng trong bảng thành một ca unittest
    setattr(KiemThu, f"test_{_so.lower()}", _tao_ca(_ham, f"{_vao} -> {_mong}"))

if __name__ == "__main__":
    unittest.main()
