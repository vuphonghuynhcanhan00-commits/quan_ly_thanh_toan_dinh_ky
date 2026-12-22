"""thuat_toan.py: TẦNG GIẢI THUẬT, Nhóm 7, BAF713_261_L12.

Đề tài: Quản lý thanh toán định kỳ và cảnh báo gia hạn tự động trên thẻ ngân hàng.
Mọi cấu trúc dữ liệu và giải thuật nằm ở file này; menu.py, app.py và file kiểm thử chỉ gọi lại.
Dữ liệu chỉ là MÔ PHỎNG, không dùng thông tin thật của khách hàng.
"""
import calendar
import csv
import heapq
import io
import json
import random
import re
import statistics
import time
import unicodedata
from datetime import date, timedelta

SO_THANG = {"thang": 1, "quy": 3, "nam": 12}          # chu kỳ -> số tháng
TRANG_THAI = ("hoat_dong", "tam_dung")
NHOM_THIET_YEU = {"Hóa đơn", "Bảo hiểm"}              # không gợi ý cắt giảm
DIEM_NHOM = {"Công việc": 4, "Học tập": 4, "Lưu trữ": 3, "Sức khỏe": 3, "Giải trí": 2}
DON_VI = 1000                                          # cái túi tính theo nghìn đồng
COT = ["ma_goi", "ten_dv", "nha_cung_cap", "nhom", "so_tien",
       "chu_ky", "ngay_gia_han", "trang_thai", "ma_the", "dung_thu"]


# ==================== 1. CHUẨN HÓA VÀ KIỂM TRA DỮ LIỆU ====================
def chuan_hoa_ncc(ten):
    """' Fit  Trial ' và 'FIT TRIAL' phải là cùng một nhà cung cấp."""
    return " ".join(str(ten).split()).casefold()


def doc_so_tien(gia_tri):
    """Trả về số nguyên VND, hoặc None nếu không đọc được."""
    if isinstance(gia_tri, bool):
        return None
    if isinstance(gia_tri, int):
        return gia_tri
    chuoi = str(gia_tri).strip()
    if re.fullmatch(r"-?[0-9]+", chuoi):
        return int(chuoi)
    if re.fullmatch(r"[0-9]{1,3}([.,][0-9]{3})+", chuoi):   # 260.000 hoặc 1,200,000
        return int(re.sub(r"[.,]", "", chuoi))
    return None


def doc_ngay(gia_tri):
    """Nhận date hoặc chuỗi YYYY-MM-DD. Trả về date, hoặc None nếu sai."""
    if isinstance(gia_tri, date):
        return gia_tri
    chuoi = str(gia_tri).strip()
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", chuoi):
        return None
    try:
        return date.fromisoformat(chuoi)
    except ValueError:                                  # ví dụ 2026-02-30
        return None


def doc_co_khong(gia_tri):
    """Đọc ô 'có/không' (dùng cho cột dung_thu). Trả về True, False hoặc None nếu không hiểu."""
    if isinstance(gia_tri, bool):
        return gia_tri
    chuoi = bo_dau(gia_tri or "")
    if chuoi in ("", "khong", "0", "false", "no", "n"):
        return False
    if chuoi in ("co", "1", "true", "yes", "y", "x"):
        return True
    return None


def kiem_tra_du_lieu(goi, kho=None):
    """Trả về danh sách lỗi; danh sách rỗng nghĩa là hợp lệ."""
    loi = []
    ma = str(goi.get("ma_goi", "")).strip().upper()
    if ma == "":
        loi.append("Thiếu mã gói")
    elif kho is not None and ma in kho:                 # tra khóa dict: O(1)
        loi.append(f"Mã {ma} đã tồn tại")
    for truong, nhan in (("ten_dv", "tên dịch vụ"), ("nha_cung_cap", "nhà cung cấp")):
        if str(goi.get(truong, "")).strip() == "":
            loi.append(f"Thiếu {nhan}")
    tien = doc_so_tien(goi.get("so_tien", ""))
    if tien is None:
        loi.append("Số tiền không phải số nguyên")
    elif tien <= 0:
        loi.append("Số tiền phải lớn hơn 0")
    if goi.get("chu_ky") not in SO_THANG:
        loi.append("Chu kỳ phải là thang, quy hoặc nam")
    if doc_ngay(goi.get("ngay_gia_han", "")) is None:
        loi.append("Ngày gia hạn không đúng dạng YYYY-MM-DD hoặc không có thật")
    if goi.get("trang_thai", "hoat_dong") not in TRANG_THAI:
        loi.append("Trạng thái phải là hoat_dong hoặc tam_dung")
    if doc_co_khong(goi.get("dung_thu", False)) is None:
        loi.append("Cột dùng thử chỉ nhận có hoặc không")
    return loi


def cong_chu_ky(ngay, chu_ky, ngay_neo):
    """Ngày gia hạn kế tiếp. ngay_neo giữ ngày gốc: 31/01 -> 28/02 -> 31/03."""
    thu_tu = ngay.year * 12 + (ngay.month - 1) + SO_THANG[chu_ky]
    nam, thang = thu_tu // 12, thu_tu % 12 + 1
    ngay_cuoi = calendar.monthrange(nam, thang)[1]
    return date(nam, thang, min(ngay_neo, ngay_cuoi))


# ==================== 2. TRIE: GỢI Ý TÊN THEO TIỀN TỐ ====================
def bo_dau(chuoi):
    """'Khóa  học' -> 'khoa hoc', để gõ không dấu vẫn tìm ra."""
    tach = unicodedata.normalize("NFD", str(chuoi).casefold().replace("đ", "d"))
    return " ".join("".join(c for c in tach if unicodedata.category(c) != "Mn").split())


class NutTrie:
    __slots__ = ("con", "ma")

    def __init__(self):
        self.con = {}            # ký tự -> nút con
        self.ma = set()          # mã các gói có tên kết thúc tại nút này


