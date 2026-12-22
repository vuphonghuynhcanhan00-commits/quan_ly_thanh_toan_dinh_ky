"""test_ngau_nhien.py: thử Heap và Trie bằng 30.000 thao tác ngẫu nhiên. Chạy: python test_ngau_nhien.py

Cứ 5 thao tác, so canh_bao() (Heap) và goi_y_ten() (Trie) với cách duyệt toàn bộ kho.
"""
import random

from thuat_toan import *


def vet_can(ql, hom_nay):
    return sorted((g["ngay_gia_han"], g["ma_goi"]) for g in ql.kho.values()
                  if g["trang_thai"] == "hoat_dong" and (g["ngay_gia_han"] - hom_nay).days <= 7)


def chay(so_thao_tac=30000, seed=1):
    rd, ql, hom_nay, so_lan_so = random.Random(seed), QuanLyGoi(), HOM_NAY, 0
    for buoc in range(so_thao_tac):
        ma, viec = f"A{rd.randint(0, 40)}", rd.random()
        ngay = hom_nay + timedelta(days=rd.randint(0, 60))
        if viec < 0.40:
            ql.them_goi(ma_goi=ma, ten_dv=" ".join(rd.choices(TU_GHEP, k=3)), nha_cung_cap=f"N{rd.randint(0, 9)}", so_tien=1000,
                        chu_ky=rd.choice(list(SO_THANG)), ngay_gia_han=ngay)
        elif viec < 0.55:
            ql.xoa_goi(ma)
        elif viec < 0.75:
            ql.sua_goi(ma, ngay_gia_han=ngay)
            ql.sua_goi(ma, ten_dv=" ".join(rd.choices(TU_GHEP, k=2)))
        elif viec < 0.85:
            ql.sua_goi(ma, trang_thai=rd.choice(TRANG_THAI))
        elif viec < 0.97:
            (ql.chan if rd.random() < 0.5 else ql.bo_chan)(f"N{rd.randint(0, 9)}")
        else:
            hom_nay += timedelta(days=1)
            ql.xu_ly_den_han(hom_nay)
        if buoc % 5 == 0:
            heap = [(g["ngay_gia_han"], g["ma_goi"]) for g in ql.canh_bao(hom_nay)]
            assert [x[0] for x in heap] == sorted(x[0] for x in heap), "sai thứ tự"
            assert sorted(heap) == vet_can(ql, hom_nay), "sai danh sách"
            tien_to = rd.choice(TU_GHEP)[:rd.randint(1, 4)]
            cap = [(Trie.cac_khoa(g["ten_dv"]), g["ma_goi"]) for g in ql.kho.values()]
            assert ql.trie.goi_y(tien_to) == goi_y_duyet(cap, tien_to), "Trie sai"
            so_lan_so += 1
    return so_lan_so


if __name__ == "__main__":
    print(f"Khớp cả {chay():,} lần đối chiếu.")
