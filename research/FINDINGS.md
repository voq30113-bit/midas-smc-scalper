# ĐÃ CHỌN — tài khoản nhỏ rủi ro cao: Kelly trần 4% + v3.2 2% + nấc risk theo số dư (21/12/2026)

Bộ người dùng chốt cho tài khoản $200. Code: `research/mini200_v32.py` (`TIERS`, `stake`), report `research/mb200_report.py --tiers`
(file HTML/CSV trong `reports/`, không commit). Replay từ lệnh MT5 (M1 OHLC), min lot Exness, trần rủi ro mở 30%.

Risk gốc mỗi lệnh: ETH 4,00 · vàng live 3,93 · BTC 3,79 · DE30 2,96 · USTEC 2,57 · v3.2 2,00 · US30 1,57 (%).
Nấc theo số dư (hệ số × risk gốc; không còn khóa khối lượng ở $10k):

| Số dư | ≤ $10k | $10–20k | $20–35k | $35–60k | $60–100k | ≥ $100k |
|---|---|---|---|---|---|---|
| Hệ số | 100% | 85% | 70% | 55% | 45% | 37,5% (ETH 1,5%) |

| Bắt đầu $200 | Cuối kỳ | DD tối đa | MC: vỡ / số dư 24th p50 |
|---|---|---|---|
| 01/2025 → 12/2026 | $65.7k (2025 +2,504%, 2026 +1,162%) | −46,8% | 3% / $81.6k |
| 01/2022 → 12/2026 | $7,48M (không thực tế: lot vàng 236, ETH 5.400 cuối kỳ) | −46,2% (12/2022) | 2,3% (oos 5,7%) / $61.5k |

So với khóa $10k (bản cũ, 2025→: $43.2k / −47,5%) và sàn 1,5% ($57.9k / −47,4%): lãi cao nhất, DD như nhau. Từ 2022: DD đầu kỳ
tăng 37% → 46% (vùng $10–35k risk còn cao). Trên vài trăm nghìn $ cần khóa khối lượng (thanh khoản). Vàng hơi lạc quan
(tick thật: −1/4 lãi).

Theo thứ trong tuần (R TB/lệnh, 2022–26, chỉ tham khảo, không lọc): T2 +0,22 · T3 +0,13 · T4 +0,22 · T5 +0,29 · T6 +0,25.
Ngày tốt nhất từng năm: 2022 T5 · 2023 T5 · 2024 T4 · 2025 T2 · 2026 T4; ngày kém nhất đổi theo năm (T5 2025 ≈ 0R) → không ổn định.

# Xác nhận MT5 tài khoản $200 + risk theo bot ("Kelly") (20/12/2026, `mb200_check.py`, `mb200_kelly.py`)

MT5 chạy từng bot riêng trên $200, 2022-01→2026-12-13, M1 OHLC, risk cố định (tắt ladder/ratchet/capital floor), rồi ghép
lệnh MT5 vào một tài khoản chung $200 (cùng engine `mini200_v32.py`). Kết quả chi tiết: `mb200_check_out.txt`, `mb200_kelly_out.txt`.
Replay lịch sử từ lệnh MT5 khớp mô phỏng Python (4% không v3.2: $196k vs $200k).

Từng bot riêng ($200, 3% / 4%; US30 1,5 / 2%; v3.2 2 / 4%) — cuối kỳ / DD: XAU $737 / 22% → $1,304 / 19% · US30 $314 / 25% → $429 / 56% ·
DE30 $2,442 / 36% → $3,919 / 46% · USTEC $2,547 / 53% → $3,634 / 64% · BTC $6,385 / 46% → $16,771 / 58% · ETH $11,574 / 22% → $33,800 / 28% ·
v3.2 $1,220 / 29% → $1,476 / 56% (lợi thế mỏng: risk cao chỉ khuếch đại dao động).

Tài khoản chung, Kelly = tỷ trọng học 2022–2024 (XAU 5,01 · ETH 5,1 · BTC 4,83 · DE30 3,77 · USTEC 3,28 · US30 2,0).
"oos" = Monte Carlo chỉ rút R của 2025–2026 (ngoài mẫu với tỷ trọng). MC 300 lần, sai số ±2 điểm %.

| Cấu hình | v3.2 | Lịch sử: cuối / DD | MC toàn kỳ: vỡ / số dư 24th p50 / DD p50 | MC oos: vỡ / số dư 24th p50 |
|---|---|---|---|---|
| đều 4% (US30 2) | 0 | $196k / 55% | 7,3% / $41.6k / 54% | 10,7% / $37.2k |
| đều 4% | 2% | $216k / 43% | 7,3% / $50.8k / 53% | 8,3% / $41.4k |
| đều 3% (US30 1,5) | 0 | $142k / 52% | 2,7% / $29.9k / 45% | 7,0% / $22.3k |
| Kelly TB 4% (XAU/ETH ~5%) | 0 | $224k / 49% | 8,3% / $52.9k / 55% | 12,0% / $40.7k |
| **Kelly trần 4%** (ETH 4 · XAU 3,9 · BTC 3,8 · DE30 3,0 · USTEC 2,6 · US30 1,6) | 0 | $167k / 51% | **3,3%** / $37.7k / 48% | **6,3%** / $23.8k |
| **Kelly trần 4%** | 2% | $185k / **37%** | 3,3% / $40.5k / 48% | 6,0% / $28.6k |
| Kelly TB 3% | 0 | $159k / 51% | 1,7% / $33.5k / 47% | 8,7% / $20.8k |

Kết luận: "đều 4%" so với "đều 3%" cho ~1,4–1,7× số dư sau 24 tháng nhưng vỡ gấp ~1,5–2,5 lần và DD trung vị +9 điểm.
Kelly trần 4% nằm giữa: vỡ gần bằng 3% (3,3% / 6,3% oos), số dư hơn 3% khoảng 7–25%; thêm v3.2 2% giảm DD lịch sử còn 37%
mà không tăng vỡ. Kelly TB 4% (XAU/ETH ~5%) nhanh nhất nhưng vỡ cao nhất — không đáng. Lợi thế của Kelly ở đây chủ yếu đến
từ việc giảm risk USTEC/DE30/US30 (DD riêng cao), không phải từ tăng risk bot tốt.

Real tick vs M1 OHLC (MT5, $200, 2025-01→2026-12-13, mỗi bot riêng; lãi / PF / DD / lệnh):
- Vàng live (x17): 3% OHLC $274 / 3,25 / 13,1% / 51 → real tick $193 / 2,50 / 11,0% / 50 (tổng R 35,4 → 26,9, −24%); 4% $380 / 3,04 → $249 / 2,28.
- v3.2: 2% OHLC $520 / 1,22 / 36,2% / 274 → real tick $479 / 1,20 / 38,9% / 274 (−8%); 4% $570 / 1,16 → $467 / 1,13 / 45,9%.
v3.2 giữ được lợi thế mỏng khi chạy tick thật (ít nhạy hơn bot vàng live); bot vàng live mất ~1/4 lãi nhưng vẫn PF 2,3–2,5.
Các con số tài khoản chung ở trên dùng M1 OHLC → phần vàng hơi lạc quan.

# Tài khoản nhỏ $200 rủi ro cao + thêm v3.2 (20/12/2026, `research/mini200_v32.py`)

Replay như `mini100.py` (6 bot live, journal x15 2022-01→2026-12, lot tối thiểu Exness, quy tắc min-lot 1.5x, trần rủi ro mở 30%)
+ 533 lệnh v3.2 cùng giai đoạn (từ backtest MT5 đơn). Risk v3.2 = risk chính × hệ số. MC 300 lần; vỡ = còn một nửa vốn.

| Risk chính | v3.2 × | Lịch sử: cuối kỳ / DD | MC: vỡ / x10 trong 24 tháng / số dư tháng 24 (p50) / DD p50 |
|---|---|---|---|
| 4% | 0 | $200k / 50.8% | 9.0% / 91.0% / $48.8k / 53.6% |
| 4% | 0.5 | $218k / 44.4% | 6.7% / 93.3% / $53.5k / 52.8% |
| 4% | 1.0 | $233k / 41.3% | 6.3% / 93.7% / $59.2k / 52.9% |
| 3% | 0 | $143k / 52.4% | 3.7% / 94.7% / $28.4k / 46.5% |
| 3% | 0.5 | $155k / 49.1% | 4.0% / 95.3% / $31.4k / 45.8% |
| 3% | 1.0 | $168k / 38.0% | 3.7% / 96.3% / $34.1k / 46.3% |

- v3.2 hầu như luôn vào được lệnh (bỏ 0–22/533 do lot tối thiểu), kể cả với $200.
- Thêm v3.2 tăng lãi 8–18% và giảm DD lịch sử, giảm nhẹ xác suất vỡ ở 4%; ở 3% xác suất vỡ không đổi. DD trung vị MC gần như không đổi.
- Lợi ích có nhưng nhỏ; lợi thế v3.2 mỏng (+0.13R/lệnh, 2026 đang âm) nên hệ số 0.5 là mức thận trọng.

# v3.2: giảm số lệnh có tạo lợi thế thật không? (19/12/2026, `MIDAS_Gold_SMC_v3.2x.mq5`)

Lưới 72 tổ hợp trên v3.2x (lõi v3.2 giữ nguyên; tất cả tùy chọn mới tắt = v3.2): co giãn thông số $ theo giá {tắt, ref 1800},
lệnh tối đa/ngày {1,3,5}, bỏ SL > k×ATR {tắt, 2.5, 5}, râu quét {0.50, 0.65}, FVG tối thiểu {$0.3, $0.6}.
Chạy riêng 2021–2024 (chọn) và 2025-01→2026-12-13 (kiểm tra), $5k, 2%, M1 OHLC Exness. Trước đó: lưới 144 tổ hợp bật/tắt
BOS/M1/CHoCH/TP1/partial/ladder trên 2021–2024 → cấu hình gốc gần tốt nhất (tắt xác nhận M1 làm hỏng hẳn).