class Trie:
    """Cây tiền tố. Mỗi tên được chèn từ đầu từng từ, nên gõ 'pre' ra 'Spotify Premium'."""

    def __init__(self):
        self.goc = NutTrie()

    @staticmethod
    def cac_khoa(ten):
        tu = bo_dau(ten).split()
        return [" ".join(tu[i:]) for i in range(len(tu))]

    def them(self, ten, ma):
        for khoa in self.cac_khoa(ten):
            nut = self.goc
            for ky_tu in khoa:
                nut = nut.con.setdefault(ky_tu, NutTrie())
            nut.ma.add(ma)

    def xoa(self, ten, ma):
        for khoa in self.cac_khoa(ten):
            duong, nut = [], self.goc
            for ky_tu in khoa:
                if ky_tu not in nut.con:
                    break
                duong.append((nut, ky_tu))
                nut = nut.con[ky_tu]
            else:
                nut.ma.discard(ma)
                for cha, ky_tu in reversed(duong):      # tỉa các nút không còn dùng
                    if cha.con[ky_tu].con or cha.con[ky_tu].ma:
                        break
                    del cha.con[ky_tu]

    def goi_y(self, tien_to, k=5):
        """Tối đa k mã gói có một từ bắt đầu bằng tien_to, theo thứ tự chữ cái."""
        nut, khoa, ket_qua = self.goc, bo_dau(tien_to), []
        if not khoa:
            return []
        for ky_tu in khoa:                              # đi xuống theo tiền tố: O(m)
            nut = nut.con.get(ky_tu)
            if nut is None:
                return []
        ngan_xep = [nut]                                # duyệt cây con theo chiều sâu
        while ngan_xep and len(ket_qua) < k:
            nut = ngan_xep.pop()
            ket_qua += [m for m in sorted(nut.ma) if m not in ket_qua]
            ngan_xep += [nut.con[c] for c in sorted(nut.con, reverse=True)]
        return ket_qua[:k]


