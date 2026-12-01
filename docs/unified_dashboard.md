# Dashboard chung: lịch sử và theo dõi gần nhất

Từ 20/11/2026, dùng một giao diện tại **https://neo-liquiditylab-monitor.onrender.com/dashboard**. Không còn mục điều hướng DNSE/SSI hoặc trang phân tích riêng theo nhà cung cấp. Người xem không cần đăng nhập; quyền ghi và ghi chú riêng giữ nguyên bảo vệ.

## Cách dùng

1. Chọn **Lịch sử**. Gõ ngày theo `dd/mm/yyyy` hoặc mở danh sách cạnh ô ngày. Gõ mã và nhấn **Enter** hoặc **Mở mã**. Trong **Theo dõi**, gõ giờ Việt Nam theo `HH:mm` hoặc `HH:mm:ss` để xem sổ lệnh tại hoặc trước mốc đó. Mốc tra cả bảng dùng đúng giờ nhập và độc lập với thời điểm sổ lệnh cuối của mã đang mở.
2. Chọn **Theo dõi gần nhất** rồi gõ mã để mở dữ liệu SSI. ACB/FPT/HPG có luồng cập nhật nhanh. Các mã HOSE/HNX/UPCOM còn lại đọc từ checkpoint Parquet đã lưu và hiển thị giờ của đoạn. Dashboard tra tối đa ba đoạn gần nhất của ngày chọn. Danh mục có thể gồm mã chưa nhận được sổ lệnh trong các đoạn đang tra. Mã chưa có quan sát giữ nguyên lựa chọn và hiện lý do.
3. Chọn ngày và bản thu để xem đợt thu khác. Mở menu **Bản thu** để tạm dừng theo dõi, theo dõi mới nhất hoặc chuyển đoạn. Các thao tác này chỉ điều khiển màn hình.
   Trong **Theo dõi**, bấm **Cập nhật** cạnh mốc giờ để kiểm tra lại mã và ngày đang chọn. Sau khi tải, bảng tới giờ nhận mới nhất hiện có. Phản hồi ghi số quan sát và số giao dịch khớp trong phần đã tải. Sổ lệnh SSI gộp khối lượng theo mức giá nên không cho biết số lệnh chờ riêng lẻ.
4. Bản thu được tải theo đoạn: ban đầu tối đa 2.000–5.000 quan sát tùy trạng thái lưu; bộ đệm trình duyệt giữ tối đa 15.000. Dùng **Đoạn trước / Đoạn sau** để tải tiếp phần đã thu. Thanh tua và giao dịch trên biểu đồ chỉ thuộc đoạn đang tải, không phải toàn bộ phiên.
5. Bấm **Phát lại** ngay dưới heatmap hoặc nhấn **Space** khi con trỏ không nằm trong ô nhập. Thanh tua, đồng hồ và tốc độ nằm trong cùng khung. Mục **Tua** mở các mốc theo giờ và theo sự kiện. Mục **Hiển thị** mở thang màu và tùy chọn bubbles.
6. Nút cạnh logo thu gọn hoặc mở rộng menu. Trên máy tính, menu thu gọn còn lại các biểu tượng. Trình duyệt nhớ lựa chọn của bạn.
7. Trong **Rà soát & ghi chú → Lịch sử**, tìm mã hoặc duyệt toàn bộ danh mục, chọn ngày rồi bấm **Xem sự kiện**. Với **Mọi ngày**, mỗi mã hiện ngày mới nhất có sổ lệnh đã lưu. **Tất cả mã** quay về danh mục và giữ bộ lọc ngày. Chọn **Xem bằng chứng** để tua đến lúc phát hiện. Chủ dự án có thêm **Đã ghi chú** để tìm lại nhận xét đã lưu.

## Ý nghĩa trạng thái và dữ liệu