| Cấu hình | 2021–24: lệnh / PF / lãi / DD | 2025–26: lệnh / PF / lãi / DD |
|---|---|---|
| v3.2 gốc | 440 / 1.18 / $4,272 / 24.4% | 366 / 1.15 / $3,622 / 33.1% |
| Tốt nhất 2021–24 (scale, 1 lệnh/ngày, râu 0.65, FVG 0.6) | 174 / **1.59** / $4,876 / 15.2% | 154 / **1.01** / $102 / 25.7% |
| Ít lệnh nhất (SL ≤ 2.5 ATR, râu 0.65, FVG 0.6) | 25 / 2.15 / $1,104 / 9.4% | 26 / 0.82 / −$196 / 11.3% |
| Chỉ co giãn theo giá (ref 1800) | 401 / 1.16 / $2,976 / 30.6% | 282 / 1.26 / $4,617 / 28.9% |

- Tương quan PF giữa hai giai đoạn trên 72 tổ hợp: **−0.62**. Lọc càng chặt thì càng đẹp ở 2021–24 và càng tệ ở 2025–26 = dò số.
- Ở 2025–26, nhiều lệnh hơn đi cùng lãi/DD tốt hơn (tương quan +0.69). Giảm lệnh KHÔNG tạo lợi thế thật cho v3.2.
- Co giãn thông số $ theo giá: tốt hơn ở 2025–26 nhưng tệ hơn ở 2021–24, chưa đủ chắc để thay bản gốc.

Kết luận: giữ nguyên v3.2 gốc. Lợi thế của nó nằm ở số lệnh nhiều với lãi nhỏ mỗi lệnh; cắt lệnh chỉ cắt mẫu chứ không lọc ra lệnh tốt.

# Ghép v3.2 làm bot vàng thứ hai cạnh bot live v44? (19/12/2026, `research/v32_combo.py`)

Dữ liệu: backtest đơn v3.2 (Exness XAUUSD M5, M1 OHLC, $5k, 2%, 2021-01→2026-12-13; 582 lệnh lấy từ log tester,
lãi đã trừ swap/phí theo tỷ lệ cho khớp báo cáo +$11,513) và journal bot live (85 lệnh). Ghép = cộng % lãi/lỗ từng lệnh
vào một tài khoản chung theo thời điểm đóng lệnh; DD tính trên số dư đóng lệnh (chưa tính lệnh đang mở).

- Trùng thời điểm: 12/85 lệnh live (14%) mở cùng lúc với một lệnh v3.2, 11 trong số đó cùng chiều. Giữ lệnh TB: v3.2 6.2h, live 1.8h.
- Tương quan lãi/lỗ: ngày +0.05, tuần −0.03, tháng −0.08 → gần như độc lập.

| Kịch bản | Cuối kỳ | CAGR | Max DD | Tháng tệ nhất | CAGR/DD |
|---|---|---|---|---|---|
| Chỉ live | $11,759 | 15.5% | 11.9% | −5.6% | 1.30 |
| Chỉ v3.2 (2%) | $16,162 | 21.8% | 27.5% | −9.9% | 0.79 |
| Live + v3.2 @0.5% | $16,303 | 22.0% | 9.7% | −4.2% | **2.27** |
| Live + v3.2 @1% | $22,101 | 28.4% | 13.6% | −6.1% | 2.08 |
| Live + v3.2 @2% | $38,010 | 40.7% | 22.9% | −10.2% | 1.78 |
| Live x1.5 một mình | $17,094 | 23.0% | 17.5% | −8.3% | 1.31 |

Theo năm (live / v3.2): 2021 −2%/−4%, 2022 +10%/+46%, 2023 −1%/+5%, 2024 +28%/+29%, 2025 +2%/+111%, 2026 +68%/−19%.

Kết luận: v3.2 ở 0.5–1% là bổ sung tốt hơn hẳn việc tăng risk bot live (cùng mức lãi, DD thấp hơn) vì hai bot gần như không tương quan.
Rủi ro: lãi v3.2 dồn vào 2022 và 2025, năm 2026 đang lỗ −19%; PF chỉ 1.16 nên nhạy với spread/trượt giá thật. Nên chạy demo trước.

# Bản MIDAS vàng cũ (v2.1–v3.4) backtest lại trên Exness (19/12/2026)

MT5 Exness, XAUUSD M5, M1 OHLC, vốn $5.000, 2021-01-01 → 2026-12-13. Input lấy đúng từ report cũ, rủi ro như report
(v3.x: 2%, v2.1: 0,15% + growth mode; tham số tính theo point của v2.1 nhân 10 vì vàng Exness có 3 chữ số).
Bot live (v44, x17_ohlc_XAU) chạy ở rủi ro 2% cố định để so sánh. "Lệnh" là số giao dịch MT5 đếm (gồm cả chốt một phần).

| Bản | Lệnh | Lãi | PF | DD | Lãi%/DD% | PF 21–22 / 23–24 / 25–26 |
|---|---|---|---|---|---|---|
| v2.1 | 757 | +$1.554 | 1,15 | 18,3% | 1,7 | 1,06 / 1,28 / 1,10 |
| v3.2 | 806 | +$11.513 | 1,16 | 33,3% | 6,9 | 1,22 / 1,15 / 1,15 |
| v3.3 | 388 | +$7.610 | 1,19 | 40,5% | 3,8 | 1,30 / 1,23 / 1,17 |
| v3.4 | 318 | +$9.406 | 1,23 | 38,3% | 4,9 | 1,51 / 1,47 / 1,11 |
| **live v44** | 124 | +$6.759 | **2,30** | **13,8%** | **9,8** | 1,50 / 1,97 / 2,69 |

Report cũ (dữ liệu MetaQuotes/FivePercent) đẹp hơn trên Exness (vd v3.2: PF 1,34, +$27k). v3.2 là bản cũ tốt nhất:
nhiều lệnh nhất và dương ở cả 3 giai đoạn, nhưng lợi thế mỏng (PF ~1,15) nên DD cao. Bot live ít lệnh hơn ~6 lần
nhưng lãi trên mỗi đơn vị sụt vốn cao gấp ~1,4 lần v3.2 và đang tốt dần lên (PF 2,69 ở 2025–26), còn v3.4 yếu đi (1,11).
Chưa kiểm tra: tương quan lệnh giữa v3.2 và bot live (nếu thấp, v3.2 có thể là bot vàng thứ hai ở rủi ro nhỏ).

# Backtest MT5 trên tài khoản cent thật (16/12/2026, MT5_Cent, mã ...c, 2022-01→2026-12, 1000 USC/bot, M1 OHLC)

`tools/opt_queue.py --cent`, phân tích `research/cent_check.py` → `research/cent_check_out.txt`. Cấu hình live, profile
dùng chung với mã thường.

| Bot | Mã thường: lệnh / avgR / PF | Mã cent: lệnh / avgR / PF | Cent 3%: cuối / DD |
|---|---|---|---|
| XAU | 81 / +0,78 / 2,46 | 55 / +0,57 / 1,98 | 2.246 USC / 30% |
| US30 | 488 / +0,13 / 1,21 | **856 / +0,05 / 1,08** | 1.382 USC (1,5%) / 52% |
| USTEC | 584 / +0,21 / 1,42 | 586 / +0,26 / 1,53 | 24.027 USC / 48% |
| BTC | 588 / +0,24 / 1,46 | 581 / +0,21 / 1,39 | 23.581 USC / 50% |
| ETH | 562 / +0,27 / 1,55 | 562 / +0,31 / 1,66 | 54.876 USC / 22% |

US30c: spread/R trung vị 0,21% vs 1,58% ở mã thường → bộ lọc spread để lọt gần gấp đôi lệnh (2023–24: 163–175 lệnh/năm
vs 24–48), lợi thế gần như mất. Bỏ US30 trên cent.

Tài khoản chung 1000 USC ghép từ lệnh MT5 cent (MC 300 lần, "cháy" = −50%):

| Cấu hình | Cháy | ×10 trong 12 tháng | ×10 trong 24 tháng | DD trung vị / p90 |
|---|---|---|---|---|
| 5 bot, 3% (US30 1,5%) | 3% | 51% | 94% | 50 / 66 |
| **4 bot (không US30), 3%** | **2%** | 47% | **94%** | **46 / 62** |
| 4 bot, 2% | 0% | 9% | 84% | 36 / 48 |
| 4 bot, 4% | 6% | 65% | 94% | 54 / 69 |

Đề xuất cho cent: XAU + USTEC + BTC + ETH, 3%/lệnh. Vẫn là trong mẫu (cấu hình bot chọn trên 2022–2026).

# MIDAS mini: tài khoản cent (16/12/2026, TRONG MẪU, MC 300 lần, `research/cent_account.py`)

Kiểm tra thật qua MCP tài khoản Standard Cent (Exness-MT5Real48, USC): CÓ XAUUSDc, US30c, USTECc, BTCUSDc, ETHUSDc
(chưa thấy DE30c). Hợp đồng nhỏ hơn 100 lần (XAUUSDc 1 oz/lot, BTCUSDc 0,01 BTC/lot) → hết vấn đề lot tối thiểu.
(Nhận định trước "cent chỉ có forex + kim loại" từ nguồn bên thứ ba là SAI với tài khoản này.) $100, "cháy" = −50%:

| Trường hợp | Rủi ro | Cháy | ×10 trong 24 tháng | Lệnh bị bỏ |
|---|---|---|---|---|
| 6 bot, chuẩn | 2% / 3% / 4% | 1% / 5% / 9% | 74% / 91% / 90% | 9% / 4% / 1% |
| 5 bot (không DE30), cent | 2% / 3% / 4% | 0% / 1% / 10% | 88% / 96% / 89% | 0% |
| 6 bot, cent | 2% / 3% / 4% | 0% / 3% / 9% | 96% / 97% / 91% | 0% |

