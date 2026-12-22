"""app.py: TẦNG GIAO DIỆN Streamlit nhiều trang. Không chứa giải thuật, chỉ gọi thuat_toan.py.

Chạy trên máy:   pip install -r requirements.txt   rồi   streamlit run app.py
"""
import os
import tempfile
from datetime import date, datetime, timedelta, timezone
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import thuat_toan as tt

TEN_CHU_KY = {"thang": "Hằng tháng", "quy": "Hằng quý", "nam": "Hằng năm"}
TEN_TRANG_THAI = {"hoat_dong": "Đang hoạt động", "tam_dung": "Tạm dừng"}
TEN_KET_QUA = {"THANH_CONG": "Thành công", "TU_CHOI": "Từ chối (bị chặn)", "KHONG_DU_TIEN": "Không đủ tiền"}
XANH, DO = "#1F3B8C", "#C8102E"
GIO_VN = timezone(timedelta(hours=7))          # máy chủ Streamlit Cloud không chạy theo giờ Việt Nam


def hom_nay_that():
    return datetime.now(GIO_VN).date()

st.set_page_config(page_title="Thanh toán định kỳ", page_icon="💳", layout="wide")
if "ql" not in st.session_state:
    st.session_state.ql = tt.tao_du_lieu_mau()
    st.session_state.hom_nay = tt.HOM_NAY
ql = st.session_state.ql

st.html("""<style>
.lich{display:grid;grid-template-columns:repeat(8,minmax(112px,1fr));gap:8px;overflow-x:auto;padding-bottom:6px}
.ngay{background:#EEF2FC;border-radius:10px;padding:10px;min-height:210px}
.ngay.khan{background:#FDE8EA}.ngay.gap{background:#FFF1D6}
.ngay h4{margin:0 0 8px;font-size:15px;line-height:1.3;color:#1B2136}.ngay h4 span{display:block;font-weight:400;font-size:13px}
.the{background:#fff;border-radius:7px;padding:7px 9px;margin-bottom:7px;font-size:14px;line-height:1.35;color:#1B2136}
.the b{display:block}.the.chan b{text-decoration:line-through}.the.chan{color:#C8102E}
.dau{background:#1F3B8C;color:#fff;border-radius:12px;padding:22px 26px}.dau h1{color:#fff;font-size:30px;line-height:1.2;margin:0;padding:0}
.dau p{margin:6px 0 0;color:#D5DEF8}
</style>""")


# ---------- Hàm dùng chung ----------
def vnd(so):
    return f"{so:,.0f}".replace(",", ".") + " đ"


def tieu_de(chu, mo_ta):
    st.html(f'<div class="dau"><h1>{chu}</h1><p>{mo_ta}</p></div>')
    if "thong_bao" in st.session_state:
        noi_dung, tot = st.session_state.pop("thong_bao")
        (st.success if tot else st.error)(noi_dung)


def bao(loi, thanh_cong):
    """Lưu thông báo rồi vẽ lại trang để mọi số liệu cùng cập nhật."""
    st.session_state.thong_bao = ("; ".join(loi), False) if loi else (thanh_cong, True)
    st.rerun()


def hien_bang(dong):
    st.dataframe(pd.DataFrame(dong), hide_index=True, width="stretch")


def dong_goi(g):
    return {"Mã": g["ma_goi"], "Dịch vụ": g["ten_dv"], "Nhà cung cấp": g["nha_cung_cap"], "Nhóm": g["nhom"],
            "Số tiền": vnd(g["so_tien"]), "Chu kỳ": TEN_CHU_KY[g["chu_ky"]],
            "Gia hạn": g["ngay_gia_han"].strftime("%d/%m/%Y"), "Trạng thái": TEN_TRANG_THAI[g["trang_thai"]],
            "Thẻ": ten_the(g["ma_the"]), "Dùng thử": "Có" if g["dung_thu"] else "",
            "Bị chặn": "Có" if ql.bi_chan(g["nha_cung_cap"]) else ""}


def ten_the(ma):
    return f'{ql.the[ma]["ten"]} ({ma})' if ma in ql.the else (ma or "Chưa gắn")


def chon_the(o, nhan, hien_tai="", key=None):
    ds = [""] + list(ql.the) + ([hien_tai] if hien_tai and hien_tai not in ql.the else [])
    return o.selectbox(nhan, ds, ds.index(hien_tai), format_func=lambda m: ten_the(m) if m else "Chưa gắn thẻ", key=key)