# ==================== 3. LỚP QuanLyGoi: DICT + SET + HEAP + LIST ====================
class QuanLyGoi:
    def __init__(self):
        self.kho = {}            # DICT: ma_goi -> thông tin gói
        self.ds_chan = set()     # SET : tên nhà cung cấp bị chặn (đã chuẩn hóa)
        self.heap = []           # HEAP: (ngày gia hạn, số thứ tự, ma_goi)
        self.phieu = {}          # ma_goi -> số thứ tự của phần tử heap còn hiệu lực
        self.dem = 0             # bộ đếm cấp số thứ tự
        self.lich_su = []        # LIST: nhật ký giao dịch theo thời gian
        self.trie = Trie()       # TRIE: tên dịch vụ -> mã gói, để gợi ý khi gõ
        self.the = {}            # DICT: ma_the -> {ten, so_du}; so_du None nghĩa là chưa nhập

    # ---------- DICT: thêm, tra cứu, sửa, xóa ----------
    def them_goi(self, **goi):
        loi = kiem_tra_du_lieu(goi, self.kho)
        if loi:
            return loi
        ngay = doc_ngay(goi["ngay_gia_han"])
        ma = str(goi["ma_goi"]).strip().upper()
        self.kho[ma] = {
            "ma_goi": ma,
            "ten_dv": str(goi["ten_dv"]).strip(),
            "nha_cung_cap": " ".join(str(goi["nha_cung_cap"]).split()),
            "nhom": str(goi.get("nhom", "")).strip() or "Khác",
            "so_tien": doc_so_tien(goi["so_tien"]),
            "chu_ky": goi["chu_ky"],
            "ngay_gia_han": ngay,
            "ngay_neo": ngay.day,
            "trang_thai": goi.get("trang_thai", "hoat_dong"),
            "ma_the": str(goi.get("ma_the") or "").strip().upper(),
            "dung_thu": doc_co_khong(goi.get("dung_thu", False)),
        }
        self.trie.them(self.kho[ma]["ten_dv"], ma)
        self._xep_lich(ma)
        return []

    def tra_cuu(self, ma_goi):
        return self.kho.get(str(ma_goi).strip().upper())   # trung bình O(1)

    def sua_goi(self, ma_goi, **thay_doi):
        goi = self.tra_cuu(ma_goi)
        if goi is None:
            return ["Không tìm thấy mã gói"]
        la = [t for t in thay_doi if t not in COT or t == "ma_goi"]
        if la:
            return [f"Không được sửa trường {t}" for t in la]
        ban_moi = {**goi, **thay_doi}
        loi = kiem_tra_du_lieu(ban_moi)                 # kiểm tra trước, ghi sau
        if loi:
            return loi
        ban_moi["so_tien"] = doc_so_tien(ban_moi["so_tien"])
        ban_moi["ngay_gia_han"] = doc_ngay(ban_moi["ngay_gia_han"])
        ban_moi["ma_the"] = str(ban_moi.get("ma_the") or "").strip().upper()
        ban_moi["dung_thu"] = doc_co_khong(ban_moi.get("dung_thu", False))
        if "ngay_gia_han" in thay_doi:
            ban_moi["ngay_neo"] = ban_moi["ngay_gia_han"].day
        self.trie.xoa(goi["ten_dv"], goi["ma_goi"])
        self.trie.them(ban_moi["ten_dv"], goi["ma_goi"])
        self.kho[goi["ma_goi"]] = ban_moi
        if "ngay_gia_han" in thay_doi or "trang_thai" in thay_doi:
            self._xep_lich(goi["ma_goi"])
        return []

    def xoa_goi(self, ma_goi):
        goi = self.kho.pop(str(ma_goi).strip().upper(), None)
        if goi is not None:
            self.phieu.pop(goi["ma_goi"], None)         # phần tử heap cũ hết hiệu lực
            self.trie.xoa(goi["ten_dv"], goi["ma_goi"])
        return goi

    # ---------- TRIE: gợi ý tên ----------
    def goi_y_ten(self, tien_to, k=5):
        return [self.kho[m] for m in self.trie.goi_y(tien_to, k)]

    # ---------- SET: danh sách chặn ----------
    def chan(self, nha_cung_cap):
        self.ds_chan.add(chuan_hoa_ncc(nha_cung_cap))

    def bo_chan(self, nha_cung_cap):
        self.ds_chan.discard(chuan_hoa_ncc(nha_cung_cap))

    def bi_chan(self, nha_cung_cap):
        return chuan_hoa_ncc(nha_cung_cap) in self.ds_chan

    # ---------- DICT: thẻ ngân hàng và số dư ----------
    def them_the(self, ma_the, ten="", so_du=None):
        ma = str(ma_the).strip().upper()
        loi = ["Thiếu mã thẻ"] if not ma else [f"Thẻ {ma} đã có"] if ma in self.the else []
        tien = None if so_du in (None, "") else doc_so_tien(so_du)
        if so_du not in (None, "") and (tien is None or tien < 0):
            loi.append("Số dư phải là số nguyên không âm")
        if not loi:
            self.the[ma] = {"ma_the": ma, "ten": str(ten).strip() or ma, "so_du": tien}
        return loi

    def sua_the(self, ma_the, ten=None, so_du=None):
        the = self.the.get(str(ma_the).strip().upper())
        if the is None:
            return ["Không tìm thấy thẻ"]
        tien = None if so_du in (None, "") else doc_so_tien(so_du)
        if so_du not in (None, "") and (tien is None or tien < 0):
            return ["Số dư phải là số nguyên không âm"]
        if ten is not None:
            the["ten"] = str(ten).strip() or the["ma_the"]
        the["so_du"] = tien
        return []

    def xoa_the(self, ma_the):
        """Xóa thẻ; các gói đang gắn thẻ này chuyển về 'chưa gắn thẻ'."""
        the = self.the.pop(str(ma_the).strip().upper(), None)
        if the is not None:
            for goi in self.kho.values():
                if goi["ma_the"] == the["ma_the"]:
                    goi["ma_the"] = ""
        return the

    def du_bao_so_du(self, hom_nay, so_ngay=30):
        """Lần lượt trừ các khoản sắp đến trong so_ngay ngày, báo thẻ nào sẽ thiếu tiền.

        Mỗi gói đang trả tiền có một phần tử trong heap: (ngày trừ kế tiếp, mã gói).
        Lấy khoản sớm nhất ra, trừ vào số dư của thẻ, rồi đẩy kỳ kế tiếp của gói đó vào lại.
        Chi phí O((p + k) log p), p là số gói, k là số lần trừ trong khoảng dự báo.
        """
        han_cuoi = hom_nay + timedelta(days=so_ngay)
        so_du = {m: t["so_du"] for m, t in self.the.items() if t["so_du"] is not None}
        ket_qua = {m: {"ma_the": m, "ten": self.the[m]["ten"], "so_du": so_du[m], "tong_tru": 0,
                       "thap_nhat": so_du[m], "ngay_thieu": None, "goi_thieu": None, "su_kien": []}
                   for m in so_du}
        cho = [(g["ngay_gia_han"], g["ma_goi"]) for g in self.danh_sach(chi_dang_tra=True)
               if g["ma_the"] in so_du]
        heapq.heapify(cho)
        while cho and max(cho[0][0], hom_nay) <= han_cuoi:
            ngay, ma = heapq.heappop(cho)
            goi, the = self.kho[ma], ket_qua[self.kho[ma]["ma_the"]]
            ngay_tru = max(ngay, hom_nay)               # khoản quá hạn sẽ bị trừ ngay hôm nay
            so_du[goi["ma_the"]] -= goi["so_tien"]
            the["tong_tru"] += goi["so_tien"]
            the["su_kien"].append({"ngay": ngay_tru, "ma_goi": ma, "ten_dv": goi["ten_dv"],
                                   "so_tien": goi["so_tien"], "so_du_sau": so_du[goi["ma_the"]]})
            if so_du[goi["ma_the"]] < 0 and the["ngay_thieu"] is None:
                the["ngay_thieu"], the["goi_thieu"] = ngay_tru, goi["ten_dv"]
            the["thap_nhat"] = min(the["thap_nhat"], so_du[goi["ma_the"]])
            heapq.heappush(cho, (cong_chu_ky(ngay, goi["chu_ky"], goi["ngay_neo"]), ma))
        for the in ket_qua.values():
            the["so_du_cuoi"] = the["so_du"] - the["tong_tru"]
            the["can_nap"] = max(-the["thap_nhat"], 0)
        return ket_qua

    # ---------- HEAP: lịch gia hạn và cảnh báo ----------
    def _xep_lich(self, ma):
        """Đưa gói vào heap. Phần tử cũ của cùng mã tự hết hiệu lực (xóa lười)."""
        self.phieu.pop(ma, None)
        goi = self.kho[ma]
        if goi["trang_thai"] == "hoat_dong":
            self.dem += 1
            self.phieu[ma] = self.dem
            heapq.heappush(self.heap, (goi["ngay_gia_han"], self.dem, ma))

    def _bo_phan_tu_cu(self):
        """Gỡ các phần tử hết hiệu lực đang nằm ở đỉnh heap."""
        while self.heap and self.phieu.get(self.heap[0][2]) != self.heap[0][1]:
            heapq.heappop(self.heap)

    def goi_gap_nhat(self):
        self._bo_phan_tu_cu()
        return self.kho[self.heap[0][2]] if self.heap else None

    def canh_bao(self, hom_nay, so_ngay=7):
        """Các gói đến hạn trong so_ngay tới, gấp nhất đứng trước."""
        han_cuoi = hom_nay + timedelta(days=so_ngay)
        lay_ra, ket_qua = [], []
        self._bo_phan_tu_cu()
        while self.heap and self.heap[0][0] <= han_cuoi:
            phan_tu = heapq.heappop(self.heap)
            lay_ra.append(phan_tu)
            goi = self.kho[phan_tu[2]]
            con_lai = (phan_tu[0] - hom_nay).days
            ket_qua.append({**goi, "con_lai": con_lai, "muc": muc_canh_bao(con_lai),
                            "bi_chan": self.bi_chan(goi["nha_cung_cap"])})
            self._bo_phan_tu_cu()
        for phan_tu in lay_ra:                          # chỉ xem, nên trả lại heap
            heapq.heappush(self.heap, phan_tu)
        return ket_qua

    def xu_ly_den_han(self, hom_nay):
        """Mô phỏng ngân hàng xử lý lệnh trừ tiền của mọi gói đã đến hạn.

        Bị chặn: từ chối và tạm dừng gói. Thẻ không đủ tiền: từ chối, gói giữ nguyên hạn
        để hôm sau trừ lại. Thành công: trừ số dư của thẻ (nếu đã nhập) và hẹn kỳ kế tiếp.
        """
        moi, cho_lai = [], []
        goi = self.goi_gap_nhat()
        while goi is not None and goi["ngay_gia_han"] <= hom_nay:
            the = self.the.get(goi["ma_the"])
            if self.bi_chan(goi["nha_cung_cap"]):
                ket_qua = "TU_CHOI"
            elif the is not None and the["so_du"] is not None and the["so_du"] < goi["so_tien"]:
                ket_qua = "KHONG_DU_TIEN"
            else:
                ket_qua = "THANH_CONG"
            moi.append({"ngay": goi["ngay_gia_han"], "ma_goi": goi["ma_goi"],
                        "nha_cung_cap": goi["nha_cung_cap"], "so_tien": goi["so_tien"],
                        "ma_the": goi["ma_the"], "ket_qua": ket_qua})
            if ket_qua == "TU_CHOI":
                goi["trang_thai"] = "tam_dung"          # rời khỏi lịch gia hạn
                self._xep_lich(goi["ma_goi"])
            elif ket_qua == "KHONG_DU_TIEN":
                self.phieu.pop(goi["ma_goi"])           # tạm gỡ khỏi heap, cuối hàm đưa lại
                cho_lai.append(goi["ma_goi"])
            else:
                if the is not None and the["so_du"] is not None:
                    the["so_du"] -= goi["so_tien"]
                goi["dung_thu"] = False                 # hết dùng thử, từ nay là gói trả phí
                goi["ngay_gia_han"] = cong_chu_ky(goi["ngay_gia_han"], goi["chu_ky"],
                                                  goi["ngay_neo"])
                self._xep_lich(goi["ma_goi"])
            goi = self.goi_gap_nhat()
        for ma in cho_lai:
            self._xep_lich(ma)
        self.lich_su.extend(moi)
        return moi

    def dung_thu_sap_het(self, hom_nay, so_ngay=7):
        """Gói dùng thử sắp tự chuyển sang trả phí. Hạn hủy là trước ngày trừ tiền một ngày."""
        return [{**g, "han_huy": g["ngay_gia_han"] - timedelta(days=1)}
                for g in self.canh_bao(hom_nay, so_ngay) if g["dung_thu"]]

    # ---------- LIST: danh sách để sắp xếp, tìm kiếm, thống kê ----------
    def danh_sach(self, chi_dang_tra=False):
        """chi_dang_tra=True: bỏ gói tạm dừng và gói của nhà cung cấp bị chặn."""
        return [g for g in self.kho.values()
                if not chi_dang_tra or (g["trang_thai"] == "hoat_dong"
                                        and not self.bi_chan(g["nha_cung_cap"]))]