Cent cho phép chạy rủi ro thấp (2–3%) mà không bị bỏ lệnh → gần như không cháy mà vẫn ×10 trong 2 năm ở đa số
kịch bản. Ở 4–5% cent không khác chuẩn. Cấu hình "nhanh mà an toàn" cho $100: cent, 5 bot, 3%. Chưa kiểm: spread/phí
của mã cent (phải backtest trên chính XAUUSDc… trước khi dùng).

# MIDAS mini: vốn tối thiểu (16/12/2026, TRONG MẪU, Monte Carlo 300 lần)

Rủi ro ở lot tối thiểu Exness (lệnh 2025–26, trung vị / p90): XAU $4,8/$10,3 · US30 $5,8/$9,1 · DE30 $10,0/$17,3 ·
USTEC $3,7/$6,7 · BTC $8,2/$13,2 · ETH $3,3/$6,4. Để 90% lệnh vào đúng mức 4% (US30 2%) cần khoảng $300.
Mô phỏng (`research/min_capital.py`, "cháy" = mất 50% vốn ban đầu):

| Vốn | 4% (US30 2%): cháy / ×10 trong 24 tháng / lệnh bị bỏ | 3% (US30 1,5%): cháy / ×10 / bỏ |
|---|---|---|
| $100 | 10% / 88% / 3% | 3% / 94% / 7% |
| $200 | 7% / 92% / 0% | 3% / 96% / 1% |
| $300 | 7% / 93% / 0% | 2% / 97% / 0% |
| $500 | 4% / 96% / 0% | 2% / 98% / 0% |
| $1.000–2.000 | 5–6% / 94–95% / 0% | 1–2% / 97–98% / 0% |

Dưới $200 lot tối thiểu làm tăng rủi ro cháy; từ ~$500 trở lên không còn cải thiện — phần còn lại là rủi ro của chính
chiến lược. Mức rủi ro % ảnh hưởng nhiều hơn số vốn.

# Xác nhận MT5: Kelly 4% + reset ×3 trên $100 (16/12/2026) — KHÔNG xác nhận được lợi thế

MT5 chạy từng bot trên $100 riêng (M1 OHLC, ratchet có sẵn của EA: InpUseRatchet, InpRatchetPct 200, InpScaleStepPct 40,
InpScaleAddPct 0,15 × gốc), 2 giai đoạn, 4 biến thể/bot. Code `research/kv_check.py`, kết quả `research/kv_check_out.txt`.

Bộ mô phỏng khớp MT5 trong ~1% với vàng, US30, DE30, USTEC (kể cả bậc thang + ratchet). Với BTC/ETH, MT5 cho kết quả cao
hơn mô phỏng (vd. ETH 2025–26: $539 vs $377): EA đặt lot crypto hơi lớn hơn bản replay (chưa rõ nguyên nhân) → mô phỏng
thận trọng với crypto.

Tài khoản chung $100 ghép từ lệnh MT5 thật (Monte Carlo 300 lần):

| Cấu hình | 2025–26: cháy / $1k≤12m / $10k≤24m / DD | 2022–26: cháy / $1k≤12m / $10k≤24m / DD |
|---|---|---|
| Kelly 4% + reset ×3 | 12% / 69% / 94% / 57 | 9% / 72% / 92% / 59 |
| Kelly 4% cố định | 11% / 67% / 94% / 54 | 9% / 72% / 90% / 56 |
| đều 4% cố định | 10% / 71% / 94% / 56 | 9% / 66% / 86% / 55 |
| đều 5% cố định | 15% / 84% / 98% / 62 | 13% / 75% / 91% / 62 |

Với lệnh MT5 thật, Kelly + reset KHÔNG ít cháy hơn "đều 4%" (mức giảm 1/3 ở mô phỏng trước không lặp lại); mọi chênh
lệch nằm trong sai số MC. Điều chắc chắn: mức rủi ro chung quyết định tốc độ và khả năng cháy; chia theo Kelly giúp US30
an toàn hơn hẳn (2%: DD 29% vs 4%: DD 55%) mà gần như không mất lãi. Hiện tượng "kẹt min lot": DE30 Kelly + bậc thang
2025–26 sụt sớm rồi chỉ vào 75 lệnh (min lot 0,07 rủi ro quá 1,5× mức muốn) — tài khoản nhỏ có thể "chết lâm sàng" mà
không cháy.

# MIDAS mini $100: tune rủi ro "nhanh mà an toàn" — học 2022–2024, kiểm tra 2025–2026 (16/12/2026)

Ghép 3 cơ chế: (a) chia rủi ro theo chất lượng bot (Kelly từng bot, co 50% về trung bình; "sqrt" = căn bậc hai, nhẹ hơn),
(b) phanh theo sụt giảm từ đỉnh (mạnh: ×0,35 ở DD 40%; nhẹ: không đổi tới DD 25%, ×0,5 ở DD 50%), (c) bậc thang reset
×3 (rủi ro tăng tới ×1,6 trong chu kỳ, chạm ×3 thì reset). 90 cấu hình. Tỷ trọng và việc chọn chỉ dùng 2022–2024;
kiểm tra bằng Monte Carlo chỉ lấy R của 2025–2026 (tài khoản $100 mới ở đầu 2025). Code `research/risk_tune.py`,
toàn bộ bảng `research/risk_tune_out.txt`.

Tỷ trọng Kelly học trên 2022–2024: XAU 1,25 · ETH 1,27 · BTC 1,21 · DE30 0,94 · USTEC 0,82 · US30 0,50.

| Cấu hình (kiểm tra 2025–2026) | Cháy | $1k ≤ 12 tháng | $10k ≤ 24 tháng | DD trung vị / p90 |
|---|---|---|---|---|
| đều 3% | 7% | 59% | 72% | 52 / 65 |
| đều 4% | 14% | 78% | 92% | 62 / 75 |
| đều 5% | 18% | 89% | 95% | 67 / 82 |
| **sqrt 3% + reset ×3** (chọn trên train, cháy ≤5%) | **3,5%** | 66% | 75% | 53 / 67 |
| **Kelly 4% + reset ×3** (chọn trên train, cháy ≤10%) | **9,5%** | 78% | 88% | 61 / 75 |
| đều 4% + phanh nhẹ | 3% | 63% | 73% | 54 / 64 |
| Kelly 5% + phanh nhẹ | 10% | 70% | 80% | 57 / 68 |
| phanh mạnh (mọi mức) | 0–9% | 15–57% | 17–66% | 29–54 |

Kết luận: chia rủi ro theo bot giữ được tác dụng ngoài mẫu — Kelly 4% + reset ×3 nhanh ngang "đều 4%" tới $1k nhưng
cháy ít hơn ~1/3 (9,5% vs 14%). Bậc thang reset nhẹ (×1,6) thêm tốc độ mà không thêm cháy ở cả 2 giai đoạn. Phanh mạnh
an toàn nhưng giết tăng trưởng; phanh nhẹ chủ yếu cắt đuôi DD (p90). Lưu ý: chỉ lớp rủi ro là ngoài mẫu — chính các bot
được chọn trên cả 2022–2026; MC 200 lần (sai số ±3%).

# MIDAS mini $100: bậc thang tăng rủi ro có reset theo mốc (16/12/2026, TRONG MẪU, Monte Carlo 300 lần)

Ý tưởng: rủi ro tăng từ BASE% lên TOP% khi tài khoản đi từ mốc S tới S×M (tăng theo log số dư); chạm S×M thì reset về
BASE% và S = số dư mới. Dưới S giữ BASE%; biến thể "phanh" giảm nửa rủi ro khi số dư < 70% S. Cùng cách mô phỏng với
mini100 (6 bot, min lot thật, trần rủi ro mở 30%, ngừng lãi kép từ $10k). Code: `research/reset_ladder.py`,
kết quả đầy đủ (58 cấu hình): `research/reset_ladder_out.txt`.

| Cấu hình | MC: cháy ≥1 | $1k trong 12 tháng | $10k trong 24 tháng | DD trung vị / p90 |
|---|---|---|---|---|
| cố định 3% | 4% | 47% | 57% | 49 / 65 |
| cố định 4% | 13% | 73% | 84% | 57 / 75 |
| cố định 5% | 18% | 84% | 94% | 66 / 81 |
| bậc thang cũ 10/7/5/3/2 | 47% | 95% | 92% | 66 / 83 |
| 4→10%, reset ×5 ($100→$500) | 16% | 75% | 89% | 69 / 82 |
| 4→10%, KHÔNG reset | 17% | 74% | 89% | 83 / 95 |
| 3→6%, reset ×2 | 6% | 58% | 74% | 54 / 68 |
| 3→8%, reset ×5 + phanh | 2% | 58% | 69% | 60 / 76 |
| 3→6%, reset ×2 + phanh | 2% | 51% | 64% | 52 / 64 |
| 4% cố định + phanh (chu kỳ ×3) | 5% | 58% | 70% | 54 / 70 |

Kết luận: (1) khả năng cháy gần như chỉ do rủi ro ở mức khởi đầu (BASE): 2% ≈ 0–1%, 3% ≈ 5–8%, 4% ≈ 13–17%.
(2) Tăng TOP chỉ làm DD sâu hơn, gần như không nhanh hơn — 4→10% ×5 thua hẳn cố định 5% (chậm hơn, DD sâu hơn, cháy
tương đương). (3) Reset có ích thật so với tăng không reset (DD trung vị 69% vs 83%). (4) Vùng an toàn có cải thiện:
3→8% reset ×5 + phanh nhanh hơn cố định 3% (58% vs 47% tới $1k/12 tháng) mà cháy ít hơn (2% vs 4%). Chênh lệch vài %
nằm trong sai số MC (±3%), và tất cả là trong mẫu.