def bieu_do_ngang(bang, nhan, so, mau=XANH):
    """Biểu đồ thanh ngang, sắp giảm dần, ghi số ngay cạnh thanh (triệu đồng)."""
    goc = alt.Chart(bang).encode(y=alt.Y(f"{nhan}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
                                 x=alt.X(f"{so}:Q", axis=None))
    st.altair_chart((goc.mark_bar(color=mau, cornerRadiusEnd=3)
                     + goc.mark_text(align="left", dx=5, fontSize=13).encode(text="Nhãn:N"))
                    .properties(height=30 * len(bang) + 10), width="stretch")


def trieu(so):
    return f"{so / 1e6:.2f}".replace(".", ",") + " tr"


# ---------- Trang 1: Tổng quan ----------
def tong_quan():
    hom_nay = st.session_state.hom_nay
    tieu_de("Sắp bị trừ tiền khoản nào?", f"Lịch 7 ngày tới, tính từ {hom_nay:%d/%m/%Y}. Min-Heap luôn đưa gói gấp nhất lên trước.")
    tong, sap_den = tt.thong_ke(ql.danh_sach(chi_dang_tra=True)), ql.canh_bao(hom_nay)
    cot = st.columns(4)
    cot[0].metric("Gói đang trả tiền", tong["so_goi"])
    cot[1].metric("Trung bình mỗi tháng", vnd(tong["tong_thang"]))
    cot[2].metric("Cả năm", vnd(tong["tong_nam"]))
    cot[3].metric("Sắp trừ trong 7 ngày", vnd(sum(g["so_tien"] for g in sap_den if not g["bi_chan"])))

    for g in ql.dung_thu_sap_het(hom_nay):
        if g["bi_chan"]:
            continue
        con = (g["han_huy"] - hom_nay).days
        han = "hôm nay là ngày trừ tiền, đã quá hạn hủy" if con < 0 else f"hủy trước hết ngày {g['han_huy']:%d/%m} (còn {con} ngày)"
        st.warning(f"**Gói dùng thử sắp tính phí:** {g['ten_dv']} sẽ trừ {vnd(g['so_tien'])} ngày "
                   f"{g['ngay_gia_han']:%d/%m}; {han}. Xử lý ở trang Gói dùng thử.", icon=":material/timer:")
    for t in ql.du_bao_so_du(hom_nay).values():
        if t["ngay_thieu"]:
            st.error(f"**{t['ten']} sẽ thiếu tiền ngày {t['ngay_thieu']:%d/%m}** khi trừ {t['goi_thieu']}. "
                     f"Cần nạp thêm {vnd(t['can_nap'])} để đủ trả 30 ngày tới.", icon=":material/account_balance_wallet:")

    o = []
    for i in range(8):
        the = "".join(
            f'<div class="the{" chan" if g["bi_chan"] else ""}"><b>{escape(g["ten_dv"])}</b>{vnd(g["so_tien"])}'
            f'{"<br>Sẽ từ chối" if g["bi_chan"] else "<br>Quá hạn" if g["con_lai"] < 0 else ""}</div>'
            for g in sap_den if max(g["con_lai"], 0) == i)
        nhan = ["Hôm nay", "Ngày mai"][i] if i < 2 else f"Còn {i} ngày"
        lop = "khan" if i <= 1 else "gap" if i <= 3 else ""
        o.append(f'<div class="ngay {lop}"><h4>{nhan}<span>{hom_nay + timedelta(days=i):%d/%m}</span></h4>{the}</div>')
    st.html(f'<div class="lich">{"".join(o)}</div>')

    a, b, _ = st.columns([2, 1, 2])
    if a.button("Xử lý các gói đến hạn hôm nay", type="primary", width="stretch"):
        gd = ql.xu_ly_den_han(hom_nay)
        dem = {k: sum(x["ket_qua"] == k for x in gd) for k in TEN_KET_QUA}
        bao([], f"Đã xử lý {len(gd)} lệnh: {dem['THANH_CONG']} thành công, {dem['TU_CHOI']} bị chặn, "
                f"{dem['KHONG_DU_TIEN']} không đủ tiền (sẽ trừ lại vào hôm sau).")
    if b.button("Sang ngày mai", width="stretch"):
        st.session_state.hom_nay = hom_nay + timedelta(days=1)
        st.rerun()
    st.subheader("Nhật ký giao dịch")
    if ql.lich_su:
        hien_bang([{"Ngày": x["ngay"].strftime("%d/%m/%Y"), "Mã": x["ma_goi"], "Nhà cung cấp": x["nha_cung_cap"],
                    "Số tiền": vnd(x["so_tien"]), "Thẻ": ten_the(x.get("ma_the", "")),
                    "Kết quả": TEN_KET_QUA.get(x["ket_qua"], x["ket_qua"])} for x in reversed(ql.lich_su)])
    else:
        st.write("Chưa có giao dịch nào được xử lý.")


# ---------- Trang 2: Gói dịch vụ ----------
def goi_dich_vu():
    tieu_de("Gói dịch vụ", "Dict tra theo mã, Trie gợi ý tên khi gõ vài chữ đầu, không cần gõ dấu.")
    trai, phai = st.columns([2, 1])
    tu = trai.text_input("Tìm gói", placeholder="Gõ G01, khoa hoc, pre... rồi nhấn Enter", key="tu_khoa")
    nhom = phai.multiselect("Lọc theo nhóm", sorted({g["nhom"] for g in ql.danh_sach()}), placeholder="Tất cả các nhóm")
    if tu.strip():
        trung_ma, goi_y = ql.tra_cuu(tu), ql.goi_y_ten(tu)
        ket_qua = [trung_ma] if trung_ma else goi_y or tt.tim_theo_tu_khoa(ql.danh_sach(), tu)
        st.caption("Khớp mã gói, tra bằng Dict." if trung_ma else "Gợi ý từ Trie, tối đa 5 gói." if goi_y
                   else "Không có tên nào bắt đầu như vậy, chuyển sang duyệt List.")
    else:
        ket_qua = ql.danh_sach()
    ket_qua = [g for g in ket_qua if not nhom or g["nhom"] in nhom]
    if ket_qua:
        hien_bang([dong_goi(g) for g in ket_qua])
    else:
        st.info("Không tìm thấy gói nào.")

    trai, phai = st.columns(2)
    with trai.form("them"):
        st.subheader("Thêm gói")
        a, b = st.columns(2)
        moi = {"ma_goi": a.text_input("Mã gói"), "ten_dv": b.text_input("Tên dịch vụ"),
               "nha_cung_cap": a.text_input("Nhà cung cấp"), "nhom": b.text_input("Nhóm", "Giải trí"),
               "so_tien": a.text_input("Số tiền (VND)", placeholder="89.000"),
               "chu_ky": b.selectbox("Chu kỳ", list(TEN_CHU_KY), format_func=TEN_CHU_KY.get),
               "ngay_gia_han": a.text_input("Ngày gia hạn (YYYY-MM-DD)"), "ma_the": chon_the(b, "Trả bằng thẻ")}
        moi["dung_thu"] = st.checkbox("Đang dùng thử miễn phí, ngày trên là ngày bắt đầu tính phí")
        if st.form_submit_button("Thêm gói", type="primary", width="stretch"):
            bao(ql.them_goi(**moi), f"Đã thêm {moi['ten_dv']}.")
    with phai.container(border=True):
        st.subheader("Sửa hoặc xóa")
        if ql.kho:
            ma = st.selectbox("Chọn gói", list(ql.kho), format_func=lambda m: f"{m} - {ql.kho[m]['ten_dv']}")
            g = ql.tra_cuu(ma)
            tien = st.text_input("Số tiền mới", str(g["so_tien"]), key=f"tien_{ma}_{g['so_tien']}")
            ngay = st.text_input("Ngày gia hạn mới", str(g["ngay_gia_han"]), key=f"ngay_{ma}_{g['ngay_gia_han']}")
            moi_tt = st.selectbox("Trạng thái", tt.TRANG_THAI, tt.TRANG_THAI.index(g["trang_thai"]),
                                  format_func=TEN_TRANG_THAI.get, key=f"tt_{ma}_{g['trang_thai']}")
            moi_the = chon_the(st, "Trả bằng thẻ", g["ma_the"], key=f"the_{ma}_{g['ma_the']}")
            moi_dt = st.checkbox("Đang dùng thử", g["dung_thu"], key=f"dt_{ma}_{g['dung_thu']}")
            a, b = st.columns(2)
            if a.button("Lưu thay đổi", type="primary", width="stretch"):
                doi = {"so_tien": tien, "trang_thai": moi_tt, "ma_the": moi_the, "dung_thu": moi_dt}
                if ngay != str(g["ngay_gia_han"]):      # chỉ gửi ngày khi có đổi, để giữ ngày neo
                    doi["ngay_gia_han"] = ngay
                bao(ql.sua_goi(ma, **doi), f"Đã cập nhật {ma}.")
            if b.button("Xóa gói", width="stretch"):
                ql.xoa_goi(ma)
                bao([], f"Đã xóa {ma}.")

    with st.expander("Đọc và ghi CSV"), tempfile.TemporaryDirectory() as thu_muc:
        ten_file = os.path.join(thu_muc, "goi.csv")
        tt.ghi_csv(ql, ten_file)
        with open(ten_file, "rb") as f:
            st.download_button("Tải danh sách gói (.csv)", f.read(), "goi_dich_vu.csv", "text/csv")
        tep = st.file_uploader("Nạp file CSV, thay cho danh sách hiện tại", type="csv")
        if tep and st.button("Nạp file này"):
            with open(ten_file, "wb") as f:
                f.write(tep.getvalue())
            try:
                st.session_state.ql, loi = tt.doc_csv(ten_file)
            except (UnicodeDecodeError, ValueError):
                bao(["File không đọc được. Hãy lưu CSV với mã hóa UTF-8"], "")
            chi_tiet = "; ".join(f"dòng {d}: {', '.join(x)}" for d, x in loi)
            bao([], f"Đã nạp {len(st.session_state.ql.kho)} gói." + (f" Bỏ qua {chi_tiet}." if loi else ""))


# ---------- Trang 3: Danh sách chặn ----------
def danh_sach_chan():
    tieu_de("Danh sách chặn", "Set trả lời gần như tức thì: nhà cung cấp này có bị chặn không?")
    ncc = sorted({g["nha_cung_cap"] for g in ql.danh_sach()}, key=str.casefold)
    dang_chan = [n for n in ncc if ql.bi_chan(n)]
    chon = st.pills("Bấm để chặn hoặc bỏ chặn", ncc, selection_mode="multi", default=dang_chan,
                    key="chan_" + "|".join(dang_chan))
    if set(chon) != set(dang_chan):
        for n in set(chon) - set(dang_chan):
            ql.chan(n)
        for n in set(dang_chan) - set(chon):
            ql.bo_chan(n)
        st.rerun()
    lien_quan = [g for g in ql.danh_sach() if ql.bi_chan(g["nha_cung_cap"])]
    if lien_quan:
        tiet_kiem = sum(tt.chi_phi_nam(g) for g in lien_quan)
        st.metric("Chi phí năm của các gói bị chặn", vnd(tiet_kiem))
        hien_bang([dong_goi(g) for g in lien_quan])
        st.caption("Ngừng trả tiền chưa chắc đã chấm dứt hợp đồng. Bạn vẫn nên hủy gói với nhà cung cấp.")
    else:
        st.write("Chưa chặn nhà cung cấp nào.")


# ---------- Trang 4: Chi phí và ngân sách ----------
def chi_phi():
    tieu_de("Chi phí và ngân sách", "Sắp xếp trộn tìm gói tốn nhất; quy hoạch động chọn gói nên giữ khi ngân sách có hạn.")
    ds = ql.danh_sach(chi_dang_tra=True)
    if not ds:
        st.info("Chưa có gói nào đang trả tiền.")
        return
    t_giu, t_xep, t_loc = st.tabs(["Nên giữ gói nào?", "Xếp hạng chi phí", "Lọc theo số tiền"])
    with t_giu:
        toi_da = -(-sum(map(tt.chi_phi_thang, ds)) // 50_000) * 50_000
        ngan_sach = st.slider("Ngân sách mỗi tháng (đồng)", 0, toi_da, min(1_500_000, toi_da), 50_000)
        trai, phai = st.columns([2, 3])
        with trai:
            st.write("**Chấm mức cần thiết, từ 1 đến 5**")
            xet = [g for g in ds if g["nhom"] not in tt.NHOM_THIET_YEU]
            sua = st.data_editor(
                pd.DataFrame([{"Mã": g["ma_goi"], "Dịch vụ": g["ten_dv"], "Mỗi tháng": vnd(tt.chi_phi_thang(g)),
                               "Điểm": tt.diem_can_thiet(g)} for g in xet]),
                hide_index=True, width="stretch", disabled=["Mã", "Dịch vụ", "Mỗi tháng"], height=430,
                column_config={"Điểm": st.column_config.NumberColumn(min_value=1, max_value=5, step=1, required=True)},
                key="diem_" + "_".join(g["ma_goi"] for g in xet)) if xet else None
            st.caption("Hóa đơn và bảo hiểm luôn được giữ trước, không cần chấm điểm.")
        diem = {} if sua is None else {m: int(d) for m, d in zip(sua["Mã"], sua["Điểm"]) if pd.notna(d)}
        kq = tt.chon_goi_giu(ds, ngan_sach, diem)
        tl = tt.chon_goi_giu(ds, ngan_sach, diem, cach=tt.cai_tui_tham_lam)
        with phai:
            if kq["thieu"]:
                st.error(f"Riêng hóa đơn và bảo hiểm đã vượt ngân sách {vnd(kq['thieu'])} mỗi tháng.")
            a, b, c = st.columns([3, 2, 2])
            a.metric("Chi mỗi tháng", vnd(kq["tong_thang"]))
            b.metric("Điểm, quy hoạch động", kq["tong_diem"])
            c.metric("Điểm, tham lam", tl["tong_diem"])
            a, b = st.columns(2)
            a.success("**Nên giữ**\n\n" + ("\n".join(f"- {g['ten_dv']}" for g in kq["giu"]) or "Không có"))
            b.error("**Nên bỏ**\n\n" + ("\n".join(f"- {g['ten_dv']}" for g in kq["bo"]) or "Không có"))
            st.caption("Kết quả dựa trên điểm bạn chấm. Chi phí được làm tròn lên nghìn đồng khi tính.")
    with t_xep:
        xep = tt.sap_xep_tron(ds, tt.chi_phi_nam, giam_dan=True)
        trai, phai = st.columns([3, 2])
        with trai:
            st.write("**Chi phí mỗi năm theo gói**")
            bieu_do_ngang(pd.DataFrame([{"Gói": g["ten_dv"], "Tiền": tt.chi_phi_nam(g), "Nhãn": trieu(tt.chi_phi_nam(g))}
                                        for g in xep]), "Gói", "Tiền")
        with phai:
            st.write("**Theo nhóm**")
            bieu_do_ngang(pd.DataFrame([{"Nhóm": n, "Tiền": t, "Nhãn": trieu(t)}
                                        for n, t in tt.thong_ke(ds)["theo_nhom"].items()]), "Nhóm", "Tiền")
            st.write("**Theo thẻ**")
            bieu_do_ngang(pd.DataFrame([{"Thẻ": ten_the(m) if m in ql.the else m, "Tiền": t, "Nhãn": trieu(t)}
                                        for m, t in tt.thong_ke(ds)["theo_the"].items()]), "Thẻ", "Tiền")
            st.info("**Nên xem lại trước:** " + ", ".join(g["ten_dv"] for g in tt.goi_y_cat_giam(ds))
                    + ". Hóa đơn và bảo hiểm không nằm trong gợi ý.")
    with t_loc:
        cao = -(-max(g["so_tien"] for g in ds) // 10_000) * 10_000
        tu, den = st.slider("Số tiền mỗi kỳ (tìm nhị phân trên list đã sắp)", 0, cao,
                            (min(50_000, cao), min(300_000, cao)), 10_000)
        loc = tt.loc_khoang_tien(tt.sap_xep_tron(ds, lambda g: g["so_tien"]), tu, den)
        if loc:
            hien_bang([dong_goi(g) for g in loc])
        else:
            st.info("Không có gói nào trong khoảng này.")


# ---------- Trang mới: Thẻ và số dư ----------
def the_so_du():
    hom_nay = st.session_state.hom_nay
    tieu_de("Thẻ và số dư", "Nhập số dư từng thẻ. Heap lần lượt trừ các khoản sắp đến để báo trước ngày nào thẻ thiếu tiền.")
    so_ngay = st.segmented_control("Dự báo cho", [7, 30, 60, 90], default=30, format_func=lambda n: f"{n} ngày") or 30
    db = ql.du_bao_so_du(hom_nay, so_ngay)
    if ql.the:
        cot = st.columns(min(len(ql.the), 3))
        for i, (m, t) in enumerate(ql.the.items()):
            with cot[i % len(cot)].container(border=True):
                st.write(f"**{t['ten']}** · {m}")
                if t["so_du"] is None:
                    st.caption("Chưa nhập số dư nên chưa dự báo.")
                    continue
                d = db[m]
                st.metric("Số dư hiện tại", vnd(t["so_du"]), f"-{vnd(d['tong_tru'])} trong {so_ngay} ngày", delta_color="off")
                if d["ngay_thieu"]:
                    st.error(f"Thiếu tiền từ ngày {d['ngay_thieu']:%d/%m} ({d['goi_thieu']}). Cần nạp thêm {vnd(d['can_nap'])}.")
                else:
                    st.success(f"Đủ tiền. Còn lại khoảng {vnd(d['so_du_cuoi'])} sau {so_ngay} ngày.")
                if d["su_kien"]:
                    hien_bang([{"Ngày": x["ngay"].strftime("%d/%m"), "Khoản": x["ten_dv"], "Trừ": vnd(x["so_tien"]),
                                "Còn lại": vnd(x["so_du_sau"])} for x in d["su_kien"]])
        chua_gan = [g for g in ql.danh_sach(chi_dang_tra=True) if g["ma_the"] not in ql.the]
        if chua_gan:
            st.info(f"{len(chua_gan)} gói chưa gắn thẻ nên không có trong dự báo: "
                    + ", ".join(g["ten_dv"] for g in chua_gan[:6]) + ("..." if len(chua_gan) > 6 else "") + ".")
    else:
        st.info("Chưa có thẻ nào. Thêm thẻ ở bên dưới.")

    trai, phai = st.columns(2)
    with trai.form("them_the", clear_on_submit=True):
        st.subheader("Thêm thẻ")
        a, b = st.columns(2)
        ma, ten = a.text_input("Mã thẻ", placeholder="Ví dụ GN02"), b.text_input("Tên gợi nhớ", placeholder="Thẻ lương")
        so_du = st.text_input("Số dư hoặc hạn mức còn lại (đồng)", placeholder="Để trống nếu chưa muốn dự báo")
        st.caption("Chỉ cần tên gợi nhớ. Không nhập số thẻ thật.")
        if st.form_submit_button("Thêm thẻ", type="primary", width="stretch"):
            bao(ql.them_the(ma, ten, so_du), f"Đã thêm thẻ {ma.strip().upper()}.")
    with phai.container(border=True):
        st.subheader("Cập nhật số dư")
        if ql.the:
            m = st.selectbox("Thẻ", list(ql.the), format_func=ten_the)
            t = ql.the[m]
            moi = st.text_input("Số dư mới (đồng)", "" if t["so_du"] is None else str(t["so_du"]), key=f"sd_{m}_{t['so_du']}")
            a, b = st.columns(2)
            if a.button("Lưu số dư", type="primary", width="stretch"):
                bao(ql.sua_the(m, so_du=moi), f"Đã cập nhật {t['ten']}.")
            if b.button("Xóa thẻ", width="stretch"):
                ql.xoa_the(m)
                bao([], f"Đã xóa thẻ {m}. Các gói của thẻ này chuyển về chưa gắn thẻ.")
        else:
            st.write("Chưa có thẻ.")


# ---------- Trang mới: Gói dùng thử ----------
def dung_thu():
    hom_nay = st.session_state.hom_nay
    tieu_de("Gói dùng thử", "Gói miễn phí sẽ tự tính phí vào ngày ghi trên lịch. Hủy trước một ngày để không mất tiền.")
    ds = [g for g in ql.danh_sach() if g["dung_thu"]]
    if not ds:
        st.info("Không có gói nào đang dùng thử. Khi thêm gói, đánh dấu ô Đang dùng thử.")
        return
    for g in tt.sap_xep_tron(ds, lambda x: x["ngay_gia_han"]):
        con = (g["ngay_gia_han"] - hom_nay).days - 1
        with st.container(border=True):
            a, b = st.columns([3, 2])
            a.write(f"**{g['ten_dv']}** · {g['nha_cung_cap']} · {vnd(g['so_tien'])} mỗi {dict(thang="tháng", quy="quý", nam="năm")[g['chu_ky']]}")
            if ql.bi_chan(g["nha_cung_cap"]):
                a.caption("Nhà cung cấp đã bị chặn: lệnh trừ tiền sẽ bị từ chối.")
            elif g["trang_thai"] == "tam_dung":
                a.caption("Đã tạm dừng, sẽ không bị trừ tiền.")
            elif con < 0:
                a.error(f"Đã quá hạn hủy. Sẽ trừ tiền ngày {g['ngay_gia_han']:%d/%m}.")
            else:
                (a.warning if con <= 3 else a.info)(f"Còn {con} ngày để hủy, hạn chót hết ngày "
                                                    f"{g['ngay_gia_han'] - timedelta(days=1):%d/%m}. "
                                                    f"Tính phí từ {g['ngay_gia_han']:%d/%m}.")
            x, y, z = b.columns(3)
            if x.button("Đã hủy", key=f"huy_{g['ma_goi']}", width="stretch", help="Tạm dừng gói này"):
                bao(ql.sua_goi(g["ma_goi"], trang_thai="tam_dung"), f"Đã tạm dừng {g['ten_dv']}.")
            if y.button("Chặn", key=f"chan_{g['ma_goi']}", width="stretch", help="Chặn nhà cung cấp để ngân hàng từ chối"):
                ql.chan(g["nha_cung_cap"])
                bao([], f"Đã chặn {g['nha_cung_cap']}.")
            if z.button("Giữ lại", key=f"giu_{g['ma_goi']}", width="stretch", help="Chuyển thành gói trả phí"):
                bao(ql.sua_goi(g["ma_goi"], dung_thu=False), f"{g['ten_dv']} chuyển thành gói trả phí.")
    st.caption("Chặn chỉ làm ngân hàng từ chối lệnh trừ tiền. Bạn vẫn nên hủy đăng ký trong ứng dụng của nhà cung cấp.")


# ---------- Trang mới: Đọc sao kê ----------
def sao_ke():
    tieu_de("Đọc sao kê", "Dán hoặc nạp sao kê CSV. Dict gom theo nhà cung cấp, sắp xếp theo tiền và ngày để tìm khoản trừ đều đặn.")
    a, b = st.columns([3, 1])
    tep = a.file_uploader("Nạp sao kê (.csv có cột ngày, nội dung, số tiền)", type="csv")
    if b.button("Dùng sao kê mẫu 3 tháng", width="stretch"):
        st.session_state.sao_ke = tt.MAU_SAO_KE
    if tep is not None:
        try:
            st.session_state.sao_ke = tep.getvalue().decode("utf-8-sig")
        except UnicodeDecodeError:
            st.error("File không đọc được. Hãy lưu CSV với mã hóa UTF-8.")
    van_ban = st.text_area("Hoặc dán nội dung sao kê", st.session_state.get("sao_ke", ""), height=150,
                           placeholder="Ngày giao dịch,Nội dung,Số tiền\n24/11/2026,TT NETFLIX.COM,-260.000")
    st.caption("Sao kê chỉ dùng trong phiên đang mở và không được lưu lại sau khi đóng trang. Khi app chạy trên mạng, "
               "dữ liệu đi qua máy chủ chạy app, nên xóa số thẻ, số tài khoản và tên người trước khi dán.")
    if not van_ban.strip():
        return
    gd, loi = tt.doc_sao_ke(van_ban)
    if loi:
        st.warning("Bỏ qua: " + "; ".join(loi[:5]) + ("..." if len(loi) > 5 else ""))
    if not gd:
        return
    kq = tt.tim_khoan_dinh_ky(gd, ql)
    st.write(f"Đọc được **{len(gd)} khoản chi** từ {min(x['ngay'] for x in gd):%d/%m/%Y} đến "
             f"{max(x['ngay'] for x in gd):%d/%m/%Y}. Tìm thấy **{len(kq)} khoản trừ định kỳ**.")
    for i, k in enumerate(kq):
        with st.container(border=True):
            a, b = st.columns([3, 1])
            a.write(f"**{k['ten_goi_y']}** · {vnd(k['so_tien'])} {TEN_CHU_KY[k['chu_ky']].lower()} · "
                    f"{k['so_lan']} lần, gần nhất {k['lan_cuoi']:%d/%m} · dự kiến lần tới {k['du_kien']:%d/%m}")
            ghi = []
            if k["tang_gia"]:
                ghi.append(f"Tăng giá từ {vnd(k['gia_cu'])} lên {vnd(k['so_tien'])}")
            if k["do_tin_cay"] == "thấp":
                ghi.append("Mới thấy 2 lần, nên kiểm tra lại")
            if k["ma_co_san"]:
                goi = ql.tra_cuu(k["ma_co_san"])
                ghi.append(f"Đã có trong danh sách ({k['ma_co_san']})"
                           + (f", nhưng danh sách đang ghi {vnd(goi['so_tien'])}" if k["lech_gia"] else ""))
                if k["lech_gia"] and b.button("Cập nhật giá", key=f"gia_{i}", width="stretch"):
                    bao(ql.sua_goi(k["ma_co_san"], so_tien=k["so_tien"]), f"Đã cập nhật giá {goi['ten_dv']}.")
            else:
                ghi.append("**Chưa có trong danh sách**")
                if b.button("Thêm vào danh sách", key=f"them_{i}", type="primary", width="stretch"):
                    so = 1
                    while f"S{so:02d}" in ql.kho:
                        so += 1
                    bao(ql.them_goi(ma_goi=f"S{so:02d}", ten_dv=k["ten_goi_y"], nha_cung_cap=k["nha_cung_cap"],
                                    nhom="Khác", so_tien=k["so_tien"], chu_ky=k["chu_ky"], ngay_gia_han=k["du_kien"]),
                        f"Đã thêm {k['ten_goi_y']} với mã S{so:02d}.")
            a.caption(" · ".join(ghi))
    if not kq:
        st.info("Chưa thấy khoản nào lặp lại đều đặn. Sao kê nên dài ít nhất 2 đến 3 tháng.")


# ---------- Trang mới: Dữ liệu của tôi ----------
def du_lieu():
    tieu_de("Dữ liệu của tôi", "Dùng danh sách thật của bạn thay cho dữ liệu mẫu, rồi tải file sao lưu để lần sau nạp lại.")
    a, b = st.columns(2)
    with a.container(border=True):
        st.subheader("Bắt đầu")
        st.write(f"Đang có {len(ql.kho)} gói, {len(ql.the)} thẻ, {len(ql.ds_chan)} nhà cung cấp bị chặn.")
        if st.button("Bắt đầu với danh sách trống", type="primary", width="stretch"):
            st.session_state.ql, st.session_state.hom_nay = tt.QuanLyGoi(), hom_nay_that()
            bao([], "Đã xóa dữ liệu mẫu. Hãy thêm thẻ rồi thêm gói, hoặc đọc sao kê để app tự tìm.")
        if st.button("Nạp lại dữ liệu mẫu", width="stretch", key="mau2"):
            st.session_state.ql, st.session_state.hom_nay = tt.tao_du_lieu_mau(), tt.HOM_NAY
            bao([], "Đã nạp lại dữ liệu mẫu.")
        st.caption("Bắt đầu trống thì ngày hôm nay lấy theo lịch thật của máy.")
    with b.container(border=True):
        st.subheader("Sao lưu và khôi phục")
        st.download_button("Tải file sao lưu (.json)", tt.luu_json(ql), f"thanh_toan_dinh_ky_{hom_nay_that():%Y%m%d}.json",
                           "application/json", type="primary", width="stretch")
        tep = st.file_uploader("Khôi phục từ file sao lưu", type="json")
        if tep and st.button("Khôi phục file này", width="stretch"):
            try:
                st.session_state.ql, loi = tt.doc_json(tep.getvalue().decode("utf-8-sig"))
            except (ValueError, UnicodeDecodeError, AttributeError, TypeError):
                bao(["File sao lưu không đọc được"], "")
            bao([], f"Đã khôi phục {len(st.session_state.ql.kho)} gói." + (f" Bỏ qua: {'; '.join(loi)}." if loi else ""))
        st.caption("App không tự giữ dữ liệu khi bạn đóng trang. File sao lưu nằm trên máy bạn, gồm gói, thẻ, "
                   "danh sách chặn và nhật ký.")


# ---------- Trang 5: Bên trong cấu trúc ----------
def ve_cay(nut, canh):
    return ("digraph { bgcolor=transparent; node [shape=box, style=\"filled,rounded\", fontname=Arial, fontsize=12, "
            "color=\"#1F3B8C\"]; edge [color=\"#7A86A8\"];" + ";".join(nut + canh) + "}")


def ve_heap():
    nut = [f'{i} [label="{escape(ma)}\\n{ngay:%d/%m/%Y}", fillcolor="{"#E8EDFA" if ql.phieu.get(ma) == stt else "#E0E0E0"}"]'
           for i, (ngay, stt, ma) in enumerate(ql.heap[:15])]
    return ve_cay(nut, [f"{(i - 1) // 2} -> {i}" for i in range(1, len(nut))])


def ve_trie(tien_to, toi_da=40):
    """Vẽ nhánh Trie ứng với tiền tố; chuỗi nút chỉ có một con được gộp lại cho gọn."""
    khoa, goc = tt.bo_dau(tien_to), ql.trie.goc
    for c in khoa:
        goc = goc.con.get(c)
        if goc is None:
            return None
    sach = lambda x: x.replace("\\", "").replace('"', "'").replace(" ", "␣")
    nut, canh, cho = [f'0 [label="{sach(khoa) or "gốc"}", fillcolor="#1F3B8C", fontcolor=white]'], [], [(0, goc)]
    while cho and len(nut) < toi_da:
        cha, n = cho.pop(0)
        for c in sorted(n.con):
            chu, con = c, n.con[c]
            while len(con.con) == 1 and not con.ma:
                c = next(iter(con.con))
                chu, con = chu + c, con.con[c]
            so = len(nut)
            ma = "\\n" + ", ".join(map(sach, sorted(con.ma))) if con.ma else ""
            nut.append(f'{so} [label="{sach(chu)}{ma}", fillcolor="{"#FFF1D6" if con.ma else "#E8EDFA"}"]')
            canh.append(f"{cha} -> {so}")
            cho.append((so, con))
    return ve_cay(nut, canh)


def ben_trong():
    tieu_de("Bên trong cấu trúc dữ liệu", "Vẽ trực tiếp từ bộ nhớ của chương trình, thay đổi theo từng thao tác.")
    t_heap, t_trie, t_bam = st.tabs(["Min-Heap", "Trie", "Dict và Set"])
    with t_heap:
        st.graphviz_chart(ve_heap(), width="stretch")
        st.caption(f"Vẽ tối đa 15 trong {len(ql.heap)} phần tử. Nút xám đã hết hiệu lực do gói đổi ngày hoặc bị xóa, "
                   "sẽ được gỡ khi lên tới gốc.")
    with t_trie:
        hinh = ve_trie(st.text_input("Tiền tố", "g", help="Thử: g, p, co, ti"))
        if hinh:
            st.graphviz_chart(hinh, width="stretch")
            st.caption("Nút vàng là chỗ kết thúc một tên, kèm mã gói. Dấu ␣ là khoảng trắng. "
                       "Đoạn chỉ có một nhánh được gộp vào một ô.")
        else:
            st.info("Không có tên nào bắt đầu như vậy.")
    with t_bam:
        a, b = st.columns(2)
        a.write("**Dict** `kho`: mã gói trỏ tới thông tin gói")
        a.code("\n".join(f"{k!r}: {v['ten_dv']!r}" for k, v in list(ql.kho.items())[:8]) + "\n..." if ql.kho else "{}")
        b.write("**Set** `ds_chan`: tên đã chuẩn hóa, không trùng")
        b.code(str(ql.ds_chan or "set()"))


# ---------- Trang 6: Hiệu năng ----------
def hieu_nang():
    tieu_de("Đo hiệu năng", "Chạy trực tiếp trên máy đang mở, lấy trung vị 5 lần. Mức 10.000 bản ghi có trong notebook.")
    if st.button("Đo với 100 và 1.000 bản ghi", type="primary"):
        with st.spinner("Đang đo..."):
            st.session_state.do = tt.thuc_nghiem((100, 1000), lap=5), tt.thuc_nghiem_cai_tui((6, 12, 18), lap=5)
    if "do" in st.session_state:
        bang, tui = st.session_state.do
        st.write("**Cấu trúc nhóm chọn so với phương án đối chứng**")
        hien_bang(pd.DataFrame(bang).round(3))
        st.write("**Cái túi: quy hoạch động so với vét cạn**")
        hien_bang(pd.DataFrame(tui).round(3))
        st.caption("Với ít món, vét cạn có thể nhanh hơn. Từ khoảng 18 món, quy hoạch động bỏ xa vì vét cạn tăng gấp đôi sau mỗi món.")


# ---------- Trang 7: Giới thiệu nhóm ----------
def gioi_thieu():
    tieu_de("Giới thiệu nhóm", "Nhóm 7, lớp BAF713_261_L12. Cấu trúc dữ liệu tài chính và giải thuật, GVHD Nguyễn Hoàng Chung.")
    hien_bang([{"Thành viên": t, "Phần phụ trách": p} for t, p in (
        ("Huỳnh Ngọc Bảo Nhi (nhóm trưởng)", "Dict, ghép chương trình"),
        ("Nguyễn Thị Hoàng Mai", "Set, kiểm tra dữ liệu đầu vào"),
        ("Nguyễn Thị Thu Hiền", "Min-Heap, cảnh báo gia hạn"),
        ("Trần Việt Hoàn", "List, sắp xếp, thống kê, demo"),
        ("Huỳnh Vũ Phong", "Kiểm thử, đo hiệu năng, slide"))])
    st.write("**Mỗi nhu cầu dùng một cấu trúc hoặc giải thuật**")
    hien_bang([{"Nhu cầu": a, "Chọn": b, "Chi phí": c} for a, b, c in (
        ("Tra gói theo mã", "Dict", "O(1) trung bình"), ("Nhà cung cấp có bị chặn?", "Set", "O(1) trung bình"),
        ("Gói nào gấp nhất?", "Min-Heap", "Xem O(1), lấy ra O(log n)"),
        ("Gợi ý tên khi gõ", "Trie", "O(m) để tới tiền tố dài m"),
        ("Gói nào tốn nhất?", "List, sắp xếp trộn", "O(n log n)"),
        ("Giữ gói nào khi ngân sách có hạn?", "Quy hoạch động", "O(n × W), W là ngân sách tính theo nghìn đồng"),
        ("Thẻ nào sắp thiếu tiền?", "Min-Heap theo ngày trừ kế tiếp", "O((p + k) log p), k là số lần trừ trong kỳ dự báo"),
        ("Khoản nào trong sao kê là định kỳ?", "Dict gom nhóm, sắp xếp trộn", "O(n log n)"))])
    st.caption("Dữ liệu mô phỏng, chỉ phục vụ học tập. Chương trình không kết nối với thẻ hay tài khoản thật.")


trang = st.navigation({
    "Sử dụng": [st.Page(tong_quan, title="Tổng quan", icon=":material/calendar_month:", default=True),
                st.Page(goi_dich_vu, title="Gói dịch vụ", icon=":material/list_alt:"),
                st.Page(the_so_du, title="Thẻ và số dư", icon=":material/credit_card:"),
                st.Page(dung_thu, title="Gói dùng thử", icon=":material/timer:"),
                st.Page(danh_sach_chan, title="Danh sách chặn", icon=":material/block:"),
                st.Page(chi_phi, title="Chi phí và ngân sách", icon=":material/savings:"),
                st.Page(sao_ke, title="Đọc sao kê", icon=":material/receipt_long:"),
                st.Page(du_lieu, title="Dữ liệu của tôi", icon=":material/save:")],
    "Tìm hiểu": [st.Page(ben_trong, title="Bên trong cấu trúc", icon=":material/account_tree:"),
                 st.Page(hieu_nang, title="Hiệu năng", icon=":material/speed:"),
                 st.Page(gioi_thieu, title="Giới thiệu nhóm", icon=":material/groups:")]})
with st.sidebar:
    st.session_state.hom_nay = st.date_input("Hôm nay (mô phỏng)", st.session_state.hom_nay, format="DD/MM/YYYY")
    if st.button("Nạp lại dữ liệu mẫu", width="stretch"):
        st.session_state.ql, st.session_state.hom_nay = tt.tao_du_lieu_mau(), tt.HOM_NAY
        st.session_state.pop("do", None)
        st.rerun()
trang.run()
