# LiquidityLab

LiquidityLab giúp nhà đầu tư cổ phiếu và người học tài chính kiểm tra diễn biến thanh khoản trong phiên. Chọn mã và thời điểm để xem spread, lượng chờ mua/bán tại ba mức giá, giao dịch đã khớp và bằng chứng của các sự kiện thanh khoản. Công cụ phục vụ phân tích học thuật, không đưa khuyến nghị đầu tư.

[Mở dashboard công khai](https://neo-liquiditylab-monitor.onrender.com/dashboard) · [Trang giới thiệu](https://neo-liquiditylab-monitor.onrender.com/) · [Kho mã nguồn](https://github.com/TranThanhPhu39/neo-liquiditylab)

## 1. Dùng bản web

Người xem mở dashboard trực tiếp. Quyền lưu ghi chú và chỉnh cấu hình của chủ dự án nằm ở `/admin`.

1. Chọn **Lịch sử**. Nhập ngày dạng `dd/mm/yyyy` hoặc chọn ngày từ danh sách. Gõ mã rồi nhấn **Enter** hoặc **Mở mã**.
2. Vào **Phân tích mã**. Đọc spread và độ sâu hai phía, rồi bấm **Phát lại** hoặc kéo thanh tua ngay dưới heatmap. **Tua → Đến giờ** nhận giờ Việt Nam. Trong **Hiển thị**, bật **Volume bubbles** và dùng **Tới giao dịch đầu** nếu mã và ngày có dữ liệu khớp.
3. Vào **Theo dõi** để nhập mốc giờ, xem các snapshot không muộn hơn mốc đó và đọc trạng thái dữ liệu. Chế độ **Theo dõi gần nhất** mở bản thu SSI, hiển thị thời gian nhận và phần dữ liệu đã tải. Nút **Cập nhật** kiểm tra lại mã đang chọn.
4. Vào **Rà soát & ghi chú** để tìm mã/ngày, xem danh sách sự kiện, mở bằng chứng tại lúc phát hiện và xuất hồ sơ có sẵn.

**Ví dụ đã kiểm tra.** Mở **VHM ngày 30/11/2026**. Ở khoảng **10:26** kho chưa có bản tin khớp của mã. **Tới giao dịch đầu** tua đến khoảng **14:08:50**. Tua đến **14:15** để thấy bubbles trong cửa sổ 15 phút.

[Hướng dẫn các màn hình và cách đọc trạng thái](docs/unified_dashboard.md).

## 2. Cài đặt mã nguồn

Cần Git và Python 3.11 trở lên. Quy trình vận hành dùng Python 3.12. Node.js 22 trở lên dùng cho bộ kiểm thử JavaScript.

### Windows PowerShell

```powershell
git clone https://github.com/TranThanhPhu39/neo-liquiditylab.git
Set-Location neo-liquiditylab
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
```

Nếu máy chỉ có Python 3.11, dùng `py -3.11` khi tạo môi trường. Nếu máy không có lệnh `py`, kiểm tra `python --version` rồi dùng `python -m venv .venv`. Chạy các lệnh dưới đây từ thư mục chứa README. Trong một cửa sổ PowerShell mới, gán lại biến `$python`.

### macOS hoặc Linux

```bash
git clone https://github.com/TranThanhPhu39/neo-liquiditylab.git
cd neo-liquiditylab
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

Trong các ví dụ PowerShell bên dưới, dùng `./.venv/bin/python` thay cho `& $python` nếu chạy trên macOS hoặc Linux. Các biến PowerShell dùng cú pháp shell tương ứng.

## 3. Chạy trên máy

### Demo giả lập trên bản mới tải

Demo Streamlit có sẵn ba mã ACB, FPT và HPG. Dùng được ngay sau khi cài phụ thuộc, kể cả ngoài giờ giao dịch, và không cần khóa API.

```powershell
$env:DATA_SOURCE = "demo"
& $python -m streamlit run src/app/main.py --server.address 127.0.0.1 --server.port 8501
```

Mở [Streamlit demo tại cổng 8501](http://127.0.0.1:8501/). Chọn **Demo · Dữ liệu giả lập**, rồi thử **Thanh khoản**, **Mô phỏng lệnh · A1** hoặc **Stress danh mục · B5**. Số liệu này là fixture cố định. Nếu muốn tái tạo bản ghi và báo cáo chất lượng của demo, chạy trong cửa sổ khác tại thư mục dự án.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m scripts.collect_once --source demo
& $python -m scripts.validate_database --source demo --output report/demo_quality.json
```

### Dashboard heatmap và replay

```powershell
& $python -m scripts.serve_orderbook_monitor --port 8877
```

Mở [dashboard cục bộ tại cổng 8877](http://127.0.0.1:8877/). Nếu cổng đang được dùng, chọn cổng khác bằng `--port`. Dừng bằng **Ctrl+C**.

Để có nội dung **Lịch sử**, đặt bộ dữ liệu đã xuất đúng cấu trúc bên dưới. Với bản clone mới, các kho Parquet thị trường không kèm trong mã nguồn. Nếu dashboard cục bộ tải giao diện rồi báo lỗi 404 khi đọc danh mục, kiểm tra tệp `data/exports/orderbook-monitor/index.json`. Khi chưa có bản xuất, dùng dashboard công khai để xem dữ liệu thật hoặc dùng Streamlit để chạy demo giả lập. Nếu dữ liệu nằm ngoài thư mục repo, dùng `--data-root "<thư-mục-chứa-data>"` để server đọc đường dẫn `data/` bên trong thư mục đó.

| Tệp hoặc thư mục dưới data root | Vai trò |
| --- | --- |
| `data/exports/orderbook-monitor/index.json` và các tệp export đi kèm | Danh mục replay đã xuất |
| `data/compact/monitor/` | Khung sổ lệnh và sự kiện Parquet mà danh mục tham chiếu |
| `data/compact/market/catalog.json` và `data/compact/market/<ngày>/` | Danh mục và dữ liệu replay theo ngày của các mã mở rộng |
| `data/realtime/ssi/<ngày>/<run_id>/` | Bản thu SSI cục bộ hoặc bản đã khôi phục, gồm Parquet và manifest |
| `data/realtime/ssi-market/<ngày>/<run_id>/` | Checkpoint toàn danh mục SSI đã khôi phục về máy |
| `data/compact/ssi-trades/daily/<ngày>/<phiên-bản>/` | Parquet giao dịch khớp SSI theo ngày, dùng cho bubbles khi có sổ lệnh replay cùng mã/ngày |
| `data/control/orderbook-monitor-reviews.db` | Ghi chú của dashboard cục bộ |

Nếu đã có kho lịch sử chuẩn hóa và audit tương ứng ở repo, có thể xuất lại gói của một ngày và nhóm mã sau.

```powershell
& $python -m scripts.build_orderbook_monitor --date 2026-11-11 --symbols ACB FPT HPG
```

Lệnh xuất trên đọc kho lịch sử đã kiểm định. Dữ liệu SSI đang thu theo phiên mở ở **Theo dõi gần nhất** hoặc qua bản thu đã khôi phục. [Cách xuất lại dữ liệu lịch sử](docs/event_monitor_runbook.md#xuất-thêm-dữ-liệu-đã-lưu).

## 4. Thu SSI và kiểm tra dữ liệu theo ngày

Chỉ người vận hành cần tạo `.env` và điền `SSI_API_KEY`, `SSI_API_SECRET` có quyền **Market Data**. Giữ các giá trị trong máy hoặc GitHub Actions Secrets. Sử dụng [tệp cấu hình mẫu](.env.example).

```powershell
if (-not (Test-Path -LiteralPath ".env")) { Copy-Item .env.example .env }
& $python -m pip install -r requirements-ssi.txt
& $python -m scripts.collect_ssi_live --seconds 60 --symbols ACB FPT HPG
```

Lệnh trên là thử ngắn trong giờ giao dịch với nhóm ba mã. Dừng lệnh sau khi kiểm tra và tránh chạy đồng thời với bộ thu Windows trên cùng máy. Workflow [SSI realtime Parquet collector](.github/workflows/ssi-realtime.yml) thu toàn danh mục HOSE, HNX và UPCOM theo cấu hình. Lịch GitHub gọi lúc **08:19** và **12:12**, giờ Việt Nam. Cửa sổ thu dự kiến **08:50–11:35** và **12:45–15:10**. Khi GitHub xếp hàng trễ, dữ liệu WebSocket bắt đầu từ lúc nhận được bản tin. Lịch dự phòng Windows cần máy bật, có mạng và đã đăng nhập.

```powershell
& $python -m scripts.install_ssi_local_task --verify-only
& $python -m scripts.audit_daily_delivery --date 2026-12-01
```

Xem kết quả tại `report/automation/daily-delivery/<ngày>.json`. Kiểm tra phạm vi mã, mốc đầu/cuối, khoảng ngắt và dữ liệu thực sự đọc được trên web. Một lượt Actions thành công vẫn có thể chỉ bao phủ một phần phiên.

Sau mỗi lượt thu theo phiên, workflow tổng hợp các checkpoint sẵn có thành Parquet giao dịch khớp theo ngày và lưu bản mã hóa lên GitHub Releases. Người có quyền đọc gói mã hóa có thể khôi phục checkpoint hoặc tổng hợp lại một ngày bằng các lệnh dưới đây. Dùng đúng khóa giải mã hiện có của kho.

```powershell
& $python -m scripts.restore_ssi_checkpoint --list
& $python -m scripts.restore_ssi_checkpoint --tag "TAG_CHECKPOINT"
& $python -m scripts.publish_ssi_trade_history --day 2026-11-30
```

Ở dòng khôi phục, thay `TAG_CHECKPOINT` bằng tên tag nhận được từ dòng đầu. Lệnh cuối mặc định ghi Parquet và báo cáo trên máy. Chỉ người vận hành kho mới dùng `--publish` để gửi gói mã hóa lên GitHub Releases. Mỗi gói giữ mã, sàn, giờ nguồn, giờ nhận, giá và khối lượng của bản tin khớp.

[Lịch tự động và phương án dự phòng](docs/independent_collection_schedule.md).

## 5. Dữ liệu đi qua những lớp nào

| Thành phần | Nơi đọc mã |
| --- | --- |
| Thu SSI, chuẩn hóa thời gian và lưu checkpoint | `scripts/github_ssi_realtime.py`, `src/data_pipeline/`, `scripts/ssi_checkpoint.py` |
| Khối lượng khớp theo mã/ngày | `src/data_pipeline/ssi_trade_history.py`, `scripts/publish_ssi_trade_history.py` |
| Logic thị trường và phát hiện sự kiện | `src/monitoring/spread.py`, `src/monitoring/events.py`, `src/monitoring/relative.py` |
| Mô phỏng thực hiện lệnh và danh mục | `src/finance/`, `src/app/` |
| Backend local, backend Render và giao diện | `scripts/serve_orderbook_monitor.py`, `scripts/serve_monitor_cloud.py`, `web/monitor/` |
| Kiểm thử | `tests/`, `tests/js/` |

Các bản tin được lưu kèm ngày giao dịch, dấu thời gian nguồn và dấu thời gian nhận. Giao diện trình bày theo giờ Việt Nam. Spread tính bằng `10.000 × (ask1 − bid1) / ((ask1 + bid1) / 2)` theo bps. Hai chỉ số depth là tổng lượng chờ ở ba mức của mỗi phía. Heatmap đọc snapshot lượng chờ. Volume bubbles đọc giá và lượng khớp riêng.

D1 theo dõi spread mở rộng so với đường cơ sở quá khứ. D2 so lượng chờ tại các mức giá còn quan sát được. D3 đo độ lệch giữa hai phía khi dữ liệu đủ điều kiện. Gắn bằng chứng với thời điểm phát hiện để khi tua lùi, giao diện chỉ trình bày thông tin đã có đến con trỏ. [Phương pháp và phạm vi phân tích](docs/relative_market_analysis.md).

## 6. Kiểm thử

Để chạy cả các kiểm thử checkpoint mã hóa, cài thêm phụ thuộc của bộ thu SSI. Các lệnh kiểm thử dưới đây không cần khóa API.

```powershell
& $python -m pip install -r requirements-ssi.txt
& $python -m pytest -q
node --test tests/js/event-replay.test.cjs tests/js/monitor-http.test.cjs tests/js/capture-model.test.cjs
```

Muốn kiểm tra nhanh lưu giao dịch SSI và luồng replay công khai, chạy lệnh sau.

```powershell
& $python -m pytest -q tests/test_ssi_trade_history.py tests/test_event_monitor.py tests/test_public_monitor.py
```

Các phép thử dữ liệu thị trường trong bộ kiểm thử sử dụng fixture. Có thể đối chiếu thêm trên bản web bằng ví dụ VHM ở mục 1. [Đối chiếu giao diện và đề cuối kỳ](docs/assignment_compliance.md).

## 7. Giới hạn

- **Nguồn hiện hành.** SSI FastConnect là nguồn thu mới. Dữ liệu lịch sử giữ thông tin nhà cung cấp gốc. Bản triển khai hiện tại chưa dùng VPBankS NEO API làm nguồn hoặc hạ tầng cốt lõi theo yêu cầu đề cuối kỳ.
- **Kho cũ.** Các lệnh thu và thăm dò của nhà cung cấp cũ đã ngừng. Các tên cũ trong cấu trúc archive, metadata và bộ đọc vẫn dùng để đối chiếu lịch sử. Cấu hình mới dùng `HISTORY_CATALOG_PATH` cho kho replay.
- **Độ phủ giao dịch.** Một mã có thể nằm trong danh mục nhưng chưa có bản tin ở đoạn đang xem. Khoảng bỏ lỡ, mất kết nối hoặc ngoài đoạn đã lưu được giữ là thiếu dữ liệu.
- **Độ sâu và đơn vị.** Dashboard tập trung vào ba mức giá. Phân tích tuyệt đối và D3 chỉ dùng đầu vào đủ điều kiện. Ngưỡng sự kiện còn thử nghiệm. Những biến động quan sát được dùng để rà soát và chưa đủ để kết luận về thao túng hoặc hiệu quả đầu tư.
- **Độ mới và vận hành.** Dữ liệu cập nhật nhanh và checkpoint có độ trễ khác nhau. Bản thu có thể xuất hiện trong **Theo dõi gần nhất** trước khi sổ lệnh ngày đó được phát hành cho **Lịch sử**. Render có thể cần thời gian mở lại kho dữ liệu. Giao diện sẽ báo trạng thái chờ hoặc lỗi.
