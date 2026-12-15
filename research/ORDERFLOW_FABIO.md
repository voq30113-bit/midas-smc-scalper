# Bóc tách: mô hình order flow của Fabio Valentino (Chart Fanatics, video tvERE-Beu2U, 3h32')

Nguồn: transcript đầy đủ của video (đọc 15/12/2026). Thị trường của anh ấy: hợp đồng tương lai NASDAQ (NQ/MNQ), ES.
Công cụ: Deepcharts (footprint, "big trades" lọc theo số hợp đồng, volume profile, delta theo mức giá, CVD).

## Ý tưởng gốc: Auction Market Theory
- Thị trường đa phần ở trạng thái **cân bằng** (giá quanh vùng giá trị, value area). Chỉ khoảng 30% lần phá vỡ đi tiếp được,
  phần còn lại quay về vùng giá trị → đánh theo xu hướng khi thị trường còn cân bằng thì dính SL liên tục.
- Khi **mất cân bằng** (giá rời vùng giá trị kèm một bên mua/bán hung hăng hơn), thị trường đi tìm vùng cân bằng mới.
  Mục tiêu tự nhiên là POC của vùng cân bằng trước (nơi khối lượng giao dịch nhiều nhất).
- Đổi lại, R:R càng xa thì tỷ lệ thắng càng thấp. Anh ấy chốt **toàn bộ ở POC** (khoảng 70% lần giá phản ứng ở đó).

## Mô hình 1: theo xu hướng (chỉ phiên New York, đóng hết trước khi hết phiên)
1. **Trạng thái thị trường:** chỉ giao dịch khi đã mất cân bằng: giá ra khỏi value area của vùng cân bằng trước
   (profile của ngày trước, hoặc của vùng nén gần nhất).
2. **Vị trí:** vẽ volume profile từ điểm A đến điểm B của nhịp phá vỡ, tìm **low volume node (LVN)**, tức chỗ giá đi qua nhanh.
   Đặt cảnh báo (không đặt lệnh limit) hơi trước LVN. Không vào ở lần phá vỡ đầu tiên mà chờ nhịp hồi về LVN.
3. **Kích hoạt:** khi giá về LVN, phải thấy **lực hung hăng** theo hướng giao dịch: lệnh thị trường lớn
   (lọc ≥30 hợp đồng NQ ở khung M1/M5 phiên NY, ≥20 ở phiên London), kèm có follow-through.
   Nếu thấy lực ngược chiều bị hấp thụ (absorption: bóng lớn mà giá không đi) thì càng chắc.
4. **SL:** đặt ngay sau "bóng" lệnh lớn (rất sát, 5 đến 10 tick), không đặt sau đỉnh/đáy swing.
   Mẹo: đặt SL cách đỉnh/đáy 1–2 tick về phía trong để tránh trượt giá.
5. **Quản lý:** dời về hòa vốn thật sớm, ngay khi có nhịp phá tiếp hoặc CVD tăng mạnh theo hướng lệnh.
   Chốt hết ở POC. Nếu đang tạo vùng giá trị mới (không còn POC phía trước) thì trailing.
6. R:R thường từ 1:2,5 đến 1:5, hiếm khi 1:10 trở lên (chỉ vào những ngày NASDAQ chạy 2–3%).

## Mô hình 2: hồi về trung bình (phiên London, ngày nén, mùa hè)
1. **Trạng thái:** vùng cân bằng/nén (đơn giản nhất là profile ngày hôm trước).
2. Giá phá ra khỏi value area. **Không vào lần phá vỡ đầu.** Chờ giá quay lại trong vùng, rồi lấy nhịp thứ hai
   (vào ở lần hồi tiếp theo, tại LVN của nhịp đó).
3. **Kích hoạt:** lệnh lớn theo hướng quay về vùng. **SL:** sau lệnh lớn hoặc sát đỉnh/đáy vừa tạo.
   **Mục tiêu:** POC (không nhắm phía đối diện của vùng).