def muc_canh_bao(con_lai):
    if con_lai < 0:
        return "QUÁ HẠN"
    if con_lai <= 1:
        return "KHẨN (≤ 1 ngày)"
    if con_lai <= 3:
        return "GẤP (≤ 3 ngày)"
    if con_lai <= 7:
        return "SẮP ĐẾN (≤ 7 ngày)"
    return "CHƯA GẤP"


# ==================== 4. SẮP XẾP, TÌM KIẾM, THỐNG KÊ ====================
def chi_phi_nam(goi):
    """Quy mọi chu kỳ về một năm để so sánh công bằng."""
    return goi["so_tien"] * 12 // SO_THANG[goi["chu_ky"]]


def sap_xep_tron(ds, khoa, giam_dan=False):
    """Merge sort, ổn định, trả về list mới. Luôn O(n log n)."""
    if len(ds) <= 1:
        return list(ds)
    giua = len(ds) // 2
    trai = sap_xep_tron(ds[:giua], khoa, giam_dan)
    phai = sap_xep_tron(ds[giua:], khoa, giam_dan)
    ket_qua, i, j = [], 0, 0
    while i < len(trai) and j < len(phai):
        a, b = khoa(trai[i]), khoa(phai[j])
        if (a >= b) if giam_dan else (a <= b):          # dấu "=" giữ tính ổn định
            ket_qua.append(trai[i])
            i += 1
        else:
            ket_qua.append(phai[j])
            j += 1
    return ket_qua + trai[i:] + phai[j:]


def sap_xep_chen(ds, khoa, giam_dan=False):
    """Insertion sort, dùng để đối chứng. Tốt nhất O(n), trung bình O(n²)."""
    a = list(ds)
    for i in range(1, len(a)):
        x, kx, j = a[i], khoa(a[i]), i - 1
        while j >= 0 and ((khoa(a[j]) < kx) if giam_dan else (khoa(a[j]) > kx)):
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a


def tim_tuan_tu(ds, ma_goi):
    for goi in ds:
        if goi["ma_goi"] == ma_goi:
            return goi
    return None


def tim_theo_tu_khoa(ds, tu_khoa):
    tu_khoa = tu_khoa.strip().casefold()
    return [g for g in ds if tu_khoa in g["ten_dv"].casefold()
            or tu_khoa in g["nha_cung_cap"].casefold()]


def vi_tri_dau_tien(ds_tang, muc_tien):
    """Tìm nhị phân: vị trí gói đầu tiên có so_tien >= muc_tien. O(log n)."""
    trai, phai = 0, len(ds_tang)
    while trai < phai:
        giua = (trai + phai) // 2
        if ds_tang[giua]["so_tien"] < muc_tien:
            trai = giua + 1
        else:
            phai = giua
    return trai


def loc_khoang_tien(ds_tang, tu, den):
    """ds_tang phải được sắp tăng dần theo so_tien; den là số nguyên."""
    return ds_tang[vi_tri_dau_tien(ds_tang, tu):vi_tri_dau_tien(ds_tang, den + 1)]


def thong_ke(ds):
    tong_nam, theo_nhom, theo_the = 0, {}, {}
    for goi in ds:                                      # một lần duyệt: O(n)
        tien = chi_phi_nam(goi)
        tong_nam += tien
        theo_nhom[goi["nhom"]] = theo_nhom.get(goi["nhom"], 0) + tien
        the = goi.get("ma_the") or "Chưa gắn thẻ"
        theo_the[the] = theo_the.get(the, 0) + tien
    return {"so_goi": len(ds), "tong_nam": tong_nam,
            "tong_thang": round(tong_nam / 12), "theo_nhom": theo_nhom, "theo_the": theo_the}


def goi_y_cat_giam(ds, k=3):
    """Top-k gói tốn nhất mỗi năm, bỏ qua nhóm thiết yếu."""
    xet = [g for g in ds if g["nhom"] not in NHOM_THIET_YEU]
    return sap_xep_tron(xet, chi_phi_nam, giam_dan=True)[:k]