# Phase thị trường + hội đồng agent (16/12/2026, walk-forward 2023–2026, KHÔNG cải thiện đáng tin)

Phase mỗi ngày = xu hướng 20 ngày (UP/RANGE/DOWN theo z-score) × biến động (ATR so với 1 năm), chỉ từ dữ liệu trước ngày đó.
Mọi phép thử: học trên các năm trước, chấm trên năm sau (2023, 2024, 2025, 2026). Dữ liệu: D1 Exness + 11 chuỗi FRED
(lùi theo ngày công bố). Code: `research/phases.py`, `research/agents.py`, `research/phase_tune_mt5.py`.

**Agent tune theo phase** (bật/tắt, chỉ long, chỉ short cho mỗi bot × phase; journal 6 bot, 2.530 lệnh ngoài mẫu):
gốc 476,9R → thận trọng 421,6R → "tham" 341,5R. Quy luật năm trước không lặp lại năm sau; tối ưu càng mạnh càng tệ.
Kể cả biết trước phase 20 ngày tới (không thể) cũng chỉ +19R (+4%): bot đã chịu được mọi phase.

**Agent vĩ mô** dự đoán phase 20 ngày tới (ridge-logistic, refit hàng tháng): vàng 40% đúng, thua "luôn đoán phase phổ
biến nhất" (53%); 5 mã khác 45–53% vs 55–58%. Tương quan vĩ mô–vàng đổi dấu theo năm (lợi suất thực: +0,23 / +0,32 /
−0,14 / −0,29 / −0,12 cho 2022…2026) → chỉ để tham khảo.

**Hội đồng 5 agent** chấm từng lệnh lúc vào (giá, biến động, liên thị trường, vĩ mô, phong độ bot; ridge trên R, nhân rủi ro
×1,5 / ×1 / ×0,5 theo tercile; p = 500 hoán vị điểm trong từng năm):

| Agent | Tổng R | R / đơn vị rủi ro | p |
|---|---|---|---|
| gốc | 476,9 | 0,188 | – |
| giá | 477,5 | 0,194 | 0,33 |
| biến động | 505,2 | 0,200 | 0,09 |
| liên thị trường | 442,6 | 0,172 | 0,58 |
| vĩ mô | 404,2 | 0,170 | 0,90 |
| phong độ bot | 475,0 | 0,189 | 0,30 |
| giá+biến động+liên thị trường+bot | 488,6 | 0,205 | 0,05 |

18 tổ hợp đã thử → một p≈0,05 là mức may rủi bình thường. Không đưa vào bot.

**Tune tham số engine theo phase trên MT5** (`research/phase_tune_mt5.py`; mỗi bot lưới 3×3 hai tham số chính, 2022–2026
M1 OHLC; năm Y chọn bộ tốt nhất trên các năm trước, riêng cho từng phase; 5 bot trừ vàng — 81 lệnh là quá ít):

| Cách chọn tham số (ngoài mẫu 2023–2026, 5 bot) | Tổng R | PF | DD (R) |
|---|---|---|---|
| bộ live (được chọn trên cả 2022–2026 → có lợi thế nhìn lại) | 417,0 | 1,33 | 29,7 |
| tối ưu lại hằng năm, 1 bộ chung | 409,6 | 1,28 | 47,3 |
| tối ưu lại theo phase xu hướng | 412,7 | 1,27 | 47,6 |
| tối ưu lại theo phase xu hướng × biến động | 371,9 | 1,25 | 43,1 |

Tune theo phase không hơn tối ưu lại một bộ chung, DD gần gấp rưỡi bộ live. Giữ lệnh 18h thay 12h (K=2.0, cùng lưới): BTC tệ hơn (111,9R vs
139,7R, DD 22,5 vs 16,5); ETH nhiều R hơn (174,8 vs 150,5) nhưng DD gần gấp đôi (18,0 vs 9,9). Sweep mịn 8–24h (K=2.0, 2022–2026, `research/hold_sweep_out.txt`):
BTC 12h tốt nhất cả tổng R lẫn R/DD (139,7R, DD 16,5); các mức khác nhiễu, không có vùng ổn định → giữ 12h. ETH tăng đều
theo thời gian giữ (12h 150,5R → 20h 187,7R → 22h 190,1R) nhưng DD từ 9,9 lên 17–21R; R/DD tốt nhất vẫn là 12h (15,2 vs
11,0 ở 20h). Giữ 12h cho cả hai; ETH 20h là ứng viên theo dõi, chưa đổi.

**Chấm điểm bóng (live, từ 16/12/2026):** `Agent/shadow_scorer.py` chạy trong mỗi chu kỳ Agent, mô hình đóng băng
`Agent/shadow_model.json` (sha 01d098756e78, học trên 3.121 lệnh backtest 2022-01 → 2026-12-04). Hai panel: `vol` và
`pvcb` (giá+biến động+liên thị trường+bot). Ghi `Agent/shadow_scores.csv` (không commit) + tóm tắt vào agent_state.
Không đổi gì trên bot. 10 lệnh live đầu (7–15/12) được chấm sau khi đóng — điểm chỉ dùng dữ liệu trước ngày vào lệnh nên
giống hệt chấm lúc vào. Xét lại sau ~3 tháng: lệnh HIGH có hơn rõ lệnh LOW không.

# MIDAS mini: tài khoản $100, rủi ro cao (16/12/2026, MT5 Exness 2022–12/2026, M1 OHLC, TRONG MẪU)

Muốn chạy $100 phải tắt 2 chốt của tài khoản $5.000: `InpMaxNotionalX` (15× vốn → vàng 0.01 lot ≈ $1.800 bị chặn hết, US30
min 0.05 cũng vậy) và `InpUseCapitalFloor` (HALT vĩnh viễn ở DD 50%). Lot tối thiểu Exness: XAU/BTC 0.01, US30/USTEC 0.05,
DE30 0.07, ETH 0.1 — ở 1% rủi ro hơn nửa số lệnh bị bỏ vì min lot rủi ro quá 1,5× mức muốn.

MT5 từng bot riêng, $100, lãi kép không giới hạn (lợi nhuận $ / DD%):

| Rủi ro | XAU | US30 | DE30 | USTEC | BTC | ETH |
|---|---|---|---|---|---|---|
| 2% | 43 / 20 (52 lệnh, min lot) | 334 / 32 | −9 / 11 (min lot) | 624 / 38 | 724 / 30 | 1.307 / 15 |
| 4% | 490 / 17 | 388 / 59 | 2.024 / 46 | 1.708 / 64 | 8.261 / 58 | 17.421 / 28 |
| 6% | 761 / 26 | 335 / 76 | 2.264 / 64 | 2.883 / 79 | 32.976 / 75 | 94.640 / 39 |
| 8% | 2.091 / 31 | **−78 / 91** | 5.006 / 77 | 1.692 / 88 | 97.426 / 86 | 334.168 / 49 |
| 10% | 4.134 / 36 | **−83 / 94** | 3.127 / 86 | 807 / 93 | 123.366 / 93 | 873.706 / 39 |

Cả 6 bot chung 1 tài khoản (`research/mini100.py`, R từ journal 5 năm, lot tối thiểu thật, trần rủi ro mở 30%,
ngừng lãi kép từ $10k; Monte Carlo 300 lần xáo kết quả lệnh từng bot; "cháy" = số dư ≤ $50):

| Cấu hình | Lịch sử: tới $1k / $10k | MC: $1k trong 12 tháng | MC: $10k trong 24 tháng | MC: cháy ≥1 lần | MC: DD trung vị / p90 |
|---|---|---|---|---|---|
| 6 bot, 3% | 7,5 / 26 tháng | 47% | 58% | 4% | 49% / 65% |
| 6 bot, 4% | 5,0 / 10 tháng | 73% | 85% | 13% | 57% / 75% |
| 6 bot, 5% | 3,3 / 7,6 tháng | 84% | 94% | 18% | 66% / 81% |
| bậc thang 10→7→5→3→2% | 1,8 / 10 tháng | 95% | – | 47% | 66% / 83% |
| XAU+BTC+ETH, 4% | 7,1 / 25 tháng | 41% | 42% | 7% | 50% / 66% |

Đủ 6 bot tốt hơn bộ rút gọn (đa dạng + nhiều lệnh). Trên 6% mỗi bot, chỉ số (DE30/USTEC/US30) bị "volatility drag":
lợi nhuận giảm, US30 cháy. Đây là trần lạc quan: cấu hình được chọn trên chính dữ liệu này, tick thật kém hơn (vàng PF 3,8→2,8).

# AMT / order flow proxy (Fabio Valentino) — không đạt (16/12/2026)

Test đã đăng ký trước trên M1 Exness 2022–06/2025: USTEC mô hình 1: 70 lệnh, −0,118R, PF 0,79 (thua cả placebo);
mô hình 2: 9 lệnh. US30: −0,102R / −0,072R. Hold-out không mở. Chi tiết: research/ORDERFLOW_FABIO.md.

# Backtest tick thật vs M1 OHLC (16/12/2026, MT5 Exness 05/01–13/12/2026, binary live)

| Bot | OHLC | Tick thật | Lệnh khác nhau |
|---|---|---|---|
| AURUM XAU | $2.651, PF 3,80 | $1.811, PF 2,78 | 10/11 13:30 UTC (giây ra tin): OHLC +6,09R, tick −1,24R (khớp rồi quét SL cùng giây) |
| TITAN US30 | $479, PF 1,31 | $459, PF 1,30 | 14/07 12:30 UTC: SL trượt −1,67R |
| BASTION DE30 | $602, PF 1,33 | $589, PF 1,33 | không có |
| VECTOR USTEC | $314, PF 1,20 | $272, PF 1,17 | 11/02 SL trượt −1,44R; 12/08 BE thành −0,30R |
| TEMPEST BTC | $388, PF 1,37 | $390, PF 1,37 | gần như trùng |
| ZEPHYR ETH | $724, PF 1,51 | $714, PF 1,50 | gần như trùng |

