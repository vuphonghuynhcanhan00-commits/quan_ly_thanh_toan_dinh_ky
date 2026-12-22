"""test_thuc_te.py: KIỂM THỬ CÁC CHỨC NĂNG DÙNG THẬT. Chạy: python -m unittest -v test_thuc_te.py

Thẻ và số dư, nhắc hủy gói dùng thử, lưu và nạp lại dữ liệu, đọc sao kê tìm khoản định kỳ.
Mỗi hàm ttXX trả về (mong đợi, thực tế), giống test_thuat_toan.py.
"""
import os
import tempfile
import unittest

from thuat_toan import *
from test_thuat_toan import ma, mot_goi, ql_voi


def tt01():
    ql = QuanLyGoi()
    a = ql.them_the(" gn01 ", "Thẻ ghi nợ", "500.000")
    return ([], ["Thẻ GN01 đã có"], ["Số dư phải là số nguyên không âm"], ["Thiếu mã thẻ"], 500000), \
           (a, ql.them_the("GN01"), ql.them_the("X", so_du=-1), ql.them_the(""), ql.the["GN01"]["so_du"])


def tt02():
    ql = tao_du_lieu_mau()
    ql.chan("Fit Trial")
    db = ql.du_bao_so_du(HOM_NAY)
    gn, td = db["GN01"], db["TD01"]
    return (date(2026, 12, 28), "Cước di động trả sau", 818000, None, 954000), \
           (gn["ngay_thieu"], gn["goi_thieu"], gn["can_nap"], td["ngay_thieu"], td["so_du_cuoi"])


def tt03():
    ql = ql_voi(mot_goi(ma_goi="A", ma_the="T1"), mot_goi(ma_goi="B", ma_the="T1", nha_cung_cap="Chan"),
                mot_goi(ma_goi="C", ma_the="T1", trang_thai="tam_dung"), mot_goi(ma_goi="D", ma_the="T2"))
    ql.them_the("T1", so_du=1_000_000)
    ql.them_the("T2")                                   # chưa nhập số dư thì không dự báo
    ql.chan("chan")
    db = ql.du_bao_so_du(HOM_NAY, so_ngay=40)
    return (["T1"], ["A", "A"], 800000), (list(db), [x["ma_goi"] for x in db["T1"]["su_kien"]], db["T1"]["so_du_cuoi"])


def tt04():
    ql = ql_voi(mot_goi(ma_the="T1", ngay_gia_han="2026-12-23"), mot_goi(ma_goi="T02", ma_the="T1",
                                                                         ngay_gia_han="2026-12-23", so_tien=30000))
    ql.them_the("T1", so_du=50000)
    a = [(x["ma_goi"], x["ket_qua"]) for x in ql.xu_ly_den_han(HOM_NAY)]
    giu = (str(ql.tra_cuu("T01")["ngay_gia_han"]), ql.the["T1"]["so_du"], ma(ql.canh_bao(HOM_NAY))[:1])
    ql.sua_the("T1", so_du=200000)
    b = [(x["ma_goi"], x["ket_qua"]) for x in ql.xu_ly_den_han(HOM_NAY + timedelta(days=1))]
    return ([("T01", "KHONG_DU_TIEN"), ("T02", "THANH_CONG")], ("2026-12-23", 20000, ["T01"]),
            [("T01", "THANH_CONG")], 100000), (a, giu, b, ql.the["T1"]["so_du"])


def tt05():
    ql = ql_voi(mot_goi(dung_thu="có", ngay_gia_han="2026-12-23"))
    truoc = ql.tra_cuu("T01")["dung_thu"]
    ql.xu_ly_den_han(HOM_NAY)
    return (True, False, "2027-01-23"), (truoc, ql.tra_cuu("T01")["dung_thu"], str(ql.tra_cuu("T01")["ngay_gia_han"]))


def tt06():
    ql = tao_du_lieu_mau()
    sap = [(g["ma_goi"], str(g["han_huy"]), g["con_lai"]) for g in ql.dung_thu_sap_het(HOM_NAY)]
    loi = kiem_tra_du_lieu(mot_goi(dung_thu="hình như"))
    return ([("G11", "2026-12-22", 0), ("G12", "2026-12-24", 2)], ["Cột dùng thử chỉ nhận có hoặc không"]), (sap, loi)


