# HIVE · MMO AI Agents

Bản thử nghiệm dành cho một người vận hành trên máy cá nhân. HIVE tìm dự án trên [Freelancer](https://www.freelancer.com) và việc từ [Remote OK](https://remoteok.com), chuẩn bị tài liệu, mô phỏng giao dịch và tổng hợp kết quả. Mọi thao tác nộp đơn, xuất bản, thanh toán và liên hệ đối tác đều do chủ sở hữu thực hiện. Không có cam kết lợi nhuận.

## Phase 2 · Mục tiêu 1.000.000 đồng doanh thu thực nhận

Phương án C chạy không cần khóa AI trả phí. Dashboard đếm tổng khoản thu dương đã nhập thủ công. Số này chưa trừ hoàn tiền hoặc phí. Ghi đúng tiền khách trả, tránh ghi trùng. Lãi tính riêng bằng tổng thu trừ tổng chi. Khi có thu, dashboard nhắc xem xét phương án D. Cần cấu hình nhà cung cấp, khóa riêng và ngân sách trước khi bật dịch vụ tính phí.

- **Dự án quốc tế** hiển thị tối đa 20 tin Freelancer đang khớp mẫu. Mở từng đề xuất để đọc bản nháp tiếng Anh hoặc Tây Ban Nha và tải ZIP. Chưa có tài khoản đấu thầu hoặc kênh nhận thanh toán tích hợp. Xem lại tin gốc, xác minh khách hàng và mốc thanh toán trước khi chốt. Không coi điểm là xác suất trúng việc.
- **Hàng đợi** chứa bộ nhớ từng dịch vụ và các tác vụ. Nút ưu tiên hoặc giảm tác động lên cả dịch vụ. Có thể hoàn tác phản hồi mới nhất. Khi ghi sổ, chọn dịch vụ để cập nhật lãi theo nhóm.
- **Cơ hội** giữ các tin Remote OK để xem lại. Tin bị hạn chế địa lý hoặc có từ khóa rủi ro được tách khỏi các đề xuất tự động. Phân tích văn bản có thể sai. Mô hình Naive Bayes dùng tiêu đề và nhãn sau khi có từ 2 đánh giá tích cực và 2 tiêu cực. Trọng số học tối đa ±5, không bỏ qua điều kiện loại. Từ khóa mặc định cũ được bỏ phần ưu tiên Việt Nam khi khởi tạo hàng đợi.
- **Lịch chạy** gồm một vòng đầy đủ mỗi 6 giờ và Global mỗi 2 giờ. SQLite giữ trạng thái tác vụ, mỗi worker tối đa một việc đang chờ hoặc xử lý. Worker lỗi thử lại sau 60 và 120 giây, tối đa 3 lần. Khi khởi động lại, việc gián đoạn được xếp lại nếu còn lượt. Một tiến trình điều phối, xử lý tuần tự. Không nhân bản tài khoản hay tiến trình tự trị.

### Phạm vi và bộ lọc

Global truy vấn API công khai của Freelancer cho Excel, CSV và làm sạch dữ liệu. Chỉ xem dự án mở, công khai, có ngân sách, chưa quá hạn và tối đa 7 ngày tuổi. Tăng điểm cho việc trọn gói, mới, cạnh tranh thấp, nhu cầu gần đây trong nhóm và tín hiệu có khoản trả trước. Giảm điểm với việc cần thêm tác vụ ngoài khả năng bộ mẫu. Chặn một số yêu cầu thanh toán ngoài nền tảng, spam, điều kiện phải hiện diện và nội dung không phù hợp. Không chấm uy tín từ quốc tịch. Chưa xác minh lịch sử khách hoặc số dư ký quỹ.

Dữ liệu dự án và đề xuất nằm tạm trong RAM, được thay sau lần tải thành công, ngừng hiển thị sau 6 giờ. Mỗi lần tải dùng tối đa 3 truy vấn, cách nhau giữa hai lượt thành công ít nhất 30 phút. Không ghi các tin này vào SQLite hoặc bộ mẫu. Xem [điều khoản API](https://www.freelancer.com/about/apiterms) trước khi dùng. Dữ liệu Remote OK được xử lý riêng.

Studio tạo ba gói thử nghiệm dùng dữ liệu tổng hợp. Xuất bảng tính sang CSV UTF-8 trước. Làm sạch loại trùng nguyên dòng và cắt khoảng trắng. Đối soát so sánh số lần xuất hiện của từng mã trong hai cột cùng file. Chuyển JSON xử lý mảng đối tượng. Không nhận file khách trên máy chủ. Chỉ chạy bộ mẫu trên bản sao cục bộ và đối chiếu kết quả, không tự gửi cho khách.

## Khởi động

Cần Python 3.11+ và curl trong PATH. Không cần cài thư viện Python ngoài.

~~~bash
git clone https://github.com/dvcuong05/mmo-ai-agents.git
cd mmo-ai-agents
python3 -m unittest -v
python3 app.py
~~~

Mở [dashboard](http://127.0.0.1:8787). Lượt đầu tự chạy khi chưa có dữ liệu. Giữ tiến trình hoạt động để chạy mỗi 6 giờ kể từ khi lượt trước kết thúc. Lịch kiểm tra mỗi 30 giây, bỏ qua lượt trùng trong cùng tiến trình. Nút **Tạm dừng** ngăn công việc tiếp theo, tác vụ đang chạy có thể hoàn thành. Dùng Ctrl+C để tắt.

1. Vào **Cấu hình**, thay từ khóa mẫu bằng kỹ năng của bạn, nhập giả định giá vốn, giá bán và phí. Chọn **Chạy ngay**.
2. Vào **Cơ hội**, xem bài gốc, kiểm tra thời hạn và địa bàn. Chọn **Phù hợp** hoặc **Bỏ qua**, chọn lại để xóa đánh giá. Tin cũ được lưu và có thể hết hạn. Kiểm tra nội dung, điền thông tin thật trước khi tự gửi.
3. Vào **Sản phẩm** để xem bản mới nhất và tải về. Ví dụ chạy công cụ tải từ Forge bằng `python3 margin.py`, nhập `120000 199000 10` để nhận 59100 VND trước các chi phí khác.
4. **Thu chi** chỉ nhập khoản đã xảy ra. Sửa sai bằng bút toán ngược có ghi lý do. **Báo cáo ngày** tính trực tiếp từ lịch sử và sổ theo GMT+7. Chỉ số hoạt động đếm từng bản ghi worker, gồm cả xử lý lô và tổng kết. Ngày hôm nay cập nhật theo dữ liệu đã tải. Chưa gửi báo cáo ra ngoài.

## Cách hoạt động

| Worker | Dữ liệu và giới hạn |
| --- | --- |
| Global | Lọc dự án quốc tế và dựng đề xuất theo từng dịch vụ. |
| Studio | Kiểm thử và đóng gói công cụ Python, đầu vào và đầu ra mẫu. |
| Scout | Đọc nguồn công khai, loại trùng theo ID. Mỗi từ khóa trùng trong tiêu đề, nhãn hoặc địa bàn cộng 5 điểm. Mỗi nhãn cộng tổng đánh giá ±1 từ các tin có cùng nhãn, giới hạn ±3 mỗi nhãn. |
| Pitch | Chọn tối đa 12 tin có điểm dương chưa soạn và chưa bị bỏ qua. Chia thành lô 4, tạo tối đa 3 worker song song dùng cùng hàm soạn thảo rồi giải phóng. |
| Forge | Xuất mã Python tính lãi theo đơn từ hàm đã kiểm thử. |
| Ink và Bridge | Tạo bài mẫu và thư hợp tác dựa trên kịch bản bán hàng. |
| Market | Tính lãi đơn hàng giả định và ngưỡng chi quảng cáo. |
| Orbit | Đọc giá BTC/USD từ Coinbase, bỏ qua dữ liệu quá 15 phút hoặc lặp. Bắt đầu 1.000 USD giả lập, mua tối đa 100 USD lúc đầu hoặc khi giảm trên 2% so với mẫu trước, bán hết khi tăng trên 2%, giả định phí 0,1%. Không kết nối ví. |
| Shield | Kiểm tra ba quy tắc loại dữ liệu riêng tư khỏi Git. Không quét bên thứ ba. |

Học ở đây dùng phản hồi và lãi đã ghi nhận để xếp hạng. Nhân bản là dùng lại kỹ năng soạn thảo trong các luồng giới hạn. Hệ thống không tự sửa mã hoặc tạo tài khoản.

### Soạn bằng AI cục bộ

Mặc định Pitch dùng mẫu. Nếu đã có Ollama chạy trên 127.0.0.1:11434 và mô hình cục bộ, đặt biến `OLLAMA_MODEL` thành tên mô hình đã cài trước khi chạy app. Chỉ các tin chưa có thư mới dùng cấu hình mới. Pitch chuyển tiêu đề, công ty, địa bàn và nhãn đến mô hình. Khi kết nối lỗi sẽ dùng mẫu dự phòng. Nội dung do mô hình sinh chỉ hiển thị dạng văn bản. Kiểm tra mọi thông tin trước khi dùng.

### Vận hành và dữ liệu

- `app.py` phục vụ giao diện, API và bộ lập lịch. `engine.py` quản lý SQLite và các worker. Lỗi từng worker được ghi riêng, xem **Lịch sử** khi nguồn mạng lỗi.
- Máy chủ chỉ lắng nghe loopback. Không có đăng nhập. Chỉ chạy trên máy tin cậy, không mở cổng ra internet. Chạy một tiến trình cho mỗi cơ sở dữ liệu.
- Tắt ứng dụng trước khi sao lưu hoặc khôi phục thư mục `data/`. SQLite lưu văn bản thu chi, lịch sử và các bản nháp dạng rõ. Không nhập khóa, mật khẩu hoặc thông tin thanh toán. Dữ liệu không tự xóa. API tải toàn bộ lịch sử nên cần phân trang trước khi tăng quy mô.
- Kiểm thử dùng SQLite trong bộ nhớ và nguồn giả lập. Không cần tài khoản hay khóa API.

Xem [kế hoạch và tiêu chí mở rộng](PLAN.md).

Xem [hướng dẫn Docker, đăng nhập và Cloudflare Tunnel](deploy/README.md) khi triển khai trên máy chủ riêng.

[Website công cụ công khai](tools-site/README.md) dùng một dự án Docker độc lập. [Kết nối Freelancer qua SSH](deploy/README.md#kết-nối-freelancer-qua-ssh) chỉ dùng cho chủ tài khoản.