Cùng một danh sách lệnh ở mọi mã. OHLC chỉ sai ở giây ra tin (khớp đẹp giả) và trượt SL/BE.
Agent đã chặn quanh giờ tin nên live ít gặp; PF vàng thực tế nên tính khoảng 2,8.

Ghi chú: sweep `InpSLExtraR` trên tick thật 2026: +0,20R/+0,25R lãi hơn ($2.535/$2.497) chỉ nhờ cứu đúng
lệnh tin 10/11 — một lệnh, trái với kết quả 5 năm (bị loại ở trên). Không đổi.

# Hàng đợi song song (16/12/2026)

`tools/opt_queue.py` + EA v4.79: mỗi biến thể là một pass optimization, journal từng pass gửi về bằng frame.
Kiểm chứng: XAU tick 2026, 6 pass `InpSLExtraR` 0→0,25 chạy 66 phút (1 lượt tuần tự 67 phút); pass 0 =
$1.810,27 / 26 lệnh / 23,28R, khớp lượt tuần tự ($1.810,67, chênh $0,40).

# Vàng: SL rộng thêm, giữ nguyên lot (08/12/2026, MT5 Exness 2022–05/12/2026)

Lệnh SELL 08/12 bị quét: giá vượt SL 0,15R ($0,86) rồi rơi tới +2,17R. Thử v4.78 `InpSLExtraR`: đặt SL xa thêm x·R
nhưng lot vẫn tính theo SL gốc (lệnh thua mất 1+x R), TP/ladder vẫn theo R gốc.

| SL thêm | Lợi nhuận | PF | DD | Lệnh thua được cứu |
|---|---|---|---|---|
| 0 (hiện tại) | $5.752 | 2,41 | 12,3% | – |
| +0,10R | $5.096 | 2,19 | 13,8% | 0 |
| +0,15R | $4.846 | 2,09 | 14,6% | 0 |
| +0,25R | $4.439 | 1,95 | 16,3% | 1 |

Gần như không lệnh thua nào được cứu: lệnh thua của vàng là giá đi thật, phần SL thêm chỉ làm mỗi lệnh thua mất nhiều hơn.
Giữ nguyên. Lệnh 08/12 là trường hợp hiếm.

# Điểm SL có hay bị quét không (07/12/2026, Exness)

Lệnh thua −1R, nến Exness 07/2025–12/2026: sau khi dính SL giá quay lại giá vào 15–86% (vàng 86%, US30 60%, USTEC 57%),
lên +1R 1–50%; trong giờ sau SL giá vượt tiếp trung vị 0,34–1,92R (vàng 1,92R → không phải quét râu).
Nới stop (rủi ro/lệnh giữ nguyên nên khối lượng nhỏ đi):

| Bot | Hiện tại | Nới stop |
|---|---|---|
| XAUUSD (MT5, đệm 0,25 ATR) | +63R, DD 7,8R | đệm 0,5 ATR: +49R; 0,75 ATR: +15R, DD 12,5R |
| US30 động lượng (MT5, 3 ATR) | +65R | 3,5 ATR: +48R; 4 ATR: +31R |
| USTEC / DE30 (nến Exness) | +0,19 / +0,14R/lệnh | +15–50%: +0,11–0,19 / +0,08–0,12R |
| BTC / ETH (nến Exness) | +0,18 / +0,41R/lệnh | 1,8–2,2× biên độ giờ: +0,10–0,15 / +0,22–0,29R |

Kết luận: không bot nào có lợi khi nới stop; giữ nguyên.

# Rà soát kiểu "trả lại lợi nhuận" ở các bot khác (07/12/2026, ưu tiên Exness)

Từ nhật ký backtest Exness: lệnh từng lãi ≥ +2R rồi đóng ≤ +0,1R — USTEC 37% (74/199), US30 động lượng 19%, BTC 9%, ETH 7%,
DE30 3%, vàng (đã chốt 33%) 0%. Chốt lời cố định (1–3R) hay chốt 33% ở 1–3R đều làm tổng R giảm ở mọi bot.
Dời stop về hòa vốn sau +1/1,5/2R (nến Exness 07/2025–11/2026): USTEC +0,14 → +0,19R (DD 23 → 20R), DE30 kém đi chút,
BTC/ETH kém đi (ETH +0,41 → +0,30R). EA v4.77 `InpOpBE_R`; MT5 Exness 2022–26:

| | Không BE | BE ở +1R |
|---|---|---|
| USTEC | +121R, PF 1,28, DD 12,6%, lãi $3.762 | +121R, **PF 1,42, DD 11,7%**, lãi $3.829 |
| DE30 | +75R, PF 1,28, DD 6,6% | +72R, PF 1,29, DD 6,7% |

USTEC: cùng lãi, đường vốn mượt hơn → nên bật. DE30, BTC, ETH, US30: giữ nguyên.

# Bot vàng: chốt một phần thay vì chỉ dùng thang stop (07/12/2026)

Lệnh thật đầu tiên (07/12) lên +2,18R rồi đóng +0,01R. Backtest: lệnh từng lãi ≥ +2R đóng ≤ +0,1R ở 39% (Exness 2025–26)
và 15% (Dukascopy 2021–26). Thử `InpUseRunner=true` (chốt một phần ở vùng thanh khoản đầu tiên ≥ 1,5R, phần còn lại hòa vốn
và chạy theo thang stop), lọc biến động 0,75, MT5:

| Bộ test | Hiện tại (không chốt) | Chốt 33% | Chốt 50% |
|---|---|---|---|
| Dukascopy 2021–26: tổng R / DD% / thắng | **+94R** / 7,2% / 39% | +72R / 6,5% / 56% | +55R / 8,1% / 56% |
| Exness 2025–26: tổng R / DD% / thắng | +33,6R / 7,8% / 55% | +33,8R / 5,7% / 71% | +33,7R / 6,5% / 71% |

Chốt một phần làm đường vốn mượt hơn và thắng nhiều hơn, nhưng trên 6 năm mất 24–41% lợi nhuận vì cắt bớt các lệnh chạy
xa (+13 đến +23R). Trên Exness 2025–26 tổng lãi như nhau. Giữ cách hiện tại; chốt 33% là phương án dung hòa nếu ưu tiên mượt.

# Danh mục 6 bot: tương quan và mức rủi ro (02/12/2026)

`portfolio.py`: lãi lỗ theo ngày từ backtest (01/2023–11/2026), Monte Carlo theo khối 20 ngày (giữ tương quan giữa bot).
- Tương quan theo ngày ≈ 0 giữa các nhóm; BTC–ETH 0,51; DE30–USTEC 0,17.
- R/năm theo backtest: XAUUSD +21, US30 động lượng +13, DE30 (có nhồi) +20, USTEC +21, BTC +24, ETH +26.
- Mức đang chạy (1,5 / 0,25 / 0,5 / 0,5 / 0,5 / 0,5%): trung vị 1 năm +81%, DD 95% 24% nếu kết quả thật chỉ kém backtest
  0,05R/lệnh; kém 0,15R → trung vị +39%, DD 95% 35%, 16% khả năng lỗ năm; kém 0,25R → +6%, DD 95% 46%.
- Để DD 95% ≤ 20% (với haircut 0,05R): hạ USTEC và BTC về 0,25%, giữ phần còn lại → trung vị +68%.
- Kết luận: mức hiện tại đã cao so với độ chắc chắn của backtest (nhạy với việc lợi thế thật thấp hơn); không tăng thêm cho tới
  khi có đủ lệnh thật để đo chênh lệch giữa backtest và thực tế.

# Tối ưu bot đang chạy: ý tưởng mới (02/12/2026)

1. **Đồng thuận giữa hai mã.** SHOCK: lệnh BTC/ETH khi cả hai coin cùng giật trong cùng giờ, cùng hướng: BTC +0,25 / ETH +0,37R;
   giật một mình: +0,14 / +0,05R (Exness 2023–26; không có dữ liệu ETH độc lập để kiểm). Mở cửa EU: nhìn qua thì USTEC chỉ lãi
   khi DE30 cũng phá vùng (+0,42 vs −0,01R), nhưng mô phỏng đúng thứ tự thời gian (`confirm.py`, chờ cả hai mã đã phá vùng
   mới vào) chỉ còn +0,22 → +0,29R với ít lệnh hơn 36%, tổng R/DD không đổi → không dùng.
2. **Lọc theo đường vốn** (chỉ giao dịch khi 10/20 lệnh gần nhất dương): tổng R giảm ở 5/6 bot, DD không giảm đều → không dùng.
3. **Nhồi lệnh khi đang thắng** (`pyramid.py`, EA v4.76 `InpOpAddAtR`): khi nến đóng ở +1R, mở lệnh thứ hai cùng % rủi ro,
   stop tại giá vào lệnh gốc, đóng cùng giờ. Python (Dukascopy) cho lệnh nhồi +0,34R (DE30) / +0,67R (USTEC), nhưng MT5 thực
   tế thấp hơn nhiều:

| MT5, 0,5% mỗi lệnh | Lệnh nhồi: n / R / năm | Lãi cuối (từ $5.000) | DD balance |
|---|---|---|---|
| DE30 Exness 2022–26: không / **có nhồi** | — / **201 / +0,18R**, 22 +0,27 · 23 +0,12 · 24 +0,04 · 25 +0,31 · 26 +0,18 | $7.139 / **$8.428** | 6,3% / **6,8%** |
| USTEC Exness 2022–26: không / có nhồi | — / 285 / +0,14R (t 1,2), 2023 −0,11 | $8.762 / $10.155 | 11,7% / 15,5% |
| DE30 Dukascopy 2021–26, có nhồi | 259 / +0,19R, mọi năm dương | $11.388 | 7,9% |
| USTEC Dukascopy 2021–26, có nhồi | 352 / +0,27R | $17.694 | 18,0% |

   DE30: lãi thêm ~60% với DD gần như không đổi → đáng dùng. USTEC: lãi thêm ~37% nhưng DD cũng tăng ~1/3 (tương đương tăng
   rủi ro) → không cần. Với SHOCK, nhồi lệnh không giúp (+0,07 đến +0,20R, DD tăng mạnh).