# ==================== 5. CÁI TÚI: GIỮ GÓI NÀO KHI NGÂN SÁCH CÓ HẠN ====================
def cai_tui(nang, gia, suc_chua):
    """Quy hoạch động, cái túi 0/1. Trả về chỉ số các món được chọn. O(n * suc_chua).

    bang[i][w] = tổng điểm lớn nhất khi chỉ xét i món đầu và túi chứa được w.
    """
    suc_chua = min(max(suc_chua, 0), sum(nang))
    bang = [[0] * (suc_chua + 1)]
    for c, v in zip(nang, gia):
        truoc, dong = bang[-1], bang[-1][:]             # mặc định: không lấy món này
        for w in range(c, suc_chua + 1):
            if truoc[w - c] + v > dong[w]:
                dong[w] = truoc[w - c] + v              # lấy món này thì tốt hơn
        bang.append(dong)
    w = bang[-1].index(bang[-1][-1])                    # cùng điểm thì lấy phương án rẻ nhất
    chon = []
    for i in range(len(nang), 0, -1):                   # truy vết từ dưới lên
        if bang[i][w] != bang[i - 1][w]:
            chon.append(i - 1)
            w -= nang[i - 1]
    return chon[::-1]


def cai_tui_tham_lam(nang, gia, suc_chua):
    """Lấy dần món có điểm trên mỗi đồng cao nhất. Nhanh nhưng có thể không tối ưu."""
    chon = []
    for i in sap_xep_tron(list(range(len(nang))), lambda i: gia[i] / nang[i], giam_dan=True):
        if nang[i] <= suc_chua:
            chon.append(i)
            suc_chua -= nang[i]
    return sorted(chon)


def cai_tui_vet_can(nang, gia, suc_chua):
    """Thử mọi tập con, dùng để kiểm chứng. O(2^n)."""
    def thu(i, con_cho):
        if i == len(nang):
            return 0, []
        tot = thu(i + 1, con_cho)
        if nang[i] <= con_cho:
            diem, chon = thu(i + 1, con_cho - nang[i])
            if diem + gia[i] > tot[0]:
                tot = diem + gia[i], [i] + chon
        return tot
    return thu(0, suc_chua)[1]