def tt07():
    ql = tao_du_lieu_mau()
    ql.xoa_the("GN01")
    return (None, "", 0), (ql.the.get("GN01"), ql.tra_cuu("G01")["ma_the"],
                           sum(g["ma_the"] == "GN01" for g in ql.kho.values()))


def tt08():
    ql = tao_du_lieu_mau()
    ql.chan("Fit Trial")
    for i in range(10):
        ql.xu_ly_den_han(HOM_NAY + timedelta(days=i))
    moi, loi = doc_json(luu_json(ql))
    return (True, True, True, True, [], ma(ql.canh_bao(HOM_NAY))), \
           (moi.kho == ql.kho, moi.the == ql.the, moi.ds_chan == ql.ds_chan, moi.lich_su == ql.lich_su, loi,
            ma(moi.canh_bao(HOM_NAY)))


def tt09():
    van_ban = ("Ngày,Diễn giải,Ghi nợ,Ghi có\n"
               "05-11-2026,TT NETFLIX.COM,\"(260,000)\",\n"
               "06/11/2026,LUONG THANG 11,,15.000.000\n"
               "31/02/2026,LOI NGAY,10.000,\n"
               "07/11/2026,SPOTIFY,59000.00,\n")
    gd, loi = doc_sao_ke(van_ban)
    return ([(date(2026, 11, 5), 260000), (date(2026, 11, 7), 59000)], ["Dòng 4: không đọc được ngày hoặc số tiền"],
            (["Cần có cột ngày, nội dung và số tiền ở dòng đầu"])), \
           ([(x["ngay"], x["so_tien"]) for x in gd], loi, doc_sao_ke("A,B\n1,2\n")[1])


def tt10():
    ql = tao_du_lieu_mau()
    kq = tim_khoan_dinh_ky(doc_sao_ke(MAU_SAO_KE)[0], ql)
    moi = [k["ten_goi_y"] for k in kq if k["ma_co_san"] is None]
    tang = [(k["ma_co_san"], k["gia_cu"], k["so_tien"]) for k in kq if k["tang_gia"]]
    return (7, ["Disney Plus"], [("G03", 79000, 89000)], False), \
           (len(kq), moi, tang, any(k["khoa"] in ("grab", "highlands") for k in kq))


def tt11():
    gd = lambda *ds: [{"ngay": doc_ngay(n), "noi_dung": nd, "so_tien": t} for n, nd, t in ds]
    mot_lan = tim_khoan_dinh_ky(gd(("2026-10-01", "ABC", 1000)))
    khong_deu = tim_khoan_dinh_ky(gd(("2026-10-01", "ABC", 1000), ("2026-10-09", "ABC", 1000), ("2026-11-20", "ABC", 1000)))
    quy = tim_khoan_dinh_ky(gd(("2026-03-15", "EDU QUY", 1500000), ("2026-06-15", "EDU QUY", 1500000)))
    return ([], [], [("quy", "thấp", "2026-09-15")]), \
           (mot_lan, khong_deu, [(k["chu_ky"], k["do_tin_cay"], str(k["du_kien"])) for k in quy])


def tt12():
    ql = tao_du_lieu_mau()
    with tempfile.TemporaryDirectory() as thu_muc:
        ten_file = os.path.join(thu_muc, "goi.csv")
        ghi_csv(ql, ten_file)
        doc, loi = doc_csv(ten_file)
    return (True, [], "GN01", True), (doc.kho == ql.kho, loi, doc.tra_cuu("G11")["ma_the"], doc.tra_cuu("G11")["dung_thu"])


def du_bao_duyet(ql, hom_nay, so_ngay):
    """Cách đối chứng: liệt kê mọi lần trừ của từng gói, sắp theo ngày, rồi cộng dồn."""
    lan, han = [], hom_nay + timedelta(days=so_ngay)
    for g in ql.danh_sach(chi_dang_tra=True):
        if ql.the.get(g["ma_the"], {}).get("so_du") is None:
            continue
        ngay = g["ngay_gia_han"]
        while max(ngay, hom_nay) <= han:
            lan.append((ngay, ql.phieu[g["ma_goi"]], g["ma_the"], g["so_tien"]))
            ngay = cong_chu_ky(ngay, g["chu_ky"], g["ngay_neo"])
    so_du = {m: t["so_du"] for m, t in ql.the.items() if t["so_du"] is not None}
    thap = dict(so_du)
    for _, _, the, tien in sorted(lan):
        so_du[the] -= tien
        thap[the] = min(thap[the], so_du[the])
    return {m: (so_du[m], max(-thap[m], 0)) for m in so_du}