# Vòng 7: khung M30 / H1 / H4 (02/12/2026)

`tf.py`: 8 engine (Donchian 20/55, hồi về EMA20 theo EMA20/50, RSI14 đảo chiều theo EMA200, theo nến lớn giữ 6/12 nến,
phá nén Bollinger) × 3 khung × 8 mã, Dukascopy 2021–11/2026, có spread và swap. 128/160 cấu hình hòa hoặc lỗ.
Chỉ đạt (DEV t > 1,5 và VAL > 0): **BTC H1 theo nến lớn** (+0,18 / +0,22R) — chính là engine SHOCK đang chạy.
Gần đạt nhưng không đủ: USTEC / DE30 H1 theo nến lớn (+0,09R, t 1,7), vàng H4 Donchian 55 (+0,18R, 197 lệnh, t 1,1),
vàng H4 hồi về EMA (+0,15R, chỉ nhờ 2025), USTEC M30 phá nén (+0,10R, DD 33R).

# Vòng 6: khung ngày / swing (02/12/2026)

`swing.py`, nến ngày từ Dukascopy 2021–11/2026, có spread và swap qua đêm (chỉ số 0,015%/đêm, vàng 0,02%, BTC 0,06%).

- Mua khi giảm sâu trong xu hướng tăng (RSI2 < 5/10, giá trên trung bình 200 ngày, thoát khi đóng trên trung bình 5 ngày):
  thắng 60–87% nhưng chỉ 16–50 lệnh/mã trong 6 năm. Gộp USTEC+DE30+XAU+BTC: 179 lệnh, +0,05R (t 1,6), DEV −0,05 /
  VAL +0,09 → chỉ tốt từ 2024. Không đạt.
- Hồi về theo xu hướng (đáy 3 ngày, trên trung bình 50 > 200 ngày): ≈ 0. Cuối tháng đầu tháng (mua 2 ngày cuối → ngày thứ 3):
  ≈ 0 trên chỉ số, vàng +0,09R chỉ nhờ 2024–25.
- Giữ lệnh mua khi giá trên trung bình N ngày (so với mua-giữ, đơn vị %/năm và DD lớn nhất):

| Mã | Mua-giữ | 50 ngày | 100 ngày | 150 ngày | 200 ngày |
|---|---|---|---|---|---|
| USTEC | +7,3% / 38% | +6,0% / 20% | +9,6% / 18% | +9,9% / 14% | +9,7% / 16% |
| DE30 | +5,8% / 29% | −1,7% / 28% | −2,0% / 27% | +0,7% / 18% | +0,8% / 21% |
| XAUUSD | +9,2% / 38% | +11,6% / 15% | +8,0% / 32% | +10,0% / 21% | +10,3% / 24% |
| XAGUSD | +8,4% / 66% | +0,7% / 61% | +1,0% / 54% | +13,4% / 43% | +12,9% / 45% |
| BTCUSD | −15,8% / 81% | +10,3% / 63% | +17,8% / 33% | +6,4% / 42% | +0,5% / 43% |

  Bộ lọc giữ lệnh theo xu hướng chủ yếu cắt DD (gần như mọi mã, mọi độ dài) chứ không tạo lợi thế ổn định; lãi phụ thuộc
  vào việc thị trường đi lên (USTEC, vàng). Đây là kiểu đầu tư có bảo vệ, không phải engine giao dịch có lợi thế riêng.

# Vòng 5: cặp tiền EURUSD / GBPUSD (02/12/2026)

`engines5.py`, Dukascopy M1 2021–11/2026, spread Exness đo từ tick (EURUSD 0,6 pip, GBPUSD 0,7 pip, cao hơn sau 21h UTC).
Không có engine nào đạt (dương ở cả DEV và VAL trên cả hai cặp):

| Ý tưởng | EURUSD R/lệnh | GBPUSD R/lệnh |
|---|---|---|
| Phá vùng mở cửa London (08:00 / 09:00 giờ Frankfurt), đóng 11:00 hoặc 15:55 NY | −0,03 đến +0,07 | −0,00 đến +0,01 |
| Như trên + lọc xu hướng 20 ngày | +0,11 (2022, 2024 âm) / +0,01 | −0,02 / −0,01 |
| Phá vùng phiên Á (00–07 UTC) theo hướng / đánh ngược về giữa | +0,02 / −0,06 | −0,00 / −0,02 |
| SHOCK theo / ngược (k 2–3, giữ 6h) | −0,07 đến −0,16 | −0,04 đến −0,19 |
| Đánh ngược sau giờ fix London 16:00 | −0,03 | −0,04 |
| Hướng sáng London → chiều New York | −0,04 | −0,01 |
| Đảo chiều phiên Á theo dải Bollinger 2–3 sd | −0,03 đến 0,00 | −0,03 đến +0,01 |
| Theo xu hướng nhiều ngày (kênh 20/55/100 ngày) | −0,22 đến 0,00 | −0,30 đến −0,02 |
| Xu hướng theo giờ trong ngày | không giờ nào thắng chi phí | không giờ nào thắng chi phí |

Trước đó (quét 11/2026) engine quét thanh khoản trên ~30 cặp tiền cũng hòa hoặc lỗ. Kết luận: cặp tiền chính rất hiệu quả
với các quy tắc đơn giản; chưa nên giao dịch FX.

# Nhóm BTC/ETH SHOCK: nghiên cứu sâu (02/12/2026)

Nhật ký Exness 2023–26 (~650 lệnh/mã): lệnh cuối tuần BTC −0,01R / ETH −0,08R (ngày thường +0,15 / +0,22R); lệnh vào
20–24h UTC −0,22 / −0,17R. Dukascopy BTC 2021–26 xác nhận cùng hướng nhưng nhẹ hơn (+0,23 → +0,27R). Thêm vào EA v4.74:
`InpShkWeekend`, `InpShkSkipFrom/To`; v4.75: `InpShkCloseOut` (cú giật đóng yếu).

| Exness 2023–11/2026, MT5 | BTC: lệnh / R / DD | ETH: lệnh / R / DD |
|---|---|---|
| Đang chạy: giữ 12h, không lọc | 652 / +0,12 / 29R | 651 / +0,14 / 30R |
| **Lọc cuối tuần + 20–24h, giữ 12h** | **463 / +0,20 / 17R** | **451 / +0,23 / 10R** |
| Giữ 24h, không lọc | 618 / +0,19 / 43R | 616 / +0,12 / 41R |
| Lọc + giữ 24h | 446 / +0,20 / 22R | 435 / +0,25 / 18R |
| Lọc + bỏ cú giật đóng yếu | 438 / +0,21 / 17R | 422 / +0,23 / 12R |

- Bản lọc, giữ 12h: năm nào cũng dương trên cả hai mã (BTC 23 +0,09 · 24 +0,43 · 25 +0,06 · 26 +0,21;
  ETH 23 +0,15 · 24 +0,26 · 25 +0,15 · 26 +0,36). Lưu ý bộ lọc tìm ra từ chính dữ liệu Exness này.
- Giảm lệnh dính stop (`shock_quality.py`): stop rộng hơn → ít dính SL (52% → 27%) nhưng lãi/lệnh giảm mạnh; chờ xác nhận,
  vào lệnh khi giá hồi → kém hơn; trailing stop → kém hơn (+0,23 → +0,10–0,20R). Engine theo đà: thắng ~40% là bình thường.
- BTC và ETH vào lệnh cùng giờ ~55% số lần. Monte Carlo (trừ 0,05R/lệnh): mỗi bot 0,5% → DD 95% ~10–11%; cả cặp ở 0,5%
  mỗi bot → DD 95% ~16%.

# Nhóm bot mở cửa châu Âu: kiểm Exness 2022–2026 (02/12/2026)

Backtest MT5 Exness 01/2022–11/2026 (M1 OHLC, v4.71), không lọc / lọc xu hướng 20 ngày:

| Mã | Lệnh | R/lệnh | DD | Theo năm (có lọc) |
|---|---|---|---|---|
| US30 không lọc (bot đang chạy) | 1152 | +0,04 (t 0,6) | **87R** | không lọc: 22 +0,15 · 23 −0,21 · 24 −0,12 · 25 +0,29 · 26 +0,10 |
| US30 có lọc | 611 | +0,07 (t 0,7) | 52R | 22 +0,31 · 23 −0,23 · 24 −0,10 · 25 +0,30 · 26 +0,09 |
| DE30 không lọc / **có lọc** | 1069 / **614** | +0,07 / **+0,12 (t 2,4)** | 17R / **13R** | 22 +0,22 · 23 −0,03 · 24 +0,10 · 25 +0,19 · 26 +0,14 |
| USTEC không lọc / **có lọc** | 1147 / **580** | +0,12 / **+0,21 (t 2,1)** | 48R / **25R** | 22 +0,38 · 23 +0,03 · 24 +0,37 · 25 +0,16 · 26 +0,10 |

- DE30 và USTEC có lọc khớp Dukascopy 2021–26 (+0,17 / +0,26R): lợi thế bền trên hai nguồn dữ liệu.
- US30: lãi chỉ ở 2022, 2025–26; 2023–24 lỗ, DD rất sâu → đề xuất tắt.
- Thử thêm (Python, Dukascopy, đã lọc xu hướng): giờ đóng lệnh khác → hai mã ngược chiều nhau, bỏ qua; bỏ ngày vùng mở cửa
  rộng > 0,45× biên độ ngày → DE30 +0,15 → +0,21R, USTEC +0,22 → +0,24R (chưa đưa vào EA).
