# NEO LiquidityLab

**Nguồn vận hành từ 30/11/2026.** SSI FastConnect thu dữ liệu mới. Lịch Windows dự phòng riêng cho phiên sáng kiểm tra mỗi 2 phút từ 08:52 và phiên chiều mỗi 5 phút từ 12:47, giờ Việt Nam. Ngày 24/11/2026 là ngày nghỉ giao dịch được loại khỏi lịch. Kho DNSE đã lưu vẫn giữ tên nhà cung cấp trong metadata và được đọc dưới các thư mục lưu trữ mới. Các mốc cũ bên dưới ghi lại lịch sử triển khai.

**Nghiệm thu dữ liệu theo ngày.** Lịch Windows sau phiên ghi kết quả tại `report/automation/daily-delivery/<ngày>.json`. Báo cáo đối chiếu dữ liệu gốc, Parquet, checkpoint và dữ liệu thực sự đọc được trên dashboard. Trạng thái chuyển dữ liệu và độ đầy đủ của phiên được ghi riêng. Để kiểm tra lại một ngày, chạy `.\.venv\Scripts\python.exe -m scripts.audit_daily_delivery --date 2026-11-25`. [Cách đọc báo cáo](docs/independent_collection_schedule.md#nghiệm-thu-dữ-liệu-theo-ngày).

**Khởi động SSI và theo dõi gap — 25/11/2026:** cron chuẩn bị runner lúc 08:19/12:12; Windows guard dự phòng chạy từ 08:15, mỗi 5 phút. Giờ bắt đầu thu giữ 08:50/12:45. Guard phân biệt xếp hàng với kết nối thật, xử lý run chưa chạy của phiên cũ, giới hạn thử lại và giữ ngày dự kiến của dispatch. Worker có heartbeat, first connection và thống kê gap theo nguyên nhân/thời lượng; gap làm mới token vẫn mang nhãn partial. Windows cần máy bật, có mạng và đăng nhập; chưa bảo đảm cron cloud đúng giờ khi máy tắt. Xem [lịch dự phòng và cách nghiệm thu](docs/independent_collection_schedule.md).

Bộ thu SSI trên máy kiểm tra từ **08:52/12:47** khi thiếu bằng chứng cloud đang thu; lưu Parquet riêng, checkpoint mã hóa mỗi 15 phút và thử lại upload bị lỡ. Giữ máy không Sleep. Local không ghi đè relay GitHub; dữ liệu dự phòng lên web qua chu kỳ khôi phục checkpoint, có độ trễ. Kiểm tra lịch bằng `.\.venv\Scripts\python.exe -m scripts.install_ssi_local_task --verify-only`; dừng riêng local bằng `data/control/STOP_SSI_LOCAL`.

**Sửa RAM truy vấn snapshot — 25/11/2026:** bảng theo dõi dùng hai bước: tìm vị trí snapshot theo thời gian/id rồi đọc payload bằng Parquet batch, thay vì tải cả lịch sử để chọn một dòng. Giữ nguyên quy tắc cutoff, tie-break, đơn vị, null và số 0. Danh mục và trạng thái hosting dùng chung giới hạn tác vụ nặng với recovery. Trên cùng kho web 28.834 bộ dữ liệu, đỉnh RAM trong phép thử cục bộ giảm từ khoảng 710 MB xuống 210 MB. Workflow `Monitor real-history memory check` kiểm tra image Linux với giới hạn cứng 512 MiB và gói lịch sử mã hóa đã có; không thay lịch thu hoặc nâng gói Render.

**Nghiên cứu vượt đỉnh — 23/11/2026:** trong **Phân tích mã**, mở **Nghiên cứu vượt đỉnh phiên trước** để xem lần giá khớp vượt mức tham chiếu, giá quan sát sau 5/15 phút và sổ lệnh có trước lần vượt. Có lựa chọn nhập đỉnh đã kiểm tra, dùng cutoff replay và xuất JSON. Cần giao dịch khớp riêng; đỉnh từ giao dịch đã lưu chỉ là mức thăm dò. [Hướng dẫn](docs/breakout_research.md).

**Xử lý máy chủ bận/phục hồi — 20/11/2026:** dashboard nhận biết riêng `DATA_RESTORING_RETRY`, `SERVER_BUSY_RETRY` và lỗi kết nối; hiển thị trạng thái chờ, tự thử lại có giới hạn và gộp các yêu cầu GET trùng. Không tự gửi lại yêu cầu lưu ghi chú. Backend chia sẻ giới hạn xử lý giữa phục hồi checkpoint và truy vấn nặng, giải phóng payload checkpoint sau khi cài, và xuất hồ sơ từ metadata thay vì tải cả replay vào RAM. [Cách dùng dashboard](docs/unified_dashboard.md).

Bổ sung giảm RAM: phản hồi danh mục 25.796 bộ dữ liệu giảm từ khoảng 29,1 MB xuống 8,1 MB và được truyền từng mục; metadata chi tiết vẫn nằm trong API bộ dữ liệu. Checkpoint giải mã qua tệp tạm, Parquet đọc theo batch không prefetch nhiều, bộ đệm quote trên web giữ 2.000 quan sát/mã và phát lại phần cũ từ Parquet. Không xóa, lấy mẫu hoặc thay đổi giá trị dữ liệu gốc.

**Một dashboard chung — 20/11/2026:** dùng [dashboard](https://neo-liquiditylab-monitor.onrender.com/dashboard), chọn **Lịch sử** hoặc **Theo dõi gần nhất** trên cùng giao diện heatmap, bubbles, sổ lệnh và replay. Không còn điều hướng riêng theo DNSE/SSI; tên nguồn chỉ nằm trong thông tin chất lượng. Mã được giữ khi đổi chế độ; nếu chưa có bản thu thì báo rõ. Link `/realtime` cũ chuyển về dashboard chung. [Cách sử dụng và giới hạn](docs/unified_dashboard.md).

**Xem công khai — 20/11/2026:** [dashboard chung](https://neo-liquiditylab-monitor.onrender.com/dashboard) không yêu cầu đăng nhập khi bật `MONITOR_PUBLIC_READ=true` trên Render. Ghi chú riêng không xuất hiện với người xem; quyền lưu ghi chú và thay cấu hình vẫn dành cho chủ dự án qua `/admin`. Không cần tài khoản ChatGPT. Xem [quyền truy cập hiện tại](docs/online_monitor.md).

**Khôi phục lịch — 18/11/2026:** đến 13:29, GitHub chưa tạo run cron hôm nay. Đã dispatch SSI lúc 13:31 (web nhận quote/trade thật) và DNSE lúc 13:35 sau khi làm mới catalog mã hóa 1.517 mã. Đã cài Windows guard kiểm tra GitHub mỗi 5 phút trong giờ thu, chống trùng/giới hạn retry và tự làm mới danh mục DNSE theo ngày. Lịch REST cuối ngày giữ mốc 15:15, thêm kiểm tra mỗi 30 phút để tránh bỏ lỡ khi tác vụ cũ còn chạy. **Máy phải bật và đăng nhập để các lịch Windows hoạt động**; chưa bảo đảm cron GitHub phát đúng giờ hoặc phục hồi realtime phần phiên đã lỡ. Xem [lịch dự phòng và cách kiểm tra](docs/independent_collection_schedule.md).

**Phân tích tương đối toàn thị trường — 17/11/2026:** đang triển khai D1 spread theo bps và D2 lượng chờ giảm theo tỷ lệ tại cùng giá cho dữ liệu đủ đầu vào. Giữ nguyên nhãn đơn vị chưa xác minh; D3 và tính toán tuyệt đối vẫn khóa. Không thay dữ liệu gốc hoặc cấp chứng nhận đơn vị mới. Xem [cách dùng và giới hạn](docs/relative_market_analysis.md).

**Đối chiếu đơn vị theo nhóm mã — 17/11/2026:** đã có lệnh thu mẫu bảng giá cho nhóm mã tùy chọn và audit độc lập theo mã/sàn/ngày trực tiếp từ Parquet. Chạy thử 1.517 mã ngày 16/11 cho thấy 1.514 mã chưa có mẫu đối chiếu trong bộ bằng chứng hiện tại. Không tự nâng nhãn hoặc mở detector khi thiếu mẫu; ACB/FPT/HPG giữ phạm vi xác minh hiện có. Xem [quy trình mở rộng xác minh](docs/market_unit_verification.md). Bộ kiểm thử liên quan đạt 24/24 tại máy; chưa triển khai thay đổi này lên web.

**Nghiệm thu online 17/11/2026:** [Dashboard Render](https://neo-liquiditylab-monitor.onrender.com/dashboard) đã phục hồi toàn thị trường tới **16/11**, 14 ngày/12.863.385 quan sát; đã kiểm tra trực tiếp HOSE/HNX/UPCOM, replay VIX 78.400 khung, cutoff và mã thiếu dữ liệu, quyền đăng nhập và lịch sử SSI. **517/517 kiểm thử đạt.** Đã sửa đường khởi động catalog lớn gây request bị treo; chạy lại lịch trả `already_current=true`, không upload/deploy lặp. Tìm mã/lọc sàn → chọn mã → **Mở mã**; tải lại trang nếu còn giao diện cũ. Detector và SSI realtime vẫn theo ba mã đã nghiệm thu. Bằng chứng: `report/market_monitor_hosted_2026-11-16.json`.

**Mở rộng theo yêu cầu 16/11 — toàn thị trường lịch sử:** thêm tìm mã, lọc HOSE/HNX/UPCOM và phân trang cho toàn danh mục DNSE đã thu. Kho 14 ngày có **12.863.385 quan sát**, **1.523 mã xuất hiện trong danh mục qua các ngày**; riêng 16/11 có **1.517 mã**, 1.300 có quan sát và 217 không được nguồn trả dữ liệu. Giữ toàn bộ quan sát, không lấy mẫu. Gói hiển thị mã hóa được chia theo ngày, Render chỉ tải ngày cần xem và giữ hai ngày cache. **Detector và SSI realtime vẫn theo phạm vi ACB/FPT/HPG**; mã bổ sung chỉ quan sát, giữ nhãn chưa xác minh và không tự tạo trades/bubbles. Xem [cách dùng và vận hành toàn thị trường](docs/market_monitor.md). Chính sách `market_enabled` nối phần này vào lịch cuối ngày; các thông tin “chỉ ba mã” bên dưới mô tả giai đoạn trước mở rộng.

**Cập nhật kiểm tra web — 16/11/2026:** Dashboard Render đã lên **870.907 quan sát, 14 ngày đến 16/11, 42 replay chính của ACB/FPT/HPG**. Đơn vị quote của ba mã đã xác minh. Đã nối lịch Windows với toàn bộ luồng tải REST → chuẩn hóa → audit → replay ba mã → mã hóa → GitHub Releases → khôi phục Render. Người sở hữu đã duyệt cập nhật định kỳ đúng ba mã; không công khai plaintext hoặc API key. Đã kiểm tra trình duyệt thật trên desktop/điện thoại và thử chạy lại không tải/upload lặp. Xem [vận hành tự động hiện tại](docs/daily_monitor_automation.md) và [báo cáo kiểm tra](report/web_completion_audit_2026-11-16.md).

**Điều kiện vận hành:** task Windows chạy **15:15 thứ Hai–thứ Sáu**, tải bù khi đăng nhập trong cửa sổ bảy ngày. Máy phải bật, đăng nhập và có mạng. GitHub SSI vẫn bật lịch nhưng đã phát sự kiện sáng 16/11 lúc 15:32; chưa bảo đảm thu realtime cả phiên hoặc xác nhận cờ `LO`. Lịch sử sổ lệnh mới không tự tạo giao dịch khớp: ngày 12, 13 và 16/11 chưa có gói trades DNSE để vẽ bubbles. SQLite dẫn xuất cũ **19,85 GB đã xóa ngày 16/11 theo chấp thuận**, sau khi đối chiếu toàn bộ với Parquet và kiểm tra bản sao khôi phục; raw, Parquet và backup giữ nguyên. Các đoạn có ngày cũ bên dưới là lịch sử triển khai, không thay thế trạng thái hiện tại này.

**Dashboard online — 15/11/2026:** Trang giới thiệu công khai: **https://neo-liquiditylab-monitor.onrender.com/**, không cần đăng nhập. Mở **https://neo-liquiditylab-monitor.onrender.com/dashboard** để xem heatmap, volume bubbles, replay, sự kiện và cấu hình phân tích; trang SSI ở **https://neo-liquiditylab-monitor.onrender.com/realtime**. Tên đăng nhập `liquiditylab`, mật khẩu nằm trong `.env` trên máy ở `MONITOR_WEB_PASSWORD`; không cần đăng nhập ChatGPT. Đã phục hồi 34 replay gốc của 11 ngày ACB/FPT/HPG và các checkpoint SSI gần nhất. Bộ thu SSI trên GitHub đã nối relay HTTPS vào web; khung thu sáng 08:50–11:35, chiều 12:45–15:10 giờ Việt Nam các ngày thứ Hai–thứ Sáu. Đây là khung vận hành bộ thu, không phải xác nhận phiên liên tục của sàn. Phép thử GitHub → Render đã đạt bằng bản ghi thật ngày 13/11, chưa nghiệm thu một phiên live trọn vẹn. [Cách truy cập, vận hành và giới hạn Free](docs/online_monitor.md).

**SSI realtime — 13/11:** Đã có trang `/realtime` để thu ACB/FPT/HPG, xem heatmap theo mức giá thực nhận, bubbles từ giao dịch khớp riêng, tạm dừng/tua lại và lưu Parquet theo batch. SSI hiện gửi 10 ô mỗi phía nhưng chỉ 3 mức có giá hợp lệ; ô 0 đệm không phải depth thật. Phiên thử 120 giây nhận 680 quote và 472 trades. Đơn vị ACB đã đối chiếu độc lập; detector giữ khóa khi chưa xác nhận được phiên LO hoặc phạm vi đơn vị. Xem [hướng dẫn realtime](docs/ssi_realtime_runbook.md). Bản local vẫn dùng được song song với triển khai online ở trên.

**Kho Parquet — 12/11:** Dashboard lịch sử, heatmap/replay và volume bubbles đã có bộ đọc Parquet. Kho gồm 12 ngày, 11.354.800 snapshot và 338.942 giao dịch khớp; ID, lineage, đơn vị và ghi chú được giữ nguyên. Luồng cập nhật mới chuẩn hóa từng ngày bằng SQLite tạm rồi giữ Parquet, tránh dựng lại database toàn lịch sử. Tiến độ dọn bản cũ: `report/dashboard_parquet_cleanup.json`; chỉ xóa khi bản thay thế và sao lưu đã xác minh, các tiến trình liên quan đã nhả khóa. Chưa upload cloud. [Quy trình và lệnh](docs/parquet_dashboard_storage.md).

**Hướng mới — 12/11/2026:** Theo dõi sổ lệnh → phát hiện sự kiện thanh khoản → replay và giải thích, tham khảo Bookmap và quy trình rà soát của TT Trade Surveillance. Làm một mình, hạn nộp **01/12/2026**: ACB đầu tiên, tối đa ba mã HOSE, heatmap 2D, spread event và depth event khi dữ liệu đủ điều kiện. A1 thành chức năng phụ; B5/3D không thuộc MVP mới. Xem [phạm vi](docs/product_scope.md), [khả năng SSI](docs/ssi_source_capabilities.md), [đặc tả detector](docs/detector_specs.md) và [kế hoạch tới hạn nộp](docs/event_monitoring_delivery.md). Đây là hướng đã chốt; bản MVP online được mô tả ở đầu README. Các phần A1/B5/DNSE bên dưới mô tả bản đang vận hành và lịch sử triển khai.

**SSI đã nhận quote thật:** probe 11–12/11 đạt với topic riêng ACB/FPT/HPG; ngày 12/11 nhận 100 cập nhật, 10 mức mỗi bên. Chưa xác minh độc lập đơn vị, semantics snapshot/delta, clock skew và vận hành cả phiên; chưa chuyển lịch hoặc dashboard khỏi DNSE. Xem [quy trình chuyển SSI](docs/ssi_migration.md).

**Bản offline v2 — hoàn thiện trước realtime:** ba màn hình Theo dõi → Phân tích mã → Rà soát & ghi chú; heatmap/replay, D1 spread, D2 depth cùng giá, D3 imbalance, bằng chứng, lọc, nhận xét giữ lịch sử, phiên bản ngưỡng và CSV/JSON. Đã chuẩn bị 33 bộ (11 ngày × ACB/FPT/HPG), 694.905 quan sát. ACB có 211 episode theo ngưỡng thử nghiệm; FPT/HPG chỉ xem, detector bị chặn vì chưa xác minh độc lập đơn vị. Mở bằng `.\.venv\Scripts\python.exe -m scripts.serve_orderbook_monitor`, vào **http://127.0.0.1:8877/**; nếu server cũ đang chạy, Ctrl+C rồi chạy lại. [Hướng dẫn chi tiết](docs/event_monitor_runbook.md). Hồi quy 397 kiểm thử đạt; chưa nghiệm thu hình thức browser thật do công cụ bị chặn. Bản offline vẫn chạy local; bản online và relay SSI hiện được mô tả ở đầu README. Pages cũ giữ nguyên.

Các mô tả Vnstock, DNSE và các bản dashboard đời đầu sau đây ghi lại lịch sử triển khai.

Hệ thống mô phỏng chi phí thực hiện lệnh và stress thanh khoản danh mục cổ phiếu Việt Nam, phục vụ đồ án UEL 2026–2027. Nhà đầu tư có thể xem quy mô lệnh so với ba mức chào mua/bán và số tiền ước tính **chỉ trên phần được bao phủ**. Dành cho người có vị thế tương đối lớn so với độ sâu quan sát.

MVP gồm A1, B5, danh mục nhập tay, SQLite, collector và Replay. **DNSE OpenAPI là nguồn chính theo quyết định ngày 03/11/2026; không tiếp tục tích hợp NEO VPBankS.** Vnstock là nguồn cũ, Demo là synthetic. Không có chức năng đặt/sửa/hủy lệnh thật.

**Luồng WS mới (04/11):** sau mỗi checkpoint GitHub, dữ liệu được chuẩn hóa, audit và lưu checkpoint mã hóa riêng `dnse-ws-normalized`. Giữ số nguồn, timestamp nanosecond, tất cả mức giá, receipts/gaps và quarantine. **ACB/G1/HOSE đã đối chiếu WS–REST 88/88 thông điệp tại 83 thời điểm nguồn: giá ×1.000, khối lượng ×10.** Với ACB, thông điệp đủ ba mức mỗi bên có thêm `canonical_snapshot` VND/CP dùng cho A1/B5; không ghép mức thiếu. Các mã khác vẫn chưa xác minh độc lập; chưa khẳng định semantics toàn bộ 10 mức. Xem [quy trình, bằng chứng và lệnh khôi phục/xuất tệp riêng](docs/dnse_ws_normalization.md).

[Quyết định nguồn](docs/data_source_decision.md) ghi nhận người thực hiện đã xác nhận việc dùng DNSE được thống nhất ngày 03/11/2026. Dashboard dùng giao diện đen–xám theo Penpot, mặc định nguồn DNSE; tên repo và adapter NEO cũ còn được giữ.

## Dashboard web và Streamlit

Bản dashboard đời đầu trên GitHub Pages: https://tranthanhphu39.github.io/neo-liquiditylab/ — truy cập công khai, không cần đăng nhập ChatGPT. Bản Sites riêng tư trước đó vẫn được giữ.

Bản web gồm **Thanh khoản, Mô phỏng lệnh A1 và Stress danh mục B5**. A1/B5 dùng cùng lõi Python/Decimal với Streamlit; phần quan sát sổ lệnh và 3D chạy trực tiếp bằng JavaScript/SVG, không chờ Python hoặc WebGL. Khi mở trang, dashboard **tự tải ngày DNSE mới nhất đã công bố**, không cần chọn tệp. Dữ liệu công khai là lịch sử đã chuẩn hóa/audit, có lấy mẫu; dữ liệu mẫu giả lập vẫn có nhãn riêng. Không đưa khóa API vào trình duyệt. Xem [cách dùng biểu đồ 3D](docs/depth_surface.md).

Lần xuất hiện tại gồm 7 ngày đến 05/11/2026, 119 phần dữ liệu nén tổng khoảng 17,9 MB. Mỗi ngày có mốc 11:29, 14:20, 15:10 toàn thị trường và lịch sử từng mã lấy snapshot cuối mỗi khoảng 6 phút. Trình duyệt chỉ tải thêm lịch sử của mã/danh mục đang chọn, kiểm tra checksum và giữ nguyên nhãn thiếu dữ liệu, chưa xác minh đơn vị. Đây không phải toàn bộ tick trong phiên hoặc dữ liệu realtime.

Cập nhật dữ liệu web từ kho REST **đã chuẩn hóa và audit** trên máy:

```powershell
.\.venv\Scripts\python.exe -m scripts.export_web_data --publish
```

Hoặc tải ngày mới, audit, chuẩn hóa rồi tự xuất và đẩy dữ liệu gọn lên dashboard trong cùng lệnh (sau 15:10 giờ Việt Nam):

```powershell
.\.venv\Scripts\python.exe -m scripts.update_dnse_day --publish-web
```

Các lệnh có `--publish`/`--publish-web` công khai phần dữ liệu chuẩn hóa gọn trong `web/data/`; raw, database đầy đủ và thông tin tài khoản không được đưa lên Pages. Các ngày cũ không đổi được tái sử dụng. Bản web tự chọn ngày mới nhất sau lần cập nhật thành công. **Bước thu REST và chuẩn hóa vẫn chạy trên máy; checkpoint WebSocket của Actions chưa tự trở thành dữ liệu chuẩn hóa cho dashboard.**

Xuất tệp để mở trên web, từ kho đã tải và chuẩn hóa trên máy:

```powershell
# Toàn bộ mã có snapshot trước 14:20 của ngày mới nhất
.\.venv\Scripts\python.exe -m scripts.export_dashboard
# Thêm lịch sử ACB, tối đa 300 điểm mẫu
.\.venv\Scripts\python.exe -m scripts.export_dashboard --date 2026-11-03 --symbols ACB --samples 300
```

Tệp nằm ở `data/exports/dashboard/dnse_YYYY-MM-DD.json`. **Mở tệp riêng** là tùy chọn bổ sung, không cần dùng để mở dashboard. Có thể dùng `--at 15:10` để xem cuối ngày; mô phỏng vẫn khóa snapshot ngoài phiên liên tục. Tệp riêng không upload lên máy chủ và không còn trong bộ nhớ khi tải lại tab; trang trở lại dữ liệu web tự tải. Mã không có snapshot không được tự gán 0. Tối đa 25 MB / 30.000 snapshot mỗi tệp; nếu nhiều mẫu, hãy giới hạn `--symbols`.

Streamlit tiếp tục đọc trực tiếp SQLite trên máy:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py
```

Thiết kế gốc nằm trong Penpot; mã web công khai ở [`web/`](web/README.md). Workflow [`dashboard-pages.yml`](.github/workflows/dashboard-pages.yml) tự đóng gói lõi Python và deploy khi mã web thay đổi trên `main`; không sử dụng secret DNSE. Mã chưa xác minh đơn vị vẫn có thể xem chỉ số quan sát, nhưng bị loại khỏi A1/B5. Chọn Replay và thời điểm phiên liên tục để phân tích dữ liệu lịch sử.

**Chốt dữ liệu đến 03/11/2026:** năm ngày giao dịch 28, 29, 30/10 và 02, 03/11, **4.570.076 snapshot duy nhất**. Audit 5.195.736 lượt raw từ sáu kho đạt, 0 cách ly, integrity ok, 0 lỗi FK. Riêng 03/11: 1.517 mã trong danh mục, 827.811 bản ghi raw, 823.094 snapshot duy nhất. Hồi quy gần nhất **214 tests đạt**; AppTest dữ liệu 02/11 đạt ba màn hình. Báo cáo ngày nằm cục bộ ở `report/dnse_day_completion_2026-11-03.md/.json`. Xem thêm [đối chiếu đề](docs/assignment_compliance.md), [giới hạn](docs/limitations.md).

## Quy trình vận hành hằng ngày

Collector SSI trên GitHub chuẩn bị runner lúc 08:19 và 12:12, giờ Việt Nam. Guard GitHub kiểm tra phiên sáng từ 08:24 và có thể kích hoạt lại nếu thiếu lượt thu. Windows là đường dự phòng độc lập, kiểm tra mỗi 2 phút từ 08:52 cho phiên sáng và mỗi 5 phút từ 12:47 cho phiên chiều. Máy cần bật, có mạng và đăng nhập Windows để dự phòng hoạt động. Ngày nghỉ theo `excluded_dates` trong `config/ssi_github_schedule.json`.

```powershell
.\.venv\Scripts\python.exe -m scripts.install_ssi_local_task --verify-only
.\.venv\Scripts\python.exe -m scripts.audit_daily_delivery --date YYYY-MM-DD
```

Xem bản thu SSI tại **Theo dõi gần nhất** trên [dashboard Render](https://neo-liquiditylab-monitor.onrender.com/dashboard). Checkpoint SSI Parquet được mã hóa và gửi lên GitHub Releases. Dùng báo cáo theo ngày để kiểm tra giờ kết nối, phạm vi mã, khoảng gián đoạn và khả năng đọc lại trên web. SSI WebSocket ghi được từ khi collector nhận dữ liệu.

| Nội dung | Nơi lưu |
| --- | --- |
| Parquet SSI thu trên máy | `data/realtime/ssi/<ngày>/<run>` |
| Kho lịch sử chuyển thư mục | `data/history/ssi`, `data/compact/ssi`, `data/processed/ssi` |
| Giao dịch khớp lịch sử | `data/history/ssi-trades`, `data/compact/ssi-trades` |
| Bản ghi WebSocket lịch sử | `data/processed/ssi_ws`, `data/realtime/ssi/legacy-market` |
| Báo cáo theo ngày | `report/automation/daily-delivery/<ngày>.json` |

Nguồn ban đầu của từng bản ghi lịch sử vẫn nằm trong metadata. Lịch và kết nối DNSE cũ đã ngừng. Xem [lịch SSI và cách nghiệm thu](docs/independent_collection_schedule.md), [bộ thu SSI](docs/ssi_realtime_runbook.md) và [kho Parquet](docs/parquet_dashboard_storage.md).

### Nhật ký triển khai Vnstock cũ

**Bộ thu toàn thị trường đã kiểm tra, task Windows đang Disabled:** [hướng dẫn vận hành](docs/whole_market_automation.md). Cấu hình lịch Windows là 09:10 thứ Hai–thứ Sáu, có bắt kịp khi đăng nhập; thu các cửa sổ 09:15–11:30 và 13:00–14:30. Danh mục làm mới mỗi ngày; lượt thử đã lấy đủ 1.520 cổ phiếu HOSE/HNX/UPCOM theo nhóm. Toàn thị trường lưu raw; A1/B5 tự động chuẩn hóa hiện giới hạn FPT/HPG/ACB đã thẩm định. Cờ STOP_VNSTOCK/NEO_READY hoặc `enabled=false` dừng thu, lịch không có ngày kết thúc cố định.

Đã chuẩn bị [phương án server miễn phí và bộ systemd Linux](docs/free_server_deployment.md). Chưa có VM; workflow Vnstock giữ tắt vì giới hạn thiết bị. Lịch GitHub DNSE từng được thử trong giai đoạn này.

Cập nhật 28/10: đã thu và chuẩn hóa **66 snapshot thật / 22 batch / 3 mã**, từ 13:23 đến 14:28, collector dừng 14:30. [Thẩm định đơn vị](report/kbs_unit_review_2026-10-28.md) kết luận SDK 5.2.1/KBS đã trả VND và CP, hệ số 1/1, dựa trên chú thích bảng KBS và 8 cặp đối chiếu chính xác; thời điểm ảnh chỉ xấp xỉ, không chứng nhận đồng bộ quote. [Kiểm chứng A1/B5](report/normalized_validation_2026-10-28.json) đã chạy trên 66 snapshot chuẩn hóa. Mở ứng dụng, chọn **vnstock → Replay lịch sử** để phân tích offline; không cần bật collector. Timestamp nguồn vẫn thiếu, dữ liệu chỉ thuộc một phần cửa sổ chiều.

Xem [báo cáo có biểu đồ](report/analysis_2026-10-28.html) hoặc [bản Markdown](report/analysis_2026-10-28.md). Tái tạo offline bằng `python -m scripts.report_normalized`; CSV chuẩn hóa ở `data/processed/normalized_2026-10-28.csv`. [Kiểm tra migration](report/normalization_verification_2026-10-28.json) xác nhận checksum raw không đổi, 66 dòng lineage và chạy lại không sinh trùng.

## Chạy trên Windows / PowerShell

Yêu cầu Python >=3.11; đã chạy kiểm thử trên Python 3.12.10. Tại thư mục chứa README:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.check_environment
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py --server.address 127.0.0.1
```

Mở http://localhost:8501. Mặc định `DATA_SOURCE=demo`, không cần token hay mạng khi chạy. Không cần kích hoạt môi trường hay đổi ExecutionPolicy. Môi trường `.venv` đã được tạo trong lần triển khai này. Nếu Python Microsoft Store báo Access denied trong sandbox, chạy các lệnh từ PowerShell bình thường; không cần thay đổi chính sách hệ thống.

`requirements-lock.txt` chốt toàn bộ phiên bản đã kiểm thử, bao gồm SDK Vnstock tùy chọn. Để tái lập đúng môi trường đó: cài bằng `python -m pip install --extra-index-url https://vnstocks.com/api/packages -r requirements-lock.txt`, rồi `python -m pip install -e . --no-deps`. Cài theo `requirements.txt` là đủ cho MVP offline và không bắt buộc SDK.

Ba màn hình: **Thanh khoản**, **Mô phỏng thực hiện lệnh**, **Stress danh mục**. HPG demo dùng đúng ví dụ 30.000/29.950/29.900 VND với 1.000/1.500/1.000 CP. Cảnh báo snapshot cũ là chủ ý: fixture cố định ngày 20/10/2026. Quyền cho phép phân tích dữ liệu cũ được hiển thị rõ. Không dùng giá fixture như giá hiện tại.

## Thu thập, kiểm tra, xuất và replay

Đã có collector **raw thật** cho giai đoạn chưa xác minh đơn vị: xem [runbook thu thập](docs/collection_runbook.md). Raw được lưu riêng, có quota/rate gate, báo cáo tiến độ, CSV và backup; dashboard có raw replay. Chế độ này không đưa dữ liệu chưa xác minh vào A1/B5. Bộ lệnh bên dưới thao tác kho snapshot chuẩn hóa.

Đã triển khai [migration và chốt sau phiên](docs/raw_normalization.md): hồ sơ đơn vị có bằng chứng/checksum, lineage raw → snapshot, chống trùng và rollback; giữ chặn khi chưa có bằng chứng thật. Có price-only diagnostics và tác vụ chốt audit/CSV/backup sau 14:30 cho lượt thu ngày 28/10.

```powershell
.\.venv\Scripts\python.exe -m scripts.collect_once --source demo
.\.venv\Scripts\python.exe -m scripts.validate_database --source demo --output report/demo_quality.json
.\.venv\Scripts\python.exe -m scripts.export_data --source demo --symbol HPG --output data/processed/hpg.csv
.\.venv\Scripts\python.exe -m scripts.export_data --source demo --start '2026-10-20T00:00:00+07:00' --end '2026-10-20T23:59:59+07:00' --output data/processed/demo.parquet
```

Dashboard có nút lưu fixture demo, bộ lọc ngày, tải CSV và JSON chất lượng. Chọn **Replay lịch sử** để đọc snapshot đã lưu; không gọi mạng. Khi replay, thời gian phân tích là thời điểm nhận đã chọn, không phải đồng hồ hiện tại. Không nội suy lịch sử hay dùng thông điệp chưa đến.

Chạy demo collector định kỳ không sinh dữ liệu mới: fixture giữ nguyên thời điểm và được dedup. Database có thể xem bằng trình SQLite hoặc các CLI trên. Bảng raw chỉ lưu trường thị trường theo allowlist; tách khỏi bản chuẩn hóa.

## Vnstock (tùy chọn)

Đọc [tài liệu cài đặt](https://vnstocks.com/docs/vnstock/cai-dat), [Market](https://vnstocks.com/docs/vnstock/thi-truong-market) và [quyền/hạn mức](https://vnstocks.com/docs/vnstock/tham-khao/cap-quyen-va-gioi-han) trước khi bật. Adapter gọi `Market().quote(symbols, source="kbs")`; không gọi `order_book()` cần quyền Mở rộng. Giá quote dùng VND, khác OHLCV nghìn đồng. Phải xác nhận khối lượng là cổ phiếu trong môi trường tài khoản thực trước khi bật, không tự nhân/chia giá hay khối lượng.

Phiên bản SDK thực tế và các hạn chế được ghi trong [xác minh nguồn](docs/source_verification.md). Đã kiểm thử quote thật và migration trên dữ liệu thực thu; chưa kiểm thử NEO. Chỉ cài bản được nhà cung cấp hỗ trợ và đã đối chiếu adapter.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-collector.txt
Copy-Item .env.example .env
# Chỉnh .env sau khi xác minh quyền, quota và đơn vị:
# DATA_SOURCE=vnstock
# VNSTOCK_ACCESS_CONFIRMED=true
# VNSTOCK_PRICE_UNIT=VND
# VNSTOCK_VOLUME_UNIT=shares
# VNSTOCK_API_KEY=<chỉ lưu cục bộ nếu tài khoản yêu cầu>
.\.venv\Scripts\python.exe -m scripts.check_environment --source vnstock
.\.venv\Scripts\python.exe -m scripts.collect_once --source vnstock --symbols FPT HPG ACB
.\.venv\Scripts\python.exe -m scripts.collect_market --source vnstock --duration 7200 --interval 180
```

Không ghi token vào lệnh shell/history, repo, screenshot hoặc báo cáo. Đăng nhập SDK có thể lưu khóa trong kho cục bộ của Vnstock theo cơ chế nhà phát hành. Không commit thư mục đó. SDK chạy trong subprocess, timeout mặc định 30 giây; tối đa 2 retry **chỉ với timeout**, exponential backoff với sàn 180 giây cho Vnstock. Không retry lỗi quyền, schema, hạn mức. `.env` mặc định không bật quyền và chưa xác nhận đơn vị volume. Request thất bại không chuyển sang demo.

Khóa có thể lưu trong `.env` dưới tên chuẩn `VNSTOCK_API_KEY` hoặc tên thay thế `vnstock_api`. Khi cả hai có giá trị, tên chuẩn được ưu tiên. Không cần đổi hoặc gửi lại khóa vào chat. Kiểm tra đăng nhập bằng `.\.venv\Scripts\python.exe -m scripts.probe_vnstock`; lệnh này chỉ in trạng thái tài khoản và quota đã lọc thông tin nhạy cảm, không gọi bảng giá. Thêm `--quote` để thực hiện một lần chẩn đoán bảng giá, tách khỏi collector và kho phân tích. Collector tự động yêu cầu đăng nhập; không dùng cấp Khách cho vòng lặp.

Collector chạy trong cửa sổ bảo thủ 09:15–11:30 và 13:00–14:30 giờ Việt Nam ngày thường; đây **không phải lịch sàn đã xác minh**, không phân biệt đầy đủ HOSE/HNX/UPCOM. Cung cấp ngày nghỉ qua `--holidays YYYY-MM-DD ...`. Không tự chạy vào ATO/ATC; `--include-outside-session` là lựa chọn thủ công, không làm dữ liệu thành realtime. Dừng bằng Ctrl+C. Tiến trình không tự khởi động khi mở máy và không tự bật thu một tháng.

Khởi đầu 3 mã; thêm 10–15 mã trong `config/symbols.yaml` khi quyền/hạn mức cho phép. Theo dõi báo cáo chất lượng mỗi ngày. Nghỉ tối thiểu 180 giây trong provider và database dùng chung, kể cả bấm lại dashboard; nhịp này **không bảo đảm** đủ quota ngày/tháng. Không chạy nhiều database/collector cho cùng tài khoản để tăng hạn mức. Mục tiêu 5–10 phiên thật trở lên, tốt hơn một tháng thực thu; báo cáo không tự tạo phiên thiếu.

## Biểu đồ độ sâu trong bản dashboard đời đầu

**Biểu đồ độ sâu 3D:** màn hình Thanh khoản có mặt lưới xanh theo **giá – thời gian nguồn – khối lượng**, chọn Bid/Ask/hai bên và khối lượng từng mức/tích lũy. Chỉ dùng ba mức quan sát, ngắt khi thiếu và qua khoảng nghỉ; không tạo tick hoặc mức giá mới. Có bản xuất HTML tương tác độc lập. Xem [cách dùng và giới hạn](docs/depth_surface.md).

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest_tmp
```

Tests chạy offline, không gọi SDK mạng. Bao gồm ví dụ bắt buộc (gross 89.875.000, cost 125.000 VND), invariant, stress/reverse stress, CSV, stale/skew, dedup, khóa SQLite và ba màn hình qua Streamlit AppTest. Kết quả thực tế lưu ở [báo cáo kiểm thử](report/test_results.md).

## Kiến trúc

```mermaid
flowchart LR
    Demo[Demo fixtures] --> Normalize[Chuẩn hóa và validation]
    Vnstock[Vnstock adapter / subprocess] --> Normalize
    SSI[SSI FastConnect] --> Parquet[Parquet và checkpoint mã hóa]
    Parquet --> Monitor[Dashboard Render]
    Archive[Kho lịch sử đã lưu] --> Monitor
    Neo[Adapter NEO cũ chưa cấu hình] -.-> Normalize
    Normalize --> DB[(SQLite raw / normalized / audit)]
    Normalize --> Engine[A1 / B5 / Portfolio]
    DB --> Replay[Replay / lịch sử / chất lượng]
    Replay --> Engine
    Engine --> UI[Streamlit 3 màn hình]
```

`src/finance` chỉ nhận schema nội bộ, không import Vnstock. `config/` quản lý môi trường, mã và kịch bản tham khảo. Giá trị tiền dùng Decimal; chỉ chuyển float để vẽ. Có thể xuất Parquet khi cài pyarrow (đã có cùng Streamlit trong môi trường kiểm thử).

Tài liệu: [quyết định dùng DNSE](docs/data_source_decision.md), [kiến trúc](docs/architecture.md), [dictionary](docs/data_dictionary.md), [phương pháp](docs/financial_methodology.md), [chất lượng](docs/data_quality.md), [giới hạn](docs/limitations.md), [đối chiếu đề](docs/assignment_compliance.md), [dàn ý báo cáo](report/report_outline.md). [Kế hoạch NEO cũ](docs/neo_integration_plan.md) chỉ giữ lịch sử.









# Nghiên cứu phản ứng sau lần vượt đỉnh

Trong **Phân tích mã**, mở **Nghiên cứu vượt đỉnh phiên trước** để xem giá khớp vượt mức tham chiếu, kết quả quan sát sau 5/15 phút và sổ lệnh có trước lần vượt. Dùng **Lịch sử** và mã/ngày có giao dịch khớp riêng; đỉnh từ giao dịch đã lưu có nhãn thăm dò, có thể nhập đỉnh phiên trước đã kiểm tra. Kết quả là nghiên cứu hồi tố, chưa phải tín hiệu giao dịch hoặc nến ngày đóng cửa xác nhận. [Hướng dẫn và giới hạn](docs/breakout_research.md).