def chi_phi_thang(goi):
    return -(-goi["so_tien"] // SO_THANG[goi["chu_ky"]])   # làm tròn lên


def diem_can_thiet(goi, diem=None):
    """Điểm 1-5 do người dùng chấm; chưa chấm thì lấy điểm mặc định theo nhóm."""
    return (diem or {}).get(goi["ma_goi"], DIEM_NHOM.get(goi["nhom"], 3))


def chon_goi_giu(ds, ngan_sach, diem=None, cach=cai_tui):
    """Chọn gói nên giữ để tổng điểm cần thiết lớn nhất mà không vượt ngân sách tháng.

    Nhóm thiết yếu luôn được giữ trước. 'thieu' > 0 nghĩa là riêng nhóm này đã vượt ngân sách.
    """
    bat_buoc = [g for g in ds if g["nhom"] in NHOM_THIET_YEU]
    xet = [g for g in ds if g["nhom"] not in NHOM_THIET_YEU]
    con_lai = ngan_sach - sum(map(chi_phi_thang, bat_buoc))
    nang = [-(-chi_phi_thang(g) // DON_VI) for g in xet]
    gia = [diem_can_thiet(g, diem) for g in xet]
    chon = set(cach(nang, gia, max(con_lai, 0) // DON_VI))
    giu = bat_buoc + [g for i, g in enumerate(xet) if i in chon]
    return {"giu": giu, "bo": [g for i, g in enumerate(xet) if i not in chon],
            "tong_thang": sum(map(chi_phi_thang, giu)), "tong_diem": sum(gia[i] for i in chon),
            "thieu": max(-con_lai, 0)}


# ==================== 6. ĐỌC / GHI CSV ====================
def ghi_csv(ql, ten_file):
    with open(ten_file, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COT, extrasaction="ignore")
        w.writeheader()
        w.writerows({**g, "dung_thu": "co" if g["dung_thu"] else ""} for g in ql.danh_sach())
    return len(ql.kho)


def doc_csv(ten_file):
    """Trả về (QuanLyGoi, danh sách (số dòng, lỗi)). Dòng lỗi bị bỏ qua."""
    ql, loi_doc = QuanLyGoi(), []
    with open(ten_file, encoding="utf-8-sig", newline="") as f:
        for so_dong, dong in enumerate(csv.DictReader(f), start=2):
            loi = ql.them_goi(**{c: dong.get(c) or "" for c in COT})
            if loi:
                loi_doc.append((so_dong, loi))
    return ql, loi_doc


def luu_json(ql):
    """Toàn bộ dữ liệu của người dùng thành một chuỗi JSON, để tải về và nạp lại sau."""
    ngay = lambda d: d.isoformat()
    return json.dumps({
        "phien_ban": 1,
        "goi": [{**g, "ngay_gia_han": ngay(g["ngay_gia_han"])} for g in ql.kho.values()],
        "the": list(ql.the.values()), "chan": sorted(ql.ds_chan),
        "lich_su": [{**x, "ngay": ngay(x["ngay"])} for x in ql.lich_su]}, ensure_ascii=False, indent=1)


def doc_json(van_ban):
    """Ngược với luu_json. Trả về (QuanLyGoi, danh sách lỗi)."""
    du_lieu, ql, loi = json.loads(van_ban), QuanLyGoi(), []
    for t in du_lieu.get("the", []):
        loi += ql.them_the(t.get("ma_the", ""), t.get("ten", ""), t.get("so_du"))
    for g in du_lieu.get("goi", []):
        loi_goi = ql.them_goi(**{c: g.get(c, "") for c in COT})
        if loi_goi:
            loi.append(f"{g.get('ma_goi', '?')}: {', '.join(loi_goi)}")
        elif g.get("ngay_neo"):
            ql.kho[str(g["ma_goi"]).strip().upper()]["ngay_neo"] = int(g["ngay_neo"])
    for ncc in du_lieu.get("chan", []):
        ql.chan(ncc)
    ql.lich_su = [{**x, "ngay": doc_ngay(x["ngay"])} for x in du_lieu.get("lich_su", [])]
    return ql, loi


# ==================== 7. ĐỌC SAO KÊ, TỰ TÌM KHOẢN ĐỊNH KỲ ====================
BO_QUA = set("""tt thanh toan thanhtoan payment pay pos qr gd giao dich dinh ky visa mastercard master
the tai tu ref ma com vn www bill billing subscription sub auto debit online ecom purchase mua hang
ck chuyen khoan cuoc phi trich no""".split())
KHOANG_KY = {"thang": (25, 35), "quy": (80, 100), "nam": (350, 380)}


def doc_ngay_sao_ke(chuoi):
    """Nhận 05/12/2026, 5/12/2026, 05-12-2026 hoặc 2026-12-05."""
    chuoi = str(chuoi).strip().split(" ")[0]
    m = re.fullmatch(r"([0-9]{1,2})[/-]([0-9]{1,2})[/-]([0-9]{4})", chuoi)
    if m:
        try:
            return date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return None
    return doc_ngay(chuoi)


def doc_tien_sao_ke(chuoi):
    """Nhận -260.000, 260,000, 260000.00 hoặc (260.000). Trả về số dương hoặc None."""
    chuoi = re.sub(r"[đ₫\s]|vnd", "", str(chuoi).strip().casefold()).strip("()+-")
    chuoi = re.sub(r"[.,]00$", "", chuoi)
    tien = doc_so_tien(chuoi)
    return tien if tien else None


def doc_sao_ke(van_ban):
    """Đọc sao kê dạng CSV có cột ngày, nội dung và số tiền (chi ra). Trả về (giao dịch, lỗi)."""
    dong = list(csv.reader(io.StringIO(van_ban.lstrip("\ufeff"))))
    if not dong:
        return [], ["File rỗng"]
    dau = [bo_dau(c) for c in dong[0]]
    tim = lambda *tu: next((i for i, c in enumerate(dau) if any(t in c for t in tu)), None)
    c_ngay, c_noi_dung = tim("ngay", "date"), tim("noi dung", "mo ta", "dien giai", "description", "chi tiet")
    c_tien = tim("ghi no", "phat sinh no", "so tien", "debit", "amount")
    if None in (c_ngay, c_noi_dung, c_tien):
        return [], ["Cần có cột ngày, nội dung và số tiền ở dòng đầu"]
    giao_dich, loi = [], []
    for so, d in enumerate(dong[1:], start=2):
        if not any(x.strip() for x in d):
            continue
        if len(d) <= max(c_ngay, c_noi_dung, c_tien):
            loi.append(f"Dòng {so}: thiếu cột")
            continue
        ngay, tien = doc_ngay_sao_ke(d[c_ngay]), doc_tien_sao_ke(d[c_tien])
        if ngay is None or tien is None:
            if d[c_tien].strip():
                loi.append(f"Dòng {so}: không đọc được ngày hoặc số tiền")
            continue                                    # dòng tiền vào để trống cột chi: bỏ qua
        giao_dich.append({"ngay": ngay, "noi_dung": d[c_noi_dung].strip(), "so_tien": tien})
    return giao_dich, loi


def tu_khoa_ncc(noi_dung):
    """'TT DINH KY NETFLIX.COM REF 4821' -> ['netflix']: bỏ dấu, bỏ mã số và từ chung chung."""
    tu = re.sub(r"[^a-z0-9]+", " ", bo_dau(noi_dung)).split()
    return [t for t in tu if len(t) > 1 and t not in BO_QUA and not re.search(r"[0-9]", t)] or ["khac"]


def tim_khoan_dinh_ky(giao_dich, ql=None):
    """Tìm khoản trừ lặp lại đều đặn trong sao kê.

    1. DICT gom giao dịch theo từ khóa nhà cung cấp.
    2. Trong mỗi nhóm, sắp theo số tiền rồi tách cụm khi hai mức liền nhau chênh quá 15%.
    3. Mỗi cụm có từ 2 lần trở lên: sắp theo ngày, xem khoảng cách giữa các lần có đều
       quanh 30, 90 hoặc 365 ngày không. Có thì coi là khoản định kỳ.
    """
    nhom = {}
    for gd in giao_dich:                                # O(n)
        tu = tu_khoa_ncc(gd["noi_dung"])
        nhom.setdefault(tu[0], []).append({**gd, "tu": tu})
    ket_qua = []
    for khoa, ds in nhom.items():
        theo_tien, cum = sap_xep_tron(ds, lambda x: x["so_tien"]), []
        for gd in theo_tien:
            if cum and gd["so_tien"] <= cum[-1][-1]["so_tien"] * 1.15:
                cum[-1].append(gd)
            else:
                cum.append([gd])
        for c in cum:
            c = sap_xep_tron(c, lambda x: x["ngay"])
            ngay = [x["ngay"] for x in c]
            khoang = [(b - a).days for a, b in zip(ngay, ngay[1:]) if (b - a).days > 0]
            if not khoang:
                continue
            giua = statistics.median(khoang)
            chu_ky = next((k for k, (lo, hi) in KHOANG_KY.items() if lo <= giua <= hi), None)
            if chu_ky is None or sum(KHOANG_KY[chu_ky][0] <= k <= KHOANG_KY[chu_ky][1] for k in khoang) < len(khoang):
                continue
            cuoi, dau_tien = c[-1], c[0]
            ten = " ".join(cuoi["tu"][:2]).title()
            co_san = None
            if ql is not None:
                co_san = next((g for g in ql.kho.values()
                               if tu_khoa_ncc(g["nha_cung_cap"])[0] == khoa
                               and abs(g["so_tien"] - cuoi["so_tien"]) <= 0.15 * g["so_tien"]), None)
            ket_qua.append({
                "khoa": khoa, "ten_goi_y": ten, "nha_cung_cap": khoa.title(), "so_tien": cuoi["so_tien"],
                "chu_ky": chu_ky, "so_lan": len(c), "lan_dau": dau_tien["ngay"], "lan_cuoi": cuoi["ngay"],
                "du_kien": cong_chu_ky(cuoi["ngay"], chu_ky, cuoi["ngay"].day),
                "tang_gia": cuoi["so_tien"] > dau_tien["so_tien"] * 1.03, "gia_cu": dau_tien["so_tien"],
                "do_tin_cay": "cao" if len(c) >= 3 else "thấp",
                "ma_co_san": co_san["ma_goi"] if co_san else None,
                "lech_gia": bool(co_san) and co_san["so_tien"] != cuoi["so_tien"],
                "noi_dung_mau": cuoi["noi_dung"]})
    return sap_xep_tron(ket_qua, lambda x: x["so_tien"] * 12 // SO_THANG[x["chu_ky"]], giam_dan=True)


MAU_SAO_KE = """Ngày giao dịch,Nội dung,Số tiền
23/09/2026,APPLE.COM/BILL ICLOUD REF 1101,-59.000
24/09/2026,TT DINH KY NETFLIX.COM REF 2201,-260.000
26/09/2026,SPOTIFY P0926A,-59.000
28/09/2026,MOBIPLUS THANH TOAN CUOC T09,-150.000
30/09/2026,GOOGLE YOUTUBE PREMIUM REF 3301,-79.000
30/09/2026,FITZONE GYM THANG 09,-450.000
02/10/2026,GRAB CAR HCM 8812,-46.000
05/10/2026,DISNEY PLUS REF 5501,-99.000
09/10/2026,HIGHLANDS COFFEE Q1,-55.000
14/10/2026,SHOPEE DON HANG 77120,-312.000
23/10/2026,APPLE.COM/BILL ICLOUD REF 1102,-59.000
24/10/2026,TT DINH KY NETFLIX.COM REF 2202,-260.000
26/10/2026,SPOTIFY P1026B,-59.000
27/10/2026,GRAB CAR HCM 9035,-63.000
28/10/2026,MOBIPLUS THANH TOAN CUOC T10,-150.000
30/10/2026,GOOGLE YOUTUBE PREMIUM REF 3302,-79.000
31/10/2026,FITZONE GYM THANG 10,-450.000
05/11/2026,DISNEY PLUS REF 5502,-99.000
11/11/2026,HIGHLANDS COFFEE Q3,-65.000
18/11/2026,GRAB CAR HCM 1290,-38.000
23/11/2026,APPLE.COM/BILL ICLOUD REF 1103,-59.000
24/11/2026,TT DINH KY NETFLIX.COM REF 2203,-260.000
26/11/2026,SPOTIFY P1126C,-59.000
28/11/2026,MOBIPLUS THANH TOAN CUOC T11,-150.000
30/11/2026,GOOGLE YOUTUBE PREMIUM REF 3303,-89.000
30/11/2026,FITZONE GYM THANG 11,-450.000
02/12/2026,TIKI DON HANG 88231,-189.000
05/12/2026,DISNEY PLUS REF 5503,-99.000
08/12/2026,HIGHLANDS COFFEE Q1,-45.000
15/12/2026,GRAB CAR HCM 4471,-52.000
"""


# ==================== 8. DỮ LIỆU MÔ PHỎNG ====================
# Tên dịch vụ để dễ hình dung; giá tiền và ngày gia hạn là giả lập.
HOM_NAY = date(2026, 12, 23)

DU_LIEU_MAU = [
    ("G01", "Netflix Cao cấp", "Netflix", "Giải trí", 260000, "thang", "2026-12-24"),
    ("G02", "Spotify Premium", "Spotify", "Giải trí", 59000, "thang", "2026-12-26"),
    ("G03", "YouTube Premium", "Google", "Giải trí", 79000, "thang", "2026-12-30"),
    ("G04", "iCloud+ 200GB", "Apple", "Lưu trữ", 59000, "thang", "2026-12-23"),
    ("G05", "Google One 100GB", "Google", "Lưu trữ", 450000, "nam", "2027-03-15"),
    ("G06", "Canva Pro", "Canva", "Công việc", 1190000, "nam", "2026-12-29"),
    ("G07", "Microsoft 365", "Microsoft", "Công việc", 1490000, "nam", "2027-06-01"),
    ("G08", "Duolingo Super", "Duolingo", "Học tập", 899000, "nam", "2027-01-20"),
    ("G09", "Khóa học tiếng Anh", "EduViet", "Học tập", 1500000, "quy", "2027-01-05"),
    ("G10", "Phòng gym", "FitZone", "Sức khỏe", 450000, "thang", "2026-12-31"),
    ("G11", "App thiền dùng thử", "Fit Trial", "Sức khỏe", 199000, "thang", "2026-12-23"),
    ("G12", "VPN dùng thử", "FreeVPN Pro", "Công việc", 249000, "thang", "2026-12-25"),
    ("G13", "Internet cáp quang", "NetHome", "Hóa đơn", 220000, "thang", "2027-01-01"),
    ("G14", "Cước di động trả sau", "MobiPlus", "Hóa đơn", 150000, "thang", "2026-12-28"),
    ("G15", "Bảo hiểm sức khỏe", "BaoAn", "Bảo hiểm", 3600000, "nam", "2027-02-10"),
    ("G16", "Báo điện tử", "TinNhanh", "Học tập", 120000, "quy", "2026-12-24"),
    ("G17", "Game Pass", "Microsoft", "Giải trí", 129000, "thang", "2027-01-12"),
    ("G18", "Truyện tranh số", "ComicVN", "Giải trí", 49000, "thang", "2027-01-31"),
]


THE_MAU = [("TD01", "Thẻ tín dụng", 5_000_000), ("GN01", "Thẻ ghi nợ", 500_000)]
GN_MAU = {"G01", "G02", "G04", "G10", "G11", "G13", "G14", "G16"}   # gói trả bằng thẻ ghi nợ
DUNG_THU_MAU = {"G11", "G12"}


def tao_du_lieu_mau():
    ql = QuanLyGoi()
    for ma, ten, so_du in THE_MAU:
        ql.them_the(ma, ten, so_du)
    for dong in DU_LIEU_MAU:
        goi = dict(zip(COT, dong))
        goi["ma_the"] = "GN01" if goi["ma_goi"] in GN_MAU else "TD01"
        goi["dung_thu"] = goi["ma_goi"] in DUNG_THU_MAU
        loi = ql.them_goi(**goi)
        assert not loi, loi
    return ql


def sinh_du_lieu(n, seed=2026):
    """Sinh n gói giả lập. Cùng seed thì ra cùng dữ liệu."""
    rd = random.Random(seed)
    nhom = ["Giải trí", "Học tập", "Công việc", "Lưu trữ", "Hóa đơn"]
    return [{"ma_goi": f"P{i:05d}", "ten_dv": f"Dịch vụ {i}", "nha_cung_cap": f"NCC {i:05d}",
             "nhom": rd.choice(nhom), "so_tien": rd.randint(20, 3000) * 1000,
             "chu_ky": rd.choice(list(SO_THANG)),
             "ngay_gia_han": HOM_NAY + timedelta(days=rd.randint(0, 364)),
             "trang_thai": "hoat_dong"} for i in range(n)]


# ==================== 9. THỰC NGHIỆM HIỆU NĂNG ====================
CAP_SO_SANH = [("Kiểm tra chặn", "Set", "List"), ("Tra cứu mã", "Dict", "Duyệt List"),
               ("Lấy gói gấp nhất", "Heap", "Duyệt List"), ("Gợi ý tên", "Trie", "Duyệt List"),
               ("Sắp xếp", "Trộn", "Chèn")]
TU_GHEP = "phim nhac game sach hoc bao tin the thao suc khoe luu tru anh video web may chu du lich".split()


def do_ms(ham, lap):
    """Chạy ham() lap lần. Trả về (kết quả, trung vị thời gian tính bằng mili-giây)."""
    cac_lan = []
    for _ in range(lap):
        bat_dau = time.perf_counter()
        ket_qua = ham()
        cac_lan.append((time.perf_counter() - bat_dau) * 1000)
    return ket_qua, statistics.median(cac_lan)


def lay_bang_heap(lich, so_luot):
    """Lặp: lấy gói gấp nhất rồi dời hạn 30 ngày. heapreplace = heappop + heappush."""
    a, thu_tu = list(lich), []
    heapq.heapify(a)
    for _ in range(so_luot):
        ngay, i = a[0]
        thu_tu.append(i)
        heapq.heapreplace(a, (ngay + timedelta(days=30), i))
    return thu_tu


def lay_bang_duyet(lich, so_luot):
    """Cùng việc đó nhưng mỗi lượt duyệt toàn bộ list để tìm ngày nhỏ nhất."""
    a, thu_tu = list(lich), []
    for _ in range(so_luot):
        ngay, i = min(a)
        thu_tu.append(i)
        a[i] = (ngay + timedelta(days=30), i)
    return thu_tu


def goi_y_duyet(cap_ten_ma, tien_to, k=5):
    """Cùng việc với Trie.goi_y nhưng duyệt mọi tên rồi sắp xếp, để đối chứng."""
    khoa, thay = bo_dau(tien_to), []
    for cac_khoa, ma in cap_ten_ma:
        hop = [x for x in cac_khoa if x.startswith(khoa)]
        if hop:
            thay.append((min(hop), ma))
    return [ma for _, ma in sorted(thay)[:k]]


def thuc_nghiem(cac_n=(100, 1000, 10000), lap=7, seed=2026):
    """So sánh từng cặp phương án; báo lỗi nếu hai phương án cho kết quả khác nhau."""
    bang = []
    for n in cac_n:
        ds = sinh_du_lieu(n, seed)
        rd = random.Random(seed + n)
        ten = [chuan_hoa_ncc(g["nha_cung_cap"]) for g in ds]
        tap = set(ten)
        hoi = rd.choices(ten, k=500) + [f"khong co {i}" for i in range(500)]
        kho = {g["ma_goi"]: g for g in ds}
        can = rd.choices(list(kho), k=1000)
        lich = [(g["ngay_gia_han"], i) for i, g in enumerate(ds)]
        cay, cap = Trie(), []
        for g in ds:                                    # tên ghép ngẫu nhiên từ 4 từ
            ten_dv = " ".join(rd.choices(TU_GHEP, k=4))
            cay.them(ten_dv, g["ma_goi"])
            cap.append((Trie.cac_khoa(ten_dv), g["ma_goi"]))    # khóa tính sẵn cho cả hai bên
        go = [" ".join(rd.choices(TU_GHEP, k=2))[:rd.randint(2, 6)] for _ in range(100)]
        viec = {
            "Kiểm tra chặn": (lambda: [x in tap for x in hoi], lambda: [x in ten for x in hoi]),
            "Tra cứu mã": (lambda: [kho.get(m) for m in can], lambda: [tim_tuan_tu(ds, m) for m in can]),
            "Lấy gói gấp nhất": (lambda: lay_bang_heap(lich, 200), lambda: lay_bang_duyet(lich, 200)),
            "Gợi ý tên": (lambda: [cay.goi_y(x) for x in go], lambda: [goi_y_duyet(cap, x) for x in go]),
            "Sắp xếp": (lambda: sap_xep_tron(ds, chi_phi_nam, True), lambda: sap_xep_chen(ds, chi_phi_nam, True)),
        }
        for tn, a, b in CAP_SO_SANH:
            kq_a, ms_a = do_ms(viec[tn][0], lap)
            kq_b, ms_b = do_ms(viec[tn][1], lap)
            assert kq_a == kq_b, f"{tn}: hai phương án cho kết quả khác nhau"
            bang.append({"Thí nghiệm": tn, "n": n, "PA chọn": a, "PA chọn (ms)": ms_a,
                         "Đối chứng": b, "Đối chứng (ms)": ms_b, "Nhanh hơn (lần)": ms_b / ms_a})
    return bang


def thuc_nghiem_cai_tui(cac_n=(6, 12, 18, 22), lap=7, seed=2026):
    """So quy hoạch động với vét cạn và tham lam trên cùng dữ liệu ngẫu nhiên."""
    bang, rd = [], random.Random(seed)
    for n in cac_n:
        nang, gia = [rd.randint(20, 450) for _ in range(n)], [rd.randint(1, 5) for _ in range(n)]
        suc_chua = sum(nang) * 2 // 5                   # ngân sách bằng 40% tổng chi phí
        diem = lambda chon: sum(gia[i] for i in chon)
        qhd, ms_qhd = do_ms(lambda: cai_tui(nang, gia, suc_chua), lap)
        vc, ms_vc = do_ms(lambda: cai_tui_vet_can(nang, gia, suc_chua), lap)
        assert diem(qhd) == diem(vc) and sum(nang[i] for i in qhd) <= suc_chua
        bang.append({"n": n, "Sức chứa (nghìn đồng)": suc_chua, "Quy hoạch động (ms)": ms_qhd,
                     "Vét cạn (ms)": ms_vc, "Điểm QHĐ": diem(qhd), "Điểm vét cạn": diem(vc),
                     "Điểm tham lam": diem(cai_tui_tham_lam(nang, gia, suc_chua))})
    return bang