- **Đang cập nhật** chỉ hiện khi đúng bản thu hiện tại, bộ thu còn hoạt động và sổ lệnh của chính mã đang xem còn mới trong 15 giây. Đứt relay, dữ liệu cũ hoặc đang xem lại không được gắn nhãn này.
- Bảng sổ lệnh giữ các mức và đơn vị mà nguồn trả. Hai chỉ số depth vẫn là top 3 theo schema phân tích. Không tự nâng nhãn đơn vị hoặc mở khóa detector khi đổi chế độ.
- Lịch sử dùng thời gian nguồn; bản thu dùng thứ tự/thời gian nhận. Xem nhà cung cấp và thời gian nguồn tại **Theo dõi → Chất lượng đến mốc phát lại**. Đơn vị giá và khối lượng nằm dưới bảng sổ lệnh trong **Phân tích mã**. Hai chuỗi không được nối thành một lịch sử giả hoặc cộng trùng giao dịch.
- Sự kiện và peak sau con trỏ được ẩn. Trong phát lại bản thu, kiểm tra sự kiện được cập nhật theo đợt; giao diện ghi mốc đã kiểm tra. Hồ sơ JSON bản thu chỉ xuất đến con trỏ nhận. Bubbles chỉ vẽ giao dịch khớp riêng, không suy ra từ thay đổi lượng chờ.
- Sau mỗi lượt thu theo phiên, GitHub Actions tổng hợp giao dịch khớp trong các checkpoint SSI của cả ba sàn theo ngày và lưu Parquet mã hóa. Kho cục bộ nằm ở `data/compact/ssi-trades/daily/<ngày>/<phiên-bản>`. Lịch sử đọc gói khớp đúng mã/ngày khi đã có sổ lệnh replay. Mục **Cách đọc heatmap** ghi khoảng thời gian thực được lưu. Giá và lượng SSI giữ đơn vị nguồn, các bubbles này có màu trung tính.
- Trong chế độ bản thu, bảng theo dõi thể hiện mã đang chọn tại con trỏ. Kiểm kê SSI hiển thị từng trang mã theo checkpoint đã lưu. Mã ngoài phạm vi luồng cập nhật nhanh dùng đơn vị nguồn và chỉ hiển thị quan sát. Thư viện **Lịch sử** tính sự kiện theo mã/ngày đang mở, với D1/D2 theo tỷ lệ khi dữ liệu đủ điều kiện.

Link `/realtime` cũ chuyển về `/dashboard?view=capture`, sử dụng cùng HTML và bộ điều khiển. Collector, API thu dữ liệu, lịch GitHub/Windows, chuẩn hóa và xuất Parquet không thay đổi.

## Khi máy chủ tạm thời chưa sẵn sàng

Nếu backend đang phục hồi sau khởi động hoặc có truy vấn khác đang chiếm tài nguyên, trang hiện thông báo đang chờ và tự thử lại có giới hạn. Không cần bấm liên tục “Mở mã” hoặc tải lại thư viện. Nếu hết thời gian chờ, thông báo phân biệt máy chủ chưa phục hồi, đang bận, lỗi kết nối và kho ghi chú; dữ liệu đã tải vẫn giữ nguyên. Yêu cầu lưu/ghi không được tự gửi lại, tránh lưu trùng khi chưa rõ kết quả.

Đây là xử lý trạng thái phục vụ dữ liệu; không tự biến dữ liệu trễ hoặc thiếu thành dữ liệu đầy đủ. Giới hạn xử lý và checkpoint trên backend không ảnh hưởng bản Parquet gốc hoặc lịch thu.

Backend không giữ nhiều bản sao JSON của toàn danh mục khi trả danh sách mã. Danh mục HTTP chỉ chứa các trường điều hướng và nhãn đơn vị; provenance đầy đủ vẫn có khi mở bộ dữ liệu. Cửa sổ quote RAM của relay giữ 2.000 quan sát/mã, phần đã ra khỏi cửa sổ vẫn được đọc lại từ Parquet bằng Đoạn trước/Đoạn sau. Giới hạn bộ đệm giao dịch khớp không đổi. Giải mã checkpoint và đọc Parquet theo luồng giảm đỉnh RAM, vẫn kiểm tra AES-GCM, hash, số hàng, thứ tự và cutoff.

## Kiểm tra kỹ thuật

`node --test tests/js/*.test.cjs` kiểm tra chuyển chế độ, giữ mã, xử lý mã chưa thu, bỏ phản hồi cũ sau khi đổi chế độ, giới hạn đơn vị, clock và bằng chứng sau con trỏ. Bộ HTTP kiểm tra link cũ chuyển hướng, asset allowlist, quyền xem công khai và quyền ghi riêng. `python -m scripts.verify_unified_monitor_browser` mở hồ sơ trình duyệt mới, không cung cấp mật khẩu và chặn mọi request ghi để kiểm tra hai chế độ trên cùng URL, desktop và mobile.