- Monte Carlo (Exness 2022–26, trừ 0,05R/lệnh): ở 0,5% DE30 DD 95% ~10%, USTEC ~17,5%; ở 0,75% USTEC ~25% → đề xuất
  DE30 và USTEC lên 0,5%.

# Bot động lượng US30 / US500: kiểm 2022–2026 (02/12/2026)

Backtest MT5 Exness 01/2022–11/2026, cấu hình probe đang chạy (v46, K 2, stop 3 ATR, lọc ATR ≥ trung bình dài):

| Bot | Lệnh | R/lệnh | DD | Theo năm |
|---|---|---|---|---|
| US30 | 489 | +0,12 (t 1,3) | 21R | 22 +0,06 · 23 +0,16 · 24 −0,29 · 25 +0,18 · 26 +0,19 |
| US500 | 490 | +0,01 | 46R | 22 −0,30 · 23 −0,28 · 24 +0,09 · 25 +0,16 · 26 +0,09 |

- Trước 2025: US30 ≈ 0 (159 lệnh), US500 −0,15R (194 lệnh); không tách theo biến động hay hướng nào sửa được.
- Khớp với Dukascopy USTEC/DE30 2021–25: lợi thế chỉ xuất hiện từ 2024–25 (hiệu ứng giai đoạn).
- Đề xuất: tắt US500; US30 giữ 0,25% làm bot thử với điều kiện dừng, hoặc tắt.

# Bot XAUEUR / XAUGBP: kiểm 6 năm bằng giá tổng hợp (02/12/2026)

Exness chỉ có lịch sử từ 07/2025 (bằng chứng cũ: 21–28 lệnh, toàn bộ lãi từ một lệnh +14,5R trùng với XAUUSD).
Dựng XAUEUR = XAUUSD ÷ EURUSD, XAUGBP = XAUUSD ÷ GBPUSD từ Dukascopy M1 2021–11/2026 (`tools/duka_synth.py`), lệch giá
Exness thật ~0,02%. Spread: lịch sử nến Exness ghi cố định 2,3 cho hai mã này (sai); tick thật 11/2026 cho ~0,31 / ~0,26
(`cross_spreads.json`), co giãn theo mức giá cho các năm trước. Lưu ý: agent tester giữ bản lịch sử mã tùy chỉnh cũ
(`AppData\Roaming\MetaQuotes\Tester\<id>ases\<server>\history\<SYM>`), phải xóa sau khi nạp lại dữ liệu.

| Bộ test (MT5, cấu hình đang chạy) | Lệnh | R/lệnh | DD | Theo năm |
|---|---|---|---|---|
| XAUEUR 2021–26 | 149 | −0,11 | 43R | 21 +0,35 · 22 −0,36 · 23 −0,44 · 24 −0,35 · 25 +0,07 · 26 +0,09 |
| XAUEUR, lọc biến động 0,75 | 97 | +0,01 | 25R | 2022–25 đều âm |
| XAUGBP 2021–26 | 166 | −0,06 | 47R | 21 −0,36 · 22 +0,64 · 23 −0,23 · 24 −0,25 · 25 −0,35 · 26 +0,03 |
| XAUGBP, lọc biến động 0,6 / 0,75 | 142 / 119 | −0,12 / −0,26 | 43R / 42R | |
| (so sánh) XAUUSD 2021–26 | 100 | +0,83 | 15R | mọi năm dương |

Kết luận: engine quét thanh khoản không có lợi thế trên vàng tính bằng EUR/GBP; lợi thế chỉ có trên XAUUSD.
Đề xuất tắt hai bot (hoặc giữ 0,25% để quan sát).

# Bot US30 quét thanh khoản: nghiên cứu sâu (02/12/2026)

Bot 580020 (v45, cấu hình của vàng, 0,5%). Bằng chứng ban đầu chỉ là 24 lệnh Exness 2025–26 (+0,72R, t 1,5).
Backtest MT5 dài hơn (M1 OHLC, cấu hình như bot đang chạy):

| Bộ test | Lệnh | R/lệnh | Theo năm |
|---|---|---|---|
| US30 Exness 2022–11/2026 | 38 | +0,42 (t 1,4) | 22 −0,27 · 23 −0,13 · 24 −0,67 · 25 +0,87 · 26 +0,88 |
| US500 Exness 2022–11/2026 | 40 | −0,03 | 22 −0,40 · 23 −0,79 · 24 +0,09 · 25 +0,69 · 26 −0,14 |
| USTEC Dukascopy 2021–11/2026 | 74 | **−0,36 (t −2,6)** | lỗ 5/6 năm |

- Lợi thế trên US30 chỉ xuất hiện 2025–26; trước đó lỗ, và trên hai chỉ số Mỹ khác engine này lỗ hoặc hòa.
- Lọc biến động thấp (0,75) gần như không đổi gì trên chỉ số.
- Kết luận: không có bằng chứng bền cho engine quét thanh khoản trên chỉ số Mỹ → không tăng rủi ro; đề xuất tắt
  hoặc hạ về mức thử 0,25%.

# Bot vàng XAUUSD: nghiên cứu sâu (02/12/2026)

Engine quét thanh khoản v45 (cấu hình `final`). Lợi nhuận đến từ ít lệnh rất lớn (8–23R); 33–52% lệnh thắng; Dukascopy
2021–26: 100 lệnh, +0,83R/lệnh, chuỗi thua dài nhất 15. Nhật ký cho thấy lệnh lúc biến động thấp (ATR < 0,75× trung bình
ngày trước) lỗ ở cả 2021–24 (−0,67R) và 2025–26 (−0,28R) → thêm `InpMinVolRatio` vào EA v4.73 (chặn đặt lệnh mới).

| XAUUSD | Lệnh | R/lệnh | Tổng R | DD |
|---|---|---|---|---|
| Dukascopy 2021–26: tắt / 0,6 / **0,75** / 0,9 | 100 / 89 / 64 / 42 | +0,83 / +0,99 / **+1,47** / +1,36 | 83 / 88 / **94** / 57 | 15 / 13 / **7** / 7 |
| Exness 2025–26: tắt / 0,6 / **0,75** / 0,9 | 66 / 61 / 44 / 24 | +0,51 / +0,64 / **+0,76** / +0,63 | 34 / 39 / **34** / 15 | 7 / 6 / **6,5** / 6,7 |

- Vùng 0,6–0,75 tốt hơn bản gốc ở cả hai nguồn và mọi năm (0,75 trên Dukascopy); 0,9 lọc quá tay.
- XAUEUR / XAUGBP (chỉ 2026, ~20 lệnh): bộ lọc không giúp (XAUGBP 0,75: +0,63 → −0,26R) → giữ nguyên.
- Lọc xu hướng khung lớn (`InpLong/ShortHTFStrict`): R/lệnh cao hơn nhưng số lệnh và tổng R giảm, lỗ 2021–22 → không dùng.
- 3 bot vàng: ~15% lệnh trùng thời gian, cùng hướng, kết quả gần như giống hệt.
- Monte Carlo (`risk_mc.py`, 1 năm, trừ 0,3–0,5R/lệnh): XAUUSD có lọc ở 1,5% → DD 95% ~15–17%, P(DD>20%) ~1%;
  ở 2% → DD 95% ~20–22%. Bản gốc ở 2% → DD 95% 25–32%.

# Vòng 4: dầu theo khung ngày (02/12/2026)

`engines4.py`, ngày giao dịch dầu 18:00 → 17:00 giờ New York, Dukascopy USOIL 2021–11/2026. Không có ý tưởng nào đạt:

| Ý tưởng | R/lệnh (DEV / VAL) |
|---|---|
| Phá ngày biên độ hẹp NR4 / NR7 | +0,04 / +0,01 · +0,10 / +0,04 (2023, 2025 âm) |
| Đảo chiều sau 2–5 ngày cực trị, giữ 1–3 ngày (có/không lọc xu hướng 100 ngày) | −0,04 đến +0,05, không ổn định |
| Đánh ngược khoảng trống cuối tuần | > 0,15 biên độ ngày: −0,03 / +0,36; > 0,3: chỉ 41 lệnh |
| Phá đỉnh/đáy hôm trước thất bại (phiên Mỹ / phiên Âu) | +0,02 / −0,06 · +0,06 / −0,03 |
| Hồi về giá đóng cửa hôm trước theo xu hướng 10/20/50 ngày | ≈ 0 |
| Engine quét thanh khoản (EA, MT5 cũ) | −0,09 (Exness) / −0,14R (Dukascopy) |

Kết luận sau 4 vòng (khoảng 25 ý tưởng): các quy tắc đơn giản không có lợi thế trên dầu sau chi phí.

**Thay thế: SHOCK giữ 12h trên ETHUSD** (MT5, Exness 2023–11/2026, 0,5% rủi ro): 651 lệnh, +0,14R/lệnh, PF 1,30, DD 15%;
theo năm 2023 0,00 · 2024 +0,12 · 2025 +0,28 · 2026 +0,24. Tương quan cao với bot BTC.

# Vòng 3: engine riêng cho BTC và dầu (02/12/2026)

`engines3.py`, `robust_shock.py`; Dukascopy 2021–11/2026, chọn trên DEV (< 2024).

