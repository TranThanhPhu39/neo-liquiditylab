# Đối chiếu đồ án cuối kỳ

Đối chiếu ngày **01/12/2026** theo đề đồ án cá nhân của học phần **Gói phần mềm ứng dụng cho tài chính 1**, mã lớp **261BFF401101 và 261BFF401102**. Kết quả kiểm tra áp dụng cho dashboard LiquidityLab đang công khai trên Render.

## Giao diện theo mục 6 của đề

| Tiêu chí | Đánh giá | Bằng chứng hoặc điểm còn thiếu |
| --- | --- | --- |
| Tên sản phẩm, mục tiêu và nhóm người dùng | Một phần | Trang giới thiệu có tên LiquidityLab và nêu mục tiêu kiểm tra thanh khoản. Nhóm nhà đầu tư cổ phiếu và người học tài chính đã ghi trong README, chưa có câu chỉ rõ trên trang giới thiệu. |
| Thời điểm dữ liệu mới nhất và trạng thái kết nối | Có, còn điểm cần làm rõ | Thanh trạng thái phân biệt Lịch sử và bản thu. Theo dõi có giờ nguồn/giờ nhận. Ô giờ trong replay là giờ của con trỏ đang xem. Một nhãn cố định cho mốc nhận mới nhất sẽ giúp phân biệt hai mốc trên cùng màn hình. |
| Tối thiểu ba chỉ số tổng hợp | Đạt | Có spread theo bps, độ sâu chờ mua, độ sâu chờ bán và số sự kiện. Thử ACB ngày 30/11 lúc khoảng 10:26 cho 25,61 bps, 410.800 CP chờ mua, 404.900 CP chờ bán và 11 sự kiện đến con trỏ. |
| Tối thiểu hai dạng trực quan hóa | Đạt | Heatmap sổ lệnh theo giá và thời gian, timeline sự kiện theo thời gian. Bubbles bổ sung giao dịch khớp khi có bản tin. |
| Lọc hoặc chọn dữ liệu | Đạt | Chọn chế độ, ngày, mã, giờ, phía mua/bán và cửa sổ heatmap. Thư viện hỗ trợ lọc ngày, mã và loại sự kiện. |
| Khu vực phân tích hoặc giải thích | Đạt | Tìm các đợt spread mở rộng, depth giảm và mất cân bằng khi đủ đầu vào. Mở bằng chứng tại thời điểm phát hiện. |
| Phương pháp và giới hạn | Đạt | Nút **Cách đọc & giới hạn**, mục **Quy tắc & ngưỡng**, điều kiện chất lượng và hướng dẫn sử dụng. |
| Trạng thái thiếu dữ liệu, kết nối và lỗi | Đạt tiêu chí hiển thị | Trình duyệt hiện hướng dẫn khi để trống mã. Web có thông báo chờ khi khôi phục hoặc xử lý truy vấn và kiểm thử hồi quy cho lỗi tạm thời. Việc có thông báo không chứng nhận uptime hoặc dữ liệu đầy phiên. |

Đã xem trực tiếp ở desktop **1440 × 1000** và mobile **390 × 844**. Heatmap và nút phát lại nằm trong cùng khung phân tích ở kích thước desktop đã kiểm tra. Mobile không tràn ngang ở kích thước trên, với phần số liệu và bằng chứng sắp theo chiều dọc.

Ví dụ có giao dịch khớp đã kiểm tra là **VHM ngày 30/11**. Ở mốc **10:26** chưa có bản tin khớp trong kho cho đoạn đang xem. Nút **Tới giao dịch đầu** tua tới **14:08:50**. Khoảng **14:15** hiển thị **158 bubbles** trong cửa sổ 15 phút. [Mở dashboard](https://neo-liquiditylab-monitor.onrender.com/dashboard).

## Điều kiện bắt buộc ngoài giao diện

- **Nguồn cốt lõi chưa đạt theo nguyên văn đề.** Mục 2 và mục 4 yêu cầu NEO API của VPBankS làm nguồn dữ liệu hoặc hạ tầng chính, với ít nhất một luồng WebSocket lưu dữ liệu hoặc hai nhóm API liên quan. Bản đang vận hành thu mới bằng SSI FastConnect và giữ lịch sử nguồn cũ. Luồng SSI không phải bằng chứng đã tích hợp NEO. Chưa có bằng chứng trong lần rà soát này rằng giảng viên đã chấp thuận ngoại lệ cho nguồn SSI.
- **Ứng dụng tương tác và lớp logic tài chính đã có.** Web công khai chạy replay, chỉ số và bằng chứng phân tích. Ngưỡng D1/D2/D3 vẫn thử nghiệm. Số sự kiện quan sát được không phải thước đo độ chính xác hoặc lợi nhuận.
- **Tái lập và kiểm thử.** README có quy trình cài đặt, demo giả lập, cách chạy dashboard từ gói replay và cách vận hành nguồn SSI. Các gói thị trường được quản lý ngoài Git. Bản clone mới tự chạy được demo giả lập, còn replay thật cần mở dashboard công khai hoặc có gói dữ liệu hợp lệ. [README](../README.md).

Theo thang điểm mục 11, đề quy định trần **50/100** khi NEO API không phải thành phần cốt lõi. Kết quả đối chiếu giao diện không thay đổi điều kiện này.
