# Lịch thu SSI và cách kiểm tra

Giờ trong tài liệu là giờ Việt Nam. Dữ liệu mới đến từ SSI FastConnect. Kho lịch sử đọc từ Parquet và giữ nguồn của các bản ghi đã lưu.

| Lớp | Thời gian | Vai trò |
| --- | --- | --- |
| Bộ thu GitHub | Prewarm 08:19 và 12:12. Cửa sổ thu 08:50–11:35 và 12:45–15:10. | Thu trong phiên, lưu checkpoint đã mã hóa và tạo kho giao dịch khớp theo ngày. |
| GitHub guard | Các mốc 08:24/08:34/08:44/08:54 và các lượt kiểm tra sau đó. | Phát hiện lượt thu chưa khởi động và kích hoạt lại nếu đủ điều kiện. |
| Windows dispatch guard | Từ 08:15, mỗi 5 phút trong ngày giao dịch và khi đăng nhập. | Kiểm tra và kích hoạt GitHub khi máy đang bật và có mạng. |
| Windows thu dự phòng | Phiên sáng mỗi 2 phút từ 08:52. Phiên chiều mỗi 5 phút từ 12:47. | Thu SSI trực tiếp khi bộ thu cloud chưa có bằng chứng hoạt động. |

Giờ và ngày nghỉ của bộ thu nằm trong [cấu hình lịch](../config/ssi_github_schedule.json). [Workflow thu SSI](../.github/workflows/ssi-realtime.yml) và [workflow dự phòng](../.github/workflows/ssi-schedule-guard.yml) dùng múi giờ UTC trong biểu thức cron.

Windows cần máy bật, có mạng và người dùng đăng nhập cho hai lớp dự phòng. Một runner GitHub đã khởi động có thể tiếp tục chạy khi máy Windows tắt. GitHub có thể phát lịch trễ. Đọc **giờ nhận bản tin đầu tiên**, độ phủ và log khoảng ngắt để xác định phần dữ liệu đã thu.

## Kiểm tra lịch và dữ liệu

```powershell
.\.venv\Scripts\python.exe -m scripts.install_ssi_local_task --verify-only
.\.venv\Scripts\python.exe -m scripts.audit_daily_delivery --date 2026-12-01
```

Dùng `--scheduled` thay cho `--date` khi cần kiểm tra ngày giao dịch đã đóng gần nhất theo lịch SSI. Báo cáo nằm ở `report/automation/daily-delivery/<ngày>.json`. Với ngày có hồ sơ kho cũ, kết quả đối chiếu replay nằm ở trường `historical_replay`.

- `report/automation/cloud_dispatch_status.json` ghi trạng thái kiểm tra và kích hoạt GitHub.
- `report/automation/ssi-local/<ngày>-<phiên>.json` ghi thời gian bắt đầu, chất lượng thu và checkpoint của bộ thu dự phòng.
- `report/automation/ssi-trade-history/<ngày>.json` ghi số bản tin khớp và khoảng thời gian thực tế của kho Parquet theo ngày.

`queued` và `in_progress` mô tả trạng thái của runner. Khi kiểm tra phiên, đọc riêng kết quả kết nối, checkpoint, khoảng gián đoạn và khả năng mở dữ liệu trên [dashboard](https://neo-liquiditylab-monitor.onrender.com/dashboard).

Hai tệp điều khiển dự phòng dùng khi vận hành là `data/control/STOP_GITHUB_DISPATCH` cho Windows dispatch guard và `data/control/STOP_SSI_LOCAL` cho bộ thu cục bộ.