4. Nhược điểm: ngày nén kéo dài → chuỗi SL nhỏ. Hai mô hình bù cho nhau: một cái thua thì cái kia thắng.

## Quy tắc chung
- Rủi ro 0,25% mỗi lệnh (tài khoản cá nhân), 0,5% khi thi đấu, 1% khi đã lãi trên 100%. **Dừng ngày ở −2%** (khoảng 8 lệnh thua).
- Từng thua 11 lệnh liên tiếp. Khoảng 2.400 lệnh/năm (600 lệnh/quý). Lãi chủ yếu nhờ R:R cao, không nhờ tỷ lệ thắng.
- Không giao dịch trước giờ mở cửa phiên NY (và 10–20 phút trước giờ mở). Hướng trong ngày thường rõ sau 15–30 phút đầu phiên.
- Không vào khi không thấy rõ lực hung hăng. Theo anh ấy, chính quy tắc này chặn được giao dịch trả thù.
- Lệnh "ngoài playbook" (vào trong vùng nhiễu) chỉ dùng tiền lãi trong ngày, tỷ lệ thắng ≤40%.

## Áp dụng vào MIDAS (MT5 / Exness CFD)
| Thành phần | Có dữ liệu trên Exness không | Proxy khả thi |
|---|---|---|
| Volume profile, POC, VAH/VAL, LVN | Không có volume thật. Chỉ có tick volume (số lần giá đổi) | Profile theo tick volume. Tick volume có tương quan với volume thật trên chỉ số lớn, dùng được ở mức gần đúng |
| Delta, CVD | Không có phía chủ động (aggressor) | Tick rule: tick tăng giá tính là mua, tick giảm tính là bán (từ tick thật 2026). Chỉ là gần đúng |
| Big trades (≥30 hợp đồng) | **Không có**: CFD không có băng giao dịch (tape) | Không thay được. Gần nhất là nến M1 có tick volume/biên độ đột biến theo hướng lệnh |
| Absorption | Không | Nến M1 volume lớn nhưng thân nhỏ hoặc râu dài ở LVN (rất thô) |
| Phiên NY, POC ngày trước, chốt ở POC, SL sát, hòa vốn sớm | Có | Làm được đầy đủ |

**Kết luận sơ bộ:** phần "đọc lệnh lớn", tức lõi của bước 3, không tái tạo được trên MT5 CFD.
Phần **khung AMT** thì test được bằng proxy: vùng giá trị/POC ngày trước, trạng thái mất cân bằng, hồi về LVN, mục tiêu POC, phiên NY.
Mô hình 2 khá giống engine SWEEP của vàng (phá ra ngoài thất bại → quay vào), chỉ khác là mục tiêu là POC.

## Đăng ký trước khi test (15/12/2026, viết trước khi xem bất kỳ kết quả nào)
Dữ liệu: nến M1 Exness kèm tick volume, xuất từ Strategy Tester (`tools/MIDAS_DumpM1.mq5`). Giá là bid, spread lấy từ từng nến.
**Train 2022-01-01 → 2025-06-30. Hold-out 2025-07-01 → 2026-12-12 (khóa, chỉ mở một lần cuối).**
Profile: tick volume của mỗi nến M1 chia đều cho các mức giá từ low đến high, bin = 0,02% giá. Value area = 70%.
Vùng cân bằng = profile phiên RTH ngày trước (09:30–16:00 New York).