def tt13():
    rd, lech = random.Random(11), 0
    for _ in range(300):
        ql = QuanLyGoi()
        for m in ("A", "B", "C"):
            ql.them_the(m, so_du=rd.choice([None, rd.randint(0, 3_000_000)]))
        for i in range(rd.randint(0, 12)):
            ql.them_goi(**mot_goi(ma_goi=f"X{i}", ma_the=rd.choice("ABC"), so_tien=rd.randint(1, 900) * 1000,
                                  chu_ky=rd.choice(list(SO_THANG)), nha_cung_cap=f"N{rd.randint(0, 3)}",
                                  ngay_gia_han=HOM_NAY + timedelta(days=rd.randint(-20, 90))))
        ql.chan("N0")
        so_ngay = rd.randint(1, 120)
        db = {m: (t["so_du_cuoi"], t["can_nap"]) for m, t in ql.du_bao_so_du(HOM_NAY, so_ngay).items()}
        lech += db != du_bao_duyet(ql, HOM_NAY, so_ngay)
    return 0, lech


KIEM_THU = [
    ("TT01", "Thêm thẻ: hợp lệ, trùng mã, số dư âm, thiếu mã", "Nhận thẻ đúng; từ chối ba trường hợp sai", tt01),
    ("TT02", "Dự báo 30 ngày trên dữ liệu mẫu", "Thẻ ghi nợ thiếu ngày 28/12, cần nạp 818.000 đ", tt02),
    ("TT03", "Dự báo khi có gói bị chặn, tạm dừng, thẻ chưa nhập số dư", "Chỉ tính gói đang trả trên thẻ có số dư", tt03),
    ("TT04", "Thẻ không đủ tiền khi đến hạn, hôm sau nạp thêm", "Từ chối, giữ hạn; hôm sau trừ được", tt04),
    ("TT05", "Gói dùng thử bị trừ tiền lần đầu", "Chuyển thành gói trả phí, hẹn kỳ sau", tt05),
    ("TT06", "Nhắc hủy gói dùng thử; giá trị dùng thử sai", "G11, G12 với đúng hạn hủy; báo lỗi", tt06),
    ("TT07", "Xóa thẻ đang có gói gắn vào", "Gói chuyển về chưa gắn thẻ", tt07),
    ("TT08", "Lưu JSON sau 10 ngày xử lý rồi nạp lại", "Gói, thẻ, danh sách chặn, nhật ký khớp hết", tt08),
    ("TT09", "Sao kê khác tên cột, ngày dd-mm-yyyy, tiền (260,000), dòng tiền vào", "Đọc đúng 2 khoản chi, báo dòng lỗi", tt09),
    ("TT10", "Tìm khoản định kỳ trong sao kê mẫu 3 tháng", "7 khoản, 1 khoản mới, 1 khoản tăng giá; bỏ Grab, cà phê", tt10),
    ("TT11", "Một lần trừ, khoảng cách không đều, gói quý", "Không nhận hai trường hợp đầu; nhận gói quý", tt11),
    ("TT12", "Ghi CSV rồi đọc lại", "Giữ mã thẻ và cờ dùng thử", tt12),
    ("TT13", "Dự báo số dư: 300 bộ dữ liệu ngẫu nhiên", "Heap khớp cách liệt kê rồi sắp xếp, không lệch lần nào", tt13),
]


def chay_bang():
    bang = []
    for so, dau_vao, mong_doi, ham in KIEM_THU:
        can, thuc = ham()
        bang.append({"Mã": so, "Đầu vào": dau_vao, "Mong đợi": mong_doi,
                     "Thực tế": str(thuc), "Đánh giá": "Đạt" if can == thuc else "KHÔNG ĐẠT"})
    return bang


class KiemThuThucTe(unittest.TestCase):
    maxDiff = None


def _tao_ca(ham, mo_ta):
    def ca(self):
        can, thuc = ham()
        self.assertEqual(can, thuc)
    ca.__doc__ = mo_ta
    return ca


for _so, _vao, _mong, _ham in KIEM_THU:
    setattr(KiemThuThucTe, f"test_{_so.lower()}", _tao_ca(_ham, f"{_vao} -> {_mong}"))

if __name__ == "__main__":
    unittest.main()