## BTC
| Ý tưởng | Kết quả |
|---|---|
| Xu hướng theo giờ trong ngày (giữ 1 giờ) | Không giờ nào thắng được chi phí (−0,04 đến −0,07R) |
| Đánh ngược khoảng trống cuối tuần của CME | Lỗ ở mọi ngưỡng (−0,17 đến −0,27R) |
| Phá vùng giá phiên Á (00–08 UTC) | Hòa |
| Đánh ngược giờ biến động mạnh | Lỗ rõ (−0,22R) |
| **SHOCK: theo giờ biến động mạnh** (giờ vừa đóng chạy > 2× biên độ giờ TB 24h; stop 1,5× biên độ giờ; giữ N giờ) | **Giữ 6h: +0,14R, DEV +0,16 / VAL +0,12, mọi năm dương, 12 lệnh/tháng. Giữ 12h: +0,23R** |

- SHOCK ổn với k 2–3, giữ 3–24 giờ, cả mua lẫn bán. Không ổn khi stop rộng (2–3×) hoặc spread gấp đôi (+0,04R).
- Cùng quy tắc trên mã khác: ETH (Exness 17 tháng) +0,17R; USTEC +0,06R; dầu 0; vàng, bạc âm. Hiệu ứng riêng của crypto.
- Backtest MT5 trên Exness BTCUSD 2023–11/2026 (M1 OHLC, có swap và spread thật, 0,5% rủi ro):

| Giữ | Lệnh | R/lệnh | PF | DD% | Theo năm |
|---|---|---|---|---|---|
| 6 giờ | 683 | +0,07 | 1,23 | 9,4 | 23 +0,01 · 24 +0,14 · 25 +0,04 · 26 +0,11 |
| 12 giờ | 652 | +0,12 | 1,26 | 12,5 | 23 +0,04 · 24 +0,26 · 25 +0,13 · 26 +0,03 |

  Thấp hơn Python khoảng 0,05–0,1R (swap, spread thật). Lợi thế mỏng. Backtest MT5 trên BTCUSD.D (Dukascopy) cho kết quả
  vô lý (R/lệnh +1 đến +5) do thông số mã tùy chỉnh, đã bỏ.

## Dầu (USOIL)
Không có ý tưởng nào dương ở cả DEV và VAL: xu hướng theo giờ, theo/ngược giờ biến động mạnh, báo cáo EIA thứ Tư
(theo: DEV +0,10 / VAL −0,11; ngược: DEV 0 / VAL +0,4), báo cáo API thứ Ba, đánh vào giờ chốt giá 14:30, phá vùng phiên Á,
thứ trong tuần (mua thứ Sáu DEV +0,14 / VAL +0,01).

# Vòng 2: cải tiến engine mở cửa châu Âu và thử mã mới (02/12/2026)

Engine OPEN (v4.7, `InpEntryEngine = 4`): vùng giá 09:00–10:00 giờ Frankfurt; nến M5 đầu tiên đóng ngoài vùng trong 3 giờ
sau đó → vào lệnh theo hướng phá, stop ở cạnh còn lại của vùng, không chốt lời, đóng lúc 15:55 giờ New York.
Chọn cấu hình trên DEV (2021–2023), xem VAL (2024–11/2026) sau. Đơn vị R.

## Cải tiến (Dukascopy DE30 / USTEC 2021–11/2026, `orb2.py`)
| Biến thể | DE30 R/lệnh (DEV / VAL) | DD | USTEC R/lệnh (DEV / VAL) | DD |
|---|---|---|---|---|
| Gốc | +0,11 (+0,08 / +0,14) | 17R | +0,12 (+0,08 / +0,17) | 41R |
| **Chỉ đánh theo xu hướng 20 ngày** | **+0,15 (+0,12 / +0,17)** | **11R** | **+0,22 (+0,22 / +0,22)** | **22R** |
| Ngược xu hướng 20 ngày | +0,06 | 15R | +0,02 | 42R |
| Stop ở giữa vùng | +0,17 | 35R | +0,18 | 53R |
| Dời stop về hòa vốn / trailing | ≈ gốc | | ≈ gốc | |
| Lệnh thứ hai (đảo chiều) | −0,07 | | −0,10 | |

- Bộ lọc xu hướng ổn với mọi độ dài trung bình đã thử (10/20/50/100 ngày) → đưa vào EA v4.71 (`InpOpTrendDays = 20`,
  mặc định bật; đặt 0 để tắt). Số lệnh giảm khoảng 45%.
- Backtest MT5 (0,5% rủi ro, M1 OHLC), không lọc → có lọc:

| Bộ test | Lệnh | R/lệnh | PF | DD% | Theo năm (có lọc) |
|---|---|---|---|---|---|
| DE30 Dukascopy 2021–11/2026 | 1280 → 737 | +0,14 → **+0,18** | 1,31 → 1,41 | 7,2 → 5,2 | 21 +0,06 · 22 +0,23 · 23 +0,04 · 24 +0,13 · 25 +0,37 · 26 +0,20 |
| USTEC Dukascopy 2021–11/2026 | 1373 → 714 | +0,15 → **+0,26** | 1,18 → 1,32 | 19,0 → 15,8 | 21 +0,22 · 22 +0,37 · 23 +0,18 · 24 +0,57 · 25 +0,01 · 26 +0,19 |
| DE30 Exness 2025–11/2026 | 420 → 241 | +0,10 → +0,16 | 1,21 → 1,38 | 7,5 → 5,4 | |
| USTEC Exness | 455 → 233 | +0,12 → +0,13 | 1,15 → 1,16 | 19,7 → 12,5 | |
| US30 Exness | 454 → 243 | +0,20 → +0,20 | 1,23 → 1,23 | 13,6 → 12,9 | |
| US500 Exness | 451 → 249 | +0,07 → +0,05 | 1,08 → 1,05 | 15,8 → 14,0 | |

  Lưu ý: terminal giữ danh sách input của bản EA đã nạp lúc khởi động, nên input mới không truyền được vào tester cho tới khi
  khởi động lại terminal; vì vậy mặc định được đặt là 20.
- Trên Exness 07/2025–11/2026 bộ lọc không giúp US30/US500 (US30 +0,18 → +0,12; US500 +0,09 → 0,00). Chỉ có 17 tháng dữ liệu.
- Vùng hẹp (so với biên độ ngày) cho R/lệnh cao hơn nhưng 2023 lỗ trên DE30; thứ trong tuần là nhiễu. Không dùng.

## Mã mới (Dukascopy 2021–11/2026)
- Phá vùng mở cửa (giờ châu Âu 8:00/9:00, giờ New York 8:20/9:00/9:30) trên **XAUUSD, XAGUSD, USOIL, BTCUSD**: hòa hoặc lỗ
  ở mọi phiên; XAGUSD lỗ rõ. Bộ lọc xu hướng chỉ kéo về gần hòa.
- Dữ liệu Exness 17 tháng cho thấy ETH, USOIL (giờ châu Âu), EURUSD có lãi, nhưng trái với dữ liệu 6 năm của BTC/USOIL → không tin.
- Engine trong ngày khác (`engines2.py`: động lượng trong ngày, fade dải Bollinger, RSI2, phá biến động): không có cấu hình
  dương ở cả DEV và VAL cho kim loại/dầu/BTC.
- Theo xu hướng nhiều ngày (`trend.py`, kênh N ngày, có tính swap): chỉ vàng phía mua có lãi, chủ yếu nhờ đợt tăng 2024–2025;
  BTC, dầu, bạc, chỉ số hòa hoặc lỗ. Ít lệnh (2–4/tháng). Không dùng.

# Nghiên cứu engine động lượng (27/11/2026)

## Engine (EA v4.6, `InpEntryEngine = 3`)
Nến M5 đóng có thân > 2×ATR, ATR ≥ trung bình dài, giờ 07–20 UTC → vào theo hướng nến, stop 3×ATR, không chốt lời,
đóng trước khi hết ngày. Mỗi chiều tối đa 1 tín hiệu/ngày.

## Kết quả EA (0,5% rủi ro mỗi lệnh; R = khoảng cách stop)
| Bộ dữ liệu (US30, US500, USTEC, DE30) | Lệnh | R/lệnh | PF | DD gộp |
|---|---|---|---|---|
| Exness M1, 07/2025–11/2026 (đã dùng để chọn) | 1001 | +0,17 | 1,28 | 50R |
| Exness M1, 01–07/2025 (chưa dùng) | 241 | +0,22 | 1,33 | 20R |
| Exness tick thật, 03–11/2026 (trùng giai đoạn chọn) | 584 | +0,10 | 1,15 | 54R |
| Dukascopy USTEC + DE30, 2021 – 06/2025 | 1664 | −0,02 | 0,97 | 140R |

Dukascopy theo năm (USTEC / DE30, R mỗi lệnh): 2021 −0,20 / −0,07; 2022 −0,04 / +0,05; 2023 −0,23 / −0,16;
2024 +0,10 / +0,15; nửa đầu 2025 +0,23 / +0,19.

## Kết luận
- **Không đạt.** Lợi thế chỉ xuất hiện từ 2024; 2021–2023 hòa hoặc lỗ. Đây là hiệu ứng theo giai đoạn thị trường.
- Dữ liệu Dukascopy cho chỉ số có spread thấp hơn Exness, nên kết quả thật 2021–2023 khó khá hơn. Số lệnh USTEC.D
  năm 2025 ít hơn Exness nhiều (29 so với 73): dữ liệu hai nguồn không tương đương.
- US30 và US500 dương ở cả ba bộ Exness, nhưng đó là chọn sau khi xem kết quả, hai mã tương quan cao và không có
  dữ liệu dài để kiểm.

## Lỗi đã sửa
Trung bình ATR dài khởi tạo từ ô chưa tính (EMPTY_VALUE) khi lịch sử bắt đầu đúng ngày test → mọi tín hiệu bị loại.

## Tệp
`profile_assets.py` (đặc điểm tài sản), `analyze_trades.py` (lệnh của engine quét thanh khoản), `engines.py` /
`rank.py` (sàng lọc engine), `robust_mom.py` (độ nhạy tham số). Dữ liệu nến xuất bằng `tools/MIDAS_ExportBars.mq5`.