**M1 (theo xu hướng, NY):** vào lệnh 09:35–15:00 ET, đóng hết lúc 15:55 ET.
- Mất cân bằng: nến M5 đóng trên VAH (long) / dưới VAL (short) của ngày trước. Nến M5 đóng ngược vào trong vùng thì hủy setup.
- Nhịp: A = đáy thấp nhất 60 phút trước khi phá, B = đỉnh cao nhất sau khi phá. Yêu cầu B−A ≥ 3×ATR14(M5).
- LVN = mức giá có volume thấp nhất trong khoảng 25–75% của nhịp A→B.
- Chạm LVN (không thủng A) → trong 10 nến M1 tiếp theo cần **nến kích hoạt** (proxy cho lực hung hăng):
  nến cùng chiều, đóng ở 40% đầu biên độ theo hướng lệnh, tick volume ≥ 2× trung vị 30 nến trước. Vào lệnh ở open của nến kế tiếp.
- SL = đáy thấp nhất từ lúc chạm LVN tới nến kích hoạt − 0,25×ATR14(M1). Bỏ qua nếu R > 50% nhịp hoặc spread > 15% R.
- Mục tiêu = POC gần nhất (trong 10 ngày trước) nằm xa hơn entry + 1R theo hướng lệnh; nếu không có POC nào thì 3R.
  Hòa vốn khi đạt +1R. Tối đa 4 lệnh/ngày, dừng ngày khi thua 4 lệnh.
**M2 (hồi về trung bình, London 03:00–08:30 ET, đóng hết lúc 09:25 ET):** M5 đóng ngoài VA → M5 đóng trở lại trong VA
(lần phá vỡ đầu thất bại, không vào) → nhịp X (cực trị) → H. LVN, nến kích hoạt, SL giống M1, không được thủng X.
Mục tiêu = POC ngày trước (phải ≥ +1R), hòa vốn khi đạt +1R.
Cả hai bên mua và bán. Cùng một nến M1 chạm cả SL lẫn TP thì tính là thua.

**Ngưỡng đạt (cho từng mô hình, trên USTEC train):** ≥150 lệnh, trung bình ≥ +0,10R sau spread, PF ≥ 1,15;
lớn hơn bách phân vị 95 của 200 lần chạy placebo (nến kích hoạt được chọn ngẫu nhiên trong cửa sổ 10 nến, giữ nguyên các quy tắc khác);
US30 train trung bình > 0. Hold-out: trung bình ≥ +0,05R và ≥ 50% mức của train. Không chỉnh tham số sau khi xem kết quả hold-out.

## Kết quả test proxy (16/12/2026) — KHÔNG ĐẠT, hold-out không mở

Dữ liệu: M1 Exness dump từ Strategy Tester (2022-01-03 → 2026-12-12, đủ ngày, chỉ trống ngày lễ). Train 2022-01-01 → 2025-06-30, đúng tham số đã đăng ký, 200 placebo.

| Mã | Mô hình | Lệnh | avgR | PF | Placebo p95 | Đạt? |
|---|---|---|---|---|---|---|
| USTEC | 1 (trend NY) | 70 | −0,118 | 0,79 | +0,014 | không (thiếu lệnh, âm, thua placebo) |
| USTEC | 2 (hồi London) | 9 | +0,685 | 2,54 | +0,373 | không (9 lệnh ≪ 150) |
| US30 | 1 | 86 | −0,102 | 0,82 | +0,033 | không |
| US30 | 2 | 12 | −0,072 | 0,88 | +0,031 | không |
| DE30 (tham khảo) | 1 / 2 | 11 / 2 | −0,645 / −1,0 | | | không |

Mô hình 1 còn tệ hơn trung vị placebo (vào ngẫu nhiên trong cùng cửa sổ): bộ kích hoạt "nến volume tick ≥2× + đóng cửa mạnh"
không thêm gì so với ngẫu nhiên. Mô hình 2 trên USTEC dương nhưng 9 lệnh trong 3,5 năm là nhiễu, và US30 âm.
Theo đăng ký trước: dừng, không chỉnh tham số, không mở hold-out.

Kết luận: khung AMT (value area, LVN, POC) dựng từ volume tick của CFD không tạo được lợi thế. Điều này không bác bỏ
order flow thật (delta, big trades, absorption) — thứ proxy này không đo được.
